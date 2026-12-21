"""Run only the organizer-supplied plotting script; write an artifact and measured preflight."""
import argparse,json,sys,runpy,os,tempfile
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from PIL import Image
from layout import prepare

def tiff(fig,path,r):
    n=int(r['dpi'])
    mode={'Grayscale':'L','RGB':'RGB','CMYK':'CMYK'}[r['color_mode']]
    with tempfile.TemporaryDirectory(dir=path.parent) as t:
        png=Path(t)/'full.png'
        fig.savefig(png,format='png',dpi=n,facecolor='white',transparent=False,
                    bbox_inches=fig._journal_box,pad_inches=0,pil_kwargs=dict(compress_level=1))
        with Image.open(png) as source:
            canvas=source.convert(mode)
        compression='tiff_lzw' if r['compression']=='LZW' else 'raw'
        canvas.save(path,format='TIFF',compression=compression,dpi=(n,n))
        if compression=='raw' and path.stat().st_size>r['max_file_size_mb']*1048576:
            candidate=Path(t)/'lossless.tif'
            canvas.save(candidate,format='TIFF',compression='tiff_lzw',dpi=(n,n))
            if candidate.stat().st_size<path.stat().st_size:os.replace(candidate,path)
        canvas.close()
    with Image.open(path) as im:
        im.load()
        if im.format!='TIFF' or im.n_frames!=1 or im.tag_v2.get(296)!=2:raise ValueError('unexpected TIFF header')
        dx,dy=[float(im.tag_v2[k]) for k in (282,283)]
        return dict(width_mm=im.width*25.4/dx,height_mm=im.height*25.4/dy,dpi=min(dx,dy),
                    dpi_pair=(dx,dy),color_mode={'L':'Grayscale'}.get(im.mode,im.mode),
                    compression={5:'LZW',1:'none'}.get(im.tag_v2[259],'other'),
                    transparency='present' if 'A' in im.getbands() or im.tag_v2.get(338) else 'none')

def checks(path,r,m):
    out={}
    def add(k,need,actual,passed):
        out[k]={'required':need,'measured':actual,'pass':bool(passed)}
    with path.open('rb') as f:sig=f.read(64)
    fmt='TIFF' if sig.startswith((b'II*\x00',b'MM\x00*')) else 'PDF' if sig.startswith(b'%PDF-') else 'EPS' if sig.startswith(b'%!PS-Adobe-') and b'EPSF-' in sig else 'unknown'
    add('format',r['format'],fmt,r['format']==fmt)
    add('width_mm',r['width_mm'],m['width_mm'],abs(m['width_mm']-r['width_mm'])<=.5)
    for k,value in (('height_mm',m['height_mm']),('file_size_mb',path.stat().st_size/1048576)):
        limit=r['max_'+k];add(k,'<= '+str(limit),value,value<=limit+1e-8)
    if fmt=='TIFF':
        add('dpi',r['dpi'],m['dpi'],all(abs(d-r['dpi'])<.01 for d in m['dpi_pair']))
        for key in ('color_mode','compression'):
            if r[key] is not None:add(key,r[key],m[key],m[key]==r[key])
    else:
        font=r['fonts'];found=m['fonts']
        add('fonts',font,found,found in ('TrueType','embedded') if font=='embed' else found=='outline')
        floor=r['min_line_width_pt'];pen=m['min_line_width_pt']
        add('min_line_width_pt','>= '+str(floor),pen,pen is not None and pen+1e-6>=floor)
        if 'dpi' in m:add('dpi','>= '+str(r['dpi']),m['dpi'],m['dpi'] is not None and m['dpi']+.001>=r['dpi'])
    if not r['transparency_allowed']:add('transparency','none',m['transparency'],m['transparency']=='none')
    return dict(file=path.name,checks=out,all_pass=all(x['pass'] for x in out.values()))

def run(spec,script,out):
    r=json.loads(spec.read_text('utf-8-sig'))
    filename=r['file_name']
    if not filename or Path(filename).name!=filename or filename in ('.','..','preflight.json') or '\\' in filename:
        raise ValueError('expected a single output filename')
    out.mkdir(exist_ok=True,parents=True)
    if (out/filename).resolve() in (spec.resolve(),script.resolve()):raise ValueError('keep inputs separate')
    script=script.resolve();sys.path.append(str(script.parent))
    with mpl.rc_context(),tempfile.TemporaryDirectory(dir=out) as folder:
        path=Path(folder)/filename
        fig=runpy.run_path(str(script))['make_figure']()
        mpl.rcParams.update({'savefig.bbox':None,'savefig.transparent':False,'savefig.pad_inches':0,
                            'pdf.fonttype':42,'pdf.use14corefonts':False,'pdf.compression':9,
                            'ps.fonttype':42,'ps.useafm':False,'text.usetex':False,'image.composite_image':False})
        prepare(fig,r)
        if r['format']=='TIFF':measured=tiff(fig,path,r)
        elif r['format']=='PDF':
            from pdf_writer import export_pdf
            measured=export_pdf(fig,path,r)
        elif r['format']=='EPS':
            from eps_writer import export_eps
            measured=export_eps(fig,path,r)
        else:raise ValueError('unsupported format')
        result=checks(path,r,measured)
        report=Path(folder)/'preflight.json'
        report.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
        os.replace(path,out/filename);os.replace(report,out/report.name)
        return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('spec','script','out'):p.add_argument(arg,type=Path)
    print(json.dumps(run(**vars(p.parse_args())),ensure_ascii=False))
