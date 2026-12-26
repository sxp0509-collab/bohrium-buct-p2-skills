"""Read the actual work order, index evidence and cross-check the rendered deck."""
import argparse,hashlib,json,subprocess,shutil,sys,tempfile,unicodedata
from pathlib import Path
from caseio import read
def norm(x):
    return ''.join(unicodedata.normalize('NFC',x).split())
def matches_anchor(text,cue):
    import re
    query=norm(cue)
    if not query:return False
    # Retain delimiters at the end of a match: "Table 1. 13" is not "Table 1.13".
    raw=unicodedata.normalize('NFC',text)
    left=r'(?<!\d)' if query[0].isdigit() else ''
    right=r'(?!\d|[.,]\d)' if query[-1].isdigit() else ''
    return bool(re.search(left+r'\s*'.join(map(re.escape,query))+right,raw))
def pages(src):
    try:import pymupdf as pdf
    except ImportError:
        try:import fitz as pdf
        except ImportError:
            text=subprocess.check_output(['pdftotext','-enc','UTF-8','-layout',str(src),'-']).decode().split('\f')
            if text and not text[-1].strip():text.pop()
            return [dict(page=i,text=t,review='check rendering externally') for i,t in enumerate(text,1)]
    result=[]
    with pdf.open(src) as doc:
        for i,p in enumerate(doc,1):
            spans=[s for b in p.get_text('dict',flags=0)['blocks'] for l in b.get('lines',[]) for s in l.get('spans',[]) if s['text'].strip()]
            text=p.get_text(sort=True)
            result.append(dict(page=i,text=text,needs_ocr=not norm(text),pictures=len(p.get_images()),
                image_boxes_pt=[list(x['bbox']) for x in p.get_image_info()],
                page_pt=[p.rect.width,p.rect.height],
                fonts=sorted(set(s['font'] for s in spans)),smallest_pt=min((s['size'] for s in spans),default=None),
                edge_or_glyph=[s['text'][:50] for s in spans if not p.rect.contains(pdf.Rect(s['bbox'])) or '\ufffd' in s['text']]))
    return result

def index(root):
    out={'orders':{},'attachments':[]}
    for p in sorted(root.rglob('*')):
        if not p.is_file():continue
        key=p.relative_to(root).as_posix()
        if p.name in ('case.json','material.json','slide-workorder.json'):out['orders'][key]=read(p)
        if p.suffix.lower() in ('.pptx','.pdf','.docx','.png','.svg','.jpg','.xlsx','.md','.csv'):
            out['attachments'].append(dict(path=key,bytes=p.stat().st_size))
    return out

def render(src,output):
    exe=shutil.which('soffice') or shutil.which('libreoffice')
    if not exe:raise RuntimeError('use the available Office renderer and pass its PDF to audit')
    output.mkdir(exist_ok=True,parents=True)
    target=output/(src.stem+'.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        subprocess.run([exe,'-env:UserInstallation='+(base/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(base),str(src.resolve())],timeout=120,check=True,stdout=sys.stderr)
        pdf=base/target.name
        if not pdf.is_file() or not pages(pdf):raise ValueError('no new PDF')
        shutil.copyfile(pdf,target)
    return dict(export=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest())

def each(objects):
    for o in objects:
        yield o
        yield from each(o.get('children',[]))

def audit(pptx,pdf,template=None,before=None,count=None,plan=None,seconds=None):
    from deck import inventory,diff
    after=inventory(pptx);slides=after['slides'];export=pages(pdf)
    issues=[];review=[];items=[]
    if len(export)!=len(slides) or count is not None and len(slides)!=count:issues.append('page count mismatch')
    target=inventory(template) if template else None
    if target and after['size_emu']!=target['size_emu']:issues.append('template size mismatch')
    delta=diff(inventory(before),after) if before else None
    cards=read(plan) if plan else []
    if plan and [c['page'] for c in cards]!=list(range(1,len(slides)+1)):issues.append('map must cover pages in order')
    total=sum(c['seconds'] for c in cards) if plan else None
    if seconds is not None and (total is None or total>seconds):issues.append('missing time plan or over budget')
    sources={}
    for s in slides:
        i=s['page'];actual=s['layout']
        record=dict(page=i,layout=actual['layout'],notes_present=bool((s['notes'] or '').strip()))
        if target:
            slots={z['idx'] for z in actual['slots']}
            match=any(all(actual[k]==l[k] for k in ('master_hash','layout_hash','themes')) for l in target['layouts'])
            record['template_match']=match
            if not match:review.append([i,'compare layout/master/theme with original XML'])
            missing=[o['idx'] for o in s['objects'] if 'idx' in o and o['idx'] not in slots]
            if missing:review.append([i,'placeholder outside catalog',missing])
        if not record['notes_present']:review.append([i,'missing notes'])
        if i<=len(export):
            page=export[i-1].copy();raw=norm(page.pop('text'));record['render']=page
            if not raw or page.get('edge_or_glyph'):review.append([i,'check font, crop or image-only page'])
            for o in each(s['objects']):
                if o.get('outside'):review.append([i,'shape outside',o['id']])
                for t in [o.get('text',''),*[t for r in o.get('cells',[]) for t in r]]:
                    if norm(t) and norm(t) not in raw:review.append([i,'text differs in PDF',o['id'],t[:60]])
        if plan and i<=len(cards):
            c=cards[i-1]
            if c['seconds']<0:issues.append([i,'negative seconds'])
            if not c.get('claim'):review.append([i,'missing claim'])
            if c.get('source') and c.get('anchor'):
                f=(plan.parent/c['source']).resolve()
                if f not in sources:
                    sources[f]=pages(f) if f.suffix.lower()=='.pdf' else [dict(page=1,text=f.read_text('utf-8-sig'))]
                hits=[z['page'] for z in sources[f] if matches_anchor(z['text'],c['anchor'])]
                record['anchor_pages']=hits
                if c.get('source_page') not in hits:review.append([i,'source anchor needs review',hits])
            else:review.append([i,'supply source pointer or exception'])
            if delta is not None and 'allowed_shapes' in c:
                change=delta['slides'][i-1]
                extra=set(change['shapes'])-set(c['allowed_shapes'])
                if extra:issues.append([i,'unexpected shape changes',sorted(extra)])
                remaining=set(change['delta'])
                if c.get('allow_notes'):remaining.discard('notes')
                if c.get('allow_media'):remaining.discard('refs')
                if remaining:review.append([i,'page metadata changes',sorted(remaining)])
        items.append(record)
    if delta and (delta['removed'] or delta['layout_catalog_changed'] or delta['size_changed']):review.append('check global changes')
    return dict(slides=len(slides),pdf_pages=len(export),seconds=total,errors=issues,review=review,pages=items,delta=delta)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    cmd=parser.add_subparsers(dest='op',required=True)
    for name in ['index','pages','render','audit']:
        s=cmd.add_parser(name);s.add_argument('src',type=Path)
        if name=='render':s.add_argument('output',type=Path)
        if name=='audit':
            s.add_argument('pdf',type=Path)
            for k in ('template','before','plan','count','seconds'):s.add_argument('--'+k,type=int if k in ('count','seconds') else Path)
    a=parser.parse_args()
    if a.op=='index':out=index(a.src)
    elif a.op=='pages':out=pages(a.src)
    elif a.op=='render':out=render(a.src,a.output)
    else:out=audit(a.src,a.pdf,a.template,a.before,a.count,a.plan,a.seconds)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if isinstance(out,dict) and out.get('errors'):sys.exit(1)
