"""Create a reviewable result draft from actual artifacts. Does not declare scientific success."""
from pathlib import Path
import sys,json,hashlib,argparse
from caseio import read,audit

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as src:
        for block in iter(lambda:src.read(1<<20),b''):h.update(block)
    return h.hexdigest()

def draft(case,out,status):
    checks=read(out/'checks.json')
    if checks.get('errors'):raise ValueError('fix errors in checks.json first')
    plan=read(out/'plan.json');mapping=read(out/'claim-source.json');timeline=read(out/'time.json')
    linked={'presentation.pptx':'pptx_sha256','presentation.pdf':'pdf_sha256','plan.json':'map_sha256'}
    for name,field in linked.items():
        if sha(out/name)!=checks[field]:raise ValueError('changed artifact: '+name)
    for name,sig in checks['records_sha256'].items():
        if Path(name).name!=name or sha(out/name)!=sig:raise ValueError('outdated record: '+name)
    want=list(range(1,checks['slides']+1))
    for collection in [plan,mapping,timeline,checks['pages']]:
        if [c['page'] for c in collection]!=want:raise ValueError('incomplete or reordered page map')
    sources={};elapsed=0;items=[]
    for card,ref,tick,actual in zip(plan,mapping,timeline,checks['pages']):
        elapsed+=card['seconds']
        if tick['end']!=elapsed or card.get('claim')!=ref.get('claim'):raise ValueError('plan and evidence disagree')
        if ref.get('source_sha256'):
            p=Path(ref['source'])
            if p not in sources:sources[p]=sha(p)
            if sources[p]!=ref['source_sha256']:raise ValueError('source changed; check again')
        items.append(dict(ref,seconds=card['seconds'],layout=actual['layout'],notes_present=actual['notes_present']))
    exceptions=checks['review']
    report={'status':status,'editable_source':'presentation.pptx','export_artifact':'presentation.pdf',
            'content_map':items,'exceptions':exceptions,'compliance_checks':{
            'slides':len(items),'pdf_pages':checks['pdf_pages'],'seconds':elapsed,'review_count':len(exceptions),
            'records':list(checks['records_sha256']),'details':'checks.json',
            'pptx_sha256':checks['pptx_sha256'],'pdf_sha256':checks['pdf_sha256']}}
    if 'case_id' in case:report['case_id']=case['case_id']
    verified=audit(case,out,[*linked,*checks['records_sha256'],'checks.json'],report)
    return report,verified

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=Path('/input'))
    p.add_argument('--out',type=Path,default=Path('/app/output'))
    p.add_argument('--status',required=True,help='choose the actual status from the current case')
    p.add_argument('--draft',type=Path,default=Path('fields.json'))
    a=p.parse_args()
    report,verified=draft(read(a.input/'case.json'),a.out,a.status)
    with a.draft.open('x',encoding='utf8') as stream:json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(dict(draft=str(a.draft),review=report['exceptions'],contract_errors=verified['errors'],contract_review=verified['review']),ensure_ascii=False))
    sys.exit(int(bool(verified['errors'])))
