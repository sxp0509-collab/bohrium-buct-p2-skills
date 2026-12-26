"""Populate a true layout with native objects. No coordinates inferred from category names."""
from pptx.util import Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from PIL import Image
from io import BytesIO
from pathlib import Path
from hashlib import sha256
import math

def box(slide,part):
    if 'slot' in part:
        p=slide.placeholders[int(part['slot'])]
        if p.has_text_frame and p.text.strip():raise ValueError('occupied slot')
        values=(p.left,p.top,p.width,p.height)
    else:values=tuple(Pt(x) for x in part['rect_pt'])
    if len(values)!=4 or None in values or min(values[2:])<=0:raise ValueError('invalid or unresolved box')
    return values

def chartdata(data):
    labels=data['categories'];series=data['series']
    if not labels or not series or not all(isinstance(label,str) and label.strip() for label in labels):
        raise ValueError('need explicit category labels and values')
    result=CategoryChartData();result.categories=labels
    for name,ys in series.items():
        if len(ys)!=len(labels) or any(type(v) not in (float,int) or not math.isfinite(v) for v in ys):
            raise ValueError(('review missing or nonnumeric values',name))
        result.add_series(name,ys)
    return result

def insert(slide,part,origin=None):
    x,y,w,h=box(slide,part)
    record=dict(kind=part['kind'],slot=part.get('slot'),container=[x,y,w,h])
    if part['kind']=='text':
        if 'slot' in part:raise ValueError('use slots for template text or rect_pt for approved extra text')
        text=part.get('text');size=part.get('font_pt')
        if not isinstance(text,str) or not text.strip() or type(size) not in (int,float) or not math.isfinite(size) or size<=0:
            raise ValueError('set nonempty text and positive font_pt')
        from pptx.enum.text import MSO_AUTO_SIZE
        obj=slide.shapes.add_textbox(x,y,w,h)
        frame=obj.text_frame
        frame.auto_size=MSO_AUTO_SIZE.NONE;frame.word_wrap=True;frame.text=text
        for para in frame.paragraphs:
            para.font.size=Pt(size)
            if part.get('font'):para.font.name=part['font']
            if 'bold' in part:para.font.bold=part['bold']
        record.update(text=text,font_pt=size,font=part.get('font'),bold=part.get('bold'))
    elif part['kind']=='table':
        rows=part['rows']
        if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):raise ValueError('ragged table')
        obj=slide.shapes.add_table(len(rows),len(rows[0]),x,y,w,h)
        for i,row in enumerate(rows):
            for j,v in enumerate(row):
                if v is None:raise ValueError('label missing values explicitly')
                cell=obj.table.cell(i,j);cell.text=str(v)
                if 'font_pt' in part:
                    for p in cell.text_frame.paragraphs:p.font.size=Pt(part['font_pt'])
        record.update(rows=[[str(v) for v in r] for r in rows])
    elif part['kind']=='chart':
        kind={'bar':XL_CHART_TYPE.BAR_CLUSTERED,'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}[part['type']]
        obj=slide.shapes.add_chart(kind,x,y,w,h,chartdata(part))
        obj.chart.has_legend=len(part['series'])>1
        if 'unit' in part:
            axis=obj.chart.value_axis;axis.has_title=True;axis.axis_title.text_frame.text=part['unit']
        if kind!=XL_CHART_TYPE.LINE_MARKERS and all(v>=0 for series in part['series'].values() for v in series):
            obj.chart.value_axis.minimum_scale=0
        record.update(categories=part['categories'],series=part['series'])
    elif part['kind']=='picture':
        if 'from_id' in part:
            if origin is None:raise ValueError('picture requires source slide')
            source=next(o for o in origin.shapes if o.shape_id==part['from_id'])
            if any((source.rotation,source.crop_left,source.crop_top,source.crop_right,source.crop_bottom)):
                raise ValueError('cropped or rotated picture needs separate review')
            raw=source.image.blob;record['from_id']=part['from_id']
        else:raw=Path(part['path']).read_bytes()
        with Image.open(BytesIO(raw)) as img:iw,ih=img.size
        k=min(w/iw,h/ih);sw,sh=round(iw*k),round(ih*k)
        obj=slide.shapes.add_picture(BytesIO(raw),x+(w-sw)//2,y+(h-sh)//2,sw,sh)
        record.update(sha256=sha256(raw).hexdigest(),pixels=[iw,ih])
    else:raise ValueError(part['kind'])
    record.update(shape_id=obj.shape_id,rect_emu=[obj.left,obj.top,obj.width,obj.height])
    return record

def verify(slide,records):
    objs={o.shape_id:o for o in slide.shapes}
    for row in records:
        o=objs[row['shape_id']]
        ok=False
        if row['kind']=='text':
            ok=(o.has_text_frame and o.text==row['text']
                and list(row['rect_emu'])==[o.left,o.top,o.width,o.height]
                and all(p.font.size==Pt(row['font_pt']) and (not row['font'] or p.font.name==row['font'])
                        and (row['bold'] is None or p.font.bold==row['bold']) for p in o.text_frame.paragraphs))
        elif row['kind']=='table':
            ok=[[c.text for c in r.cells] for r in o.table.rows]==row['rows']
        elif row['kind']=='picture':
            iw,ih=row['pixels']
            ok=sha256(o.image.blob).hexdigest()==row['sha256'] and abs(o.width*ih-o.height*iw)<=iw+ih
        elif row['kind']=='chart':
            ok=([str(c.label) for c in o.chart.plots[0].categories]==row['categories'] and
                [(s.name,list(s.values)) for s in o.chart.series]==list(row['series'].items()))
        if not ok:raise ValueError(('object round-trip failed',row['shape_id']))
