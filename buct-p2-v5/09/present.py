"""One page plan produces a real deck, rendered PDF, evidence and change records."""
import argparse,json,sys,os,tempfile,math
from types import SimpleNamespace
from pathlib import Path
from pptx import Presentation
from caseio import read
import office,deck,records,native

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')

def checked_plan(path):
    job=read(path)
    if job['mode'] not in ('edit','create','adapt'):raise ValueError('choose edit, create or adapt')
    cards=job['pages']
    if len(cards)!=job['count'] or not cards:raise ValueError('page count')
    for k in ('before','template'):
        if job.get(k):job[k]=(path.parent/job[k]).resolve()
    for i,c in enumerate(cards,1):
        if c.setdefault('page',i)!=i or type(c['seconds']) not in (int,float) or c['seconds']<0:
            raise ValueError(('page order or allocation',i))
        for k in ('source',):
            if c.get(k):c[k]=str((path.parent/c[k]).resolve())
        for x in c.get('objects',[]):
            if 'path' in x:x['path']=str((path.parent/x['path']).resolve())
    if sum(c['seconds'] for c in cards)>job['seconds']:raise ValueError('talk exceeds time limit')
    return job

def create(job,path):
    before=job.get('before');template=job.get('template')
    if path.resolve() in (before,template):raise ValueError('keep source and template intact')
    pages=job['pages'];review=[];bindings=[]
    if job['mode']=='adapt' and not before:raise ValueError('missing starting deck for adaptation')
    if job['mode']=='edit':
        if not before:raise ValueError('missing starting deck')
        if len(Presentation(before).slides)!=len(pages):raise ValueError('use deck.py for structural edits')
        for e in job['edits']:
            if type(e['page'])!=int or not 1<=e['page']<=len(pages):raise ValueError('bad page number')
            card=pages[e['page']-1]
            allowed=card.get('allow_notes') if e.get('notes') else e['id'] in card.get('allowed_shapes',[])
            if not allowed:raise ValueError(('edit outside declared scope',e['page']))
        deck.build(before,{'edits':job['edits']},path)
        for i,c in enumerate(pages,1):
            c.setdefault('allowed_shapes',[]);c.setdefault('from',i)
            bindings.append(dict(page=i,edits=[e for e in job['edits'] if e['page']==i]))
    else:
        if not template:raise ValueError('need original template')
        src=Presentation(before) if job['mode']=='adapt' else None
        old=deck.inventory(before)['slides'] if src is not None else []
        mapped=set();append=[]
        for i,c in enumerate(pages,1):
            slots=dict(c.get('slots',{}));notes=c.get('notes')
            used=set();origin=None
            if 'from' in c:
                j=c['from']
                if not 1<=j<=len(old):raise ValueError(('source page',i))
                origin=src.slides[j-1];mapped.add(j)
                prior={o.shape_id:o for o in origin.shapes}
                if notes is None:notes=old[j-1]['notes']
                for key,oid in c.get('copy',{}).items():
                    if key in slots:raise ValueError('slot mapped twice')
                    o=prior[oid]
                    if not o.has_text_frame or o._element.findall('.//*[@baseline]') or o._element.findall('.//{*}hlinkClick') or o._element.findall('.//{*}fld'):
                        raise ValueError(('rich text requires explicit handling',j,oid))
                    slots[key]=o.text;used.add(oid)
                used.update(x['from_id'] for x in c.get('objects',[]) if 'from_id' in x)
                for o in old[j-1]['objects']:
                    if o['id'] not in used and any(o.get(k) for k in ('text','media','chart_part_sha256','cells','children')):
                        review.append([i,'check source object',j,o['id'],o['name']])
            if c.get('copy') and not origin:raise ValueError('copy needs a source page')
            if any(key!=str(int(key)) or int(key)<0 for key in slots):raise ValueError('use canonical placeholder numbers')
            if min(c.get('master',0),c['layout'])<0:raise ValueError('negative layout')
            append.append(dict(master=c.get('master',0),layout=c['layout'],slots=slots,notes=notes or ''))
        if src is not None and len(mapped)!=len(old):review.append(['source pages not mapped',sorted(set(range(1,len(old)+1))-mapped)])
        if len(Presentation(template).slides) and not job.get('replace_sample_slides'):
            raise ValueError('review template sample slides before replacing them')
        deck.build(template,dict(append=append,replace_sample_slides=True),path)
        d=Presentation(path)
        for i,(spec,c,slide) in enumerate(zip(append,pages,d.slides),1):
            origin=src.slides[c['from']-1] if 'from' in c else None
            if origin is not None:
                prior={s.shape_id:s for s in origin.shapes}
                for key,oid in c.get('copy',{}).items():
                    for a,b in zip(slide.placeholders[int(key)].text_frame.paragraphs,prior[oid].text_frame.paragraphs):a.level=b.level
            added=[];seen=set(map(int,spec['slots']))
            for obj in c.get('objects',[]):
                if 'slot' in obj:
                    if int(obj['slot']) in seen:raise ValueError(('slot used twice',i,obj['slot']))
                    seen.add(int(obj['slot']))
                added.append(native.insert(slide,obj,origin))
            bindings.append(dict(page=i,objects=added,layout=spec['layout'],master=spec['master'],slots=spec['slots']))
        d.save(path)
        for i,(spec,b,s) in enumerate(zip(append,bindings,Presentation(path).slides),1):
            native.verify(s,b['objects'])
            if any(s.placeholders[int(k)].text!=v for k,v in spec['slots'].items()):raise ValueError(('slot mismatch',i))
            if s.notes_slide.notes_text_frame.text!=spec['notes']:raise ValueError(('notes mismatch',i))
    return dict(pages=bindings,review=review)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('op',choices=['run','build','check'])
    p.add_argument('job',type=Path);p.add_argument('--out',type=Path,default=Path('/app/output'))
    p.add_argument('--old-pdf',type=Path)
    a=p.parse_args();out=a.out;out.mkdir(exist_ok=True,parents=True)
    job=checked_plan(a.job);target=out/'presentation.pptx';pdf=target.with_suffix('.pdf')
    before=job.get('before') if job['mode']=='edit' else None
    template=job.get('template');plan=out/'plan.json';ledger=out/'binding.json'
    if a.op!='check':
        if target.resolve() in (job.get('before'),template):raise ValueError('refuse to overwrite input')
        with tempfile.TemporaryDirectory(dir=out) as t:
            f=Path(t)/'new.pptx';binding=create(job,f)
            binding['base_files']={k:records.digest(job[k]) for k in ('template','before') if job.get(k)}
            binding.update(pptx_sha256=records.digest(f),job_sha256=records.digest(a.job))
            os.replace(f,target)
        write(ledger,binding);write(plan,job['pages'])
        if a.op=='build':return dict(next='Render this PPTX to PDF, then check',review=binding['review'])
        office.render(target,out)
    binding=read(ledger)
    if any(records.digest(job[k])!=sha for k,sha in binding['base_files'].items()):
        raise ValueError('template or starting deck has changed')
    if not pdf.is_file() or pdf.stat().st_mtime_ns<target.stat().st_mtime_ns:
        raise ValueError('export a fresh PDF from this deck')
    if records.digest(a.job)!=binding['job_sha256'] or records.digest(target)!=binding['pptx_sha256']:
        raise ValueError('PPTX or plan changed, rebuild before checking')
    write(plan,job['pages'])
    info=records.export(SimpleNamespace(map=plan,out=out,count=job['count'],seconds=job['seconds'],template=template,before=before))
    info['review']+=binding['review']
    checks=read(out/'checks.json')
    for card,observed in zip(job['pages'],checks['pages']):
        i=card['page']
        if observed.get('template_match') is False:info['errors'].append([i,'layout inheritance requires inspection'])
        if job.get('min_font_pt') and (observed.get('render',{}).get('smallest_pt') or math.inf)<job['min_font_pt']:
            info['review'].append([i,'compare min font against footnote and axis rules'])
        if card.get('require_notes') and not observed.get('notes_present'):info['errors'].append([i,'required notes missing'])
    if before and (Path(__file__).parent/'scope.py').exists():
        from scope import compare
        scope=compare(SimpleNamespace(old=before,new=target,map=plan,pdf=[a.old_pdf,pdf] if a.old_pdf else None))
        info['errors']+=scope['errors'];info['review']+=scope['review']
        write(out/'scope.json',scope)
    checks.update(errors=info['errors'],review=info['review'])
    checked_files=['binding.json', 'claim-source.json', 'time.json', 'changes.json']
    if before:checked_files.append('scope.json')
    checks['records_sha256']={name:records.digest(out/name) for name in checked_files}
    write(out/'checks.json',checks)
    return info
if __name__=='__main__':
    result=main();print(json.dumps(result,ensure_ascii=False));sys.exit(int(bool(result.get('errors'))))
