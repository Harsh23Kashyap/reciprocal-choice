"""Apply frozen predictors and review rankings only after all calls complete."""
from pathlib import Path
import json, math
import numpy as np
R=Path(__file__).resolve().parent

def prediction(a):
    return max(range(2),key=lambda i:(a[i],-i))

def ranked(rows,selector,sf,sr):
    def priority(i):
        x=rows[i];f=x['forward']['dcpmi'];r=x['reverse']['lm']
        fm=f[0]-f[1];rm=r[0]-r[1]
        if selector=='reciprocal':
            return (-int(prediction(f)==prediction(r)), -min(abs(fm)/sf,abs(rm)/sr),x['id'],i)
        if selector=='forward_margin':v=abs(fm)
        elif selector=='reverse_margin':v=abs(rm)
        elif selector=='forward_lm_margin':v=abs(x['forward']['lm'][0]-x['forward']['lm'][1])
        else:raise ValueError(selector)
        return (-v,x['id'],i)
    return sorted(range(len(rows)),key=priority)

def main():
    source=json.loads((R/'data/prepared-private.json').read_text())
    gold={r['id']:r['label'] for r in source}
    raw=json.loads((R/'results/first-scores.json').read_text());assert raw['complete']
    rows=[]
    for row in raw['rows']:
        out={k:row[k] for k in ('id','split','relation')};out['label']=gold[row['id']]
        for direction in ('forward','reverse'):
            cond=[raw['scores'][o[direction]] for o in row['options']]
            domain=[raw['scores'][o[direction+'_domain']]['logp'] for o in row['options']]
            unc=[raw['scores'][o[direction+'_unconditional']]['logp'] for o in row['options']]
            values={'lm':[x['logp'] for x in cond], 'avg':[x['logp']/x['tokens'] for x in cond],
                    'unconditional':domain,'pmi':[x['logp']-y for x,y in zip(cond,unc)],
                    'dcpmi':[x['logp']-y for x,y in zip(cond,domain)]}
            out[direction]=values
            out[direction+'_prediction']={k:prediction(v) for k,v in values.items()}
        assert len({out['reverse_prediction'][k] for k in ('lm','avg','pmi','dcpmi')})==1
        out['correct']=out['forward_prediction']['dcpmi']==out['label']
        out['agree']=out['forward_prediction']['dcpmi']==out['reverse_prediction']['lm']
        rows.append(out)
    dev=[x for x in rows if x['split']=='dev'];test=[x for x in rows if x['split']=='test']
    assert len(dev)==len(test)==500
    sf=float(np.median([abs(x['forward']['dcpmi'][0]-x['forward']['dcpmi'][1]) for x in dev])) or 1.0
    sr=float(np.median([abs(x['reverse']['lm'][0]-x['reverse']['lm'][1]) for x in dev])) or 1.0
    summaries={};curves={};accepted={}
    selectors=('reciprocal','forward_margin','reverse_margin','forward_lm_margin')
    for split,items in [('dev',dev),('test',test)]:
        summaries[split]={d:{k:sum(x[d+'_prediction'][k]==x['label'] for x in items) for k in items[0][d]} for d in ('forward','reverse')}
        curves[split]={};accepted[split]={}
        for sel in selectors:
            order=ranked(items,sel,sf,sr);curves[split][sel]=[]
            for coverage in range(10,101,10):
                n=len(items)*coverage//100;chosen=[items[i] for i in order[:n]]
                curves[split][sel].append({'coverage':coverage,'accepted':n,'correct':sum(x['correct'] for x in chosen),'precision':sum(x['correct'] for x in chosen)/n})
            accepted[split][sel]=[items[i]['id'] for i in order[:250]]
    diff=curves['test']['reciprocal'][4]['precision']-curves['test']['forward_margin'][4]['precision']
    rng=np.random.default_rng(20261216);boot=[]
    for _ in range(5000):
        sample=[test[i] for i in rng.integers(0,500,500)]
        vals=[]
        for sel in ('reciprocal','forward_margin'):
            chosen=ranked(sample,sel,sf,sr)[:250];vals.append(sum(sample[i]['correct'] for i in chosen)/250)
        boot.append(vals[0]-vals[1])
    result={'complete':True,'questions':1000,'model':'GPT-2 small124M','scores_source':'first-scores.json',
        'unlabeled_dev_scales':{'forward':sf,'reverse':sr},'full_correct_counts':summaries,
        'curves':curves,'accepted_at50':accepted,
        'primary':{'test_accepted_each':250,'precision_difference':diff,'bootstrap95':np.quantile(boot,[.025,.975]).tolist(),'bootstrap_replicates':5000,
                   'overlap':len(set(accepted['test']['reciprocal'])&set(accepted['test']['forward_margin']))},
        'disagreements':{s:{'count':sum(not x['agree'] for x in items),'forward_errors':sum(not x['correct'] and not x['agree'] for x in items),'agree_errors':sum(not x['correct'] and x['agree'] for x in items)} for s,items in [('dev',dev),('test',test)]},
        'rows':rows}
    path=R/'results/first-analysis.json'
    with path.open('x') as f:f.write(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps({'primary':result['primary'],'full_correct_counts':summaries,'disagreements':result['disagreements']},indent=2))
if __name__=='__main__':main()
