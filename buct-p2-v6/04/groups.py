"""Grouped measurements from CSV/TSV or read-only SQLite. All inference is opt-in."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,hashlib,itertools,json,math,statistics as st,sys,argparse
from decimal import Decimal,InvalidOperation
from table import read
import impact

def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def summarize(values):
    s=sorted(values)
    def quant(p):
        t=(len(s)-1)*p; i=int(t)
        return s[i]+(t-i)*(s[math.ceil(t)]-s[i])
    q1,q3=quant(.25),quant(.75); spread=q3-q1
    return dict(n=len(s),mean=st.mean(s),sd=st.stdev(s) if len(s)>1 else None,
        median=st.median(s),q1=q1,q3=q3,low=s[0],high=s[-1],fences=[q1-1.5*spread,q3+1.5*spread])

def tests(groups,desc,method,pairs):
    from scipy import stats
    from contrast import holm,contrast
    xs=list(groups.values()); k=len(xs); total=sum(map(len,xs))
    if k<2 or any(len(x)<2 for x in xs):
        return {'review':'need at least two independent groups and n>=2 in each'}
    def finite(x):return float(x) if math.isfinite(x) else None
    for name,x in groups.items():
        d=desc[name]
        d['shapiro_p']=finite(stats.shapiro(x).pvalue) if 3<=len(x)<=5000 and d['sd'] else None
        if d['sd']:
            h=float(stats.t.ppf(.975,len(x)-1))*d['sd']/math.sqrt(len(x))
            d['mean_ci95']=[d['mean']-h,d['mean']+h]
    report={'method':method,'normality':'Shapiro per group when defined',
        'levene_median_p':finite(stats.levene(*xs,center='median').pvalue) if any(len(x)>2 and len(set(x))>1 for x in xs) else None}
    overall=st.mean(itertools.chain.from_iterable(xs))
    ssb=sum(len(x)*(st.mean(x)-overall)**2 for x in xs)
    ssw=sum((len(x)-1)*st.variance(x) for x in xs)
    report['descriptive_eta_squared']=ssb/(ssw+ssb) if ssw+ssb else None
    if method=='anova' and ssw>0:
        f=(ssb/(k-1))/(ssw/(total-k))
        report.update(F=f,df1=k-1,df2=total-k,p=float(stats.f.sf(f,k-1,total-k)))
    elif method=='welch' and all(st.variance(x)>0 for x in xs):
        weights=[len(x)/st.variance(x) for x in xs]; sw=sum(weights)
        avg=sum(w*st.mean(x) for w,x in zip(weights,xs))/sw
        adj=sum((1-w/sw)**2/(len(x)-1) for w,x in zip(weights,xs))/(k*k-1)
        f=sum(w*(st.mean(x)-avg)**2 for w,x in zip(weights,xs))/(k-1)/(1+2*(k-2)*adj)
        df=1/(3*adj)
        report.update(F=f,df1=k-1,df2=df,p=float(stats.f.sf(f,k-1,df)))
    elif method=='kruskal' and (ssw+ssb)>0:
        h,p=stats.kruskal(*xs)
        report.update(H=float(h),df=k-1,p=float(p),rank_effect_H_minus_k_plus_1_over_N_minus_k=float((h-k+1)/(total-k)))
    else:report.update(review='degenerate variance or all tied; no omnibus inference')
    if pairs and method in ('anova','welch'):
        rows=[]
        for a,b in itertools.combinations(groups,2):
            row=contrast(groups[a],groups[b])
            rows.append(dict(a=a,b=b,**row))
        if all('p_two_sided' in r for r in rows):
            for r,p in zip(rows,holm([r['p_two_sided'] for r in rows])):r['p_holm']=p
        else:report['review_pairs']='incomplete family; no adjusted p'
        report['pairwise_welch_marginal_ci']=rows
    return report

def plot(out,rows,desc,axis,width,dpi):
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from PIL import Image
    panels=max(1,math.ceil(len(desc)/12))
    counts=math.ceil(len(desc)/panels)
    order=list(desc)
    try:
        if all(math.isfinite(float(v)) for v in order):order.sort(key=float)
    except ValueError:pass
    mpl.rcParams.update({'pdf.fonttype':42,'font.size':9})
    fig,axes=plt.subplots(panels,1,sharex=True,squeeze=False,figsize=(width/25.4,max(2.6,.47*len(desc)+.7*panels)),layout='constrained')
    glyphs={};marks=[];rng=np.random.default_rng(173)
    for index,name in enumerate(order):
        panel,i=divmod(index,counts)
        d=desc[name];ax=axes[panel,0]
        selected=[r for r in rows if r['group']==name]
        x=[r['value'] for r in selected];y=i+rng.uniform(-.15,.15,len(x))
        scatter=ax.scatter(x,y,alpha=.46,s=11,marker=['o','s','^','D'][i%4],
            color=['#15628B','#B04A19','#027869','#784783'][i%4],linewidths=0)
        for r,(vx,vy) in zip(selected,scatter.get_offsets()):
            if r['value']!=vx:raise ValueError('coordinate mismatch')
            marks.append(dict(id=r['id'],group=name,panel=panel+1,x=float(vx),y=float(vy)))
        band,=ax.plot([d['q1'],d['q3']],[i+.22]*2,color='#182936',linewidth=2.3)
        central,=ax.plot([d['median']],[i+.22],marker='|',ms=10,mew=2,color='#182936')
        glyphs[name]=[float(band.get_xdata()[0]),float(central.get_xdata()[0]),float(band.get_xdata()[1])]
    for j,(ax,) in enumerate(axes):
        visible=order[j*counts:(j+1)*counts]
        ax.set_yticks(range(len(visible)),[f"{g}  (n={desc[g]['n']})" for g in visible])
        ax.set_ylim(len(visible)-.56,-.36)
        ax.grid(axis='x',color='#DDE2E6',linewidth=.5);ax.set_axisbelow(True)
        ax.spines[['top','right','left']].set_visible(False)
    axes[-1,0].set_xlabel(axis)
    for ext in ['png','pdf']:fig.savefig(out/('groups.'+ext),dpi=dpi)
    plt.close(fig)
    with Image.open(out/'groups.png') as im:
        im.load(); size=im.size;actual=im.info.get('dpi')
    if len(marks)!=len(rows) or abs(size[0]-width*dpi/25.4)>1:raise ValueError('plot size or count')
    save(out/'groups-marks.json',dict(axis=axis,seed=173,encoding='points; bar Q1 to Q3, tick median',
        pixel_size=size,dpi=actual,marks=marks,quartile_marks=glyphs))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    for k in ['table','id','unit','other-table']:p.add_argument('--'+k)
    for k in ['group','value']:p.add_argument('--'+k,required=True)
    p.add_argument('--against',type=Path,help='check multiplicity in another table with same selected column names')
    p.add_argument('--test',choices=['anova','welch','kruskal'])
    p.add_argument('--missing',action='append',default=[],help='explicit measure sentinel, repeatable')
    p.add_argument('--pairs',action='store_true')
    p.add_argument('--plot',action='store_true')
    p.add_argument('--width',type=float,default=165)
    p.add_argument('--dpi',type=int,default=300)
    p.add_argument('--out',type=Path,default=Path('group-study'))
    a=p.parse_args()
    if a.pairs and a.test not in ['anova','welch']:p.error('pairs require a mean comparison')
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    names,rows,table=read(a.file,a.table)
    if not rows:p.error('input has no data rows')
    cols=([a.id] if a.id else [])+[a.group,a.value]
    def keys(names,rows):
        indexes=[names.index(k) for k in cols]
        for row in rows:
            key=[row[i] for i in indexes]
            key[:-1]=[None if x is None else str(x) for x in key[:-1]]
            val=key[-1]
            try:
                v=Decimal(str(val))
                if v.is_finite():key[-1]=v
            except InvalidOperation:pass
            yield tuple(key)
    checked=None
    if a.against:
        names2,rows2,t=read(a.against,a.other_table)
        u,v=Counter(keys(names,rows)),Counter(keys(names2,rows2))
        checked=dict(other=a.against.name,table=t,sha256=digest(a.against),columns=cols,
            extra_in_primary=sum((u-v).values()),extra_in_other=sum((v-u).values()),equal=u==v)
    groups=defaultdict(list);accepted=[];excluded=[];seen=set()
    for index,row in enumerate(rows,1):
        raw=dict(zip(names,row));group=raw[a.group];v=raw[a.value]
        source=raw[a.id] if a.id else index
        if a.id and (source is None or not str(source).strip() or source in seen):p.error('nonunique or empty --id')
        seen.add(source)
        try:
            if group is None or not str(group).strip():raise ValueError('missing group')
            if str(v).strip() in a.missing:raise ValueError('declared missing code')
            x=float(v)
            if not math.isfinite(x):raise ValueError('non-finite')
        except (ValueError,TypeError) as ex:
            why='missing measure' if v is None or not str(v).strip() else 'invalid numeric value'
            if group is None or not str(group).strip():why='missing group'
            elif str(v).strip() in a.missing:why='declared missing code'
            elif str(ex)=='non-finite':why='non-finite'
            excluded.append(dict(id=source,raw_value=impact.printable(v),group=group,reason=why));continue
        g=str(group);groups[g].append(x)
        accepted.append(dict(id=source,group=g,value=x,raw_value=v))
    desc={k:summarize(v) for k,v in groups.items()}
    for row in accepted:
        lo,hi=desc[row['group']]['fences'];row['outside_iqr_fences']=not lo<=row['value']<=hi
    if len(accepted)+len(excluded)!=len(rows):raise RuntimeError('row conservation')
    with (out/'analysis.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,['id','group','value','raw_value','outside_iqr_fences']);w.writeheader();w.writerows(accepted)
    flow,qc=impact.account(names,rows,a.group,a.value,a.id,a.missing,desc)
    impact.write_outputs(out,flow,qc)
    report=dict(source=a.file.name,sha256=digest(a.file),table=table,id_column=a.id or '1-based read order',
        group=a.group,value=a.value,unit=a.unit,n_input=len(rows),n_used=len(accepted),
        exact_copies_retained=qc['retained_copies'],exact_copies_input=len(rows)-len(set(rows)),empty_groups=qc['empty_groups'],exclusions=excluded,comparison=checked,
        groups=desc,quartiles='linear (n-1)*p',python=sys.version.split()[0],command=sys.argv)
    save(out/'analysis.json',report)
    if not groups:sys.exit('no usable rows; inspect analysis.json')
    if checked and not checked['equal']:sys.exit('cross-source mismatch, no tests or figures, inspect analysis.json')
    if a.test:
        import scipy
        report['scipy']=scipy.__version__
        if qc['empty_groups'] or qc['retained_copies']:
            report['test']=dict(review='Check empty groups or exact copies before testing independent groups. See impact.json.')
        else:report['test']=tests(groups,desc,a.test,a.pairs)
        save(out/'analysis.json',report)
    axis=a.value+(f' ({a.unit})' if a.unit else '')
    lines=[f'# {axis} by {a.group}',f"Used {len(accepted)}/{len(rows)} observations. Retained repeated rows and flagged values beyond 1.5 IQR fences.",'',
        '|Group|n|Mean|SD|Q1|Median|Q3|','|---|---:|---:|---:|---:|---:|---:|']
    for name,d in desc.items():
        lines.append('|'+name.replace('|','&#124;').replace('\n',' ').replace('\r',' ')+'|'+str(d['n'])+'|'+'|'.join(f'{d[k]:.6g}' if d[k]!=None else 'NA' for k in ('mean','sd','q1','median','q3'))+'|')
    lines.extend(['',f"Excluded {len(excluded)} observations. Retained full-row copies beyond the first: {report['exact_copies_retained']}.",
                  f"Observations flagged and retained by the within-group 1.5 IQR rule: {sum(r['outside_iqr_fences'] for r in accepted)}."])
    if excluded:
        for why,count in Counter(r['reason'] for r in excluded).items():
            lines.append(f"- {why.split(':')[0]} ({count})")
    lines.append('Quartiles use linear interpolation. SD is the sample standard deviation. NA indicates it cannot be estimated.')
    lines.extend(['',*impact.table(qc),''])
    if checked:lines.append('\nCross-source check on selected columns: '+('matched' if checked['equal'] else 'MISMATCH — see analysis.json before interpreting'))
    if a.test:
        t=report['test']
        lines.append('\n'+a.test+', assuming independent units. '+(f"p = {t['p']:.6g}" if 'p' in t else t['review']))
        if 'F' in t:lines.append(f"F({t['df1']:.5g}, {t['df2']:.5g}) = {t['F']:.6g}. Descriptive eta squared = {t['descriptive_eta_squared']:.5g}.")
        if 'H' in t:lines.append(f"H({t['df']}) = {t['H']:.6g}. Rank comparison, no claim of equal distribution shapes.")
        if t.get('pairwise_welch_marginal_ci'):
            lines.append('Pairwise Welch contrasts in measurement units. Intervals are marginal 95%.')
            for r in t['pairwise_welch_marginal_ci']:
                label=f"{r['a']} minus {r['b']}"
                if 'ci_difference' not in r:
                    lines.append('- '+label+' excluded from inference due to zero standard error.')
                    continue
                lo,hi=r['ci_difference']
                adj=f"Holm p = {r['p_holm']:.6g}" if 'p_holm' in r else 'incomplete comparison family'
                lines.append(f"- {label} = {r['difference_A_minus_B']:.6g} [{lo:.6g}, {hi:.6g}], t({r['df']:.5g}) = {r['t']:.6g}, {adj}.")
    if not a.test:lines.append('Descriptive comparison only. No independence or statistical significance is inferred.')
    if a.plot:
        plot(out,accepted,desc,axis,a.width,a.dpi)
        lines.append('\n![Distribution](groups.png)\n\nEach point is one valid observation. Vertical jitter only. Dark segment = Q1–Q3, tick = median.')
    (out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(json.dumps({'n':len(accepted),'groups':len(groups),'excluded':len(excluded),'matched':checked and checked['equal']}))
if __name__=='__main__':main()
