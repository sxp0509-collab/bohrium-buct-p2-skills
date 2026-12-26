"""Read a real table without inventing column semantics. Preserve repeated rows."""
import argparse,csv,json,math,sqlite3,statistics,hashlib,sys
from pathlib import Path
from collections import Counter

def read(path,table=None,encoding='utf-8-sig',sep=None):
    p=Path(path)
    if p.suffix.lower() in ('.sqlite','.sqlite3','.db'):
        db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            names=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
            if not table and len(names)==1:table=names[0]
            if table not in names:raise ValueError('specify --table from '+str(names))
            cursor=db.execute('SELECT * FROM "'+table.replace('"','""')+'"')
            head=[r[0] for r in cursor.description]
            return head,list(cursor),table
        finally:db.close()
    with p.open(encoding=encoding,newline='') as f:
        rows=csv.reader(f,delimiter=sep or ('\t' if p.suffix.lower()=='.tsv' else ','))
        head=next(rows)
        if len(set(head))!=len(head):raise ValueError('duplicate column names')
        vals=[]
        for n,row in enumerate(rows,1):
            if len(row)!=len(head):raise ValueError('ragged data record '+str(n))
            vals.append(tuple(row))
        return head,vals,None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    for k in ['table','group','id','value','x','y','xlabel','ylabel','sep']:ap.add_argument('--'+k)
    for name in ('missing-x','missing-y'):ap.add_argument('--'+name,action='append',default=[])
    ap.add_argument('--encoding',default='utf-8-sig')
    ap.add_argument('--compare',nargs=2,metavar=('A','B'))
    ap.add_argument('--kind',choices=['line','scatter'],default='scatter')
    ap.add_argument('--out',type=Path,default=Path('.'))
    ap.add_argument('--width',type=float,default=160)
    ap.add_argument('--dpi',type=int,default=300)
    ap.add_argument('--font')
    for k in ['xlog','ylog','facet']:ap.add_argument('--'+k,action='store_true')
    a=ap.parse_args()
    cols,rows,table=read(a.file,a.table,a.encoding,a.sep)
    idx={k:i for i,k in enumerate(cols)}
    for k in [a.group,a.id,a.value,a.x,a.y]:
        if k is not None and k not in idx:raise ValueError('unknown column '+k+', available '+str(cols))
    if a.x and a.value:ap.error('summarize other measurements separately, to preserve the plotted cohort')
    if bool(a.x)!=bool(a.y):ap.error('supply both axes')
    if a.x and (a.out/'recipe.json').exists():ap.error('use a new --out directory')
    n=len(rows)
    info={'source':a.file.name,'table':table,'sha256':hashlib.sha256(a.file.read_bytes()).hexdigest(),
          'n':n,'duplicate_rows_beyond_first':n-len(set(rows)),'blank_or_null':{k:0 for k in cols}}
    def blank(x):return x is None or not str(x).strip()
    groups={};values={};omitted=[];points=[];seen=set()
    def number(v):
        f=float(v)
        if not math.isfinite(f):raise ValueError('non-finite value')
        return f
    for n1,row in enumerate(rows,1):
        for k,i in idx.items():info['blank_or_null'][k]+=int(blank(row[i]))
        source=row[idx[a.id]] if a.id else n1
        if a.id and (blank(source) or source in seen):raise ValueError('choose a unique ID or omit --id')
        seen.add(source)
        group=row[idx[a.group]] if a.group else 'all'
        if blank(group):omitted.append([source,'group missing']);continue
        g=str(group); groups[g]=groups.get(g,0)+1
        missing=[dict(field=k,raw=row[idx[k]]) for k,codes in [(a.x,a.missing_x),(a.y,a.missing_y)] if k and str(row[idx[k]]).strip() in codes]
        if missing:omitted.append([source,'declared missing',missing]);continue
        try:
            batch=[number(row[idx[k]]) for k in (a.value,a.x,a.y) if k]
        except (TypeError,ValueError,OverflowError):
            omitted.append([source,'invalid or missing numeric field',{k:row[idx[k]] for k in (a.x,a.y,a.value) if k}]);continue
        if a.value:values.setdefault(g,[]).append(batch[0])
        if a.x and a.y:points.append(dict(group=g,source=source,x=batch[-2],y=batch[-1]))
    info.update(group_counts=groups,excluded=omitted,id_column=a.id,group_column=a.group,value_column=a.value,
        summaries={k:dict(n=len(v),mean=statistics.mean(v),median=statistics.median(v),sd=statistics.stdev(v) if len(v)>1 else None,min=min(v),max=max(v)) for k,v in values.items()})
    a.out.mkdir(exist_ok=True,parents=True)
    def save():
        (a.out/'summary.json').write_text(json.dumps(info,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
    save()
    if a.compare:
        if not a.group or not a.value or a.compare[0]==a.compare[1] or any(k not in values for k in a.compare):
            raise ValueError('specify --group and --value and two distinct, present groups')
        from contrast import contrast
        info.update(order=a.compare,contrast=contrast(*[values[k] for k in a.compare]))
        save()
    if a.x:
        if a.kind=='line' and omitted:raise ValueError('missing records could bridge gaps in a line, verify and segment before connecting')
        from plot import draw
        marks=draw(points,a.xlabel or a.x,a.ylabel or a.y,a.out,kind=a.kind,width_mm=a.width,dpi=a.dpi,font=a.font,xlog=a.xlog,ylog=a.ylog,facet=a.facet,excluded=len(omitted),group_label=a.group)
        with (a.out/'plot-data.csv').open(encoding='utf8',newline='') as f:
            actual=Counter((r['source'],r['group'],float(r['x']),float(r['y'])) for r in csv.DictReader(f))
        expected=Counter((str(p['source']),p['group'],p['x'],p['y']) for p in points)
        if actual!=expected or len(points)+len(omitted)!=n:raise ValueError('exported point mismatch')
        if hashlib.sha256(a.file.read_bytes()).hexdigest()!=info['sha256']:raise ValueError('source changed')
        from rerun import bundle
        bundle(a,a.out,'table.py',['plot.py'])
        info.update(point_table_checked=True,x_column=a.x,y_column=a.y,plotted_counts=dict(Counter(p['group'] for p in points)))
        info.update(plotted=len(points),axes=marks['axes'],review=marks['review'])
        save()
    print(json.dumps({k:v for k,v in info.items() if k not in ('excluded','group_counts','summaries') and k!='blank_or_null'}|{'excluded_count':len(omitted),'columns':cols},ensure_ascii=False,allow_nan=False))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,ImportError,sqlite3.Error,StopIteration) as e:sys.exit('table: '+str(e))
