"""Follow every source record to an exclusion or a retained measurement."""
from collections import Counter, defaultdict
import csv, json, math, statistics as st

def printable(x):
    if isinstance(x,float) and not math.isfinite(x):return repr(x)
    return x

def diagnostic(values,mask):
    subset=[v for v,remove in zip(values,mask) if not remove]
    return dict(n=len(subset),mean=st.mean(subset) if subset else None,
                delta=st.mean(subset)-st.mean(values) if subset else None)

def account(names,rows,group,value,ident,missing,desc):
    by_group=defaultdict(list);seen={};flow=[]
    for i,row in enumerate(rows,1):
        fields=dict(zip(names,row))
        raw=fields[value];g=fields[group];key=fields[ident] if ident else i
        name=None if g is None or not str(g).strip() else str(g)
        why=None;v=None
        if name is None:why='missing group'
        elif str(raw).strip() in missing:why='declared missing code'
        elif raw is None or not str(raw).strip():why='missing measure'
        else:
            try:
                v=float(raw)
                if not math.isfinite(v):v=None;why='non-finite'
            except (ValueError,TypeError):why='invalid numeric value'
        first=seen.setdefault(row,i)
        rec=dict(record=i,id=key,group=name,raw_group=g,raw_value=printable(raw),value=v,
                 reason=why,copy_of=first if first!=i else None,iqr_flag=None)
        flow.append(rec);by_group[name].append(rec)
    summary=[]
    for name,items in by_group.items():
        good=[r for r in items if r['reason'] is None]
        reasons=Counter(r['reason'] for r in items if r['reason'] is not None)
        n=len(good);total=len(items)
        if total!=n+sum(reasons.values()):raise ValueError('group denominator mismatch')
        item=dict(group=name,input=total,valid=n,excluded=total-n,reasons=dict(reasons),
                  valid_fraction=n/total,retained_copies=0,flagged=0,mean=None,
                  without_repeated_rows=None,without_flagged=None)
        if good:
            vals=[r['value'] for r in good]
            q1,_,q3=st.quantiles(vals,n=4,method='inclusive') if n>1 else vals*3
            fence=1.5*(q3-q1)
            lo,hi=desc[name]['fences']
            if n!=desc[name]['n'] or not all(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10) for a,b in [(lo,q1-fence),(hi,q3+fence)]):
                raise ValueError('group counts or IQR bounds disagree')
            for r in good:r['iqr_flag']=not lo<=r['value']<=hi
            duplicates=[r['copy_of'] is not None for r in good];flags=[r['iqr_flag'] for r in good]
            item.update(mean=st.mean(vals),retained_copies=sum(duplicates),flagged=sum(flags),
                        without_repeated_rows=diagnostic(vals,duplicates),without_flagged=diagnostic(vals,flags))
        summary.append(item)
    impact=dict(groups=summary,empty_groups=[g['group'] for g in summary if g['group'] is not None and not g['valid']],
                retained_copies=sum(g['retained_copies'] for g in summary),flagged=sum(g['flagged'] for g in summary))
    return flow,impact

def table(impact):
    def fmt(x):return 'NA' if x is None else format(x,'.6g')
    lines=['## Denominators and sensitivity by group','',
           '|Group|Input|Used|Excluded|Kept copies|IQR flags|Mean|Mean change without extra copies|Mean change without flags|',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in impact['groups']:
        label='*missing group*' if g['group'] is None else g['group'].replace('|','&#124;').replace('\n',' ').replace('\r',' ')
        cols=[label]+[str(g[k]) for k in ('input','valid','excluded','retained_copies','flagged')]+[fmt(g['mean'])]
        cols+=[fmt((g[k] or {}).get('delta')) for k in ('without_repeated_rows','without_flagged')]
        lines.append('|'+'|'.join(cols)+'|')
    lines+=['','Changes are separate diagnostic means minus the primary mean in the original units. '
            'Extra full-row copies and within-group IQR flags remain in the primary calculation. '
            'Zero usable records means no estimate. See row-flow.csv for the record decisions.']
    return lines

def write_outputs(out,flow,impact):
    with (out/'row-flow.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(flow[0]));w.writeheader();w.writerows(flow)
    (out/'impact.json').write_text(json.dumps(impact,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def verify_outputs(out,flow,impact,text):
    if json.loads((out/'impact.json').read_bytes())!=impact:raise ValueError('impact summary mismatch')
    with (out/'row-flow.csv').open(encoding='utf8',newline='') as f:
        expected=[{k:str(v) if v is not None else '' for k,v in row.items()} for row in flow]
        if list(csv.DictReader(f))!=expected:raise ValueError('source decisions mismatch')
    if '\n'.join(table(impact)) not in text:raise ValueError('group flow table mismatch')
    with (out/'analysis.csv').open(encoding='utf8',newline='') as f:
        flags=[(r['id'],r['outside_iqr_fences']) for r in csv.DictReader(f)]
        if flags!=[(str(r['id']),str(r['iqr_flag'])) for r in flow if not r['reason']]:
            raise ValueError('IQR flag mismatch')
