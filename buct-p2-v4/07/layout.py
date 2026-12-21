"""Preserve original data and adjust physical layout, line weights and paint."""
import numpy as np
from matplotlib import colors
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.transforms import Bbox
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.patches import Patch
from matplotlib.collections import Collection
from matplotlib.image import AxesImage
from matplotlib.legend import Legend
from matplotlib.offsetbox import HPacker,VPacker

def white(color,alpha=None):
    c=colors.to_rgba(color,alpha=alpha)
    a=c[3]
    if a==0 or a==1:return c
    return tuple(1-a*(1-v) for v in c[:3])+(1.,)

def matte_array(c):
    c=np.array(c,dtype=float,copy=True)
    if c.size:
        idx=(c[:,3]>0)&(c[:,3]<1)
        c[idx,:3]=1-c[idx,3:]*(1-c[idx,:3]); c[idx,3]=1
    return c

def flatten(obj):
    if isinstance(obj,Line2D):
        a=obj.get_alpha()
        base,face,edge=[white(c,a) for c in (obj.get_color(),obj.get_markerfacecolor(),obj.get_markeredgecolor())]
        obj.set_alpha(None);obj.set_color(base);obj.set_markerfacecolor(face);obj.set_markeredgecolor(edge)
    elif isinstance(obj,Patch):
        face,edge=white(obj.get_facecolor()),white(obj.get_edgecolor())
        obj.set_alpha(None);obj.set_facecolor(face);obj.set_edgecolor(edge)
    elif isinstance(obj,Text):
        c=white(obj.get_color(),obj.get_alpha())
        obj.set_alpha(None);obj.set_color(c)
    elif isinstance(obj,Collection):
        # Mapped colors are regenerated on each draw. Flatten after scalar mapping.
        original=obj.update_scalarmappable
        def mapped():
            original()
            for attr in ('_facecolors','_edgecolors'):
                vals=getattr(obj,attr,None)
                if isinstance(vals,np.ndarray) and vals.size and vals.ndim==2:
                    setattr(obj,attr,matte_array(vals))
        mapped()
        if obj.get_array() is None:
            fc=matte_array(obj.get_facecolors());ec=matte_array(obj.get_edgecolors())
            obj.set_alpha(None);obj.set_facecolor(fc);obj.set_edgecolor(ec)
        else:obj.update_scalarmappable=mapped

def adjust_type(fig,scale):
    if abs(scale-1)<1e-5:return
    for a in fig.findobj():
        if isinstance(a,Text):a.set_fontsize(a.get_fontsize()*scale)
        elif isinstance(a,Legend):a._fontsize*=scale
        elif isinstance(a,(HPacker,VPacker)):
            a.sep*=scale;a.pad*=scale
    for ax in fig.axes:
        for axis in (ax.xaxis,ax.yaxis):
            axis.labelpad*=scale
            for tick in axis.get_major_ticks()+axis.get_minor_ticks():
                tick.set_pad(tick.get_pad()*scale)

def finish_style(fig,req):
    vector=req['format']!='TIFF'
    floor=float(req.get('min_line_width_pt') or 0) if vector else 0
    floor+=0.002 if floor else 0
    for ax in fig.axes:
        if vector:ax.set_rasterization_zorder(None)
    for o in fig.findobj():
        if vector and o.get_rasterized():o.set_rasterized(False)
        if isinstance(o,Text):o.set_usetex(False)
        if isinstance(o,AxesImage) and o.get_interpolation()=='none':
            o.set_interpolation('nearest')
        if not req['transparency_allowed'] or req['format']=='EPS':flatten(o)
        if not floor:continue
        if isinstance(o,Line2D):
            if 0<o.get_markeredgewidth()<floor:o.set_markeredgewidth(floor)
        if isinstance(o,(Line2D,Patch)):
            if 0<o.get_linewidth()<floor:o.set_linewidth(floor)
        elif isinstance(o,Collection):
            w=np.asarray(o.get_linewidths(),float)
            if np.any((w>0)&(w<floor)):o.set_linewidths(np.where(w>0,np.maximum(floor,w),w))
    if not req['transparency_allowed'] or req['format']=='TIFF':
        fig.patch.set_facecolor('white');fig.patch.set_alpha(1)

def prepare(fig,req):
    canvas=FigureCanvasAgg(fig)
    fig.set_dpi(120)
    for text in fig.findobj(Text):text.set_usetex(False)
    canvas.draw()
    # Keep relative panel positions, including manual axes and color bars.
    w0,h0=fig.get_size_inches()
    if hasattr(fig,'set_layout_engine'):fig.set_layout_engine('none')
    else:fig.set_tight_layout(False)
    w=req['width_mm']/25.4;h=min(w*h0/w0,req['max_height_mm']/25.4)
    if req['format']=='TIFF':
        dpi=req['dpi']
        w=(round(w*dpi)+0.001)/dpi
        h=(min(round(h*dpi),int(req['max_height_mm']*dpi/25.4))+0.001)/dpi
    else:h-=0.0001
    if min(w,h)<=0:raise ValueError('invalid canvas')
    fig.set_size_inches(w,h,forward=False)
    adjust_type(fig,min(1.,max(.59,(min(w/w0,h/h0))**.78)))
    finish_style(fig,req)
    # Fit a fixed-size viewport around the real text, not a variable tight crop.
    margin=min(.055,w/40,h/40)
    for step in range(9):
        canvas.draw();rend=canvas.get_renderer()
        tight=fig.get_tightbbox(rend)
        extra=[]
        for a in fig.findobj(Text):
            if not a.get_visible() or not a.get_text().strip() or a.get_in_layout():continue
            ext=a.get_tightbbox(rend)
            if ext is not None:extra.append(ext.transformed(fig.dpi_scale_trans.inverted()))
        if extra:tight=Bbox.union([tight]+extra)
        k=min((w-2*margin)/max(tight.width,1e-8),(h-2*margin)/max(tight.height,1e-8))
        if k>=1-1e-6:break
        if step==8:raise ValueError('cannot contain all text within the requested page')
        fig.set_size_inches(fig.get_size_inches()*max(.5,k*.99),forward=False)
        if step>=1:adjust_type(fig,max(.8,k))
    bx,by=fig.get_size_inches()
    x=min(tight.x0-margin,max(tight.x1+margin-w,(bx-w)/2))
    y=min(tight.y0-margin,max(tight.y1+margin-h,(by-h)/2))
    fig._journal_box=Bbox.from_bounds(x,y,w,h)
    return fig._journal_box
