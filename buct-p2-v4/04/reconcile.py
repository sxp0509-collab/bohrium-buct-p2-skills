"""Compare selected records with multiplicity before computing statistics. No automatic unit conversion."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
from collections import defaultdict
import hashlib,json
from table import read

def measurement(value):
    if value is None:return None
    try:
        x=Decimal(str(value))
        if x.is_finite():return x
    except InvalidOperation:pass
    return str(value)

def extract(headers,rows,fields):
    if len(set(fields))!=len(fields) or not set(fields)<=set(headers):
        raise ValueError(('check distinct column mapping',fields,headers))
    index=[headers.index(k) for k in fields]
    groups=defaultdict(list)
    for n,r in enumerate(rows,1):
        raw=[r[j] for j in index]
        key=tuple(None if v is None else str(v) for v in raw[:-1])+(measurement(raw[-1]),)
        groups[key].append((n,raw))
    return groups

def compare(a,primary,names,rows,table,out):
    other_names,other_rows,other_table=read(a.against,a.other_table)
    other=([a.other_id or a.id] if a.id else [])+[a.other_group or a.group,a.other_value or a.value]
    left=extract(names,rows,primary)
    right=extract(other_names,other_rows,other)
    diff=[]
    for k in dict.fromkeys([*left,*right]):
        l=left.get(k,[]);r=right.get(k,[])
        if len(l)!=len(r):
            diff.append(dict(primary_n=len(l),other_n=len(r),primary_rows=[j for j,_ in l],
                             other_rows=[j for j,_ in r],primary_values=l[0][1] if l else None,
                             other_values=r[0][1] if r else None))
    count=sum(min(len(left[k]),len(right.get(k,[]))) for k in left)
    d=dict(columns=primary,other_columns=other,table=other_table,primary_table=table,other=a.against.name,
           sha256=hashlib.sha256(a.against.read_bytes()).hexdigest(),n_primary=len(rows),n_other=len(other_rows),
           matched=count,extra_in_primary=len(rows)-count,extra_in_other=len(other_rows)-count,equal=not diff,
           difference_groups=len(diff))
    report=dict(summary=d,differences=diff,
                rule='ID and group compared as text, retaining leading zeroes. Numeric measurement values compared as decimals. Null remains distinct. Row numbers use one-based read order.')
    (out/'reconciliation.json').write_text(json.dumps(report,allow_nan=False,ensure_ascii=False,indent=2),encoding='utf8')
    return d
