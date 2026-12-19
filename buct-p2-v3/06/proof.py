"""Check the final labels against the source and plan, and export crops for human review."""
from pathlib import Path
from PIL import Image
from raster import snap,diffbox
import json,sys

def check(src,plan,out,work):
    src,plan,out,work=map(Path,(src,plan,out,work));work.mkdir(exist_ok=True,parents=True)
    with Image.open(src) as im:base=im.convert('RGBA')
    with Image.open(out/'figure.png') as im:result=im.convert('RGBA')
    if base.size!=result.size:raise ValueError('canvas changed')
    data=json.loads((out/'labels_check.json').read_bytes())
    edits=json.loads(plan.read_bytes());records=data['labels']
    if len(edits)!=len(records):raise ValueError('target count differs')
    diff=diffbox(base,result);total=0
    for i,(t,rec) in enumerate(zip(edits,records),1):
        if any(t[k]!=rec[k] for k in ('id','old','new','box')):raise ValueError('label manifest mismatch')
        if 'lines' in rec and ''.join(rec['lines'])!=t['new'].replace('\n',''):raise ValueError('layout text differs')
        x,y,w,h=t['box'];box=(x,y,x+w,y+h)
        a=base.crop(box);b=result.crop(box)
        if rec['before_sha256']!=snap(a) or rec['after_sha256']!=snap(b):raise ValueError('crop mismatch')
        delta=diff.crop(box);total+=w*h-delta.histogram()[0]
        diff.paste(0,box)
        sheet=Image.new('RGB',(w*3+8,h),'#d7dfe8')
        sheet.paste(a,(0,0),a);sheet.paste(b,(w+4,0),b);sheet.paste(delta.convert('RGB'),(w*2+8,0))
        sheet.save(work/f'{i:03}.png')
    if diff.getbbox() or total!=data['changed_pixels']:raise ValueError('unplanned pixel change')
    return dict(labels=len(edits),changed_pixels=total,outside=0,review='Check source, result and absolute difference from left to right.')
if __name__=='__main__':print(json.dumps(check(*sys.argv[1:])))
