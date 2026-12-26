"""Compare original vs edited decks, checking slides, notes and optionally actual rendered pixels."""
import argparse,json,math,sys
from pathlib import Path
from deck import inventory,diff
from caseio import read

def raster(pdf):
    from PIL import Image
    import pymupdf as fitz
    with fitz.open(pdf) as d:
        for p in d:
            pm=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False,colorspace=fitz.csRGB)
            yield Image.frombytes('RGB',(pm.width,pm.height),pm.samples)

def compare(a):
    old,new=inventory(a.old),inventory(a.new)
    plan=read(a.map)
    delta=diff(old,new);errors=[];review=[];proof=[]
    if len(old['slides'])!=len(new['slides']) or delta['removed'] or delta['size_changed'] or delta['layout_catalog_changed']:
        errors.append('fixed-deck mode disallows removing or adding slides, size or template changes')
    if [x['page'] for x in plan]!=list(range(1,len(new['slides'])+1)):raise ValueError('one scope row per page required')
    if a.pdf:
        from PIL import Image,ImageChops
        first,second=map(raster,a.pdf)
    for row,card,slide in zip(delta['slides'],plan,new['slides']):
        i=row['page'];allowed=set(card['allowed_shapes']);unexpected=set(row['shapes'])-allowed
        if row['was']!=i:errors.append([i,'slide identity or order changed']);continue
        if unexpected:errors.append([i,'unauthorized shape',sorted(unexpected)])
        remaining=set(row['delta'])
        if card.get('allow_notes'):remaining.discard('notes')
        if card.get('allow_media'):remaining.discard('refs')
        if remaining:errors.append([i,'unexpected page metadata',sorted(remaining)])
        if card.get('expected_shapes') is not None and set(card['expected_shapes'])!=set(row['shapes']):
            errors.append([i,'expected edits differ'])
        if a.pdf:
            l,r=next(first,None),next(second,None)
            if l is None or r is None or l.size!=r.size:errors.append([i,'PDF geometry or page missing']);continue
            channels=ImageChops.difference(l,r).split()
            changes=ImageChops.lighter(channels[0],ImageChops.lighter(*channels[1:]))
            changed=l.width*l.height-changes.histogram()[0]
            sx,sy=l.width/old['size_emu'][0],l.height/old['size_emu'][1]
            bounds=[]
            for obj in old['slides'][i-1]['objects']:
                if obj['id'] not in allowed:continue
                if None in obj['box_emu']:review.append([i,'unresolved object extent',obj['id']]);continue
                x,y,w,h=obj['box_emu'];b=(max(0,math.floor(x*sx)),max(0,math.floor(y*sy)),min(l.width,math.ceil((x+w)*sx)),min(l.height,math.ceil((y+h)*sy)))
                if b[2]>b[0] and b[3]>b[1]:bounds.append(b);changes.paste(0,b)
            outside=l.width*l.height-changes.histogram()[0]
            proof.append(dict(page=i,changed=changed,changed_outside_original_boxes=outside,bounds_px=bounds))
            if outside:review.append([i,'pixels changed outside target',outside])
            if not allowed and changed:errors.append([i,'protected page rendered differently'])
            if row['shapes'] and not changed:review.append([i,'structure changed without visible edit'])
    if a.pdf and (next(first,None) is not None or next(second,None) is not None):errors.append('PDF contains extra pages')
    return dict(errors=errors,review=review,structure=delta,pixels=proof)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('old','new','map'):p.add_argument(name,type=Path)
    p.add_argument('--pdf',type=Path,nargs=2)
    report=compare(p.parse_args())
    print(json.dumps(report,ensure_ascii=False,indent=2));sys.exit(int(bool(report['errors'])))
