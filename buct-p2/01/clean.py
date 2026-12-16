"""Run on one long-form CSV. Exact unit aliases and QC limits come from the work order."""
import csv, sys, json, hashlib, re
from collections import Counter,defaultdict
from pathlib import Path
from decimal import Decimal,InvalidOperation,localcontext

def run(src,rules,out):
    src,rules,out=map(Path,(src,rules,out))
    out.mkdir(exist_ok=True,parents=True)
    cfg=json.loads(rules.read_text('utf-8-sig'),parse_float=Decimal)
    m,v,u=[cfg[k] for k in ('metric','value','unit')]
    key=cfg['key']
    if not key: raise ValueError('empty key')
    with src.open(encoding=cfg.get('encoding','utf-8-sig'),newline='') as f:
        rd=csv.DictReader(f,delimiter=cfg.get('delimiter',','))
        h=rd.fieldnames or []
        if len(h)!=len(set(h)) or not set(key+[m,v,u])<=set(h) or {'_record','_flags'}&set(h):
            raise ValueError('header mismatch or reserved field')
        rows=list(rd)
    audit=[]; groups=defaultdict(list); output=[]
    for n,r in enumerate(rows,1):
        if None in r or None in r.values(): raise ValueError(f'ragged record {n}')
        y=dict(r); flags=[]
        metric=r[m].strip(); spec=cfg['metrics'].get(metric)
        raw=r[v].strip(); unit=r[u].strip()
        if not spec: flags.append('unmapped_metric')
        else:
            y[m]=metric
            if raw in spec.get('missing',['']): flags.append('missing')
            elif unit not in spec['factors']: flags.append('unmapped_unit')
            else:
                raw=spec.get('repairs',{}).get(raw,raw)
                try:
                    if not re.fullmatch(r'[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?',raw):
                        raise InvalidOperation
                    with localcontext() as ctx:
                        ctx.prec=max(50,2*len(raw))
                        x=Decimal(raw)*Decimal(str(spec['factors'][unit]))
                    if not x.is_finite(): raise InvalidOperation
                    y[v],y[u]=str(x),spec['target']
                    if ('min' in spec and x<Decimal(str(spec['min']))) or ('max' in spec and x>Decimal(str(spec['max']))):
                        flags.append('outside_qc')
                except InvalidOperation: flags.append('invalid')
            if flags and flags[0] in ('missing','invalid','unmapped_unit'): y[v]=''
        k=tuple(y[c] for c in key)
        if all(a.strip() for a in k): groups[k].append(n-1)
        else: flags.append('incomplete_key')
        output.append(y)
        audit.append(dict(record=n,key=k,flags=flags,before=r,after=y))
    for indexes in groups.values():
        if len(indexes)<2: continue
        same=len({tuple(rows[i].values()) for i in indexes})==1
        for j,i in enumerate(indexes):
            audit[i]['flags'].append(('duplicate_copy' if j else 'duplicate_first') if same else 'key_collision')
    kept=[]
    for a in audit:
        a['action']='exclude_copy' if cfg.get('drop_exact') and 'duplicate_copy' in a['flags'] else 'keep'
        if a['action']=='keep': kept.append(dict(a['after'],_record=a['record'],_flags='|'.join(a['flags'])))
    if (out/'clean.csv').resolve()==src.resolve(): raise ValueError('would overwrite source')
    with (out/'clean.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,h+['_record','_flags']); w.writeheader(); w.writerows(kept)
    summary=dict(input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),rules_sha256=hashlib.sha256(rules.read_bytes()).hexdigest(),input=len(rows),kept=len(kept),excluded=len(rows)-len(kept),flags=Counter(x for a in audit for x in a['flags']),audit=audit)
    (out/'quality.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    return summary
if __name__=='__main__': run(*sys.argv[1:])
