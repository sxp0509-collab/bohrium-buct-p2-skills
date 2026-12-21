"""Apply metric rules to explicitly mapped columns and rebuild rows by physical record ordinal."""
from pathlib import Path
import argparse,csv,json,hashlib,tempfile,os,sys
from collections import Counter
from clean import run
from verify_clean import verify,require

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write_csv(p,head,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(head);w.writerows(rows)
def read_csv(p,encoding='utf-8',delimiter=','):
    with p.open(encoding=encoding,newline='') as f:
        data=csv.reader(f,delimiter=delimiter,strict=True)
        header=next(data,[])
        require(header and len(header)==len(set(header)) and all(header),'empty or duplicate headers')
        rows=[]
        for n,row in enumerate(data,1):
            require(len(row)==len(header),f'ragged record {n}')
            rows.append(dict(zip(header,row)))
        return header,rows
def bridge(src,rules,out):
    cfg=json.loads(rules.read_text('utf-8-sig'),parse_float=str)
    encoding=cfg.get('encoding','utf-8-sig'); sep=cfg.get('delimiter',',')
    head,rows=read_csv(src,encoding,sep)
    require(rows,'no data rows')
    keys=cfg['key'];fields=cfg['fields']
    require(isinstance(keys,list) and keys and set(keys)<=set(head) and len(keys)==len(set(keys)),'source keys')
    require(isinstance(fields,list) and fields,'map data fields')
    require(type(cfg.get('drop_exact',False))==bool,'drop_exact must be boolean')
    reserved=['__metric','__value','__unit','__source','__column','_record','_flags']
    require(not set(keys).intersection(reserved),'reserved key name')
    used=set(keys);rename={};units={}
    for spec in fields:
        c=spec['column'];name=spec['metric']
        require(c in head and c not in used and name in cfg['metrics'],'invalid metric column '+c)
        used.add(c)
        require(('unit_column' in spec)!=('unit' in spec),'give unit or unit_column for '+c)
        rule=cfg['metrics'][name];rename[c]=spec.get('output',c)
        if 'unit_column' in spec:
            u=spec['unit_column']
            require(u in head and u not in used,'ambiguous unit column '+u)
            used.add(u)
        else:
            u=spec['unit'].strip();u=rule.get('unit_aliases',{}).get(u,u)
            require(u in rule['factors'],'unknown fixed unit '+u)
            if u!=rule['target']:require(rename[c]!=c,'set output column to disclose the new unit for '+c)
        units[rename[c]]=rule['target']
    outhead=[rename.get(c,c) for c in head]
    require(all(outhead) and len(outhead)==len(set(outhead)),'duplicate or empty output headings')
    long=out/'source-long.csv';policy=out/'long-rules.json'
    converted=dict(key=keys+['__column'],key_rules=cfg.get('key_rules',{}),metric='__metric',
        value='__value',unit='__unit',metrics=cfg['metrics'],drop_exact=False)
    policy.write_text(json.dumps(converted,ensure_ascii=False,indent=2),encoding='utf8')
    # Exclude only entire repeated source rows. Never delete a lone measurement from a replicate.
    first={};excluded=[];remaining={};pairs=[]
    for n,row in enumerate(rows,1):
        sig=tuple(row.values())
        if cfg.get('drop_exact') and sig in first and all(row[k].strip() for k in keys):
            excluded.append([n,first[sig]]);continue
        first[sig]=n;remaining[n]=dict(row)
        for spec in fields:
            c=spec['column']
            unit=row[spec['unit_column']] if 'unit_column' in spec else spec['unit']
            pairs.append([*[row[k] for k in keys],spec['metric'],row[c],unit,n,c])
    write_csv(long,keys+reserved[:5],pairs)
    result=run(long,policy,out);audit=verify(long,policy,out)
    require(audit['kept']==len(remaining)*len(fields),'missing measurement')
    ledger=[];counts={c:Counter() for c in rename};seen=set();by_name={s['column']:s for s in fields}
    out_n={n:i for i,n in enumerate(remaining,1)}
    for a in result['audit']:
        row=a['after'];n=int(row['__source']);c=row['__column'];spec=by_name[c]
        require((n,c) not in seen and rows[n-1][c]==a['before']['__value'],'coordinate mismatch')
        seen.add((n,c));target=remaining[n]
        for k in keys:target[k]=row[k]
        target[c]=row['__value']
        if 'unit_column' in spec:target[spec['unit_column']]=row['__unit']
        flags=a['flags'];counts[c].update(flags)
        counts[c]['changed_values']+=int(target[c]!=rows[n-1][c])
        ledger.append([n,c,out_n[n],rename[c],spec['metric'],rows[n-1][c],a['before']['__unit'],
                       target[c],row['__unit'],'|'.join(flags),a['missing_reason']])
    write_csv(out/'cells.csv',['source_row','source_column','output_row','output_column','metric','raw_value','raw_unit',
                              'saved_value','saved_unit','flags','missing_reason'],ledger)
    write_csv(out/'wide.csv',outhead,([r[k] for k in head] for r in remaining.values()))
    readhead,saved=read_csv(out/'wide.csv')
    require(readhead==outhead and len(saved)+len(excluded)==len(rows),'row and column conservation')
    for original,final in zip(remaining.values(),saved):
        require(list(original.values())==list(final.values()),'wide CSV round trip')
    for n,c,j,d,metric,x,u,y,v,flags,cause in ledger:
        require(saved[j-1][d]==y and rows[n-1][c]==x,'wide cell mapping')
    for c,d in rename.items():
        counts[c]['input_blank']=sum(not row[c].strip() for row in rows)
        counts[c]['output_blank']=sum(not row[d].strip() for row in saved)
    return dict(source_sha256=digest(src),rules_sha256=digest(rules),encoding=encoding,delimiter=sep,
        source_records=len(rows),output_records=len(saved),dropped_record_and_first=excluded,target_units=units,
        columns=counts,checked_cells=len(ledger),python=sys.version.split()[0],
        hashes={p.name:digest(p) for p in sorted(out.iterdir())})

def main():
    ap=argparse.ArgumentParser()
    for arg in ('source','rules','out'):ap.add_argument(arg,type=Path)
    ap.add_argument('--verify',action='store_true')
    a=ap.parse_args()
    if a.verify:
        previous=json.loads((a.out/'wide-qc.json').read_bytes())
        require(previous['source_sha256']==digest(a.source) and previous['rules_sha256']==digest(a.rules),'source or rules changed')
        with tempfile.TemporaryDirectory() as d:
            fresh=bridge(a.source,a.rules,Path(d))
            for k in fresh:
                if k!='python':require(previous.get(k)==fresh[k],'changed '+k)
            for name,expected in fresh['hashes'].items():
                require(digest(a.out/name)==expected,'artifact changed '+name)
    else:
        require(not a.out.exists() or not any(a.out.iterdir()),'use a new or empty output directory')
        a.out.parent.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=a.out.parent) as d:
            work=Path(d);fresh=bridge(a.source,a.rules,work)
            (work/'wide-qc.json').write_text(json.dumps(fresh,ensure_ascii=False,indent=2),encoding='utf8')
            a.out.mkdir(exist_ok=True)
            for p in sorted(work.iterdir(),key=lambda p:p.name=='wide-qc.json'):os.replace(p,a.out/p.name)
    print(json.dumps({k:fresh[k] for k in ('source_records','output_records','checked_cells')}))
if __name__=='__main__':main()
