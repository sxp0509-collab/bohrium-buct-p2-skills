"""Replace one verified phrase while preserving scientific sub/superscripts and run formatting."""
from difflib import SequenceMatcher
from lxml import etree as ET
import re

def patch(frame,old,new):
    if not old or old==new or any(c in new for c in '\r\n\v'):raise ValueError('require a distinct single-line edit')
    left=r'(?<![\d.,+−-])' if old[0].isdigit() else ''
    right=r'(?!\d|[.,]\d)' if old[-1].isdigit() else ''
    found=[]
    for p in frame.paragraphs:
        for m in re.finditer('(?='+left+re.escape(old)+right+')',p.text):found.append((p,m.start()))
    if len(found)!=1:raise ValueError('expected exactly one occurrence without matching part of a number')
    p,begin=found[0];original=p.text
    if original!=''.join(r.text for r in p.runs):raise ValueError('review field, break or embedded formula')
    offsets=[];end=0
    for r in p.runs:
        start=end;end+=len(r.text)
        if end==start:continue
        style=r._r.find('{*}rPr')
        offsets.append((r,start,end,ET.tostring(style,method='c14n') if style is not None else b''))
    def replace(i,j,value):
        a=begin+i;b=begin+j
        touched=[row for row in offsets if row[1]<b and row[2]>a]
        if a==b:
            touched=[row for row in offsets if row[1]<=a<=row[2]]
            if a==begin:touched=[row for row in touched if row[2]>a]
            if a==begin+len(old):touched=[row for row in touched if row[1]<a]
        if not touched:raise ValueError('unresolved run')
        if value and len(value)!=b-a and len({r[3] for r in touched})>1:
            raise ValueError('ambiguous style boundary; split into explicit run edits')
        for k,(r,x,y,_) in enumerate(touched):
            if b==a and k:break
            lo=max(a,x);hi=min(b,y)
            if r._r.find('.//{*}hlinkClick') is not None:raise ValueError('review linked target separately')
            change=value[lo-a:hi-a] if len(value)==b-a else value if k==0 else ''
            r.text=r.text[:lo-x]+change+r.text[hi-x:]
    for code,a,b,u,v in reversed(SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
        if code!='equal':replace(a,b,new[u:v])
    if p.text!=original[:begin]+new+original[begin+len(old):]:raise ValueError('modified phrase mismatch')
