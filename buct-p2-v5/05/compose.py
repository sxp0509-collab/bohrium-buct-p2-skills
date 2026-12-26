"""Batch SVG composition from explicit role bindings. Validate counts before publishing."""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as E
import argparse,copy,json,re,tempfile,shutil
from sync import ns,link,apply,sha
def tag(t):return '{'+ns+'}'+t
def validate(root):
    ids=[e.attrib['id'] for e in root.iter() if 'id' in e.attrib]
    if len(set(ids))!=len(ids):raise ValueError('duplicate SVG id')
    refs=set()
    for e in root.iter():
        for k,v in e.attrib.items():
            if k in (link,'href') and v.startswith('#'):refs.add(v[1:])
            refs.update(re.findall(r'url\(\s*#([^\s)]+)\s*\)',v))
    if refs-set(ids):raise ValueError(('missing reference',sorted(refs-set(ids))))
def icon(asset,box,prefix):
    x,y,w,h=map(float,box)
    if not all(abs(v)<1e9 for v in (x,y,w,h)) or min(w,h)<=0:raise ValueError('invalid slot')
    root=E.parse(asset).getroot()
    if root.tag!=tag('svg') or not root.get('viewBox'):raise ValueError('icon needs SVG viewBox')
    validate(root)
    vx,vy,vw,vh=map(float,root.get('viewBox').replace(',',' ').split())
    if min(vw,vh)<=0:raise ValueError('icon extent')
    k=min(w/vw,h/vh);tx=x+(w-k*vw)/2-k*vx;ty=y+(h-k*vh)/2-k*vy
    outer=E.Element(tag('g'),transform=f'translate({tx} {ty}) scale({k})')
    ids={e.attrib['id']:prefix+e.attrib['id'] for e in root.iter() if e.get('id')}
    for e in root.iter():
        if e.tag.rsplit('}',1)[-1] in ['script','foreignObject','style','animate','set']:raise ValueError('expect static icon with inline styling')
        for name,value in list(e.attrib.items()):
            if name.startswith('on') or name=='class':raise ValueError('review dynamic or external rule')
            if name=='id':e.set(name,ids[value])
            elif name in (link,'href'):
                if not value.startswith('#'):raise ValueError('icon must be self-contained')
                e.set(name,'#'+ids[value[1:]])
            elif 'url(' in value:
                if re.search(r'url\((?!\s*#)',value):raise ValueError('unsupported resource')
                e.set(name,re.sub(r'url\(\s*#([^\s)]+)\s*\)',lambda m:'url(#'+ids[m[1]]+')',value))
    root.tag=tag('g')
    for f in ('x','y','width','height','viewBox','preserveAspectRatio'):root.attrib.pop(f,None)
    outer.append(root);return outer
def preview(file,png,scale):
    try:import pymupdf as pdf
    except ImportError:import fitz as pdf
    with pdf.open(stream=file.read_bytes(),filetype='svg') as doc:
        page=doc[0]
        if page.rect.width*page.rect.height*scale**2>25000000:raise ValueError('reduce preview scale')
        pix=page.get_pixmap(matrix=pdf.Matrix(scale,scale),alpha=False,colorspace=pdf.csRGB)
        if pix.is_unicolor:raise ValueError(('blank preview',file.name))
        pix.save(str(png))
    return dict(name=png.name,pixels=[pix.width,pix.height],sha256=sha(png))

def compose(folder,plan,dest,scale=0):
    if not 0<=scale<=10:raise ValueError('invalid PNG scale')

    if dest.exists() and any(dest.iterdir()):raise ValueError('use empty output directory')
    spec=json.loads(plan.read_text('utf-8-sig'))
    figures=spec['figures']; assets=spec.get('assets',{})
    if not figures:raise ValueError('empty figure list')
    if spec.get('all_series') and {p.name for p in folder.glob('series_*.svg')}!=set(figures):
        raise ValueError('series coverage')
    asset_files={}
    for role,f in assets.items():
        p=(folder/f).resolve()
        if not p.is_relative_to(folder.resolve()) or not p.is_file() or p.suffix.lower()!='.svg':raise ValueError('local SVG asset required')
        asset_files[role]=p
    outputs={'roles':spec['roles'],'figures':{}}
    for filename,sheet in figures.items():
        if Path(filename).name!=filename or not filename.endswith('.svg'):raise ValueError(filename)
        root=E.parse(folder/filename).getroot();validate(root)
        edits=copy.deepcopy(sheet.get('edits',[]))
        if spec.get('auto_roles'):
            for i,e in enumerate(root.iter()):
                role=e.get('data-role')
                if role in spec['roles'] and not any(op.get('index')==i or ('id' in op and op['id']==e.get('id')) for op in edits):
                    edits.append(dict(index=i,role=role))
        outputs['figures'][filename]=edits
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        mapping=apply(folder,outputs,work)
        mapping['input_rules']={p.name:sha(p) for p in [folder/'style.json',folder/'assets_map.json',folder/'terms.csv'] if p.is_file()}
        mapping['assets']={k:dict(file=assets[k],sha256=sha(p)) for k,p in asset_files.items()}
        for f in mapping['figures']:
            name=f['name'];sheet=figures[name];tree=E.parse(work/name);root=tree.getroot()
            counts=Counter()
            node_ids={s['id'] for s in sheet.get('placements',[])}
            if len(node_ids)!=len(sheet.get('placements',[])) or not all(node_ids):raise ValueError('duplicate or empty placement id')
            # Substituting two nested slots would erase one of the intended bindings.
            for node in root.iter():
                if node.get('id') in node_ids:
                    if any(k is not node and k.get('id') in node_ids for k in node.iter()):raise ValueError('nested placement ids')
            parents={child:parent for parent in root.iter() for child in parent}
            for j,slot in enumerate(sheet.get('placements',[])):
                role=slot['asset'];asset=asset_files[role];key=slot['id']
                hits=[e for e in root.iter() if e.get('id')==key]
                if slot.get('add') is True:
                    if hits:raise ValueError('new id already in use')
                    node=E.SubElement(root,tag('g'),id=key);parents[node]=root
                else:
                    if len(hits)!=1 or hits[0].tag!=tag('g'):raise ValueError('expected one dedicated icon group')
                    node=hits[0]
                    if any(e.tag in (tag('text'),tag('tspan'),tag('defs')) or any('marker-' in k or k in ('data-from','data-to') for k in e.attrib) for e in node.iter()):
                        raise ValueError('cannot replace a group containing labels, definitions or edges')
                    del node[:]
                chain=[];current=node
                while current is not None:
                    chain.append(current);current=parents.get(current)
                if root.get('viewBox') and not any(e.get('transform') or e.get('style') or (e is not root and e.tag==tag('svg')) for e in chain):
                    vx,vy,vw,vh=map(float,root.get('viewBox').replace(',',' ').split())
                    x,y,w,h=map(float,slot['box'])
                    if x>=vx+vw or y>=vy+vh or x+w<=vx or y+h<=vy:raise ValueError(('off canvas',name,key))
                node.set('data-asset',role)
                node.append(icon(asset,slot['box'],f'placed_{j}_'))
                counts[role]+=1
                f.setdefault('placements',[]).append(dict(id=key,stage=slot.get('stage',node.get('data-stage',key)),asset=role,box=slot['box'],sha256=sha(asset)))
            if 'counts' in sheet and counts!=Counter(sheet['counts']):raise ValueError(('asset counts',name,dict(counts)))
            f['placed_counts']=dict(counts)
            tree.write(work/name,encoding='utf-8',xml_declaration=True)
            back=E.parse(work/name).getroot();validate(back)
            placed={e.get('id'):e.get('data-asset') for e in back.iter() if e.get('id') in node_ids}
            if placed!={v['id']:v['asset'] for v in sheet.get('placements',[])}:raise ValueError('slot binding drift')
            if scale:f['preview']=preview(work/name,(work/name).with_suffix('.png'),scale)
            f['result']=sha(work/name)
        (work/'mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
        (work/'style-plan.json').write_bytes(plan.read_bytes())
        dest.mkdir(exist_ok=True,parents=True)
        for p in work.iterdir():shutil.copyfile(p,dest/p.name)
    return {f['name']:f['placed_counts'] for f in mapping['figures']}
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('folder','plan','dest'):parser.add_argument(name,type=Path)
    parser.add_argument('--png-scale',default=0,type=float)
    parser.add_argument('--verify',action='store_true')
    a=parser.parse_args()
    if a.verify:
        with tempfile.TemporaryDirectory() as tmp:
            replay=Path(tmp)
            summary=compose(a.folder,a.plan,replay,a.png_scale)
            for p in replay.iterdir():
                ref=a.dest/p.name
                if not ref.is_file() or sha(ref)!=sha(p):raise ValueError(('replay mismatch',p.name))
    else:summary=compose(a.folder,a.plan,a.dest,a.png_scale)
    print(json.dumps(summary,ensure_ascii=False))
