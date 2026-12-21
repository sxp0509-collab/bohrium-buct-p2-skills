"""Pairwise or common-cohort correlation heatmap. Preserve row membership and undefined cells."""
import argparse,csv,hashlib,json,math,sys,warnings
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.patches import Rectangle
from PIL import Image
from table import read

def calculate(a):
    header,rows,table=read(a.file,a.table)
    cols=a.columns
    if not 2<=len(cols)<=14 or len(set(cols))!=len(cols) or a.id in cols:
        raise ValueError('choose 2 to 14 distinct measured columns separate from ID')
    labels=a.labels or cols
    if len(labels)!=len(cols) or len(set(labels))!=len(cols):raise ValueError('one unique display label per column')
    if a.width<max(70,10*len(cols)+30) or a.dpi<72:raise ValueError('widen figure, split panels or raise dpi')
    idx=[header.index(c) for c in cols]
    if not rows:raise ValueError('empty table')
    keys=[];data=[];invalid=[]
    for i,r in enumerate(rows,1):
        key=str(r[header.index(a.id)]) if a.id and r[header.index(a.id)] is not None else ('' if a.id else str(i))
        if not key.strip():raise ValueError('empty ID')
        keys.append(key);batch=[]
        for c,j in zip(cols,idx):
            try:
                if str(r[j]).strip() in a.missing:raise ValueError()
                v=float(r[j])
                if not math.isfinite(v):raise ValueError()
            except (TypeError,ValueError,OverflowError):
                v=np.nan;invalid.append(dict(source=key,column=c,raw=r[j]))
            batch.append(v)
        data.append(batch)
    if len(set(keys))!=len(keys):raise ValueError('ID is not unique. Use row order or a verified key.')
    values=np.array(data);finite=np.isfinite(values);complete=finite.all(axis=1)
    cells=[];n=len(cols);matrix=np.full((n,n),np.nan)
    if a.method=='spearman':from scipy.stats import rankdata
    for i in range(n):
        for j in range(i+1):
            take=finite[:,i]&finite[:,j] if a.cohort=='pairwise' else complete
            x,y=values[take,i],values[take,j];r=reason=None
            if len(x)<3:reason='fewer than three observations'
            elif not np.ptp(x) or not np.ptp(y):reason='constant values'
            else:
                if a.method=='spearman':x,y=rankdata(x),rankdata(y)
                r=float(np.corrcoef(x,y)[0,1])
                if not math.isfinite(r):raise ValueError('unstable estimate. Rescale the variables.')
                matrix[i,j]=matrix[j,i]=r
            cells.append(dict(row=cols[i],column=cols[j],n=len(x),r=r,reason=reason,
                              sources=[keys[k] for k in np.flatnonzero(take)]))
    return table,labels,matrix,cells,invalid,keys,values

def render(a):
    table,labels,matrix,cells,invalid,keys,values=calculate(a)
    out=a.out;out.mkdir(exist_ok=True,parents=True)
    n=len(labels);review=[]
    mpl.rcParams.update({'pdf.fonttype':42,'font.size':9,'text.color':'#192B39','axes.labelcolor':'#192B39'})
    if a.font:
        font_manager.fontManager.addfont(a.font)
        mpl.rcParams['font.family']=font_manager.FontProperties(fname=a.font).get_name()
    fig,ax=plt.subplots(figsize=(a.width/25.4,(a.width+12)/25.4),layout='constrained')
    cmap=mpl.colors.LinearSegmentedColormap.from_list('association',['#924119','#e9af77','#fbfbfa','#86c6d8','#005b80'])
    norm=mpl.colors.Normalize(vmin=-1,vmax=1)
    texts=[];sizes=[]
    for i in range(n):
        for j in range(n):
            v=matrix[i,j]
            valid=math.isfinite(v)
            color=cmap(norm(v)) if valid else mpl.colors.to_rgba('#e5e8eb')
            rgb=np.array(color[:3]);luminance=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)@[.2126,.7152,.0722]
            ink='white' if luminance<.179 else 'black'
            box=Rectangle((j-.5,i-.5),1,1,facecolor=color,edgecolor='white',lw=1.1)
            ax.add_patch(box)
            label=('0.00' if abs(v)<.005 else f'{v:.2f}') if valid else 'NA'
            text=ax.text(j,i,label,ha='center',va='center',fontsize=8,color=ink)
            texts.append((text,box))
            sizes.append(max(1.05/(luminance+.05),(luminance+.05)/.05))
    ax.set(xlim=(-.5,n-.5),ylim=(n-.5,-.5),aspect='equal')
    ax.set_xticks(range(n),labels,rotation=38,ha='right',rotation_mode='anchor')
    ax.set_yticks(range(n),labels)
    ax.tick_params(length=0,pad=5)
    for sp in ax.spines.values():sp.set_visible(False)
    sm=mpl.cm.ScalarMappable(norm=norm,cmap=cmap)
    cb=fig.colorbar(sm,ax=ax,orientation='horizontal',fraction=.07,shrink=.72,pad=.06,aspect=32,ticks=[-1,-.5,0,.5,1])
    cb.outline.set_visible(False)
    cb.set_label('Pearson r' if a.method=='pearson' else 'Spearman rank correlation')
    with warnings.catch_warnings(record=True) as notes:
        warnings.simplefilter('always');fig.canvas.draw()
        ren=fig.canvas.get_renderer()
        if any(not box.get_window_extent(ren).contains(*corner) for t,box in texts for corner in t.get_window_extent(ren).get_points()):
            review.append('cells too small for labels, increase --width or split variables')
        for ticks in [ax.get_xticklabels(),ax.get_yticklabels()]:
            if any(x.get_window_extent(ren).overlaps(y.get_window_extent(ren)) for x,y in zip(ticks,ticks[1:])):
                review.append('overlapping tick labels, widen or abbreviate with --labels')
        for ext in ('png','pdf'):fig.savefig(out/('matrix.'+ext),dpi=a.dpi)
        review+=list(dict.fromkeys(str(w.message) for w in notes))
    plt.close(fig)
    with Image.open(out/'matrix.png') as im:
        im.load();pixels=im.size;dpi=im.info['dpi']
        if abs(pixels[0]-a.width*a.dpi/25.4)>1 or abs(dpi[0]-a.dpi)>.1:raise ValueError('output size mismatch')
        im.convert('L').save(out/'grayscale.png',dpi=dpi)
    pdf={}
    try:import pymupdf
    except ImportError:review.append('inspect PDF externally')
    else:
        with pymupdf.open(out/'matrix.pdf') as doc:
            p=doc[0]
            pdf=dict(width_mm=p.rect.width*25.4/72,rectangles=len(p.get_drawings()),
                     fonts_embedded=bool(p.get_fonts()) and all(f[0] and bool(doc.extract_font(f[0])[-1]) for f in p.get_fonts()))
            if len(doc)!=1 or abs(pdf['width_mm']-a.width)>.1 or pdf['rectangles']<n*n:raise ValueError('PDF object count or dimensions')
            if not pdf['fonts_embedded']:review.append('check PDF fonts')
            if any(''.join(t.split()) not in ''.join(p.get_text().split()) for t in labels):review.append('check PDF labels')
            for b in p.get_text('blocks'):
                if not p.rect.contains(pymupdf.Rect(b[:4])):review.append('check edge text')
    with (out/'matrix-data.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['_source',*a.columns])
        for key,row in zip(keys,values):w.writerow([key,*[v if math.isfinite(v) else '' for v in row]])
    desc=dict(source=a.file.name,sha256=hashlib.sha256(a.file.read_bytes()).hexdigest(),table=table,command=sys.argv,
              method=a.method,cohort=a.cohort,source_n=len(keys),labels=dict(zip(a.columns,labels)),cells=cells,
              invalid=invalid,scale=[-1,1],pixels=pixels,dpi=dpi,pdf=pdf,minimum_ink_contrast=float(min(sizes)),review=list(dict.fromkeys(review)))
    (out/'matrix.json').write_text(json.dumps(desc,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    counts=[c['n'] for c in cells if c['column']!=c['row']]
    policy='valid pairs separately for each cell' if a.cohort=='pairwise' else 'rows complete across all selected columns'
    caption=(f"{a.method.title()} correlation. Used {policy} from {len(keys)} records, pair n = {min(counts)} to {max(counts)}. "
             "Orange indicates negative association and blue indicates positive association. Values printed to two decimals. "
             "Grey NA indicates a constant variable or fewer than three observations. Individual counts and source IDs are in matrix.json. "
             "Descriptive only, without significance tests.")
    (out/'caption.md').write_text(caption+'\n',encoding='utf8')
    return dict(variables=n,unique_cells=len(cells),review=desc['review'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path);p.add_argument('--id');p.add_argument('--table')
    p.add_argument('--columns',nargs='+',required=True);p.add_argument('--labels',nargs='+')
    p.add_argument('--method',choices=['pearson','spearman'],default='pearson')
    p.add_argument('--cohort',choices=['complete','pairwise'],default='complete')
    p.add_argument('--missing',action='append',default=[])
    p.add_argument('--width',type=float,default=165);p.add_argument('--dpi',type=int,default=320);p.add_argument('--font')
    p.add_argument('--out',type=Path,default=Path('matrix-study'))
    print(json.dumps(render(p.parse_args()),ensure_ascii=False))
