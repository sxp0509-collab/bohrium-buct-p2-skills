"""Inventory a deck, build from true template layouts or patch text runs, then compare."""
import sys,json,hashlib,math
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE as Type
from pptx.util import Pt
from lxml import etree as ET

def sha(data): return hashlib.sha256(data).hexdigest()
def fp(part): return sha(ET.tostring(part._element,method='c14n')) if hasattr(part,'_element') else sha(part.blob)
def theme(master):
    return [fp(r.target_part) for r in master.part.rels.values() if r.reltype.endswith('/theme') and not r.is_external]
def layout_info(l):
    return dict(layout=l.name,layout_hash=fp(l.part),master_hash=fp(l.slide_master.part),themes=theme(l.slide_master),
        slots=[dict(idx=p.placeholder_format.idx,kind=str(p.placeholder_format.type),name=p.name,box_emu=[p.left,p.top,p.width,p.height]) for p in l.placeholders])
def item(s,w,h):
    box=[s.left,s.top,s.width,s.height]
    v=dict(id=s.shape_id,name=s.name,kind=str(s.shape_type),xml=sha(ET.tostring(s._element,method='c14n')),box_emu=box)
    if None not in box and w:
        x,y,a,b=box
        v['outside']=x<0 or y<0 or x+a>w or y+b>h
    if s.has_text_frame: v['text']=s.text
    if s.is_placeholder: v['idx']=s.placeholder_format.idx
    if s._element.find('{*}blipFill') is not None and hasattr(s,'image'):v['media']=sha(s.image.blob)
    if s.shape_type==Type.GROUP: v['children']=[item(c,None,None) for c in s.shapes]
    if s.has_chart:
        v['chart_part_sha256']=fp(s.chart.part)
    if s.has_table: v['cells']=[[c.text for c in r.cells] for r in s.table.rows]
    if s.shape_type==Type.PICTURE: v['media']=sha(s.image.blob)
    return v
def inventory(path):
    p=Presentation(path);w,h=p.slide_width,p.slide_height
    d=dict(size_emu=[w,h],layouts=[dict(layout_info(l),master_index=mi,layout_index=li) for mi,m in enumerate(p.slide_masters) for li,l in enumerate(m.slide_layouts)],slides=[])
    layout_index={id(p.slide_masters[x['master_index']].slide_layouts[x['layout_index']].part):x for x in d['layouts']}
    for i,s in enumerate(p.slides,1):
        notes=s.notes_slide.notes_text_frame if s.has_notes_slide else None
        refs={r.rId:fp(r.target_part) for r in s.part.rels.values() if not r.is_external and r.reltype.split('/')[-1] in ('image','chart','oleObject','package')}
        d['slides'].append(dict(page=i,slide_id=s.slide_id,layout=layout_index[id(s.slide_layout.part)],notes=notes.text if notes is not None else None,objects=[item(x,w,h) for x in s.shapes],refs=refs))
    return d
def diff(a,b):
    old={s['slide_id']:s for s in a['slides']}
    changed=[]
    for s in b['slides']:
        prev=old.pop(s['slide_id'],{})
        objs=lambda page:{o['id']:o for o in page.get('objects',[])}
        x,y=objs(prev),objs(s)
        changed.append(dict(page=s['page'],was=prev.get('page'),delta=[k for k in s if k!='objects' and s[k]!=prev.get(k)],shapes=sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k))))
    return dict(size_changed=a['size_emu']!=b['size_emu'],layout_catalog_changed=a['layouts']!=b['layouts'],removed=list(old),slides=changed)
def build(template,plan,out):
    if Path(template).resolve()==Path(out).resolve(): raise ValueError('require new output path')
    p=Presentation(template)
    if len(p.slides) and plan.get('replace_sample_slides'):
        for ref in list(p.slides._sldIdLst):
            p.part.drop_rel(ref.rId);p.slides._sldIdLst.remove(ref)
    for page in plan.get('append',[]):
        l=p.slide_masters[page.get('master',0)].slide_layouts[page['layout']]
        slide=p.slides.add_slide(l)
        for k,value in page['slots'].items():
            shape=slide.placeholders[int(k)]
            if not shape.has_text_frame: raise ValueError('not a text placeholder')
            shape.text=value
        for asset in page.get('pictures',[]):
            from PIL import Image
            x,y,w,h=asset['rect_pt']
            with Image.open(asset['path']) as im: iw,ih=im.size
            scale=min(w/iw,h/ih)
            slide.shapes.add_picture(asset['path'],Pt(x+(w-iw*scale)/2),Pt(y+(h-ih*scale)/2),width=Pt(iw*scale),height=Pt(ih*scale))
        slide.notes_slide.notes_text_frame.text=page['notes']
    for e in plan.get('edits',[]):
        if not 1<=e['page']<=len(p.slides): raise ValueError('page')
        slide=p.slides[e['page']-1]
        if e.get('notes') is True:
            if not slide.has_notes_slide:raise ValueError('notes not found')
            frame=slide.notes_slide.notes_text_frame
        else:
            s=next((x for x in slide.shapes if x.shape_id==e['id']),None)
            if s is None:raise ValueError(('shape missing',e['page'],e['id']))
            if 'cell' in e:
                row,col=e['cell']
                if not s.has_table or min(row,col)<0:raise ValueError('expected table and nonnegative indices')
                frame=s.table.cell(row,col).text_frame
            else:frame=s.text_frame
        old=e['old']
        if not old: raise ValueError('empty old value')
        matches=[]
        for par in frame.paragraphs:
            text=par.text
            if old in text:
                if text.find(old)!=text.rfind(old): raise ValueError('ambiguous target')
                if text!=''.join(r.text for r in par.runs):raise ValueError('contains field or break')
                matches.append((par,text.index(old)))
        if len(matches)!=1: raise ValueError('expected exactly one occurrence')
        par,begin=matches[0];end=begin+len(old);pos=0
        for r in par.runs:
            prior=r.text; stop=pos+len(prior)
            if stop>begin and pos<end:
                r.text=prior[:max(0,begin-pos)]+(e['new'] if pos<=begin else '')+prior[max(0,end-pos):]
            pos=stop
    p.save(out)
    return inventory(out)
if __name__=='__main__':
    op,*a=sys.argv[1:]
    if op=='inspect': report=inventory(a[0])
    elif op=='edit':
        inp,out,page,shape,old,new=a
        data={'edits':[dict(page=int(page),id=int(shape),old=old,new=new)]}
        report=diff(inventory(inp),build(inp,data,out))
    elif op=='diff': report=diff(*map(inventory,a))
    elif op=='build': report=build(a[0],json.loads(Path(a[1]).read_text('utf-8-sig')),a[2])
    else: raise ValueError(op)
    print(json.dumps(report,ensure_ascii=False,indent=2))
