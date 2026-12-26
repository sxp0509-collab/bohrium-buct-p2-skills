"""Bundle a relocatable recipe and the exact analysis scripts. No input rows or fonts are copied."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from importlib.metadata import version,PackageNotFoundError
HERE=Path(__file__).resolve().parent

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def bundle(a,out,entry,modules):
    if HERE==out.resolve():raise ValueError('choose a separate output directory')
    code={}
    for name in [entry,*modules,'rerun.py']:
        p=HERE/name
        (out/name).write_bytes(p.read_bytes())
        code[name]=digest(p)
    packages={'python':sys.version.split()[0]}
    for name in ('matplotlib','numpy','Pillow','PyMuPDF','scipy'):
        try:packages[name]=version(name)
        except PackageNotFoundError:continue
    params={k:v for k,v in vars(a).items() if k not in ('out','file','against','font') and v is not None}
    inputs={k:digest(Path(v)) for k,v in vars(a).items() if k in ('file','against','font') and v}
    rec=dict(entry=entry,versions=packages,code=code,inputs=inputs,options=params)
    (out/'recipe.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    return rec

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    p.add_argument('--out',required=True,type=Path)
    for key in ('against','font'):p.add_argument('--'+key,type=Path)
    a=p.parse_args()
    rec=json.loads((HERE/'recipe.json').read_bytes())
    if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):p.error('use a fresh output directory')
    if rec['entry'] not in ('table.py','pipeline.py'):p.error('unsupported entry')
    cmd=[sys.executable,HERE/rec['entry'],a.file,'--out',a.out]
    for name,expected in rec['code'].items():
        if Path(name).name!=name or digest(HERE/name)!=expected:p.error('script changed: '+name)
    for k,h in rec['inputs'].items():
        path=getattr(a,k)
        if not path or digest(path)!=h:p.error('missing or changed source: '+k)
        if k!='file':cmd+=['--'+k,path]
    for k,v in rec['options'].items():
        flag='--'+k.replace('_','-')
        if type(v)==bool:
            if v:cmd.append(flag)
        elif k=='compare':cmd+=[flag,*v]
        elif isinstance(v,list):cmd.extend(flag+'='+x for x in v)
        else:cmd.append(flag+'='+str(v))
    sys.exit(subprocess.call(cmd))
