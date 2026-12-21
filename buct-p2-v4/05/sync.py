"""Apply reviewed role styles without rebuilding the source diagram. Python stdlib."""
import argparse,base64,csv,json,hashlib,re
from pathlib import Path
from xml.etree import ElementTree as E
ns='http://www.w3.org/2000/svg';link='{http://www.w3.org/1999/xlink}href'
E.register_namespace('',ns);E.register_namespace('xlink',link[1:].split('}')[0])
style_keys={'stroke','stroke-width','fill','font-size','font-family','font-weight','stroke-linecap','stroke-linejoin'}
geom='id d x y x1 y1 x2 y2 cx cy rx ry r points width height viewBox transform marker-start marker-end'.split()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signature(root):
    return [(e.tag,{k:e.attrib[k] for k in geom if k in e.attrib}) for e in root.iter()]
def inventory(path):
    root=E.parse(path).getroot()
    return dict(name=path.name,sha256=sha(path),viewBox=root.get('viewBox'),items=[
        dict(index=i,tag=e.tag.split('}')[-1],id=e.get('id'),role=e.get('data-role'),
          style={k:e.get(k) for k in style_keys|{'style','class'} if e.get(k)},
          text=''.join(e.itertext()) if e.tag.endswith('}text') else None)
        for i,e in enumerate(root.iter()) if e.tag.split('}')[-1] not in ('title','desc','metadata')])
def discover(folder):
    assets=folder/'assets_map.json';terms=folder/'terms.csv'
    data={'figures':[inventory(p) for p in sorted(folder.glob('series_*.svg'))],
          'svg_files':[p.name for p in sorted(folder.glob('*.svg'))]}
    for p in (folder/'style.json',assets):
        if p.exists():data[p.name]=json.loads(p.read_text('utf-8-sig'))
    if terms.exists():
        with terms.open(encoding='utf-8-sig',newline='') as f:data['terms.csv']=list(csv.DictReader(f))
    return data
def apply(folder,config,dest):
    dest.mkdir(parents=True,exist_ok=True)
    if dest.resolve()==folder.resolve():raise ValueError('keep source directory intact')
    manifest={'rules':config,'figures':[]}
    for filename,ops in config['figures'].items():
        if Path(filename).name!=filename or not filename.endswith('.svg'):raise ValueError('require a local SVG name')
        source=folder/filename;tree=E.parse(source);root=tree.getroot();before=signature(root)
        elems=list(root.iter());changed=[];touched=set()
        for edit in ops:
            if 'id' in edit:
                hits=[i for i,e in enumerate(elems) if e.get('id')==edit['id']]
                if len(hits)!=1:raise ValueError(('ambiguous id',edit['id']))
                ix=hits[0]
            else:ix=edit['index']
            if not 0<=ix<len(elems) or ix in touched:raise ValueError('use one edit per element')
            touched.add(ix);e=elems[ix];role=edit['role']
            attrs=config['roles'][role]
            for k,v in attrs.items():
                if k not in style_keys or any(x in str(v).lower() for x in ('url(',';','!important')):raise ValueError(k)
                css=e.get('style','')
                if re.search(r'(?:^|;)\s*'+re.escape(k)+r'\s*:',css):
                    css=re.sub(r'((?:^|;)\s*'+re.escape(k)+r'\s*:)[^;]*',lambda m:m[1]+str(v),css)
                    e.set('style',css)
                e.set(k,str(v))
            rec=dict(index=ix,id=e.get('id'),role=role)
            if 'asset' in edit:
                if e.tag!='{'+ns+'}image': raise ValueError('replace only an existing image slot')
                a=folder/edit['asset']
                if not a.resolve().is_relative_to(folder.resolve()) or a.suffix.lower() not in ['.svg','.png']:raise ValueError('expected local image')
                mime='svg+xml' if a.suffix.lower()=='.svg' else 'png'
                uri='data:image/'+mime+';base64,'+base64.b64encode(a.read_bytes()).decode()
                if 'href' in e.attrib:e.set('href',uri)
                e.set(link,uri);e.set('preserveAspectRatio','xMidYMid meet')
                rec.update(asset=edit['asset'],sha256=sha(a))
            if 'new' in edit:
                if len(e) or e.tag!='{'+ns+'}text' or e.text!=edit['old']:raise ValueError('confirm exact text before editing')
                e.text=edit['new'];rec.update(old=edit['old'],new=e.text)
            changed.append(rec)
        target=dest/filename
        tree.write(target,encoding='utf-8',xml_declaration=True)
        if before!=signature(E.parse(target).getroot()):raise ValueError('geometry or marker drift')
        manifest['figures'].append(dict(name=filename,source=sha(source),result=sha(target),viewBox=root.get('viewBox'),instances=changed))
    (dest/'mapping.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path);p.add_argument('--apply',type=Path);p.add_argument('--out',type=Path,default=Path('unified'))
    a=p.parse_args()
    data=apply(a.folder,json.loads(a.apply.read_text('utf-8-sig')),a.out) if a.apply else discover(a.folder)
    print(json.dumps(data,ensure_ascii=False,indent=2))
