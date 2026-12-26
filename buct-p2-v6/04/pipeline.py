"""Run grouped analysis, validate the saved artifacts and reuse only intact successful versions."""
from pathlib import Path
from collections import Counter,defaultdict
from importlib.metadata import version,PackageNotFoundError
import statistics as st
from rerun import bundle
import hashlib,tempfile,json,os,csv,math,subprocess,sys,argparse
from table import read
import impact
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
def check(cond,why):
    if not cond:raise ValueError(why)
def load(p):return json.loads(p.read_bytes())
def verify(folder,source,table_name,ident,missing):
    d=load(folder/'analysis.json')
    check(sha(source)==d['sha256'],'input changed during analysis')
    if d['comparison']:check(d['comparison']['equal'],'cross-source mismatch, inspect analysis.json')
    names,original,_=read(source,table_name)
    expected=[];excluded=[]
    for i,row in enumerate(original,1):
        r=dict(zip(names,row));g=r[d['group']];x=r[d['value']];key=r[ident] if ident else i
        try:
            if g is None or not str(g).strip() or str(x).strip() in missing:raise ValueError()
            v=float(x)
            if not math.isfinite(v):raise ValueError()
        except (TypeError,ValueError):
            excluded.append(key);continue
        expected.append((str(key),str(g),v))
    check(len(expected)+len(excluded)==len(original)==d['n_input'] and len(expected)==d['n_used'],'row flow')
    check(Counter(excluded)==Counter(x['id'] for x in d['exclusions']),'wrong exclusions')
    with (folder/'analysis.csv').open(encoding='utf8',newline='') as f:
        observed=[(x['id'],x['group'],float(x['value'])) for x in csv.DictReader(f)]
    check(Counter(expected)==Counter(observed),'analysis rows')
    groups=defaultdict(list)
    for _,g,v in observed:groups[g].append(v)
    text=(folder/'report.md').read_text('utf8')
    check(set(groups)==set(d['groups']),'missing group')
    for g,vals in groups.items():
        desc=d['groups'][g];n=len(vals);mean=math.fsum(vals)/n
        check(n==desc['n'] and math.isclose(mean,desc['mean'],rel_tol=1e-12,abs_tol=1e-13),'mean or n drift '+g)
        q1,median,q3=st.quantiles(vals,n=4,method='inclusive') if n>1 else vals*3
        sd=st.stdev(vals) if n>1 else None
        for name,target in zip(('sd','q1','median','q3'),(sd,q1,median,q3)):
            check((target is None and desc[name] is None) or (target is not None and math.isclose(target,desc[name],abs_tol=1e-12,rel_tol=1e-12)),name+' drift '+g)
        full='|'+g.replace('|','&#124;').replace('\n',' ').replace('\r',' ')+f'|{n}|'+'|'.join('NA' if desc[k] is None else format(desc[k],'.6g') for k in ('mean','sd','q1','median','q3'))+'|'
        check(full in text.splitlines(),'report mismatch '+g)
    flow,qc=impact.account(names,original,d['group'],d['value'],ident,missing,d['groups'])
    impact.verify_outputs(folder,flow,qc,text)
    check([r['reason'] for r in flow if r['reason']]==[r['reason'] for r in d['exclusions']],'wrong exclusion reasons')
    check(d['exact_copies_retained']==qc['retained_copies'] and d['empty_groups']==qc['empty_groups'],'wrong group coverage')
    marks=folder/'groups-marks.json'
    if marks.exists():
        from PIL import Image
        m=load(marks)
        check(Counter(expected)==Counter((str(p['id']),p['group'],p['x']) for p in m['marks']),'plot point drift')
        for g,desc in d['groups'].items():
            check(m['quartile_marks'][g]==[desc[k] for k in ('q1','median','q3')],'quartile glyph drift '+g)
        with Image.open(folder/'groups.png') as im:
            im.load();check(list(im.size)==m['pixel_size'],'image sizes')
        check((folder/'groups.pdf').read_bytes().startswith(b'%PDF-') and '](groups.png)' in text,'unlinked figure')
    return dict(empty_groups=qc['empty_groups'],retained_copies=qc['retained_copies'],flagged=qc['flagged'],excluded_by_reason=dict(Counter(e['reason'] for e in d['exclusions'])),quartile_checks=len(groups),input=len(original),excluded=len(excluded),retained=len(observed),groups=len(groups),marks=len(expected) if marks.exists() else None)
def run(a):
    here=Path(__file__).resolve().parent;dest=a.out
    dest.mkdir(parents=True,exist_ok=True)
    options=['--group',a.group,'--value',a.value]
    for arg in ('table','id','unit','test','against','other_table','width','dpi'):
        v=getattr(a,arg)
        if v is not None:options+=['--'+arg.replace('_','-'),str(v)]
    options+=['--missing='+x for x in a.missing]
    if not a.no_plot:options+=['--plot']
    if a.pairs:options+=['--pairs']
    env={'python':sys.version}
    for name in ('scipy','numpy','matplotlib','Pillow'):
        try:env[name]=version(name)
        except PackageNotFoundError:env[name]=None
    config=dict(source=str(a.file),sha256=sha(a.file),second=sha(a.against) if a.against else None,args=options,environment=env,
                code={f:sha(here/f) for f in ('pipeline.py','table.py','groups.py','contrast.py','impact.py','rerun.py')})
    sig=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    for path in sorted(dest.glob('run-*/verified.json')):
        try:
            prior=load(path);files=prior['files']
            if prior['signature']!=sig or not files:continue
            if set(files)!={p.name for p in path.parent.iterdir() if p!=path}:continue
            if any(sha(path.parent/f)!=h for f,h in files.items()):continue
            if prior.get('checks')!=verify(path.parent,a.file,a.table,a.id,a.missing):continue
            return dict(status='reuse',directory=str(path.parent),**prior['checks'])
        except (ValueError,KeyError,OSError):continue
    folder=Path(tempfile.mkdtemp(prefix='run-',dir=dest))
    save(folder/'inputs.json',config)
    try:
        r=subprocess.run([sys.executable,here/'groups.py',a.file,*options,'--out',folder],capture_output=True,timeout=a.timeout,env=dict(os.environ,PYTHONHASHSEED='0',PYTHONUTF8='1'))
        (folder/'process.log').write_bytes(r.stdout+b'\n'+r.stderr)
        if r.returncode and b'cross-source mismatch' in r.stderr:raise ValueError('cross-source mismatch, inspect analysis.json')
        check(r.returncode==0,'analysis failed, inspect process.log')
        checks=verify(folder,a.file,a.table,a.id,a.missing)
        check(sha(a.file)==config['sha256'] and (not a.against or sha(a.against)==config['second']),'source changed')
        check(a.no_plot or checks['marks'] is not None,'missing plot')
        bundle(a,folder,'pipeline.py',['groups.py','table.py','contrast.py','impact.py'])
        save(folder/'verified.json',dict(signature=sig,checks=checks,files={f.name:sha(f) for f in folder.iterdir()}))
        return dict(status='run',directory=str(folder),**checks)
    except Exception as e:
        save(folder/'failed.json',dict(reason=str(e),signature=sig))
        raise RuntimeError(str(folder)+' '+str(e)) from e
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    for k in ('group','value'):p.add_argument('--'+k,required=True)
    for k in ('table','id','unit','test','other-table','width','dpi'):p.add_argument('--'+k)
    for k in ('pairs','no-plot'):p.add_argument('--'+k,action='store_true')
    p.add_argument('--against',type=Path);p.add_argument('--missing',action='append',default=[])
    p.add_argument('--out',type=Path,default=Path('runs'));p.add_argument('--timeout',type=int,default=180)
    print(json.dumps(run(p.parse_args()),ensure_ascii=False))
