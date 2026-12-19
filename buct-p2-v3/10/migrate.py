"""Rebuild a reviewed mapping on an actual target template. Preserve plain text, notes and uncropped pictures."""
from pathlib import Path
from io import BytesIO
import json,sys,argparse
from pptx import Presentation
from pptx.util import Pt
from PIL import Image
from deck import inventory,sha
from caseio import read

def migrate(src,template,plan,out):
    if out.resolve() in (src.resolve(),template.resolve()):raise ValueError('use a new path')
    p=Presentation(src);d=Presentation(template);rules=read(plan);changes=[];review=[]
    original=inventory(src);target=inventory(template)
    if len(d.slides):
        if not rules.get('replace_sample_slides'):raise ValueError('review sample pages before removal')
        for ref in list(d.slides._sldIdLst):
            d.part.drop_rel(ref.rId);d.slides._sldIdLst.remove(ref)
    if not rules['pages']:raise ValueError('no pages')
    for i,c in enumerate(rules['pages'],1):
        j=c['from'];mi=c.get('master',0);li=c['layout']
        if not 1<=j<=len(p.slides) or min(mi,li)<0:raise ValueError('invalid page or layout')
        old=p.slides[j-1];objects={s.shape_id:s for s in old.shapes}
        layout=d.slide_masters[mi].slide_layouts[li]
        new=d.slides.add_slide(layout);moved=[];used=set()
        for key,oid in c.get('slots',{}).items():
            o=objects[oid];slot=new.placeholders[int(key)]
            if not (o.has_text_frame and slot.has_text_frame):raise ValueError(('expected text',j,oid,key))
            if o._element.findall('.//{*}fld') or o._element.findall('.//{*}hlinkClick') or o._element.findall('.//*[@baseline]'):
                raise ValueError(('field, link or scientific superscript needs native preservation',j,oid))
            if any('math' in e.tag for e in o._element.iter()):raise ValueError(('equation requires native handling',j,oid))
            slot.text=o.text
            for a,b in zip(slot.text_frame.paragraphs,o.text_frame.paragraphs):a.level=b.level
            moved.append(dict(source_id=oid,new_id=slot.shape_id,idx=int(key),text=o.text))
            used.add(oid)
        for packet in c.get('pictures',[]):
            oid=packet['id'];o=objects[oid]
            if not hasattr(o,'image') or o.rotation or any(abs(x)>.0001 for x in (o.crop_left,o.crop_top,o.crop_right,o.crop_bottom)):
                raise ValueError(('use uncropped unrotated picture',j,oid))
            pic=o.image.blob
            if 'slot' in packet:
                slot=new.placeholders[packet['slot']]
                if slot.has_text_frame and slot.text:raise ValueError('occupied slot')
                x,y,w,h=slot.left,slot.top,slot.width,slot.height
            else:x,y,w,h=[Pt(v) for v in packet['rect_pt']]
            if None in (x,y,w,h) or min(w,h)<=0:raise ValueError('need explicit container')
            with Image.open(BytesIO(pic)) as im:iw,ih=im.size
            scale=min(w/iw,h/ih);width,height=round(scale*iw),round(scale*ih)
            pos=(x+(w-width)//2,y+(h-height)//2)
            shape=new.shapes.add_picture(BytesIO(pic),*pos,width=width,height=height)
            moved.append(dict(source_id=oid,new_id=shape.shape_id,media=sha(pic),target_box=[x,y,w,h],aspect=iw/ih))
            used.add(oid)
        for o in old.shapes:
            if o.shape_id in used:continue
            if o.is_placeholder and o.has_text_frame and not o.text and not hasattr(o,'image'):continue
            review.append([i,j,o.shape_id,o.name,'unmapped source object, inspect and recreate if needed'])
        notes=original['slides'][j-1]['notes']
        if notes is not None:new.notes_slide.notes_text_frame.text=notes
        if not notes:review.append([i,'source notes absent'])
        changes.append(dict(page=i,source_page=j,master=mi,layout=li,objects=moved))
    missing=set(range(1,len(p.slides)+1))-{c['from'] for c in rules['pages']}
    if missing:review.append(['unmapped source pages',sorted(missing)])
    out.parent.mkdir(parents=True,exist_ok=True)
    d.save(out);after=inventory(out)
    if after['size_emu']!=target['size_emu'] or len(changes)!=len(after['slides']):raise ValueError('canvas or page mismatch')
    for row,slide in zip(changes,after['slides']):
        i=row['page'];before=original['slides'][row['source_page']-1]
        if before['notes']!=slide['notes']:raise ValueError(('notes changed',i))
        expected=next(l for l in target['layouts'] if l['master_index']==row['master'] and l['layout_index']==row['layout'])
        if any(expected[k]!=slide['layout'][k] for k in ('layout_hash','master_hash','themes')):raise ValueError(('template mismatch',i))
        objs={o['id']:o for o in slide['objects']}
        for moved in row['objects']:
            obj=objs[moved['new_id']]
            if obj.get('outside'):review.append([i,obj['id'],'outside slide'])
            if 'text' in moved:
                if moved['text']!=obj['text'] or moved['idx']!=obj['idx']:raise ValueError(('text or placeholder changed',i))
            else:
                if moved['media']!=obj['media']:raise ValueError(('image mismatch',i))
                x,y,w,h=obj['box_emu']
                if abs(w-h*moved['aspect'])>1+moved['aspect']:raise ValueError(('aspect changed',i))
        row['layout_name']=slide['layout']['layout']
    return dict(source_sha256=sha(src.read_bytes()),template_sha256=sha(template.read_bytes()),output_sha256=sha(out.read_bytes()),
                pages=changes,review=review,status='review' if review else 'structure_verified')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','template','plan','output'):p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(migrate(a.source,a.template,a.plan,a.output),ensure_ascii=False,indent=2))
