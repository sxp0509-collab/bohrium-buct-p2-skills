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
    if not isinstance(key,list) or not key: raise ValueError('empty key')
    if len({m,v,u})!=3 or len(key)!=len(set(key)) or {v,u}.intersection(key):raise ValueError('ambiguous key or measurement columns')
    for label,rule in cfg['metrics'].items():
        if not rule.get('target') or not rule.get('factors'):raise ValueError('incomplete rule for '+label)
        if 'min' in rule and 'max' in rule and Decimal(str(rule['min']))>Decimal(str(rule['max'])):raise ValueError('reversed bounds for '+label)
        if set(map(str,rule.get('missing',[])))&set(rule.get('repairs',{})):raise ValueError('ambiguous missing code for '+label)
    if not isinstance(cfg.get('drop_exact',False),bool): raise ValueError('drop_exact must be boolean')
    with src.open(encoding=cfg.get('encoding','utf-8-sig'),newline='') as f:
        rd=csv.DictReader(f,delimiter=cfg.get('delimiter',','))
        h=rd.fieldnames or []
        if len(h)!=len(set(h)) or not set(key+[m,v,u])<=set(h) or {'_record','_flags'}&set(h):
            raise ValueError('header mismatch or reserved field')
        rows=list(rd)
    def normalized(name,value):
        rule=cfg.get('key_rules',{}).get(name,{})
        if rule.get('strip'):value=value.strip()
        if rule.get('casefold'):value=value.casefold()
        return rule.get('aliases',{}).get(value,value)
    if not set(cfg.get('key_rules',{}))<=set(key)-{m,v,u}:raise ValueError('key_rules only for identifier fields')
    missing_causes=Counter()
    audit=[]; groups=defaultdict(list)
    for n,r in enumerate(rows,1):
        if None in r or None in r.values(): raise ValueError(f'ragged record {n}')
        y=dict(r); flags=[]; cause=None
        for field in cfg.get('key_rules',{}):y[field]=normalized(field,r[field])
        metric=r[m].strip(); metric=cfg.get('metric_aliases',{}).get(metric,metric); spec=cfg['metrics'].get(metric)
        raw=r[v].strip(); unit=r[u].strip()
        if not spec: flags.append('unmapped_metric');y[v]=''
        else:
            y[m]=metric
            unit=spec.get('unit_aliases',{}).get(unit,unit)
            codes=spec.get('missing',[''])
            if raw in [str(x) for x in codes]:
                flags.append('missing')
                cause=str(codes[raw]) if isinstance(codes,dict) else 'unspecified'
                missing_causes[cause]+=1
            elif unit not in spec['factors']: flags.append('unmapped_unit')
            else:
                raw=str(spec.get('repairs',{}).get(raw,raw))
                if spec.get('decimal_mark')==',' and re.fullmatch(r'[+-]?(?:[0-9]+,[0-9]*|,[0-9]+)(?:[eE][+-]?[0-9]+)?',raw):
                    raw=raw.replace(',','.')
                try:
                    if not re.fullmatch(r'[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?',raw):
                        raise InvalidOperation
                    with localcontext() as ctx:
                        ctx.prec=max(50,2*len(raw))
                        factor=Decimal(str(spec['factors'][unit]))
                        offset=Decimal(str(spec.get('offsets',{}).get(unit,0)))
                        if not factor.is_finite() or not factor or not offset.is_finite():
                            raise ValueError('invalid conversion for '+metric+' '+unit)
                        x=Decimal(raw)*factor+offset
                    if not x.is_finite(): raise InvalidOperation
                    y[v],y[u]=str(x),spec['target']
                    if ('min' in spec and x<Decimal(str(spec['min']))) or ('max' in spec and x>Decimal(str(spec['max']))):
                        flags.append('outside_qc')
                except InvalidOperation: flags.append('invalid')
            if flags and flags[0] in ('missing','invalid','unmapped_unit'): y[v]=''
        k=tuple(y[c] for c in key)
        if all(a.strip() for a in k): groups[k].append(n-1)
        else: flags.append('incomplete_key')

        audit.append(dict(missing_reason=cause,record=n,key=k,flags=flags,before=r,after=y))
    for indexes in groups.values():
        if len(indexes)<2: continue
        # A,A,B is both an exact copy and a conflict. Do not collapse the whole key.
        by_raw=defaultdict(list)
        for i in indexes: by_raw[tuple(rows[i].values())].append(i)
        for dup in by_raw.values():
            if len(dup)>1:
                for j,i in enumerate(dup):
                    audit[i]['flags'].append('duplicate_copy' if j else 'duplicate_first')
                    audit[i]['first_identical_record']=dup[0]+1
        if len(by_raw)>1:
            for i in indexes: audit[i]['flags'].append('key_collision')
    kept=[]
    for a in audit:
        a['action']='exclude_copy' if cfg.get('drop_exact') and 'duplicate_copy' in a['flags'] else 'keep'
        if a['action']=='keep': kept.append(dict(a['after'],_record=a['record'],_flags='|'.join(a['flags'])))
    if any((out/n).resolve() in (src.resolve(),rules.resolve()) for n in ['review.csv','fields.csv','clean.csv','quality.json','changes.csv','qc.csv']):
        raise ValueError('output aliases input')
    with (out/'clean.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,h+['_record','_flags']); w.writeheader(); w.writerows(kept)
    with (out/'clean.csv').open(encoding='utf8',newline='') as f: saved=list(csv.DictReader(f))
    if len(saved)!=len(kept) or any(str(y[k])!=r[k] for y,r in zip(kept,saved) for k in y):
        raise ValueError('CSV round-trip mismatch')
    decisions=[]
    for a in audit:
        for col in h:
            old,new=a['before'][col],a['after'][col]
            if old!=new:
                decisions.append([a['record'],col,old,new,a['after'][m],a['action'],'|'.join(a['flags'])])
    with (out/'changes.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['source_record','column','old','new','metric_rule','action','flags']);w.writerows(decisions)
    qc=defaultdict(Counter)
    for a in audit:
        t=qc[a['after'][m]]; t['input']+=1
        t['excluded' if a['action']=='exclude_copy' else 'kept']+=1
    for r in saved:
        t=qc[r[m]]; flags=set(r['_flags'].split('|'))-{''}
        for code in flags:t[code]+=1
        if flags-{'duplicate_first'}:t['review_rows']+=1
        else:t['no_open_flags']+=1
    cols=['input','kept','excluded','no_open_flags','review_rows','missing','invalid','unmapped_metric','unmapped_unit','outside_qc','key_collision','incomplete_key','duplicate_first','duplicate_copy']
    with (out/'qc.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['metric',*cols])
        for metric,t in qc.items():
            assert t['input']==t['kept']+t['excluded'] and t['kept']==t['review_rows']+t['no_open_flags']
            w.writerow([metric,*[t[k] for k in cols]])
    with (out/'review.csv').open('w',encoding='utf8',newline='') as stream:
        w=csv.writer(stream); w.writerow(['source_record','field','key','flags','missing_reason','action','original_value','original_unit'])
        for a in audit:
            if a['flags']:
                w.writerow([a['record'],a['after'][m],json.dumps(a['key'],ensure_ascii=False),'|'.join(a['flags']),a['missing_reason'],a['action'],a['before'][v],a['before'][u]])
    with (out/'fields.csv').open('w',encoding='utf8',newline='') as stream:
        w=csv.writer(stream);w.writerow(['column','input_n','input_blank','output_n','output_blank','output_blank_rate','changed_input_cells'])
        for field in h:
            b=sum(not r[field].strip() for r in saved)
            w.writerow([field,len(rows),sum(not r[field].strip() for r in rows),len(saved),b,b/len(saved) if saved else '',sum(a['before'][field]!=a['after'][field] for a in audit)])
    summary=dict(missing_causes=missing_causes,changed_cells=len(decisions),flagged_input_records=sum(bool(a['flags']) for a in audit),after_qc=qc,input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),rules_sha256=hashlib.sha256(rules.read_bytes()).hexdigest(),input=len(rows),kept=len(kept),excluded=len(rows)-len(kept),flags=Counter(x for a in audit for x in a['flags']),audit=audit)
    (out/'quality.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    return summary
if __name__=='__main__': run(*sys.argv[1:])
