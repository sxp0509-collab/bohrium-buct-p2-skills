"""Independently reconcile the input, audit, clean table, change log and per-metric counts."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,sys,hashlib
from decimal import Decimal,localcontext

def require(test,msg):
    if not test:raise ValueError(msg)
def load(path,encoding='utf-8-sig',delimiter=','):
    with path.open(encoding=encoding,newline='') as f:return list(csv.DictReader(f,delimiter=delimiter))
def verify(src,rules,out):
    src,rules,out=map(Path,(src,rules,out))
    cfg=json.loads(rules.read_text('utf-8-sig'),parse_float=Decimal)
    m,v,u=(cfg[k] for k in ('metric','value','unit'))
    q=json.loads((out/'quality.json').read_bytes())
    for name,p in [('input',src),('rules',rules)]:
        require(hashlib.sha256(p.read_bytes()).hexdigest()==q[name+'_sha256'],name+' digest differs')
    original=load(src,cfg.get('encoding','utf-8-sig'),cfg.get('delimiter',','))
    final=load(out/'clean.csv');change=load(out/'changes.csv')
    require(len(q['audit'])==len(original)==q['input'] and len(final)==q['kept'] and len(original)==len(final)+q['excluded'],'row totals differ')
    actual={int(r['_record']):r for r in final}
    require(len(actual)==len(final),'duplicate record number')
    expected={};counts=defaultdict(Counter); conversions=0
    for n,(srcrow,a) in enumerate(zip(original,q['audit']),1):
        require(a['before']==srcrow and n==a['record'],'bad lineage '+str(n))
        after=a['after'];metric=after[m];c=counts[metric];c['input']+=1
        if a['action']=='exclude_copy':
            other=a.get('first_identical_record',0)
            require(cfg.get('drop_exact') and 0<other<n and original[other-1]==srcrow and other in actual and n not in actual,'wrong exclusion '+str(n))
            c['excluded']+=1
        else:
            require(a['action']=='keep' and actual.get(n)==dict(after,_flags='|'.join(a['flags']),_record=str(n)),'changed row '+str(n))
            c['kept']+=1;c.update(a['flags']);c['review_rows' if set(a['flags'])-{'duplicate_first'} else 'no_open_flags']+=1
        for field,val in after.items():
            if val!=srcrow[field]:expected[n,field]=(srcrow[field],val)
        rule=cfg['metrics'].get(metric)
        if after[v] and rule:
            raw=srcrow[v].strip();orig=str(rule.get('repairs',{}).get(raw,raw))
            if rule.get('decimal_mark')==',':orig=orig.replace(',','.')
            unit=srcrow[u].strip();unit=rule.get('unit_aliases',{}).get(unit,unit)
            with localcontext() as ctx:
                ctx.prec=max(80,len(orig)*3)
                require(Decimal(after[v])-Decimal(str(rule.get('offsets',{}).get(unit,0)))==Decimal(orig)*Decimal(str(rule['factors'][unit])) and after[u]==rule['target'],'conversion '+str(n))
            conversions+=1
    require(len(change)==q['changed_cells']==len(expected) and {(int(x['source_record']),x['column']):(x['old'],x['new']) for x in change}==expected,'cell log differs')
    qc=load(out/'qc.csv')
    require(len(qc)==len(counts) and {r['metric'] for r in qc}==set(counts),'metric coverage')
    for r in qc:
        for k,t in r.items():
            if k!='metric':require(int(t)==counts[r['metric']][k],r['metric']+' '+k)
    return dict(input=len(original),kept=len(final),changed_cells=len(change),value_checks=conversions,metrics=len(qc))
if __name__=='__main__':print(json.dumps(verify(*sys.argv[1:])))
