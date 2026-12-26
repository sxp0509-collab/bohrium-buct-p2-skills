"""Independent Welch or paired t interval for a pre-specified A minus B contrast."""
from math import sqrt,isfinite
from statistics import mean,stdev,median
from scipy import stats
import json,sys

def holm(ps):
    result=[None]*len(ps); last=0.
    for j,i in enumerate(sorted(range(len(ps)),key=ps.__getitem__)):
        if not 0<=ps[i]<=1: raise ValueError('invalid p')
        last=max(last,min(1.,(len(ps)-j)*ps[i])); result[i]=last
    return result

def contrast(a,b,paired=False,level=.95):
    if not 0<level<1: raise ValueError('confidence level')
    if paired and len(a)!=len(b): raise ValueError('align by unique pair IDs first')
    if min(len(a),len(b))<2 or not all(map(isfinite,[*a,*b])): raise ValueError('need finite analysis sets, n>=2')
    def desc(x):
        return dict(n=len(x),mean=mean(x),sd=stdev(x),median=median(x),min=min(x),max=max(x))
    def normal(x):
        return float(stats.shapiro(x).pvalue) if 3<=len(x)<=5000 and max(x)>min(x) else None
    d=mean(a)-mean(b)
    r=dict(A=desc(a),B=desc(b),difference_A_minus_B=d,level=level,method='paired' if paired else 'Welch')
    if paired:
        x=[i-j for i,j in zip(a,b)]
        d=mean(x);r["difference_A_minus_B"]=d
        se=stdev(x)/sqrt(len(x)); df=len(x)-1
        r.update(shapiro_difference=normal(x),dz=d/stdev(x) if se else None)
    else:
        u,v=[stdev(x)**2/len(x) for x in (a,b)]
        se=sqrt(u+v)
        if se: df=(u+v)**2/(u*u/(len(a)-1)+v*v/(len(b)-1))
        r.update(shapiro=[normal(a),normal(b)])
        if se and max(len(a),len(b))>2:
            p=float(stats.levene(a,b,center='median').pvalue)
            r['brown_forsythe_p']=p if isfinite(p) else None
    if not se: return dict(r,status='degenerate',reason='zero SE, no t inference')
    half=float(stats.t.ppf((1+level)/2,df))*se
    return dict(r,status='computed',se=se,t=d/se,df=df,p_two_sided=float(2*stats.t.sf(abs(d/se),df)),ci_difference=[d-half,d+half])
if __name__=='__main__':
    print(json.dumps(contrast(**json.load(sys.stdin)),allow_nan=False,indent=2))
