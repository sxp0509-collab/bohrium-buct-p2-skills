"""Verify a composed SVG series against approved sources, then check for invisible placements."""
import argparse,copy,json
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as E
from sync import sha
from compose import validate

def render(root,scale):
    try:import pymupdf as pdf
    except ImportError:import fitz as pdf
    from PIL import Image
    with pdf.open(stream=E.tostring(root,encoding='utf-8'),filetype='svg') as doc:
        p=doc[0]
        if p.rect.width*p.rect.height*scale*scale>25000000:raise ValueError('reduce preview scale')
        pix=p.get_pixmap(matrix=pdf.Matrix(scale,scale),alpha=False,colorspace=pdf.csRGB)
        return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)

def local(folder,name):
    p=(folder/name).resolve()
    if not p.is_relative_to(folder.resolve()) or not p.is_file():raise ValueError(('missing or external',name))
    return p

def verify(folder,result,proof,scale):
    if scale<0:raise ValueError('scale must be nonnegative')
    if proof.resolve() in (folder.resolve(),result.resolve()):raise ValueError('keep proof separate')
    proof.mkdir(parents=True,exist_ok=True)
    record=json.loads((result/'mapping.json').read_bytes())
    config=json.loads((result/'style-plan.json').read_bytes())
    assets=record['assets']
    if set(assets)!=set(config.get('assets',{})):raise ValueError('asset list drift')
    for role,ref in assets.items():
        if config['assets'][role]!=ref['file'] or sha(local(folder,ref['file']))!=ref['sha256']:
            raise ValueError('asset changed '+role)
    if set(config['figures'])!={f['name'] for f in record['figures']}:raise ValueError('figure list drift')
    reports=[];review=[]
    for f in record['figures']:
        name=f['name'];target=local(result,name)
        if sha(local(folder,name))!=f['source'] or sha(target)!=f['result']:raise ValueError('file changed '+name)
        root=E.parse(target).getroot();validate(root)
        byid={e.get('id'):e for e in root.iter() if e.get('id')}
        spec=config['figures'][name]
        instances=spec.get('placements',[])
        counts=Counter(t['asset'] for t in instances)
        if counts!=Counter(f['placed_counts']) or counts!=Counter(spec.get('counts',counts)):
            raise ValueError('count mismatch '+name)
        if len({s['id'] for s in instances})!=len(instances):raise ValueError('duplicate placement')
        out=dict(name=name,counts=dict(counts),placements=[],rendered=False)
        if scale:
            from PIL import ImageChops,ImageColor
            if any(node.tag.split('}')[-1] in ('linearGradient','radialGradient','filter','pattern','mask','marker','style') for node in root.iter()):
                review.append([name,'compare effects, markers and CSS in the target renderer'])
            im=render(root,scale)
            im.save(proof/(target.stem+'.png'))
            out.update(rendered=True,pixels=list(im.size))
            if all(lo==hi for lo,hi in im.getextrema()):review.append([name,'uniform page'])
        for op in config['figures'][name].get('edits',[]):
            if 'new' in op and 'id' in op:
                if ''.join(byid[op['id']].itertext())!=op['new']:raise ValueError('text drift '+name)
        for slot in instances:
            key=slot['id'];role=slot['asset'];node=byid[key]
            if node.get('data-asset')!=role:raise ValueError(('asset mismatch',name,key))
            info=dict(id=key,asset=role,source_sha256=assets[role]['sha256'])
            if scale:
                # Remove just this instance from an in-memory copy. Leave the output file intact.
                trial=copy.deepcopy(root)
                alt=next(n for n in trial.iter() if n.get('id')==key)
                del alt[:]
                mask=ImageChops.difference(im,render(trial,scale))
                rgb=mask.split();delta=ImageChops.lighter(rgb[0],ImageChops.lighter(*rgb[1:]))
                count=im.width*im.height-delta.histogram()[0]
                info.update(visible_pixels=count,bounds_px=delta.getbbox())
                if not count:review.append([name,key,'no visible contribution in this renderer'])
                elif 'check_color' in slot:
                    color=ImageColor.getrgb(slot['check_color'])
                    if len(color)!=3:raise ValueError('check_color must be RGB')
                    box=delta.getbbox()
                    hit=delta.crop(box).point(lambda v:255 if v else 0)
                    for band,expected in zip(im.crop(box).split(),color):
                        hit=ImageChops.multiply(hit,band.point(lambda v:255 if abs(v-expected)<=8 else 0))
                    info.update(expected_color=slot['check_color'],matching_pixels=hit.histogram()[255])
                    if not info['matching_pixels']:review.append([name,key,'no matching visible color'])
            out['placements'].append(info)
        reports.append(out)
    data=dict(figures=reports,review=review,scale=scale)
    (proof/'inspection.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for field in ('folder','result','proof'):p.add_argument(field,type=Path)
    p.add_argument('--scale',type=float,default=1.5,help='0 for source and structure only')
    d=verify(**vars(p.parse_args()))
    print(json.dumps(dict(figures=len(d['figures']),review=d['review'],rendered=bool(d['scale'])),ensure_ascii=False))
