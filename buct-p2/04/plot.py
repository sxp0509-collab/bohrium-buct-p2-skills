"""Draw unaggregated pairs in input order. No implicit filtering."""
import json,math,sys
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

def draw(rows,xlabel,ylabel,out,kind='scatter',xlog=False,ylog=False,width_mm=160,dpi=300):
    if kind not in ['scatter','line'] or not rows: raise ValueError('scatter/line with nonempty observations')
    groups={}
    for i,r in enumerate(rows):
        x,y=float(r['x']),float(r['y'])
        if not all(map(math.isfinite,[x,y])) or (xlog and x<=0) or (ylog and y<=0):
            raise ValueError(f'invalid point at index {i}')
        groups.setdefault(str(r['group']),[]).append((x,y,r['source']))
    if len(groups)>6: raise ValueError('facet or supply more distinct styles')
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    mpl.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'none','font.size':9})
    fig,ax=plt.subplots(figsize=(width_mm/25.4,width_mm*.70/25.4),layout='constrained')
    mapping={}
    for (g,pts),c,m,ls in zip(groups.items(),['#0072B2','#D55E00','#008662','#934B89','#242424','#9C6810'],'os^D+X',['-',':','--','-.','-',':']):
        xs,ys,ids=zip(*pts)
        if kind=='line' and any(a>=b for a,b in zip(xs,xs[1:])): raise ValueError('line needs strictly increasing x within group')
        line,=ax.plot(xs,ys,color=c,marker=m,label=g,ms=4,lw=1.2,linestyle=ls if kind=='line' else 'none')
        actual=line.get_xydata().tolist()
        if actual!=[list(z) for z in zip(xs,ys)]: raise ValueError('coordinate discrepancy')
        mapping[g]=dict(color=c,marker=m,style=line.get_linestyle(),points=actual,sources=ids)
    ax.set(xlabel=xlabel,ylabel=ylabel,xscale='log' if xlog else 'linear',yscale='log' if ylog else 'linear')
    ax.spines[['top','right']].set_visible(False)
    ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(1,1))
    for ext in ['png','pdf']: fig.savefig(out/('plot.'+ext),dpi=dpi)
    with Image.open(out/'plot.png') as im:
        im.load(); pix=im.size; measured=im.info.get('dpi')
    data=dict(groups=mapping,pixels=pix,dpi=measured,axes=[xlabel,ylabel],scales=[ax.get_xscale(),ax.get_yscale()],limits=[ax.get_xlim(),ax.get_ylim()])
    (out/'marks.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    plt.close(fig)
    return data
if __name__=='__main__': draw(**json.load(sys.stdin))
