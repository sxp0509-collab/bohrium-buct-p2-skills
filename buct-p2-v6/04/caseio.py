"""Probe inputs, audit artifacts and optionally write the reviewed result atomically."""
import argparse,csv,hashlib,importlib.util,json,math,shutil,sqlite3,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

def read(path):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj: raise ValueError('duplicate JSON key '+k)
            obj[k]=v
        return obj
    def number(s):
        n=float(s)
        if not math.isfinite(n): raise ValueError('non-finite JSON number')
        return n
    return json.loads(path.read_text('utf-8-sig'),object_pairs_hook=unique,parse_float=number,parse_constant=number)

def inspect(p):
    ext=p.suffix.lower()
    if ext in ('.csv','.tsv'):
        with p.open(encoding='utf-8-sig',newline='') as f:
            return {'first_record':next(csv.reader(f,delimiter='\t' if ext=='.tsv' else ','),[])[:40]}
    if ext in ('.sqlite','.sqlite3','.db'):
        db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            return {name:[r[1] for r in db.execute('SELECT * FROM pragma_table_info(?)',(name,))]
                for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        finally: db.close()
    if ext=='.json':
        o=read(p)
        return {'keys':list(o)[:36]} if isinstance(o,dict) else {'type':type(o).__name__}
    if ext=='.pptx':
        with zipfile.ZipFile(p) as z:
            return {'slides':len(ET.fromstring(z.read('ppt/presentation.xml')).findall('{*}sldIdLst/{*}sldId'))}
    if ext=='.svg':
        o=ET.parse(p)
        return {'viewBox':o.getroot().get('viewBox'),'text_nodes':len(o.findall('.//{*}text'))}
    if ext=='.png':
        import struct
        with p.open('rb') as f: header=f.read(24)
        if header[:8]!=bytes.fromhex('89504e470d0a1a0a'):raise ValueError('not PNG')
        return {'pixels':list(struct.unpack('>II',header[16:24]))}
    if ext=='.py': return {'make_figure':'def make_figure(' in p.read_text('utf-8-sig')}
    return {}

def probe(folder,case):
    entries=[]
    for f in sorted(folder.rglob('*')):
        if not f.is_file(): continue
        row={'path':f.relative_to(folder).as_posix(),'bytes':f.stat().st_size}
        try: row.update(inspect(f))
        except Exception as e: row['review']=str(e)
        entries.append(row)
    here=Path(__file__).resolve().parent
    deps={'contrast':'scipy','plot':'matplotlib PIL','labels':'fontTools PIL','export_artwork':'matplotlib PIL pymupdf','deck':'pptx PIL lxml pymupdf','groups':'matplotlib numpy PIL scipy'}
    mods={k for stem,items in deps.items() if (here/(stem+'.py')).exists() for k in items.split()}
    integrity=[]
    for item in case.get('input_files',[]) or []:
        if not isinstance(item,dict) or not isinstance(item.get('path'),str):continue
        p=(folder/item['path'].removeprefix('/input/')).resolve()
        if not p.is_relative_to(folder.resolve()) or not p.is_file():
            integrity.append([item['path'],'missing or outside input']);continue
        if item.get('bytes') is not None and item['bytes']!=p.stat().st_size:
            integrity.append([item['path'],'size changed'])
        elif item.get('sha256'):
            h=hashlib.sha256()
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
            if h.hexdigest()!=item['sha256']:integrity.append([item['path'],'hash changed'])
    config=[str(p) for p in [folder/'environment/resources.yaml',Path('/environment/resources.yaml'),Path('/app/environment/resources.yaml'),here/'environment/resources.yaml'] if p.is_file()]
    return dict(input_review=integrity,resource_files=config,case_id=case.get('case_id'),case_keys=list(case),output_contract=case.get('output_contract'),
        inputs=entries,missing_modules=[k for k in sorted(mods) if not importlib.util.find_spec(k)],
        tools=[n for n in ['soffice','gs','gswin64c','libreoffice','inkscape','pdftoppm','pdftotext','pdffonts','fc-match','fc-list','tesseract','latex','chromium','rsvg-convert'] if shutil.which(n)])

def audit(case,output,files,data=None):
    if data is None:data=read(output/'result.json')
    if not isinstance(data,dict): raise ValueError('result.json must be an object')
    errors=[]; review=[]
    if 'case_id' in case:
        if 'case_id' not in data or type(case['case_id'])!=type(data['case_id']) or case['case_id']!=data['case_id']:
            errors.append('case_id missing or changed in value/type')
    else: review.append('check case identifier in task')
    def fits(t,v):
        return {'string':isinstance(v,str),'object':isinstance(v,dict),'array':isinstance(v,list),
                'number':type(v) in (int,float),'integer':type(v)==int or (type(v)==float and v.is_integer()),
                'boolean':type(v)==bool,'null':v is None}.get(t,True)
    def equal(x,y):
        if type(x) in (int,float) and type(y) in (int,float):return x==y
        if type(x)!=type(y):return False
        if isinstance(x,list):return len(x)==len(y) and all(equal(a,b) for a,b in zip(x,y))
        if isinstance(x,dict):return x.keys()==y.keys() and all(equal(x[k],y[k]) for k in x)
        return x==y
    def walk(spec,v,path):
        if not isinstance(spec,dict): return
        ts=spec.get('type',[])
        if isinstance(ts,str): ts=[ts]
        if isinstance(ts,list) and ts and all(isinstance(t,str) for t in ts) and not any(fits(t,v) for t in ts):
            errors.append(path+' expected '+str(ts));return
        if isinstance(spec.get('enum'),list) and not any(equal(v,e) for e in spec['enum']):errors.append(path+' outside enum')
        if 'const' in spec and not equal(spec['const'],v):errors.append(path+' constant differs')
        if type(v) in (float,int):
            for key,invalid in [('minimum',lambda a:v<a),('exclusiveMinimum',lambda a:v<=a),('maximum',lambda a:v>a),('exclusiveMaximum',lambda a:v>=a)]:
                if type(spec.get(key)) in (float,int) and invalid(spec[key]):errors.append(path+' violates '+key)
        if isinstance(v,str):
            if type(spec.get('minLength'))==int and len(v)<spec['minLength']:errors.append(path+' too short')
            if type(spec.get('maxLength'))==int and len(v)>spec['maxLength']:errors.append(path+' too long')
            if 'pattern' in spec or 'format' in spec:review.append(path+' check pattern or format')
        if ts==['path'] or 'path' in ts and isinstance(v,str):
            if not isinstance(v,str):errors.append(path+' needs a path');return
            name=v.removeprefix('/app/output/')
            if isinstance(spec.get('value'),str) and name!=spec['value'].removeprefix('/app/output/'):
                errors.append(path+' wrong filename, expected '+spec['value'])
            files.append(name)
        if any(k in spec for k in ['$ref','anyOf','oneOf','if','allOf','not','patternProperties']):review.append(path+' check schema constraints manually')
        if isinstance(v,list):
            if type(spec.get('minItems'))==int and len(v)<spec['minItems']: errors.append(path+' too few items')
            if type(spec.get('maxItems'))==int and len(v)>spec['maxItems']: errors.append(path+' too many items')
            for i,el in enumerate(v):walk(spec.get('items'),el,f'{path}[{i}]')
        if not isinstance(v,dict): return
        req=spec.get('required',spec.get('required_fields',[]))
        if isinstance(req,list):
            for k in req:
                if isinstance(k,str) and k not in v:errors.append(path+'.'+k+' missing')
                elif not isinstance(k,str): review.append(path+' verify required list')
        props=spec.get('properties',{})
        if isinstance(props,dict):
            for k,sub in props.items():
                if k in v: walk(sub,v[k],path+'.'+k)
            if spec.get('additionalProperties') is False and not spec.get('patternProperties'):
                for k in v.keys()-props.keys():errors.append(path+'.'+k+' undeclared')
    contract=case.get('output_contract')
    files=list(files)
    if isinstance(contract,list) and all(isinstance(x,str) and x.isidentifier() for x in contract):
        for key in contract:
            if key not in data:errors.append('$.'+key+' missing')
    elif isinstance(contract,dict) and any(k in contract for k in ('required','required_fields','properties')):
        walk(contract,data,'$')
    elif isinstance(contract,dict) and any(isinstance(d,dict) and 'type' in d for d in contract.values()):
        for key,spec in contract.items():
            if not isinstance(spec,dict):review.append('check '+key+' manually');continue
            if key not in data:
                if spec.get('required') is True:errors.append('$.'+key+' missing')
                else:review.append('check '+key+' requirement')
                continue
            walk(spec,data[key],'$.'+key)
    else:
        names=contract if isinstance(contract,(list,dict)) else []
        missing=[k for k in names if isinstance(k,str) and k not in data]
        review.append('compare descriptive contract manually, unmatched: '+str(missing))
    for key in ('editable_source','export_artifact'):
        v=data.get(key)
        if isinstance(v,str) and v.lower().endswith(('.pptx','.pdf','.png','.svg')):
            files.append(v.removeprefix('/app/output/'))
    observed={}; hashes={}
    for f in dict.fromkeys(files):
        p=(output/f).resolve()
        if not p.is_relative_to(output.resolve()) or not p.is_file() or not p.stat().st_size:
            errors.append(f+' missing, empty or outside output');continue
        ext=p.suffix.lower()
        if ext=='.json':read(p)
        if ext=='.pdf' and importlib.util.find_spec('pymupdf'):
            import pymupdf
            with pymupdf.open(p) as doc:
                if doc.needs_pass or len(doc)==0:errors.append(f+' locked or empty PDF')
        elif ext=='.svg':ET.parse(p)
        elif ext in ('.png','.tiff','.tif') and importlib.util.find_spec('PIL'):
            from PIL import Image
            with Image.open(p) as im:
                if im.format!=('PNG' if ext=='.png' else 'TIFF'):errors.append(f+' wrong image format')
                im.load()
        elif ext=='.pdf':
            with p.open('rb') as stream:
                if b'%PDF-' not in stream.read(1024):errors.append(f+' missing PDF signature')
        if p.suffix.lower()=='.pptx':
            with zipfile.ZipFile(p) as z:
                if z.testzip() or 'ppt/presentation.xml' not in z.namelist():errors.append(f+' invalid PPTX')
        observed[f]=p.stat().st_size
        h=hashlib.sha256()
        with p.open('rb') as stream:
            for block in iter(lambda:stream.read(1048576),b''):h.update(block)
        hashes[f]=h.hexdigest()
    return {'errors':errors,'review':review,'files':observed,'sha256':hashes,'result_keys':list(data)}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',nargs='?',choices=['probe','check','finish'],default='probe')
    ap.add_argument('files',nargs='*',help='required paths relative to output')
    ap.add_argument('--fields',type=Path,help='approved case-specific JSON fields for finish')
    ap.add_argument('--input',default='/input',type=Path)
    ap.add_argument('--out',default='/app/output',type=Path)
    a=ap.parse_args()
    try:
        c=read(a.input/'case.json')
        if not isinstance(c,dict): raise ValueError('expected a case object')
        if a.action=='finish':
            if not a.fields:raise ValueError('supply --fields with complete reviewed answers')
            data=read(a.fields)
            if not isinstance(data,dict):raise ValueError('fields must be a JSON object')
            if 'case_id' in c:data.setdefault('case_id',c['case_id'])
            contract=c.get('output_contract',{})
            if isinstance(contract,dict):
                for key,v in contract.items():
                    if isinstance(v,dict) and v.get('type')=='path' and v.get('required') is True and isinstance(v.get('value'),str):
                        data.setdefault(key,v['value'])
            report=audit(c,a.out,a.files,data)
            if not report['errors']:
                import tempfile,os
                a.out.mkdir(parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.out,delete=False) as temp:
                    json.dump(data,temp,ensure_ascii=False,indent=2,allow_nan=False)
                os.replace(temp.name,a.out/'result.json')
                report['written']='result.json'
        else:report=probe(a.input,c) if a.action=='probe' else audit(c,a.out,a.files)
    except Exception as e: report={'errors':[str(e)]}
    print(json.dumps(report,ensure_ascii=False))
    return int(bool(report.get('errors')))
if __name__=='__main__': sys.exit(main())
