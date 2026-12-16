"""Compose editable vector instances from vetted local SVG fragments."""
from pathlib import Path
import json,sys,hashlib,copy,math,re
from xml.etree import ElementTree as E
NS='http://www.w3.org/2000/svg'
E.register_namespace('',NS)
def tag(s): return '{'+NS+'}'+s
def export(c,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    style=c['style']; assets={}; sources={}; manifest=[]
    for role,path in c['assets'].items():
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',role): raise ValueError('use ASCII asset keys')
        data=Path(path).read_bytes()
        a=E.fromstring(data)
        if 'viewBox' not in a.attrib: raise ValueError('need viewBox')
        for e in a.iter():
            if e.tag.split('}')[-1] not in 'svg g rect ellipse circle path polygon polyline line'.split() or any(k.startswith('on') or k.endswith('href') or k in ('id','style','class') or 'url(' in v for k,v in e.attrib.items()):
                raise ValueError('use simple reviewed SVGs with inline attributes')
        a.set('id','asset-'+role);a.set('preserveAspectRatio','xMidYMid meet')
        assets[role]=a
        sources[role]=dict(path=path,sha256=hashlib.sha256(data).hexdigest())
    names=set()
    for f in c['figures']:
        name=f['name']; w,h=f['size']
        if name in names or Path(name).name!=name or not name.endswith('.svg') or min(w,h)<=0: raise ValueError(name)
        names.add(name)
        nodes={n['id']:n for n in f['nodes']}
        if len(nodes)!=len(f['nodes']) or len(nodes)!=f['count']: raise ValueError('node count')
        root=E.Element(tag('svg'),viewBox=f'0 0 {w} {h}',width=str(w),height=str(h))
        color=style['edge']
        def point(n,m):
            x,y=n['center'];a,b=m['center'];sw,sh=n['size']
            ratio=max(abs(a-x)*2/sw,abs(b-y)*2/sh)
            if ratio<=1: raise ValueError('overlapping node centers')
            return x+(a-x)/ratio,y+(b-y)/ratio
        for i,(a,b) in enumerate(f['edges']):
            x,y=point(nodes[a],nodes[b]);u,v=point(nodes[b],nodes[a])
            if (u-x)*(nodes[b]['center'][0]-nodes[a]['center'][0])+(v-y)*(nodes[b]['center'][1]-nodes[a]['center'][1])<=0: raise ValueError('connectors need clearance')
            E.SubElement(root,tag('line'),{'data-from':a,'data-to':b,'stroke-width':str(style['line'])},x1=str(x),x2=str(u),y1=str(y),y2=str(v),stroke=color)
            length=math.hypot(u-x,v-y)
            ux,uy=(u-x)/length,(v-y)/length
            z=min(style['line']*5,length*.4)
            points=[(u,v),(u-z*ux+z*.45*uy,v-z*uy-z*.45*ux),(u-z*ux-z*.45*uy,v-z*uy+z*.45*ux)]
            E.SubElement(root,tag('polygon'),points=' '.join(f'{px},{py}' for px,py in points),fill=color)
        for id,n in nodes.items():
            role=n['asset'];x,y=n['center'];sw,sh=n['size']
            if min(sw,sh)<=0 or x-sw/2<0 or y-sh/2<0 or x+sw/2>w or y+sh/2>h: raise ValueError(id)
            group=E.SubElement(root,tag('g'),{'data-node':id,'data-asset':role})
            a=copy.deepcopy(assets[role]);a.attrib.pop('id')
            vx,vy,vw,vh=map(float,a.attrib.pop('viewBox').replace(',',' ').split())
            scale=min(sw/vw,sh/vh)
            a.tag=tag('g')
            for k in ['width','height','x','y','preserveAspectRatio']: a.attrib.pop(k,None)
            if 'transform' in a.attrib: raise ValueError('move source transform into a child group')
            a.set('transform',f'translate({x-(vx+vw/2)*scale} {y-(vy+vh/2)*scale}) scale({scale})')
            for obj in a.iter():
                for attr in ['fill','stroke']:
                    if obj.get(attr)=='currentColor': obj.set(attr,style['palette'][role])
            group.append(a)
            if 'label' in n:
                E.SubElement(group,tag('text'),{'font-family':style['font'],'font-size':str(style['pt']),'text-anchor':'middle'},x=str(x),y=str(n['baseline']),fill=style['ink']).text=n['label']
        E.ElementTree(root).write(out/name,encoding='utf-8',xml_declaration=True)
        back=E.parse(out/name)
        if [(e.get('data-node'),e.get('data-asset')) for e in back.findall(tag('g'))]!=[(k,n['asset']) for k,n in nodes.items()] or [[e.get('data-from'),e.get('data-to')] for e in back.findall(tag('line'))]!=f['edges']: raise ValueError('mapping drift')
        manifest.append(dict(file=name,instances=len(nodes),edges=len(f['edges']),sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
    (out/'mapping.json').write_text(json.dumps(dict(config=c,assets=sources,rendered=manifest),indent=2,ensure_ascii=False),encoding='utf8')
    return manifest
if __name__=='__main__': export(json.loads(Path(sys.argv[1]).read_text('utf-8-sig')),sys.argv[2])
