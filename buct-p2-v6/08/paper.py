"""Index candidate evidence and render a reviewed PDF rectangle in points."""
from pathlib import Path
import argparse,json,re,hashlib
from office import matches_anchor
try:import pymupdf as pdf
except ImportError:import fitz as pdf

def digest(data):return hashlib.sha256(data).hexdigest()
def index(source,out,preview):
    out.mkdir(parents=True,exist_ok=True)
    with pdf.open(source) as doc:
        if doc.needs_pass:raise ValueError('encrypted PDF requires an accessible copy')
        summary=[]
        for n,p in enumerate(doc,1):
            blocks=[];hints=[]
            for x0,y0,x1,y1,text,idx,kind,*_ in p.get_text('blocks',sort=True):
                if kind or not text.strip():continue
                r=pdf.Rect(x0,y0,x1,y1)*p.rotation_matrix
                blocks.append(dict(block=idx,box_pt=list(r),text=text))
                if re.search(r'(^|\n)\s*(?:fig(?:ure)?\.?|table|图|表)\s*[SA]?\d+',text,re.I):
                    hints.append({'block':idx,'candidate':text.strip()[:120],'box_pt':list(r)})
            stem=f'p{n:04d}'
            if preview:p.get_pixmap(matrix=pdf.Matrix(1,1),annots=False).save(out/(stem+'.png'))
            (out/(stem+'.json')).write_text(json.dumps(blocks,ensure_ascii=False,indent=2),encoding='utf8')
            summary.append(dict(page=n,box_pt=list(p.rect),blocks=len(blocks),ocr_needed=not blocks,caption_candidates=hints))
    name=out/'index.json'
    name.write_text(json.dumps(dict(source=str(source),sha256=digest(source.read_bytes()),pages=summary),ensure_ascii=False,indent=2),encoding='utf8')
    return dict(index=str(name),pages=len(summary),ocr_pages=[x['page'] for x in summary if x['ocr_needed']])


def caption_rows(p):
    # Work in points on the rotated page, as in the paper preview.
    rows=[]
    for x,y,r,b,text,idx,kind,*_ in p.get_text('blocks',sort=True):
        if kind or not text.strip():continue
        if not re.match(r'\s*(?:fig(?:ure)?\.?|table|图|表)\s*[SA]?\d+',text,re.I):continue
        rect=pdf.Rect(x,y,r,b)*p.rotation_matrix
        rows.append(dict(block=idx,box_pt=list(rect),text=text.strip()))
    return rows

def gap(r,box):
    a,b,x,y=box
    dx=max(0,r.x0-x,a-r.x1)
    dy=max(0,r.y0-y,b-r.y1)
    # Use horizontal overlap to distinguish two columns on the same row.
    return (dx*dx+dy*dy)**.5

def caption_check(p,r,cue,block):
    rows=caption_rows(p)
    hits=[row for row in rows if matches_anchor(row['text'],cue)]
    if block is not None:
        hits=[x for x in hits if x['block']==block]
        if len(hits)!=1:raise ValueError(('caption block and reference disagree',block,cue))
    if not hits:return dict(review='caption in running text only; confirm crop visually')
    chosen=min(hits,key=lambda x:gap(r,x['box_pt']))
    distance=gap(r,chosen['box_pt'])
    report=dict(block=chosen['block'],box_pt=chosen['box_pt'],gap_pt=round(distance,2))
    other=[x for x in rows if x not in hits and gap(r,x['box_pt'])+4<distance]
    if other:
        near=min(other,key=lambda x:gap(r,x['box_pt']))
        report.update(review='another caption is closer; compare panel and crop',nearer_block=near['block'],nearer_label=near['text'][:55])
    elif len(hits)>1:report['review']='several caption blocks match; choose caption_block'
    return report

def crop(source,page,part,work):
    if 'path' in part or 'from_id' in part:raise ValueError('specify only one picture source')
    cue=part['caption'].strip()
    with pdf.open(source) as doc:
        if not 1<=page<=len(doc):raise ValueError('bad source page')
        p=doc[page-1]
        # Match complete numbers. A reference to Figure 1 cannot stand in for Figure 10.
        if not cue or not matches_anchor(p.get_text(),cue):
            raise ValueError(('caption not found on cited page',cue,page))
        r=pdf.Rect(part['clip_pt'])
        if r.is_empty or not p.rect.contains(r):raise ValueError('invalid crop, check paper coordinates')
        placement=caption_check(p,r,cue,part.get('caption_block'))
        dpi=part.get('dpi',216)
        if not 72<=dpi<=600 or r.width*r.height*(dpi/72)**2>40e6:raise ValueError('check crop size or dpi')
        pix=p.get_pixmap(clip=r,dpi=dpi,annots=False,alpha=False)
        if pix.is_unicolor:raise ValueError('blank source crop')
        raw=pix.tobytes('png')
        image=work/(digest(raw)+'.png');image.write_bytes(raw)
        return image,dict(page=page,source=str(source),caption_check=placement,clip_pt=list(r),caption=cue,dpi=dpi,image_sha256=digest(raw))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path);parser.add_argument('folder',type=Path)
    parser.add_argument('--preview',action='store_true')
    a=parser.parse_args();print(json.dumps(index(a.source,a.folder,a.preview),ensure_ascii=False))
