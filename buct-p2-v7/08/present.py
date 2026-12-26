"""Create an editable paper presentation from reviewed page cards, then audit the actual export."""
from pathlib import Path
import argparse,json,sys,os,tempfile,math
from types import SimpleNamespace
from pptx import Presentation
from caseio import read
from office import norm,render
import deck,records,native

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def repeats(notes,slots,extra):
    import unicodedata
    def reduce(text):
        return ''.join(c for c in unicodedata.normalize('NFKC',text).casefold() if c.isalnum())
    words=reduce(notes)
    parts=[reduce(t) for t in list(slots.values())+extra if reduce(t)]
    if not words or words in parts or words==''.join(parts):return True
    # Also handle cards whose placeholders were supplied in a different order.
    return words==''.join(reduce(slots[k]) for k in sorted(slots,key=int))+''.join(map(reduce,extra))

def panel_check(deck,page,item,pdf_path,box):
    """Review the visible page crop, including overlays, at matched resolution."""
    from PIL import Image,ImageChops,ImageStat,ImageOps
    from io import BytesIO
    try:
        try:import pymupdf as fitz
        except ImportError:import fitz
        shape=next(o for o in deck.slides[page-1].shapes if o.shape_id==item['shape_id'])
        with Image.open(BytesIO(shape.image.blob)) as pic:
            source=ImageOps.exif_transpose(pic).convert('RGBA')
        base=Image.new('RGB',source.size,'white')
        base.paste(source,mask=source.getchannel('A'))
        with fitz.open(pdf_path) as doc:
            rect=fitz.Rect(box)
            view=doc[page-1]
            if view.rotation or rect.is_empty or not view.rect.contains(rect):
                return dict(review='check page geometry')
            zoom=1200/max(rect.width,rect.height)
            pix=view.get_pixmap(matrix=fitz.Matrix(zoom,zoom),clip=rect,colorspace=fitz.csRGB,alpha=False)
            visible=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        # Compare at low resolution to tolerate rasterization and JPEG compression.
        def thumb(img):return img.resize((160,160),Image.Resampling.BILINEAR if hasattr(Image,'Resampling') else Image.BILINEAR)
        diff=ImageChops.difference(thumb(base),thumb(visible))
        mean=sum(ImageStat.Stat(diff).mean)/3
        tiles=diff.resize((10,10),Image.Resampling.BOX if hasattr(Image,'Resampling') else Image.BOX)
        peak=max(b for a,b in tiles.getextrema())
        report=dict(mean_abs_rgb=round(mean,3),peak_tile_channel=peak,scale=255)
        if mean>8 or peak>38:report['review']='compare exported panel to original'
        return report
    except (ImportError,AttributeError,RuntimeError,ValueError,OSError,StopIteration,IndexError) as err:
        return dict(review='inspect exported panel manually',reason=type(err).__name__)

def plan(path):
    j=read(path);cards=j['pages']
    if not cards or len(cards)!=j['count']:raise ValueError('page count mismatch')
    j['template']=(path.parent/j['template']).resolve()
    files={str(j['template'])};review=[]
    for i,c in enumerate(cards,1):
        if c.setdefault('page',i)!=i or type(c['seconds']) not in (int,float) or c['seconds']<0:
            raise ValueError(('page order or talk allocation',i))
        for key in ('role','claim'):
            if not (c.get(key) or '').strip():raise ValueError(('missing field',i,key))
        c['source']=str((path.parent/c.get('source',j.get('paper',''))).resolve())
        files.add(c['source'])
        if type(c.get('source_page'))!=int or c['source_page']<1 or not c.get('anchor'):
            raise ValueError(('need physical source page and anchor',i))
        notes=c.get('notes','').strip()
        slots=c.get('slots',{})
        extra=[o['text'] for o in c.get('objects',[]) if o.get('kind')=='text']
        if repeats(notes,slots,extra):
            review.append([i,'speaker notes missing or repeat slide text'])
        if not c.get('limits'):review.append([i,'clarify limits of the claim'])
        if any(k!=str(int(k)) or int(k)<0 for k in slots):raise ValueError(('check placeholder idx',i))
        if min(c.get('master',0),c['layout'])<0:raise ValueError(('bad layout',i))
        for o in c.get('objects',[]):
            if 'clip_pt' in o:
                if o.get('source'):
                    o['source']=str((path.parent/o['source']).resolve());files.add(o['source'])
                if type(o.get('source_page',c['source_page']))!=int:raise ValueError('expected physical paper page number')
            if 'path' in o:
                o['path']=str((path.parent/o['path']).resolve());files.add(o['path'])
    if sum(c['seconds'] for c in cards)>j['seconds']:raise ValueError('talk exceeds time limit')
    if j.get('require_notes',True) and any(not c.get('notes','').strip() for c in cards):
        raise ValueError('fill speaker notes or specify require_notes false')
    return j,review,{f:records.digest(Path(f)) for f in sorted(files)}

def build(j,dest):
    template=j['template']
    if len(Presentation(template).slides) and not j.get('replace_sample_slides'):
        raise ValueError('review template sample slides before replacing them')
    rows=[dict(layout=c['layout'],master=c.get('master',0),slots=c.get('slots',{}),notes=c.get('notes','')) for c in j['pages']]
    deck.build(template,dict(append=rows,replace_sample_slides=True),dest)
    doc=Presentation(dest);bindings=[]
    for i,(c,s,row) in enumerate(zip(j['pages'],doc.slides,rows),1):
        used=set(map(int,row['slots']));bound=[]
        for spec in c.get('objects',[]):
            if 'slot' in spec:
                idx=int(spec['slot'])
                if idx in used:raise ValueError(('slot used twice',i,idx))
                used.add(idx)
            obj=spec.copy();crop_meta=None
            if 'clip_pt' in obj:
                from paper import crop
                if obj['kind']!='picture':raise ValueError('clip_pt requires picture')
                obj['path'],crop_meta=crop(Path(obj.get('source',c['source'])),obj.get('source_page',c['source_page']),obj,dest.parent)
            item=native.insert(s,obj)
            if obj['kind']=='text':
                x,y,w,h=item['rect_emu']
                if min(x,y)<0 or x+w>doc.slide_width or y+h>doc.slide_height:
                    raise ValueError(('text box outside slide',i))
            if crop_meta:
                if item['sha256']!=crop_meta['image_sha256']:raise ValueError('picture changed')
                item['paper_region']=crop_meta
            bound.append(item)
        bindings.append(dict(page=i,objects=bound,layout=row['layout'],master=row['master'],slots=row['slots']))
    doc.save(dest)
    actual=Presentation(dest)
    if len(actual.slides)!=len(rows):raise ValueError('incomplete deck')
    for i,(row,b,s) in enumerate(zip(rows,bindings,actual.slides),1):
        native.verify(s,b['objects'])
        if any(s.placeholders[int(k)].text!=v for k,v in row['slots'].items()):raise ValueError(('slot mismatch',i))
        if s.notes_slide.notes_text_frame.text!=row['notes']:raise ValueError(('notes mismatch',i))
    return bindings

def picture_issues(rows):
    return [[page['page'],item['shape_id'],report] for page in rows for item in page['objects']
            for report in [item.get('paper_region',{}).get('caption_check',{})] if 'review' in report]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('op',choices=['run','build','check'])
    p.add_argument('job',type=Path);p.add_argument('--out',type=Path,default=Path('/app/output'))
    a=p.parse_args();out=a.out;out.mkdir(exist_ok=True,parents=True)
    j,review,inputs=plan(a.job);target=out/'presentation.pptx';pdf=target.with_suffix('.pdf')
    cards=out/'plan.json';ledger=out/'binding.json';job_hash=records.digest(a.job)
    if any(str((out/n).resolve()) in inputs for n in ['presentation.pptx','presentation.pdf','plan.json','binding.json','claim-source.json','time.json','checks.json','changes.json']):
        raise ValueError('keep input and output separate')
    if a.op!='check':
        with tempfile.TemporaryDirectory(dir=out) as t:
            dest=Path(t)/'new.pptx'
            rows=build(j,dest);h=records.digest(dest)
            os.replace(dest,target)
        write(ledger,dict(pages=rows,pptx_sha256=h,job_sha256=job_hash,inputs=inputs))
        write(cards,j['pages'])
        if a.op=='build':return dict(next='Render this PPTX to PDF, then check',review=review+picture_issues(rows))
        render(target,out)
    binding=read(ledger)
    if not pdf.is_file() or pdf.stat().st_mtime_ns<target.stat().st_mtime_ns:
        raise ValueError('export a fresh PDF from this deck')
    if inputs!=binding['inputs'] or job_hash!=binding['job_sha256'] or records.digest(target)!=binding['pptx_sha256']:
        raise ValueError('input, deck or plan changed, rebuild before checking')
    write(cards,j['pages'])
    summary=records.export(SimpleNamespace(map=cards,out=out,count=j['count'],seconds=j['seconds'],template=j['template'],before=None))
    checks=read(out/'checks.json');claims=read(out/'claim-source.json')
    from importlib.metadata import version,PackageNotFoundError
    checks['versions']={'python':sys.version.split()[0]}
    for pkg in ('python-pptx','Pillow','PyMuPDF','lxml'):
        try:checks['versions'][pkg]=version(pkg)
        except PackageNotFoundError:continue
    packed=Presentation(target)
    summary['review']+=review+picture_issues(binding['pages'])
    elapsed=0;seen_notes={};script=[]
    for card,slide in zip(j['pages'],packed.slides):
        spoken=slide.notes_slide.notes_text_frame.text
        title=slide.shapes.title
        words=norm(spoken)
        if words:
            if words in seen_notes:summary['review'].append([card['page'],'duplicate speaker notes',seen_notes[words]])
            seen_notes[words]=card['page']
        tick=elapsed+card['seconds']
        script.append(dict(page=card['page'],title=title.text if title is not None else card['claim'],
                           start_s=elapsed,end_s=tick,notes=spoken,transition=card.get('transition'),
                           source_page=card['source_page'],anchor=card['anchor']))
        elapsed=tick
    write(out/'speaker-notes.json',script)
    for c,observed,claim,b in zip(j['pages'],checks['pages'],claims,binding['pages']):
        i=c['page'];claim['objects']=b['objects'];claim['anchor_pages']=observed.get('anchor_pages',[])
        if not observed.get('template_match'):summary['errors'].append([i,'layout inheritance requires inspection'])
        if (observed.get('render',{}).get('smallest_pt') or math.inf)<j.get('min_font_pt',0):
            summary['review'].append([i,'compare minimum font against footnote and axis rules'])
        if j.get('require_notes',True) and not observed['notes_present']:summary['errors'].append([i,'required notes missing'])
        render_info=observed.get('render',{})
        for item in claim['objects']:
            if item['kind']!='picture':continue
            if 'paper_region' in item:
                region=item['paper_region'];region['source_sha256']=inputs[region['source']]
            boxes=render_info.get('image_boxes_pt',[])
            if not boxes:
                summary['review'].append([i,'verify rendered picture manually',item['shape_id']])
                continue
            pw,ph=render_info['page_pt'];left,top,width,height=item['rect_emu']
            sx=pw/packed.slide_width;sy=ph/packed.slide_height
            expected=[left*sx,top*sy,(left+width)*sx,(top+height)*sy]
            def delta(box):return max(abs(x-y) for x,y in zip(box,expected))
            found=min(boxes,key=delta)
            item['export_box_check']=dict(expected_pt=expected,nearest_pt=found,max_error_pt=delta(found))
            if delta(found)>2:summary['review'].append([i,'check image placement or tiling',item['shape_id']])
            else:
                result=panel_check(packed,i,item,pdf,found)
                item['export_image_check']=result
                if 'review' in result:summary['review'].append([i,result['review'],item['shape_id']])
    checks.update(errors=summary['errors'],review=summary['review'])
    write(out/'checks.json',checks);write(out/'claim-source.json',claims)
    return summary
if __name__=='__main__':
    info=main();print(json.dumps(info,ensure_ascii=False));sys.exit(int(bool(info.get('errors'))))
