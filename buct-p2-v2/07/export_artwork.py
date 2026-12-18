"""Export and measure the saved artifact. Unknown requirements fail closed."""
import json,sys,re,runpy,math,shutil,subprocess,tempfile,os,hashlib,warnings
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from PIL import Image
from matplotlib.lines import Line2D

def measure_pdf(path):
    try: import pymupdf as pdf
    except ImportError: import fitz as pdf
    with pdf.open(path) as doc:
        if len(doc)!=1: raise ValueError('expected one page')
        p=doc[0]; pm=p.get_pixmap(matrix=pdf.Matrix(1.5,1.5))
        vec=p.get_drawings()
        widths=[x['width'] for x in vec if x.get('type') in ('s','fs') and x.get('width') is not None]
        fonts=[dict(name=f[3],type=f[2],embedded=bool(doc.extract_font(f[0])[-1]) if f[0] else False) for f in p.get_fonts()]
        pixels=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
        spans=[t for b in p.get_text('dict',flags=0)['blocks'] for line in b.get('lines',[]) for t in line['spans'] if t['text'].strip()]
        sizes=[t['size'] for t in spans]
        edge=[t['text'] for t in spans if not p.rect.contains(pdf.Rect(t['bbox']))]
        return dict(min_font_size_pt=min(sizes,default=None),text_edge_review=edge,width_mm=p.rect.width*25.4/72,height_mm=p.rect.height*25.4/72,fonts=fonts,
            embed_fonts=all(f['embedded'] for f in fonts) if fonts else None,vector=bool(vec),images=len(p.get_images()),
            min_linewidth_pt=min(widths,default=None),text=p.get_text(),format='PDF',rendered=pixels.convert('L').getextrema()[0]!=pixels.convert('L').getextrema()[1])

def main(config,script,out):
    c=json.loads(Path(config).read_text('utf-8-sig'))
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    name=c['file_name']
    if Path(name).name!=name or Path(name).suffix.lower() not in ['.pdf','.eps','.tif','.tiff']: raise ValueError('unsafe filename or extension')
    dest=out/name
    if dest.is_symlink(): raise ValueError('symlink')
    fmt=dest.suffix[1:].upper()
    if fmt=='TIF': fmt='TIFF'
    mode=c.get('color_mode',c.get('color_space','RGB')).upper()
    mode={'GRAYSCALE':'L','GREYSCALE':'L','GRAY':'L'}.get(mode,mode)
    if c.get('transparent') is True and mode=='RGB': mode='RGBA'
    comp={'lzw':'tiff_lzw','none':'raw','deflate':'tiff_adobe_deflate','zip':'tiff_adobe_deflate'}
    compression=str(c.get('compression','tiff_lzw')).lower()
    dpi=int(c.get('dpi') or 300)
    path=Path(script).resolve()
    sys.path.insert(0,str(path.parent))
    before=Path.cwd()
    try:
        os.chdir(path.parent)
        fig=runpy.run_path(str(path))['make_figure']()
    finally:
        os.chdir(before)
    mpl.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42,'savefig.bbox':None})
    w=c.get('width_mm'); h=c.get('height_mm')
    ratio=fig.get_figwidth()/fig.get_figheight()
    if w or h:
        fig.set_size_inches((w or h*ratio)/25.4,(h or w/ratio)/25.4)
    limit=c.get('min_linewidth_pt',c.get('min_line_width_pt',0))
    if limit:
        for line in fig.findobj(Line2D):
            if line.get_linestyle() not in ('None','',' ') and 0<line.get_linewidth()<limit: line.set_linewidth(limit)
        for ax in fig.axes:
            for sp in ax.spines.values():
                if 0<sp.get_linewidth()<limit: sp.set_linewidth(limit)
    clear=bool(c.get('transparent',False))
    if dpi<=0 or min(fig.get_size_inches())<=0: raise ValueError('positive size and resolution required')
    with warnings.catch_warnings(record=True) as warn:
        warnings.simplefilter('always')
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        FigureCanvasAgg(fig)
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        edge=[]
        active=list(fig.texts)
        for ax in fig.axes:
            if not ax.get_visible():continue
            active.extend(ax.texts)
            active.extend([ax.title,ax._left_title,ax._right_title])
            if ax.axison:
                for axis in (ax.xaxis,ax.yaxis):
                    if axis.get_visible():
                        active.extend([axis.label,axis.get_offset_text()])
                        for tick in axis._update_ticks():active.extend([tick.label1,tick.label2])
            if ax.get_legend():active.extend(ax.get_legend().get_texts())
        for obj in active:
            if obj.get_visible() and obj.get_text().strip():
                x,y,r,t=obj.get_window_extent(renderer).extents
                if x<-.1 or y<-.1 or r>fig.bbox.width+.1 or t>fig.bbox.height+.1:edge.append(obj.get_text())
        if fmt=='TIFF':
            import io
            buf=io.BytesIO()
            fig.savefig(buf,format='png',dpi=dpi,transparent=clear)
            with Image.open(buf) as im:
                im.convert(mode).save(dest,format='TIFF',dpi=(dpi,dpi),compression=comp.get(compression,compression))
        else:
            fig.savefig(dest,format=fmt.lower(),dpi=dpi,transparent=clear)
    m=dict(file_name=dest.name,bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
    if fmt=='TIFF':
        with Image.open(dest) as im:
            im.load()
            dx,dy=[float(im.tag_v2[k]) for k in (282,283)]
            if im.tag_v2.get(296)!=2: raise ValueError('unexpected resolution unit')
            m.update(format=im.format,dpi=[dx,dy],pixels=list(im.size),color_mode=im.mode,compression=im.info.get('compression'),
                     width_mm=im.width*25.4/dx,height_mm=im.height*25.4/dy,transparent='A' in im.getbands() and im.getchannel('A').getextrema()[0]<255,
                     rendered=len(set(im.convert('L').getextrema()))>1)
    elif fmt=='PDF':
        m.update(measure_pdf(dest))
    else:
        raw=dest.read_bytes()
        if not raw.startswith(b'%!PS-Adobe-') or b'EPSF' not in raw[:100]: raise ValueError('not EPS')
        m.update(format='EPS',font_resources=len(re.findall(b'%%BeginResource: font',raw)))
        box=re.search(rb'%%(?:HiRes)?BoundingBox:\s+([0-9 .+-]+)',raw.replace(b'%%BoundingBox:',b'%%OldBox:')) or re.search(rb'%%BoundingBox:\s+([0-9 .+-]+)',raw)
        if box:
            a,b,x,y=map(float,box[1].split())
            m.update(width_mm=(x-a)*25.4/72,height_mm=(y-b)*25.4/72)
        gs=shutil.which('gs') or shutil.which('gswin64c')
        if gs:
            with tempfile.TemporaryDirectory() as tmp:
                pdf=Path(tmp)/'render.pdf'
                subprocess.run([gs,'-dSAFER','-dBATCH','-dNOPAUSE','-dEPSCrop','-sDEVICE=pdfwrite','-sOutputFile='+str(pdf),str(dest)],check=True,timeout=45)
                m['converted_preview']=measure_pdf(pdf)
                m['rendered']=m['converted_preview']['rendered']
    m['canvas_edge_review']=edge
    checks={}
    def check(k,required,actual,ok):
        checks[k]=dict(required=required,measured=actual,**{'pass':bool(ok)})
    for key,v in c.items():
        k={'color_space':'color_mode','fonts_embedded':'embed_fonts','min_line_width_pt':'min_linewidth_pt','require_vector':'vector','max_file_size_bytes':'max_bytes'}.get(key,key)
        a=m.get(k);ok=False
        if k in ('width_mm','height_mm') and a is not None: ok=abs(a-v)<=c.get('tolerance_mm',0.1)
        elif k=='dpi' and a: ok=all(abs(t-v)<.01 for t in a)
        elif k=='color_mode': ok=mode==a or (a=='RGBA' and str(v).upper()=='RGB')
        elif k=='format': ok=str(v).upper().replace('TIFF','TIF')==a.replace('TIFF','TIF')
        elif k=='compression': ok=comp.get(compression,compression)==a
        elif k=='min_linewidth_pt' and a is not None: ok=a+1e-6>=v
        elif k in ('max_bytes','max_file_size_mb','max_size_mb'):
            a=m['bytes']/(1 if k=='max_bytes' else 1e6);ok=a<=v
        elif k in ('required_labels','required_text'):
            compact=lambda t: ''.join(t.split())
            if fmt=='PDF' and isinstance(v,list):
                a=[t for t in v if compact(t) in compact(m['text'])]
                ok=len(a)==len(v)
        elif k=='min_font_size_pt' and a is not None:ok=a+1e-4>=v
        elif k=='max_pixels' and m.get('pixels'):a=math.prod(m['pixels']);ok=a<=v
        elif k=='tolerance_mm': continue
        elif k in ('file_name','transparent','embed_fonts','vector','pixels'): ok=a is not None and a==v
        check(key,v,a,ok)
    check('canvas_text_outside',[],edge,not edge)
    if fmt=='PDF':check('pdf_text_outside',[],m['text_edge_review'],not m['text_edge_review'])
    check('rendered',True,m.get('rendered'),m.get('rendered'))
    notes=list(dict.fromkeys(str(x.message) for x in warn))
    check('missing_glyph_warnings',[],[n for n in notes if 'glyph' in n.lower()],not any('glyph' in n.lower() for n in notes))
    if dest.stat().st_size!=m['bytes'] or hashlib.sha256(dest.read_bytes()).hexdigest()!=m['sha256']:raise ValueError('file changed during preflight')
    report=dict(checks=checks,measured=m,warnings=notes,all_pass=all(x['pass'] for x in checks.values()))
    (out/'preflight.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    return report
if __name__=='__main__': main(*sys.argv[1:])
