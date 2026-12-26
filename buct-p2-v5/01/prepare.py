"""One entry for long and wide tables. Verify every artifact before publishing."""
import argparse,json,sys,tempfile,os
from collections import Counter,defaultdict
from pathlib import Path
from decimal import Decimal
from clean import run
from wide import bridge,digest,write_csv
from verify_clean import require,verify,load

def clean_and_check(src,rules,out):
    cfg=json.loads(rules.read_text('utf-8-sig'),parse_float=str)
    wide='fields' in cfg
    if wide:
        w=bridge(src,rules,out)
        (out/'wide-qc.json').write_text(json.dumps(w,ensure_ascii=False,indent=2),encoding='utf8')
        n,k=w['source_records'],w['output_records']
        raw,policy=out/'source-long.csv',out/'long-rules.json'
    else:
        q=run(src,rules,out)
        n,k=q['input'],q['kept']
        raw,policy=src,rules
    require(n,'no data rows')
    summary=verify(raw,policy,out)
    policy_cfg=json.loads(policy.read_text('utf-8-sig'),parse_float=str)
    m,v,u=[policy_cfg[name] for name in ('metric','value','unit')]
    q=json.loads((out/'quality.json').read_bytes())
    by_key=defaultdict(list);rows=load(out/'clean.csv')
    for a in q['audit']:
        if 'incomplete_key' not in a['flags']:by_key[tuple(a['key'])].append(a)
    issues=[];groups=Counter()
    for key,records in by_key.items():
        if len(records)<2:continue
        identities={tuple(a['before'].values()) for a in records}
        triples=[(a['after'][m],a['after'][v],a['after'][u]) for a in records]
        if len(identities)==1:status='identical_source'
        elif any(not x or 'unmapped_metric' in a['flags'] for a,(_,x,_) in zip(records,triples)):status='unresolved'
        elif len({(metric,Decimal(x),unit) for metric,x,unit in triples})==1:status='equal_after_conversion'
        else:status='conflicting'
        groups[status]+=1
        for a,(metric,x,unit) in zip(records,triples):
            source=a['before']['__source'] if wide else a['record']
            issues.append([json.dumps(key,ensure_ascii=False),status,source,metric,x,unit,a['action']])
    write_csv(out/'duplicates.csv',['key','classification','source_record','metric','value','unit','action'],issues)
    require(len(load(out/'duplicates.csv'))==len(issues),'duplicate coverage')
    # Recount from saved measurements, not from the declared missing codes alone.
    metrics=defaultdict(Counter)
    for row in rows:
        bucket=metrics[row[m]]
        bucket['retained']+=1
        flags=set(row['_flags'].split('|'))-{''}
        if 'missing' in flags:bucket['declared_missing']+=1
        elif flags.intersection({'unmapped_metric','unmapped_unit','invalid'}):bucket['unresolved_value']+=1
        else:
            bucket['numeric']+=1
            if Decimal(row[v])==0:bucket['zero']+=1
        if flags-{'duplicate_first'}:bucket['review']+=1
    for name,t in metrics.items():
        require(t['retained']==t['declared_missing']+t['unresolved_value']+t['numeric'],'response accounting')
        require(t['retained']==q['after_qc'][name]['kept'],'retained row mismatch')
        require(t['review']==q['after_qc'][name].get('review_rows',0),'review accounting')
    columns=['retained','numeric','zero','declared_missing','unresolved_value','review']
    write_csv(out/'denominators.csv',['metric',*columns,'declared_missing_rate'],
              ([name,*[t[c] for c in columns],t['declared_missing']/t['retained']] for name,t in metrics.items()))
    return dict(table='wide.csv' if wide else 'clean.csv',source_records=n,retained_records=k,
                excluded_records=n-k,measurement_audit=summary,duplicate_groups=groups,
                source_sha256=digest(src),rules_sha256=digest(rules),
                outputs={f.name:digest(f) for f in sorted(out.iterdir())},python=sys.version.split()[0])

def main():
    ap=argparse.ArgumentParser()
    for name in ('source','rules','out'):ap.add_argument(name,type=Path)
    ap.add_argument('--verify',action='store_true',help='regenerate from source and compare with the saved artifacts')
    a=ap.parse_args()
    if not a.verify:require(not a.out.exists() or not any(a.out.iterdir()),'use a new or empty output directory')
    a.out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        work=Path(tmp);report=clean_and_check(a.source,a.rules,work)
        if a.verify:
            old=json.loads((a.out/'manifest.json').read_bytes())
            for k,v in report.items():
                if k!='python':require(v==old[k],'replay differs at '+k)
            for f,h in report['outputs'].items():require(digest(a.out/f)==h,'changed artifact '+f)
        else:
            (work/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
            a.out.mkdir(exist_ok=True)
            for f in sorted(work.iterdir(),key=lambda f:f.name=='manifest.json'):os.replace(f,a.out/f.name)
    print(json.dumps({k:v for k,v in report.items() if k not in ('outputs','rules_sha256','source_sha256')},ensure_ascii=False))
if __name__=='__main__':main()
