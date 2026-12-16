"""Inspect real PDF exports or rasterize editable SVGs. Review findings are advisory."""
import json,sys
from pathlib import Path
def main():
    src=Path(sys.argv[1])
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=True,parents=True)
    try:import pymupdf as pdf
    except ImportError:import fitz as pdf
    with pdf.open(src) as d:
        result=[]
        for i,page in enumerate(d,1):
            ppm=page.get_pixmap(matrix=pdf.Matrix(2,2),alpha=False)
            name=f'{src.stem}-{i}.png'
            ppm.save(str(dest/name))
            spans=[s for b in page.get_text('dict',flags=0)['blocks'] for l in b.get('lines',[]) for s in l.get('spans',[])]
            notes=[]
            for s in spans:
                if '\ufffd' in s['text'] or not page.rect.contains(pdf.Rect(s['bbox'])):
                    notes.append([s['text'][:80],s['bbox']])
            result.append(dict(page=i,png=name,px=[ppm.width,ppm.height],spans=len(spans),review=notes))
        if len(sys.argv)>3:
            from deck import inventory
            deck=inventory(sys.argv[3])
            if len(deck['slides'])!=len(d): raise ValueError('PDF/PPTX page count mismatch')
            for r,s in zip(result,deck['slides']):
                r['objects_outside']=[o['id'] for o in s['objects'] if o.get('outside')]
                r['notes_present']=bool(s['notes']);r['layout']=s['layout']['layout']
        print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__': main()
