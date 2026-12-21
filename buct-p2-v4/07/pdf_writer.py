"""Keep plot geometry vector and inspect the completed PDF, including image transforms."""
from contextlib import ExitStack
from unittest.mock import patch
import math,re
import numpy as np
from matplotlib.backend_bases import RendererBase
from matplotlib.backends.backend_pdf import RendererPdf
from layout import white

def measure(path):
    try:import pymupdf as pdf
    except ImportError:import fitz as pdf
    with pdf.open(str(path)) as doc:
        if not doc.is_pdf or len(doc)!=1:raise ValueError('single PDF page required')
        p=doc[0];text=p.get_text().strip();fonts=p.get_fonts(full=True)
        if not text and not fonts:font='outline'
        elif text and fonts and all(f[2]!='Type3' and doc.extract_font(f[0])[-1] for f in fonts):
            font='TrueType' if all(f[2] in ('Type0','TrueType','CIDFontType2') for f in fonts) else 'embedded'
        else:font='unknown'
        d=p.get_drawings()
        widths=[float(a['width']) for a in d if 's' in a['type'] and a.get('width') is not None]
        alpha=any(i[1] for i in p.get_images(full=True))
        for node in d:
            for key in ('fill_opacity','stroke_opacity'):
                if node.get(key) is not None and float(node[key])<1:alpha=True
        for i in range(1,doc.xref_length()):
            s=doc.xref_object(i,compressed=True)
            if re.search(r'/SMask(?!\s*/None)(?=\s|<)',s):alpha=True
            if any(float(a)<1 for a in re.findall(r'/(?:CA|ca)\s+([0-9.]+)',s)):alpha=True
        info=dict(width_mm=p.rect.width*25.4/72,height_mm=p.rect.height*25.4/72,
                  fonts=font,min_line_width_pt=min(widths,default=None),
                  transparency='present' if alpha else 'none')
        rates=[]
        for o in p.get_image_info():
            a,b,c,d0,_,_=o['transform']
            rates.extend((72*o['width']/math.hypot(a,b),72*o['height']/math.hypot(c,d0)))
        if rates:info['dpi']=min(rates)
        pix=p.get_pixmap(matrix=pdf.Matrix(1.5,1.5),alpha=False)
        if not np.any(np.frombuffer(pix.samples,dtype=np.uint8)<250):raise ValueError('blank PDF')
        return info

def export_pdf(fig,path,req):
    check=RendererPdf.check_gc;image=RendererPdf.draw_image
    matte=not req['transparency_allowed']
    minimum=float(req['min_line_width_pt'] or 0)
    def graphics(self,gc,fillcolor=None):
        g=self.new_gc();g.copy_properties(gc)
        if 0<g.get_linewidth()<minimum:g.set_linewidth(minimum+.002)
        if matte:
            c=g.get_rgb()
            if c is None or len(c)>3 and c[3]==0:
                g.set_linewidth(0);c=(0.,0.,0.,1.)
            g.set_alpha(None);g.set_foreground(white(c),isRGBA=True)
            if fillcolor is not None:
                fillcolor=white(fillcolor) if len(fillcolor)<4 or fillcolor[3]>0 else None
        return check(self,g,fillcolor)
    def bitmap(self,gc,x,y,im,transform=None):
        if matte and im.shape[-1]==4 and np.any(im[...,3]<255):
            im=im.copy()
            for j in range(0,len(im),128):
                z=im[j:j+128];a=z[...,3:].astype(np.uint16)
                z[...,:3]=255-((255-z[...,:3])*a+127)//255;z[...,3]=255
        return image(self,gc,x,y,im,transform)
    def curves(self,gc,x,y,s,prop,angle,ismath=False,mtext=None):
        g=self.new_gc();g.copy_properties(gc)
        return RendererBase.draw_text(self,g,x,y,s,prop,angle,ismath,mtext)
    with ExitStack() as ctx:
        ctx.enter_context(patch.object(RendererPdf,'check_gc',graphics))
        ctx.enter_context(patch.object(RendererPdf,'draw_image',bitmap))
        if req['fonts']=='outline':ctx.enter_context(patch.object(RendererPdf,'draw_text',curves))
        fig.savefig(path,format='pdf',dpi=req['dpi']+2,bbox_inches=fig._journal_box,pad_inches=0,transparent=False)
    return measure(path)
