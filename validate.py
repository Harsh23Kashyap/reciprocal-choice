"""Separate saved-token aggregation and ordinary-Python decision/queue checker.

This checks evidence arithmetic, not pretrained weights or independent inference.
"""
from pathlib import Path
from decimal import Decimal, localcontext
from collections import Counter
import hashlib,json,math
R=Path(__file__).resolve().parent

def main():
    freeze=json.loads((R/'FREEZE.json').read_text())
    for name,h in freeze['files'].items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==h,name
    raw=json.loads((R/'results/first-scores.json').read_text())
    a=json.loads((R/'results/first-analysis.json').read_text())
    prepared=json.loads((R/'data/prepared-private.json').read_text())
    assert raw['complete'] and a['complete'] and len(raw['rows'])==len(a['rows'])==1000
    calls={}
    with localcontext() as ctx:
        ctx.prec=50
        for line in (R/'results/first-calls-private.jsonl').open():
            c=json.loads(line);k=c['key'];assert k not in calls
            assert k==hashlib.sha256(json.dumps([c['source_tokens'],c['target_tokens']],separators=(',',':')).encode()).hexdigest()
            assert len(c['token_logp'])==len(c['target_tokens'])==c['tokens']
            assert all(math.isfinite(v) and v<=0 for v in c['token_logp'])
            value=float(sum(Decimal(str(v)) for v in c['token_logp']))
            assert abs(value-c['logp'])<1e-10
            assert raw['scores'][k]=={name:c[name] for name in ('logp','tokens')}
            calls[k]=c
    assert len(calls)==raw['unique_calls']==9984
    rows=[]
    for original,saved,analyzed in zip(prepared,raw['rows'],a['rows']):
        assert original['id']==saved['id']==analyzed['id']
        assert original['split']==saved['split']==analyzed['split']
        assert original['label']==analyzed['label']
        x={'id':original['id'],'split':original['split'],'label':original['label']}
        for d in ['forward','reverse']:
            values={n:[] for n in ['lm','avg','pmi','dcpmi','unconditional']}
            for opt in saved['options']:
                c=calls[opt[d]];u=calls[opt[d+'_unconditional']];dom=calls[opt[d+'_domain']]
                values['lm'].append(c['logp']);values['avg'].append(c['logp']/c['tokens'])
                values['pmi'].append(c['logp']-u['logp']);values['dcpmi'].append(c['logp']-dom['logp']);values['unconditional'].append(dom['logp'])
            for k,v in values.items():assert max(abs(vv-ww) for vv,ww in zip(v,analyzed[d][k]))<1e-10
            preds={n:0 if v[0]>=v[1] else 1 for n,v in values.items()}
            assert preds==analyzed[d+'_prediction']
            x[d]=values;x[d+'_pred']=preds
        x['correct']=x['forward_pred']['dcpmi']==x['label'];x['agree']=x['forward_pred']['dcpmi']==x['reverse_pred']['lm']
        assert x['correct']==analyzed['correct'] and x['agree']==analyzed['agree']
        x['fm']=x['forward']['dcpmi'][0]-x['forward']['dcpmi'][1]
        x['rm']=x['reverse']['lm'][0]-x['reverse']['lm'][1]
        x['lm']=x['forward']['lm'][0]-x['forward']['lm'][1]
        rows.append(x)
    dev=[x for x in rows if x['split']=='dev'];test=[x for x in rows if x['split']=='test']
    def median(v):v=sorted(v);return (v[249]+v[250])/2
    sf=median([abs(x['fm']) for x in dev]) or 1.0;sr=median([abs(x['rm']) for x in dev]) or 1.0
    assert a['unlabeled_dev_scales']=={'forward':sf,'reverse':sr}
    ncheck=0
    for split,items in [('dev',dev),('test',test)]:
        for d in ['forward','reverse']:
            for k in items[0][d]:assert sum(x[d+'_pred'][k]==x['label'] for x in items)==a['full_correct_counts'][split][d][k]
        for method in ['reciprocal','forward_margin','reverse_margin','forward_lm_margin']:
            if method=='reciprocal':order=sorted(items,key=lambda x:(not x['agree'],-min(abs(x['fm'])/sf,abs(x['rm'])/sr),x['id']))
            else:
                key={'forward_margin':'fm','reverse_margin':'rm','forward_lm_margin':'lm'}[method]
                order=sorted(items,key=lambda x:(-abs(x[key]),x['id']))
            assert [x['id'] for x in order[:250]]==a['accepted_at50'][split][method]
            for j,n in enumerate(range(50,501,50)):
                c=sum(x['correct'] for x in order[:n]);reported=a['curves'][split][method][j]
                assert reported['accepted']==n and reported['correct']==c and reported['precision']==c/n
                ncheck+=1
    d=a['curves']['test']['reciprocal'][4]['precision']-a['curves']['test']['forward_margin'][4]['precision']
    assert a['primary']['precision_difference']==d
    report={'passed':True,'saved_unique_token_calls':len(calls),'decimal_token_sums_checked':len(calls),'questions':1000,'selector_curve_points':ncheck,'primary_arithmetic_checked':True,'scope':'Independent saved-token aggregation, score and ranking arithmetic; not independent inference or original dataset mirror correspondence.'}
    (R/'results/independent-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
