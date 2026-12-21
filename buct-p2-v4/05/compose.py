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
def compose(folder,plan,dest):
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
        mapping['assets']={k:dict(file=assets[k],sha256=sha(p)) for k,p in asset_files.items()}
        for f in mapping['figures']:
            name=f['name'];sheet=figures[name];tree=E.parse(work/name);root=tree.getroot()
            counts=Counter();slot_ids=set()
            for j,slot in enumerate(sheet.get('placements',[])):
                role=slot['asset'];asset=asset_files[role];key=slot['id']
                if not key or key in slot_ids:raise ValueError(('duplicate or empty placement id',name,key))
                slot_ids.add(key)
                hits=[e for e in root.iter() if e.get('id')==key]
                if slot.get('add') is True:
                    if hits:raise ValueError('new id already in use')
                    node=E.SubElement(root,tag('g'),id=key)
                else:
                    if len(hits)!=1 or hits[0].tag!=tag('g'):raise ValueError('expected one dedicated icon group')
                    node=hits[0]
                    if any(e.tag in (tag('text'),tag('tspan'),tag('defs')) or any('marker-' in k or k in ('data-from','data-to') for k in e.attrib) for e in node.iter()):
                        raise ValueError('cannot replace a group containing labels, definitions or edges')
                    del node[:]
                node.set('data-asset',role)
                node.append(icon(asset,slot['box'],f'placed_{j}_'))
                counts[role]+=1
                f.setdefault('placements',[]).append(dict(id=key,asset=role,box=slot['box'],sha256=sha(asset)))
            if 'counts' in sheet and counts!=Counter(sheet['counts']):raise ValueError(('asset counts',name,dict(counts)))
            f['placed_counts']=dict(counts)
            tree.write(work/name,encoding='utf-8',xml_declaration=True)
            reread=E.parse(work/name).getroot();validate(reread)
            actual={e.get('id'):e.get('data-asset') for e in reread.iter() if e.get('id')}
            for position in sheet.get('placements',[]):
                if actual.get(position['id'])!=position['asset']:raise ValueError(('placement lost',position['id']))
            f['result']=sha(work/name)
        (work/'mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
        (work/'style-plan.json').write_bytes(plan.read_bytes())
        dest.mkdir(exist_ok=True,parents=True)
        for p in work.iterdir():shutil.copyfile(p,dest/p.name)
    return {f['name']:f['placed_counts'] for f in mapping['figures']}
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('folder','plan','dest'):parser.add_argument(name,type=Path)
    a=parser.parse_args();print(json.dumps(compose(a.folder,a.plan,a.dest),ensure_ascii=False))
