"""Pixel-local edits on verified rectangular label regions. Never guess old text or damaged background."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageFont
from labels import fit

def diffbox(a,b):
    channels=ImageChops.difference(a,b).split()
    mask=channels[0]
    for c in channels[1:]:mask=ImageChops.lighter(mask,c)
    return mask
def snap(im):
    return hashlib.sha256(im.tobytes()).hexdigest()
def approved_rows(plan,approved):
    if approved is None:return
    if len(plan)!=len(approved) or set(approved)!={t['id'] for t in plan}:
        raise ValueError('approved target IDs differ')
    for t in plan:
        ref=approved[t['id']]
        if not isinstance(ref,dict) or any(ref.get(k)!=t[k] for k in ('old','new')):
            raise ValueError(('approved text differs',t['id']))
        if 'box' in ref and ref['box']!=t['box']:raise ValueError(('wrong location',t['id']))
        if not ref['new'] and ref.get('delete') is not True:raise ValueError('deletion not confirmed')

def patch(src,plan,out,approved=None):
    approved_rows(plan,approved)
    out=Path(out); out.mkdir(exist_ok=True,parents=True)
    if (out/'figure.png').resolve()==Path(src).resolve():raise ValueError('use a separate destination')
    with Image.open(src) as f:
        base=f.convert('RGBA'); original=f.mode
        meta={k:f.info[k] for k in ('icc_profile','dpi') if k in f.info}
    dest=base.copy();mask=Image.new('L',dest.size)
    records=[];seen=set()
    if not plan: raise ValueError('empty plan')
    for t in plan:
        key=t['id']; x,y,w,h=t['box']
        if type(t.get('delete',False)) is not bool or bool(t['new'])==t.get('delete',False):
            raise ValueError('use delete=true only with an empty replacement')
        if key in seen:raise ValueError('duplicate target '+str(key))
        seen.add(key)
        if not all(type(i)==int for i in (x,y,w,h)) or x<0 or y<0 or min(w,h)<1 or x+w>base.width or y+h>base.height:
            raise ValueError('invalid box '+str(key))
        box=(x,y,x+w,y+h)
        if any(x<r['box'][0]+r['box'][2] and x+w>r['box'][0] and y<r['box'][1]+r['box'][3] and y+h>r['box'][1] for r in records):raise ValueError('overlapping edits '+str(key))
        old=base.crop(box)
        if t.get('before_sha256') and snap(old)!=t['before_sha256']:raise ValueError('source region changed '+str(key))
        allowed=Image.new('L',old.size,255)
        if 'mask' in t:
            with Image.open(t['mask']) as f:allow=f.convert('L')
            allowed=allow.crop(box) if allow.size==base.size else allow
            if allowed.size!=old.size or sum(allowed.histogram()[1:255]):raise ValueError('use a binary approved mask matching the image or box')
        for px,py,pw,ph in t.get('protect',[]):
            if min(px,py)<0 or min(pw,ph)<=0 or px+pw>w or py+ph>h:raise ValueError('protected area must be inside crop')
            allowed.paste(0,(px,py,px+pw,py+ph))
        mask.paste(allowed,box)
        if 'underlay' in t:
            with Image.open(t['underlay']) as im:clean=im.convert('RGBA')
            tile=clean.crop(box) if clean.size==base.size else clean
            if tile.size!=old.size:raise ValueError('underlay must match image or crop exactly')
        elif 'background' in t:
            tile=Image.new('RGBA',old.size,t['background'])
        else: raise ValueError('confirm flat background or provide a reviewed underlay')
        row=dict(id=key,box=t['box'],old=t['old'],new=t['new'],before_sha256=snap(old),
                 background='reviewed patch' if 'underlay' in t else t['background'])
        text=t['new']
        if text:
            font=t['font']; small,large=t['range']; pad=t.get('pad',2)
            if small<1 or large<small or pad<0:raise ValueError('invalid font constraints')
            try:
                from fontTools.ttLib import TTFont
                with TTFont(font,fontNumber=0) as ff:
                    cmap=ff.getBestCmap()
                    absent=[c for c in text if not c.isspace() and ord(c) not in cmap]
                    if absent: raise ValueError(('missing glyphs',key,absent))
                    row['glyph_coverage']='checked'
            except ImportError: row['glyph_coverage']='not measured'
            size,lines,pitch=fit(text,font,w-pad*2,h-pad*2,small,large,t.get('keep',[]))
            if ''.join(lines)!=text.replace('\n',''):raise ValueError('text mismatch')
            face=ImageFont.truetype(font,size)
            layer=Image.new('RGBA',tile.size)
            draw=ImageDraw.Draw(layer)
            bounds=[]
            for i,line in enumerate(lines):
                ink=line.strip()
                if not ink:continue
                l,top,r,b=draw.textbbox((0,0),ink,font=face)
                dx={'left':pad,'center':(w-r+l)//2,'right':w-pad-r+l}[t.get('align','center')]-l
                dy=(h-pitch*len(lines))//2+i*pitch+(pitch-b+top)//2-top
                rect=draw.textbbox((dx,dy),ink,font=face)
                if rect[0]<0 or rect[1]<0 or rect[2]>w or rect[3]>h:raise ValueError('ink clipped')
                draw.text((dx,dy),ink,font=face,fill=t.get('fill','#111111'));bounds.append(rect)
            if not layer.getbbox():raise ValueError('blank glyph layer')
            if ImageChops.multiply(layer.getchannel('A'),ImageChops.invert(allowed)).getbbox():
                raise ValueError('text overlaps a protected pixel, adjust layout '+str(key))
            after=Image.alpha_composite(tile,layer)
            if not diffbox(tile,after).getbbox():raise ValueError('invisible text')
            row.update(pixel_size=size,font=face.getname(),lines=lines,ink_boxes_local=bounds,
                       keep=t.get('keep',[]),special_characters=[dict(index=i,glyph=c,codepoint=f'U+{ord(c):04X}') for i,c in enumerate(text) if ord(c)>127 and not '\u3400'<=c<='\u9fff'])
        else:
            if not t.get('delete'):raise ValueError('empty replacement requires explicit delete')
            after=tile; row.update(action='delete')
        after=Image.composite(after,old,allowed)
        row.update(protected_pixels=allowed.histogram()[0],changed_pixels=w*h-diffbox(old,after).histogram()[0])
        row.update(after_sha256=snap(after),changed=bool(diffbox(old,after).getbbox()))
        if not row['changed'] and t['old']!=t['new']:raise ValueError('no changed pixels for '+str(key))
        records.append(row);dest.paste(after,box)
    target=out/'figure.png'
    if original=='RGB' and dest.getchannel('A').getextrema()==(255,255):dest=dest.convert('RGB')
    dest.save(target,**meta)
    with Image.open(target) as f:again=f.convert('RGBA')
    delta=diffbox(base,again)
    outside=ImageChops.multiply(delta,ImageChops.invert(mask))
    if outside.getbbox() or again.tobytes()!=dest.convert('RGBA').tobytes():raise ValueError('unapproved pixel change')
    result=dict(approval_checked=approved is not None,figure=target.name,pixels=again.size,changed_pixels=again.width*again.height-delta.histogram()[0],
        changed_outside_mask=0,changed_outside_boxes=0,labels=records,review='Original strings and permitted areas supplied by caller. Inspect glyph rendering and scientific meaning.')
    (out/'labels_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src');p.add_argument('plan',type=Path);p.add_argument('out')
    p.add_argument('--approved',type=Path,help='independent per-ID confirmed text, optional box and deletion authorization')
    a=p.parse_args()
    print(patch(a.src,json.loads(a.plan.read_text('utf-8-sig')),a.out,json.loads(a.approved.read_text('utf-8-sig')) if a.approved else None)['changed_pixels'])
