"""Continuous predictors only. Independent rows, complete cases, intercept, HC3 t inference."""
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy import stats
from table import read
from contrast import holm

def fit(a):
    cols,rows,table=read(a.file,a.table)
    fields=[a.y,*a.x]
    if len(fields)!=len(set(fields)) or a.id in fields:raise ValueError('specify distinct outcome, predictors and optional identifier')
    ix=[cols.index(k) for k in fields]
    keys=set();used=[];values=[];excluded=[]
    for i,r in enumerate(rows,1):
        k=r[cols.index(a.id)] if a.id else i
        if k is None or not str(k).strip() or k in keys:raise ValueError('need unique, nonempty identifier')
        keys.add(k);v=[];bad=[]
        for name,j in zip(fields,ix):
            try:
                if r[j] is None or str(r[j]).strip() in a.missing:raise ValueError()
                t=float(r[j])
                if not math.isfinite(t):raise ValueError()
                v.append(t)
            except (ValueError,TypeError):bad.append([name,r[j]])
        if bad:excluded.append(dict(id=k,invalid_or_missing=bad))
        else:used.append(k);values.append(v)
    n=len(values);p=len(fields);df=n-p
    if df<2:raise ValueError('too few complete rows for slope inference')
    mat=np.array(values);y=mat[:,0];x=mat[:,1:];z=np.column_stack([np.ones(n),x])
    if not np.ptp(y) or np.linalg.matrix_rank(z)!=p:raise ValueError('constant outcome or rank-deficient design')
    q,r=np.linalg.qr(z,mode='reduced')
    pinv=np.linalg.solve(r,q.T)
    beta=pinv@y;pred=z@beta;err=y-pred;h=(q*q).sum(1)
    if np.max(h)>=1-1e-10 or np.linalg.norm(err)<=np.linalg.norm(y)*1e-12:
        raise ValueError('near-unit leverage or exact fit, HC3 inference not supported')
    se=np.sqrt(np.sum((pinv*(err/(1-h)))**2,axis=1))
    if np.min(se)<=0:raise ValueError('zero HC3 standard error')
    t=beta/se;pv=2*stats.t.sf(np.abs(t),df);half=stats.t.ppf(.975,df)*se
    results=[]
    for j,name in enumerate(['(intercept)',*a.x]):
        results.append(dict(field=name,estimate=beta[j],se_hc3=se[j],t=t[j],df=df,p=pv[j],marginal_ci95=[beta[j]-half[j],beta[j]+half[j]]))
    for rec,v in zip(results[1:],holm(pv[1:].tolist())):rec['p_holm_slopes']=v
    corr=[]
    for name,vec in zip(a.x,x.T):
        rr=stats.pearsonr(vec,y);sr=stats.spearmanr(vec,y);ci=rr.confidence_interval(confidence_level=.95)
        corr.append(dict(field=name,pearson=rr.statistic,pearson_ci95=list(ci),spearman=sr.statistic))
    sse=err@err;r2=1-sse/np.sum((y-y.mean())**2)
    diag=dict(max_leverage=h.max(),leverage_review=[used[i] for i in np.flatnonzero(h>2*p/n)],
              residual_shapiro_p=stats.shapiro(err).pvalue if n<=5000 else None,
              standardized_condition=np.linalg.cond((x-x.mean(0))/x.std(0)))
    report=dict(source=a.file.name,table=table,sha256=hashlib.sha256(a.file.read_bytes()).hexdigest(),
                outcome=a.y,predictors=a.x,n_total=len(rows),n_used=n,excluded=excluded,exact_repeats_retained=len(rows)-len(set(rows)),
                r2=r2,adjusted_r2=1-(1-r2)*(n-1)/df,estimates=results,bivariate=corr,diagnostics=diag,
                assumptions='Linear model, independent rows, HC3 covariance with residual-df t reference. Marginal 95% intervals. Holm controls the slope family. Pearson CI uses Fisher z.')
    a.out.mkdir(parents=True,exist_ok=True)
    def num(v):return v.item()
    (a.out/'model.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False,default=num),encoding='utf8')
    with (a.out/'observations.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['_source',*fields,'_fitted','_residual','_leverage'])
        for i,k in enumerate(used):w.writerow([k,*mat[i],pred[i],err[i],h[i]])
    lines=[f'# {a.y} · n = {n}/{len(rows)}',report['assumptions'],f'R² = {r2:.5g}. Adjusted R² = {report["adjusted_r2"]:.5g}.',
           'Each coefficient describes the fitted difference in the outcome per one-unit increase at fixed other predictors. Association alone cannot establish causation.']
    for b in results[1:]:
        lo,hi=b['marginal_ci95']
        lines.append(f"- {b['field']}  {b['estimate']:.6g} (95% CI {lo:.6g} to {hi:.6g}), t({df}) = {b['t']:.5g}, Holm p = {b['p_holm_slopes']:.5g}.")
    (a.out/'report.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')
    print(n,'complete cases, residual df',df,'R2',round(float(r2),6))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path);p.add_argument('--table');p.add_argument('--id')
    p.add_argument('--x',nargs='+',required=True);p.add_argument('--y',required=True)
    p.add_argument('--missing',action='append',default=[])
    p.add_argument('--out',type=Path,default=Path('model'))
    fit(p.parse_args())
