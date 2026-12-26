"""Transfer the content and scientific emphasis, inheriting target fonts and colors."""
def mark(r):
    style=r._r.find('{*}rPr')
    return [r.text,r.font.bold,r.font.italic,style.get('baseline') if style is not None else None]

def proof(frame):
    return [[p.level,[mark(r) for r in p.runs]] for p in frame.paragraphs]

def transfer(src,dst):
    if any(el.tag.rsplit('}',1)[-1] in {'fld','hlinkClick','hlinkMouseOver','br','oMath','oMathPara'} for el in src._txBody.iter()):
        raise ValueError('review fields, links, line breaks and equations separately')
    dst.clear()
    for index,p in enumerate(src.paragraphs):
        q=dst.add_paragraph() if index else dst.paragraphs[0]
        q.level=p.level
        for r in p.runs:
            text,bold,italic,baseline=mark(r)
            v=q.add_run();v.text=text
            if bold is not None:v.font.bold=bold
            if italic is not None:v.font.italic=italic
            if baseline is not None:v._r.get_or_add_rPr().set('baseline',baseline)
    if src.text!=dst.text or proof(src)!=proof(dst):raise ValueError('lost formatting or text')
    return proof(src)

def add(slide,obj,origin):
    import native
    oid=obj.get('from_id')
    if oid is None:return native.insert(slide,obj,origin)
    if origin is None:raise ValueError('from_id requires a source page')
    if obj['kind']=='picture' and 'path' not in obj:return native.insert(slide,obj,origin)
    if obj['kind']!='table' or 'rows' in obj:raise ValueError('ambiguous or unsupported source')
    source=next(o for o in origin.shapes if o.shape_id==oid)
    if not source.has_table:raise ValueError('expected a native table')
    if any(c.is_merge_origin or c.is_spanned for c in source.table.iter_cells()):
        raise ValueError('review merged cells before rebuilding')
    values=[[c.text for c in row.cells] for row in source.table.rows]
    record=native.insert(slide,dict(obj,rows=values),origin)
    dest=slide.shapes[-1].table
    record.update(from_id=oid,cell_runs=[transfer(a.text_frame,b.text_frame) for a,b in zip(source.table.iter_cells(),dest.iter_cells())])
    return record

def verify(slide,row):
    objs={o.shape_id:o for o in slide.shapes}
    for item in row['objects']:
        if 'cell_runs' in item:
            current=[proof(c.text_frame) for c in objs[item['shape_id']].table.iter_cells()]
            if current!=item['cell_runs']:raise ValueError('table runs changed after saving')
    for slot,t in row['text_map'].items():
        if proof(slide.placeholders[int(slot)].text_frame)!=t['runs']:raise ValueError('lost text or baseline')
