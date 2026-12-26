"""Traceable scatter/line plots. Keep raw coordinates even when observations overlap."""
import json,sys,math,warnings,hashlib,csv
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
import numpy as np

def draw(rows,xlabel,ylabel,out,kind='scatter',xlog=False,ylog=False,width_mm=160,dpi=300,
         font=None,facet=False,excluded=0,group_label=None):
    if not rows or kind not in ('scatter','line'):raise ValueError('require points and scatter or line')
    if not (width_mm>0 and dpi>0):raise ValueError('size')
    groups={}
    for i,r in enumerate(rows):
        x,y=float(r['x']),float(r['y'])
        if not all(map(math.isfinite,[x,y])) or (xlog and x<=0) or (ylog and y<=0):
            raise ValueError(f'invalid point at index {i}')
        groups.setdefault(str(r['group']),[]).append((x,y,r['source']))
    names=list(groups)
    try:
        if all(math.isfinite(float(k)) for k in names):names.sort(key=float)
    except ValueError:pass
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    mpl.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'none','font.size':9,'axes.edgecolor':'#526676',
                         'axes.linewidth':.7,'xtick.labelsize':8,'ytick.labelsize':8,'text.color':'#192C3B'})
    if font:
        font_manager.fontManager.addfont(font)
        mpl.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    facet=bool(facet or len(names)>5 or (len(names)>1 and max(map(len,names))>20))
    panels=len(names) if facet else 1
    cols=min(panels,max(1,min(3,int(width_mm/66))))
    nr=math.ceil(panels/cols)
    height=(max(51,min(87,.62*width_mm/cols))*nr+14) if facet else max(72,.7*width_mm)
    fig,axes=plt.subplots(nr,cols,sharex=True,sharey=True,squeeze=False,layout='constrained',figsize=(width_mm/25.4,height/25.4))
    axs=axes.ravel()
    for ax in axs[panels:]:ax.remove()
    palette=['#00689D','#BE4F15','#008369','#73468D','#374859']
    mapping={};points=[];review=[]
    for index,g in enumerate(names):
        j=0 if facet else index
        ax=axs[index] if facet else axs[0]
        c=palette[j];marker='os^DP'[j];ls=['-',':','--','-.','-'][j]
        xs,ys,ids=zip(*groups[g])
        if kind=='line' and any(a>=b for a,b in zip(xs,xs[1:])):raise ValueError('line needs strictly increasing x within group')
        label=f'{g}  (n={len(xs)})'
        style=ls if kind=='line' else 'none'
        line,=ax.plot(xs,ys,color=c,marker=marker,label=label,ms=4.8 if len(xs)<100 else 3.5,markeredgewidth=.35,
                     markeredgecolor='white',lw=1.35,linestyle=style,alpha=.92 if kind=='line' else .72)
        actual=line.get_xydata().tolist()
        if actual!=[list(z) for z in zip(xs,ys)]:raise ValueError('coordinate discrepancy')
        if facet:
            tag=chr(65+index) if index<26 else str(index+1)
            ax.set_title(f'({tag})  {label}',loc='left',fontsize=9,pad=7)
        mapping[g]=dict(color=c,marker=marker,style=style,points=actual,sources=ids,panel=index+1 if facet else 1,
                        n=len(xs),duplicate_coordinates=len(xs)-len(set(zip(xs,ys))))
        points.extend((k,g,x,y,mapping[g]['panel']) for x,y,k in groups[g])
    for ax in axs[:panels]:
        ax.set(xscale='log' if xlog else 'linear',yscale='log' if ylog else 'linear')
        ax.spines[['top','right']].set_visible(False)
        ax.grid(color='#DAE3E8',lw=.52);ax.set_axisbelow(True);ax.margins(.075)
        if facet:ax.tick_params(labelbottom=True,labelleft=True)
    if not facet and len(names)>1:
        axs[0].legend(frameon=False,ncols=min(len(names),max(1,int(width_mm/47))),fontsize=8,loc='lower center',
                   bbox_to_anchor=(.5,1.01),columnspacing=.75,handlelength=1.2,handletextpad=.35,borderaxespad=0)
    fig.supxlabel(xlabel,fontsize=9);fig.supylabel(ylabel,fontsize=9)
    with warnings.catch_warnings(record=True) as log:
        warnings.simplefilter('always')
        fig.canvas.draw()
        for ext in ('png','pdf'):fig.savefig(out/('plot.'+ext),dpi=dpi)
        review+=sorted(set(str(w.message) for w in log))
    ax=axs[0];settings=dict(scales=[ax.get_xscale(),ax.get_yscale()],limits=[ax.get_xlim(),ax.get_ylim()])
    for panel in axs[:panels]:
        if not np.allclose(panel.get_xlim(),ax.get_xlim()) or not np.allclose(panel.get_ylim(),ax.get_ylim()):raise ValueError('panel ranges')
    plt.close(fig)
    with Image.open(out/'plot.png') as im:
        im.load();pix=im.size;measured=im.info.get('dpi')
        if abs(im.width-width_mm*dpi/25.4)>1 or not measured or abs(measured[0]-dpi)>.1:raise ValueError('saved size')
        gray=im.convert('L');gray.save(out/'gray.png',dpi=(dpi,dpi))
        if gray.getextrema()[0]==255:raise ValueError('empty plot')
    pdfinfo={}
    try:
        import pymupdf as pdf
        with pdf.open(out/'plot.pdf') as doc:
            page=doc[0];fonts=page.get_fonts()
            spans=[s for b in page.get_text('dict',flags=0)['blocks'] for l in b.get('lines',[]) for s in l.get('spans',[]) if s['text'].strip()]
            pdfinfo=dict(width_mm=page.rect.width*25.4/72,fonts=[dict(name=f[3],embedded=bool(doc.extract_font(f[0])[-1]) if f[0] else False) for f in fonts],
                min_font_pt=min((s['size'] for s in spans),default=None),drawing_count=len(page.get_drawings()))
            if len(doc)!=1 or abs(pdfinfo['width_mm']-width_mm)>.1:raise ValueError('PDF geometry')
            if not fonts or not all(f['embedded'] for f in pdfinfo['fonts']):review.append('verify PDF fonts')
            for s in spans:
                if not page.rect.contains(pdf.Rect(s['bbox'])) or '\ufffd' in s['text']:review.append('check crop/glyph '+s['text'][:30])
            norm=lambda t:''.join(t.split())
            for t in [xlabel,ylabel]+(names if facet or len(names)>1 else []):
                if norm(t) not in norm(page.get_text()):review.append('PDF text check '+t)
    except ImportError:review.append('PDF check unavailable, inspect separately')
    collisions=len(points)-len(set((panel,x,y) for _,_,x,y,panel in points))
    data=dict(overlap_beyond_first=collisions,groups=mapping,pixels=pix,dpi=measured,axes=[xlabel,ylabel],kind=kind,n=len(rows),excluded=excluded,
              group_column=group_label,facet=facet,pdf=pdfinfo,review=review,**settings)
    with (out/'plot-data.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['source','group','x','y','panel']);w.writerows(points)
    data['sha256']={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ('plot.png','plot.pdf','plot-data.csv','gray.png')}
    (out/'marks.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    counts=', '.join(f"{g} (n={mapping[g]['n']})" for g in names)
    design='Shared scales across panels.' if facet else ('Colour and marker identify groups.' if len(names)>1 else '')
    caption=f'{ylabel} versus {xlabel}. Each marker represents one observed pair. {len(rows)} used, {excluded} excluded. '
    caption+=(f"Grouped by {group_label}. " if group_label else '')+counts+'. '+design
    if kind=='line':caption+=' Lines connect adjacent observations in supplied order.'
    if xlog or ylog:caption+=' Base-10 logarithmic axis: '+','.join(k for k,v in [('x',xlog),('y',ylog)] if v)+'.'
    if collisions:caption+=f' {collisions} observations coincide with earlier points in the same panel and may be hidden.'
    (out/'caption.md').write_text(caption.strip()+'\n',encoding='utf8')
    return data
if __name__=='__main__':draw(**json.load(sys.stdin))
