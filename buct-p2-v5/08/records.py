"""Generate evidence records for the actual presentation and PDF. Map them to the case contract after review."""
from pathlib import Path
import argparse,json,sys,hashlib
from caseio import read
from office import audit,pages,norm

def contains_value(text,query):
    import re
    if not query:return False
    # A match for 13 kPa must not be taken from 113 kPa, -13 kPa or 0.13 kPa.
    start=r'(?<![0-9.,+−-])' if query[0].isdigit() else ''
    end=r'(?!\d|[.,]\d)' if query[-1].isdigit() else ''
    if query[-1].isalpha():end=r'(?![/⁻²³])'
    return bool(re.search(start+re.escape(query)+end,text))

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(a):
    deck=a.out/'presentation.pptx';pdf=a.out/'presentation.pdf'
    cards=read(a.map)
    d=audit(deck,pdf,a.template,a.before,a.count,a.map,a.seconds)
    if len(cards)!=d['slides'] or d['pdf_pages']!=d['slides']:raise ValueError('fix page counts before exporting evidence')
    pdf_pages=pages(pdf);claims=[];time=[];changes=[];elapsed=0;docs={}
    for card,render in zip(cards,pdf_pages):
        i=card['page'];elapsed+=card['seconds']
        time.append({'page':i,'seconds':card['seconds'],'end':elapsed})
        source=card.get('source');ref=(a.map.parent/source).resolve() if source else None
        item={k:card.get(k) for k in ('page','role','claim','source','source_page','anchor','limits','attribution','panel','conditions','transition')}
        if ref and ref.is_file():
            if ref not in docs:
                texts=pages(ref) if ref.suffix.lower()=='.pdf' else [dict(page=1,text=ref.read_text('utf-8-sig'))]
                docs[ref]=(digest(ref),{v['page']:norm(v['text']) for v in texts})
            item['source_sha256']=docs[ref][0]
        item['values']=[]
        for v in card.get('values',[]):
            src=norm(str(v['source']));dst=norm(str(v['display']))
            found=bool(src and ref in docs and contains_value(docs[ref][1].get(card.get('source_page'),''),src))
            visible=bool(dst and contains_value(norm(render['text']),dst))
            if not (found and visible):d['review'].append([i,'check value and units',v])
            if src!=dst and not v.get('reason'):d['review'].append([i,'explain rounding or unit conversion',v])
            item['values'].append(dict(v,source_found=found,render_found=visible))
        claims.append(item)
        changes.append(dict(page=i,from_page=card.get('from'),change=card.get('change'),reason=card.get('reason'),
                            layout=d['pages'][i-1]['layout'],delta=d['delta']['slides'][i-1] if d['delta'] else None))
    d.update(pptx_sha256=digest(deck),pdf_sha256=digest(pdf),map_sha256=digest(a.map))
    if a.template:d['template_sha256']=digest(a.template)
    if a.before:d['before_sha256']=digest(a.before)
    for name,o in [('plan',cards),('claim-source',claims),('time',time),('changes',changes),('checks',d)]:
        (a.out/(name+'.json')).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    return dict(slides=d['slides'],seconds=elapsed,errors=d['errors'],review=d['review'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('map',type=Path);p.add_argument('--out',type=Path,default=Path('/app/output'))
    p.add_argument('--template',type=Path);p.add_argument('--before',type=Path)
    p.add_argument('--count',type=int,required=True);p.add_argument('--seconds',type=int,required=True)
    result=export(p.parse_args())
    print(json.dumps(result,ensure_ascii=False));sys.exit(int(bool(result['errors'])))
