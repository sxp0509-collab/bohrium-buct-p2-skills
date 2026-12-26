"""Grouped measurements from CSV/TSV or read-only SQLite. All inference is opt-in."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,hashlib,itertools,json,math,statistics as st,sys,argparse
from decimal import Decimal,InvalidOperation
from table import read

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
    if pairs and method=='kruskal' and 'H' in report:
        # Dunn contrasts use all ranks and the common tie-corrected variance.
        data=list(itertools.chain.from_iterable(xs))
        ranks=stats.rankdata(data,method='average')
        variance=total*(total+1)/12-sum(c**3-c for c in Counter(data).values())/(12*(total-1))
        if variance<=0:
            report['review_pairs']='zero rank variance'
            return report
        means={};start=0
        for g,x in groups.items():
            means[g]=float(ranks[start:start+len(x)].mean());start+=len(x)
        rows=[]
        for a,b in itertools.combinations(groups,2):
            delta=means[a]-means[b];se=math.sqrt(variance*(1/len(groups[a])+1/len(groups[b])))
            z=delta/se
            rows.append(dict(a=a,b=b,mean_rank_A_minus_B=delta,z=z,p_two_sided=float(2*stats.norm.sf(abs(z)))))
        for r,p in zip(rows,holm([r['p_two_sided'] for r in rows])):r['p_holm']=p
        report.update(pairwise_dunn=rows,rank_variance=variance,mean_ranks=means,comparison_count=len(rows))
    if pairs and method in ('anova','welch') and 'review' in report:
        report['review_pairs']='invalid overall variance, inspect groups'
        return report
    if pairs and method in ('anova','welch'):
        rows=[]
        for a,b in itertools.combinations(groups,2):
            row=contrast(groups[a],groups[b])
            rows.append(dict(a=a,b=b,**row))
        if all('p_two_sided' in r for r in rows):
            for r,p in zip(rows,holm([r['p_two_sided'] for r in rows])):
                r['p_holm']=p
                delta=r['difference_A_minus_B']
                half=float(stats.t.isf(.025/len(rows),r['df']))*r['se']
                r['ci_family95_bonferroni']=[delta-half,delta+half]
                r['p_bonferroni']=min(1.,len(rows)*r['p_two_sided'])
                # Report a descriptive pooled-SD effect in addition to the Welch interval in original units.
                df=r['A']['n']+r['B']['n']-2
                pooled=math.sqrt(sum((r[k]['n']-1)*r[k]['sd']**2 for k in ('A','B'))/df)
                correction=math.exp(math.lgamma(df/2)-math.lgamma((df-1)/2)-.5*math.log(df/2))
                r['hedges_g_pooled']=correction*delta/pooled if pooled else None
        else:report['review_pairs']='incomplete family; no adjusted p'
        report['pairwise_welch_marginal_ci']=rows
        report['comparison_count']=len(rows)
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
    marks=[];rng=np.random.default_rng(173)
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
        ax.plot([d['q1'],d['q3']],[i+.22]*2,color='#182936',linewidth=2.3)
        ax.plot([d['median']],[i+.22],marker='|',ms=10,mew=2,color='#182936')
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
        pixel_size=size,dpi=actual,marks=marks))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    for k in ['table','id','unit','other-table']:p.add_argument('--'+k)
    for k in ['group','value']:p.add_argument('--'+k,required=True)
    p.add_argument('--against',type=Path,help='check multiplicity in another table with same selected column names')
    p.add_argument('--test',choices=['anova','welch','kruskal'])
    p.add_argument('--missing',action='append',default=[],help='explicit response code, repeat for each value')
    p.add_argument('--paired',nargs=2,metavar=('A','B'),help='paired t on complete IDs for A minus B')
    p.add_argument('--pairs' ,action='store_true')
    p.add_argument('--plot',action='store_true')
    p.add_argument('--width',type=float,default=165)
    p.add_argument('--dpi',type=int,default=300)
    p.add_argument('--out',type=Path,default=Path('group-study'))
    a=p.parse_args()
    if a.pairs and not a.test:p.error('pairs require --test')
    if a.paired and (not a.id or a.test or a.pairs or a.plot or len(set(a.paired))!=2):
        p.error('--paired A B requires a subject --id and two distinct levels, without --test, --pairs or --plot')
    out=a.out
    if out.exists() and any(out.iterdir()):p.error('use a new or empty --out directory')
    out.mkdir(parents=True,exist_ok=True)
    names,rows,table=read(a.file,a.table)
    if not rows:p.error('input has no data rows')
    cols=([a.id] if a.id else [])+[a.group,a.value]
    if len(cols)!=len(set(cols)) or not set(cols)<=set(names):p.error('select distinct ID, group and response fields from '+str(names))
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
    flow=defaultdict(Counter)
    for index,row in enumerate(rows,1):
        raw=dict(zip(names,row));group=raw[a.group];v=raw[a.value]
        source=raw[a.id] if a.id else index
        level=str(group) if group is not None else ''
        flow[level]['input']+=1
        token=(str(source),level) if a.paired else str(source)
        if a.id and (source is None or not str(source).strip() or token in seen):
            p.error('nonunique or empty --id at record '+str(index)+' for the selected design')
        seen.add(token)
        if a.paired and level not in a.paired:
            excluded.append(dict(id=source,group=level,raw_value=v,reason='outside selected levels'));continue
        try:
            if group is None or not str(group).strip():raise ValueError('missing group')
            if str(v).strip() in a.missing:raise ValueError('declared missing response code')
            x=float(v)
            if not math.isfinite(x):raise ValueError('non-finite')
        except (ValueError,TypeError) as ex:
            excluded.append(dict(id=source,raw_value=v,group=group,reason=str(ex)));continue
        g=str(group);groups[g].append(x)
        accepted.append(dict(id=source,group=g,value=x,raw_value=v))
    paired=[]
    if a.paired:
        left,right=a.paired
        by_id=defaultdict(dict)
        for r in accepted:by_id[str(r['id'])][r['group']]=r
        accepted=[];groups=defaultdict(list)
        for subject,measurements in by_id.items():
            if len(measurements)!=2:
                excluded.append(dict(next(iter(measurements.values())),reason='unmatched usable measurement'));continue
            x,y=[measurements[k]['value'] for k in a.paired]
            paired.append(dict(id=subject,A=x,B=y,A_minus_B=x-y))
            for k in a.paired:
                r=measurements[k];accepted.append(r);groups[k].append(r['value'])
        with (out/'paired.csv').open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,['id','A','B','A_minus_B']);w.writeheader();w.writerows(paired)
    for r in accepted:flow[r['group']]['used']+=1
    for r in excluded:flow[str(r['group']) if r['group'] is not None else '']['excluded']+=1
    for k,c in flow.items():
        if c['input']!=c['used']+c['excluded']:raise ValueError('group flow mismatch')
        c.setdefault('used',0);c.setdefault('excluded',0)
    desc={k:summarize(v) for k,v in groups.items()}
    for row in accepted:
        lo,hi=desc[row['group']]['fences'];row['outside_iqr_fences']=not lo<=row['value']<=hi
    if len(accepted)+len(excluded)!=len(rows):raise RuntimeError('row conservation')
    with (out/'analysis.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,['id','group','value','raw_value','outside_iqr_fences']);w.writeheader();w.writerows(accepted)
    report=dict(flow=flow,source=a.file.name,sha256=digest(a.file),table=table,id_column=a.id or '1-based read order',
        group=a.group,value=a.value,unit=a.unit,n_input=len(rows),n_used=len(accepted),
        exact_copies_retained=len(rows)-len(set(rows)),exclusions=excluded,comparison=checked,
        groups=desc,quartiles='linear (n-1)*p',python=sys.version.split()[0],command=sys.argv)
    save(out/'analysis.json',report)
    if not groups:sys.exit('no usable rows; inspect analysis.json')
    if a.test or a.paired:
        import scipy
        report['scipy']=scipy.__version__
        if checked and not checked['equal']:
            report['test']={'review':'Resolve source mismatch before inference.'}
        else:
            if a.paired:
                from contrast import contrast
                t=contrast(groups[left],groups[right],paired=True) if len(paired)>1 else dict(review='need two complete pairs')
                t.update(levels=a.paired,n_pairs=len(paired))
                if t.get('status')=='computed':
                    from scipy import stats
                    ref=stats.ttest_rel(groups[left],groups[right])
                    if not all(math.isclose(b,c,abs_tol=1e-10,rel_tol=1e-8) for b,c in zip([t['t'],t['p_two_sided']],ref)):
                        raise ValueError('paired verification failed')
                    t['verified_by']='scipy.stats.ttest_rel'
                report['test']=t
            elif any(c['input'] and not c['used'] for g,c in flow.items() if g.strip()):
                report['test']={'review':'No usable observations in at least one recorded group.'}
            else:report['test']=tests(groups,desc,a.test,a.pairs)
        save(out/'analysis.json',report)
    axis=a.value+(f' ({a.unit})' if a.unit else '')
    lines=[f'# {axis} by {a.group}',f"Used {len(accepted)}/{len(rows)} observations. Flagged observations outside 1.5 IQR fences were retained.",'',
        '|Group|n|Mean|SD|Q1|Median|Q3|','|---|---:|---:|---:|---:|---:|---:|']
    for name,d in desc.items():
        lines.append('|'+name.replace('|','&#124;')+'|'+str(d['n'])+'|'+'|'.join(f'{d[k]:.6g}' if d[k]!=None else 'NA' for k in ('mean','sd','q1','median','q3'))+'|')
    if checked:lines.append('\nCross-source check on selected columns: '+('matched' if checked['equal'] else 'MISMATCH — see analysis.json before interpreting'))
    lines.append('\nReview the exclusions and denominators by group in analysis.json. The plot and tests use only the rows in analysis.csv.')
    if a.paired:
        t=report['test']
        lines.append(f'\n{len(paired)} complete pairs, {left} minus {right}. Check independence across IDs and distribution of within-ID differences.')
        if t.get('status')=='computed':
            lo,hi=t['ci_difference']
            lines.append(f"Mean paired difference {t['difference_A_minus_B']:.6g} {a.unit or ''}, 95% CI [{lo:.6g}, {hi:.6g}], t({t['df']}) = {t['t']:.6g}, two-sided p = {t['p_two_sided']:.6g}, dz = {t['dz']:.6g}.")
            lines.append('A confidence interval covering zero does not establish equivalence. Missing pairs can change the target population.')
        else:lines.append(t.get('review') or t['reason'])
    if a.test:
        t=report['test']
        lines.append('\n'+a.test+', assuming independent units. '+(f"p = {t['p']:.6g}" if 'p' in t else t['review']))
        if 'F' in t:
            lines.append(f"F({t['df1']:.6g}, {t['df2']:.6g}) = {t['F']:.6g}. Descriptive eta squared = {t['descriptive_eta_squared']:.6g}.")
        if 'H' in t:
            effect=t['rank_effect_H_minus_k_plus_1_over_N_minus_k']
            lines.append(f"H({t['df']}) = {t['H']:.6g}. Rank effect (H-k+1)/(N-k) = {effect:.6g}.")
        if 'review_pairs' in t:lines.append(t['review_pairs'])
        if 'pairwise_welch_marginal_ci' in t:
            lines.append('Welch differences in measurement units. Marginal 95% CI and Bonferroni family 95% CI are distinct. Holm p uses all selected pairs.')
            for r in t['pairwise_welch_marginal_ci']:
                label=f"{r['a']} minus {r['b']}"
                if 'p_two_sided' not in r:
                    lines.append('- '+label+' has no t inference due to zero SE.')
                    continue
                lo,hi=r['ci_difference']
                text=f"- {label} = {r['difference_A_minus_B']:.6g}, marginal CI [{lo:.6g}, {hi:.6g}], t({r['df']:.6g}) = {r['t']:.6g}, raw p = {r['p_two_sided']:.6g}"
                if 'p_holm' in r:
                    lo,hi=r['ci_family95_bonferroni']
                    text+=f", family CI [{lo:.6g}, {hi:.6g}], Bonferroni p = {r['p_bonferroni']:.6g}, Holm p = {r['p_holm']:.6g}"
                lines.append(text+'.')
        if 'pairwise_dunn' in t:
            lines.append('Dunn tests with pooled ranks, tie correction and Holm over all pairs.')
            for r in t['pairwise_dunn']:
                lines.append(f"- {r['a']} minus {r['b']}, mean rank difference {r['mean_rank_A_minus_B']:.6g}, z = {r['z']:.6g}, raw p = {r['p_two_sided']:.6g}, Holm p = {r['p_holm']:.6g}.")
        if a.pairs:
            rows_out=t.get('pairwise_dunn',t.get('pairwise_welch_marginal_ci',[]))
            if rows_out:
                keys=['a','b','difference_A_minus_B','ci_difference','ci_family95_bonferroni','hedges_g_pooled','mean_rank_A_minus_B','t','df','z','p_two_sided','p_holm','p_bonferroni','reason']
                with (out/'comparisons.csv').open('w',encoding='utf8',newline='') as f:
                    w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader();w.writerows(rows_out)
    if a.plot:
        plot(out,accepted,desc,axis,a.width,a.dpi)
        lines.append('\n![Distribution](groups.png)\n\nEach point is one valid observation. Vertical jitter only. Dark segment = Q1–Q3, tick = median.')
    (out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(json.dumps({'n':len(accepted),'groups':len(groups),'excluded':len(excluded),'matched':checked and checked['equal']}))
if __name__=='__main__':main()
