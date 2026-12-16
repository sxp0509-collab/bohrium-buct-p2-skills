"""Use only for your locally authored stage scripts. Run from a dedicated work directory."""
import hashlib,json,sys,subprocess,platform,os
from pathlib import Path
from importlib.metadata import version,PackageNotFoundError

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic(file,data):
    temp=file.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    temp.replace(file)
def run(plan):
    state=Path('stages.json')
    cache=json.loads(state.read_text('utf8')) if state.exists() else {}
    env={'python':sys.version,'system':platform.platform(),'runner':digest(__file__)}
    for mod in plan.get('packages',[]):
        try: env[mod]=version(mod)
        except PackageNotFoundError: env[mod]=None
    chain=''; used=set(); log=[]
    for i,s in enumerate(plan['stages']):
        key=str(i)+'-'+s['script']
        outputs=s['outputs']
        if not outputs or len(set(outputs))!=len(outputs) or used.intersection(outputs) or set(outputs).intersection(s['inputs']): raise ValueError('require distinct stage outputs')
        used.update(outputs)
        ins={p:digest(p) for p in [s['script'],*s['inputs']]}
        sig=hashlib.sha256(json.dumps([chain,env,ins,s],sort_keys=True).encode()).hexdigest()
        prev=cache.get(key,{})
        if prev.get('signature')==sig and all(Path(p).is_file() and digest(p)==prev['files'].get(p) for p in outputs):
            log.append([key,'reuse'])
        else:
            cache={k:v for k,v in cache.items() if int(k.split('-')[0])<i}
            atomic(state,cache)
            for p in outputs:
                f=Path(p)
                if f.is_absolute() or not f.resolve().is_relative_to(Path.cwd().resolve()): raise ValueError('use relative work paths')
                if f.exists(): raise FileExistsError(f'move stale work output to archive before retry: {p}')
            r=subprocess.run([sys.executable,s['script'],*s.get('args',[])],capture_output=True,timeout=s.get('timeout',120),env=dict(os.environ,PYTHONHASHSEED='0'))
            Path(f'step-{i}.log').write_bytes(r.stdout+b'\n'+r.stderr)
            if r.returncode or not all(Path(p).is_file() and Path(p).stat().st_size for p in outputs):
                raise RuntimeError(f'failed {key}, inspect step-{i}.log, move incomplete files before resuming')
            cache[key]=dict(signature=sig,inputs=ins,files={p:digest(p) for p in outputs},environment=env)
            atomic(state,cache);log.append([key,'run'])
        chain=sig
    return log
if __name__=='__main__': print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text('utf-8-sig')))))
