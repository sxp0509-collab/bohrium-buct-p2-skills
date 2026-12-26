"""Replace plain, horizontal SVG text, using explicit safe boxes in local user units."""
from pathlib import Path
import json,sys,re,hashlib
from xml.etree import ElementTree as ET
from PIL import ImageFont

N='{http://www.w3.org/2000/svg}'
ET.register_namespace('',N[1:-1])

def units(text,keep):
    # Protect entire matched phrases. A hard line break may never divide a protected span.
    boundaries={0,len(text)}
    for m in re.finditer(r'[\u3400-\u9fff]|\s+|[^\s\u3400-\u9fff]+',text):
        boundaries.add(m.end())
    for phrase in keep:
        i=text.find(phrase)
        while i>=0:
            boundaries={j for j in boundaries if not i<j<i+len(phrase)}
            i=text.find(phrase,i+1)
    pos=sorted(boundaries)
    return [text[a:b] for a,b in zip(pos,pos[1:])]

def fit(text,font,width,height,small,large,keep=()):
    if isinstance(keep,str) or any(not isinstance(t,str) or not t.strip() or '\n' in t or t not in text for t in keep):
        raise ValueError('keep must list exact non-empty phrases present on one source line')
    if not text.strip(): raise ValueError('empty label')
    parts=[units(line,keep) for line in text.split('\n')]
    for size in range(large,small-1,-1):
        face=ImageFont.truetype(font,size)
        def length(s):
            l,t,r,b=face.getbbox(s)
            return max(face.getlength(s),r-l)
        lines=[]
        for part in parts:
            line=''
            for token in part:
                if line and length(line+token)>width and not token.isspace():
                    lines.append(line);line=''
                line+=token
            lines.append(line)
        pitch=sum(face.getmetrics())+max(1,round(.08*size))
        if pitch*len(lines)<=height and max(map(length,lines))<=width:
            return size,lines,pitch
    raise ValueError('no fit, move or enlarge approved label area')

def patch(src,plan,dst):
    if Path(src).resolve()==Path(dst).resolve(): raise ValueError('require new output')
    from fontTools.ttLib import TTFont
    tree=ET.parse(src); entries=[]; boxes=[]
    ids=[s['id'] for s in plan]
    if len(ids)!=len(set(ids)): raise ValueError('duplicate target')
    for s in plan:
        found=[e for e in tree.iter(N+'text') if e.get('id')==s['id']]
        if len(found)!=1: raise ValueError(s['id'])
        e=found[0]
        if len(e) or e.text!=s['old'] or any(k in e.attrib for k in ('style','transform','class','textLength','rotate','dx','dy')): raise ValueError('inspect original text and transforms')
        x,y,w,h=s['box']
        if min(w,h)<=0 or any(x<a+c and x+w>a and y<b+d and y+h>b for a,b,c,d in boxes): raise ValueError('unsafe label box')
        boxes.append(s['box'])
        with TTFont(s['font'],fontNumber=0) as f:
            absent=sorted({c for c in s['new'] if not c.isspace() and ord(c) not in f.getBestCmap()})
            family=f['name'].getDebugName(1)
        if absent or not family: raise ValueError(('font coverage',absent))
        size,lines,pitch=fit(s['new'],s['font'],w-4,h-2,*s['range'],s.get('keep',[]))
        e.text=None
        cx=x+w/2;cy=y+h/2
        e.attrib.update({'font-family':family,'font-size':str(size),'text-anchor':'middle','x':str(cx),'y':str(cy)})
        asc=ImageFont.truetype(s['font'],size).getmetrics()[0]
        for i,line in enumerate(lines):
            ET.SubElement(e,N+'tspan',{'{http://www.w3.org/XML/1998/namespace}space':'preserve'},x=str(cx),y=str(cy-len(lines)*pitch/2+asc+i*pitch)).text=line
        entries.append(dict(id=s['id'],old=s['old'],new=s['new'],box=s['box'],family=family,px=size,lines=lines))
    tree.write(dst,encoding='utf-8',xml_declaration=True)
    back=ET.parse(dst)
    for a in entries:
        e=next(n for n in back.iter(N+'text') if n.get('id')==a['id'])
        if ''.join(e.itertext())!=a['new'].replace('\n',''): raise ValueError('character drift')
    def locked(t):
        for n in t.iter(N+'text'):
            if n.get('id') in ids: n.clear()
        return hashlib.sha256(ET.tostring(t.getroot())).hexdigest()
    if locked(ET.parse(src))!=locked(back): raise ValueError('unapproved SVG edit')
    Path(dst).with_suffix('.labels.json').write_text(json.dumps(entries,indent=2,ensure_ascii=False),encoding='utf8')
    return entries
if __name__=='__main__': patch(sys.argv[1],json.loads(Path(sys.argv[2]).read_text('utf-8-sig')),sys.argv[3])
