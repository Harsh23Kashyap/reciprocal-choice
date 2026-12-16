"""Validate sealed saved-score arithmetic without raw text, weights or inference."""
from pathlib import Path
import hashlib,json,math,statistics
R=Path(__file__).resolve().parent
seal=json.loads((R/'SCIENCE_SEAL.json').read_text())
for name,digest in seal['files'].items():
    assert hashlib.sha256((R/name).read_bytes()).hexdigest()==digest,name
raw=json.loads((R/'results/first-scores.json').read_text())
a=json.loads((R/'results/first-analysis.json').read_text())
assert raw['complete'] and a['complete'] and raw['unique_calls']==len(raw['scores'])==9984
assert len(raw['rows'])==len(a['rows'])==1000
assert len({x['id'] for x in a['rows']})==1000
for score in raw['scores'].values():
    assert math.isfinite(score['logp']) and score['logp']<=0 and score['tokens']>0
for row,out in zip(raw['rows'],a['rows']):
    assert row['id']==out['id'] and row['split']==out['split'] and out['label'] in (0,1)
    for direction in ('forward','reverse'):
        values={k:[] for k in ('lm','avg','pmi','dcpmi','unconditional')}
        for opt in row['options']:
            c=raw['scores'][opt[direction]];u=raw['scores'][opt[direction+'_unconditional']];d=raw['scores'][opt[direction+'_domain']]
            values['lm'].append(c['logp']);values['avg'].append(c['logp']/c['tokens'])
            values['pmi'].append(c['logp']-u['logp']);values['dcpmi'].append(c['logp']-d['logp']);values['unconditional'].append(d['logp'])
        for key,v in values.items():
            assert v==out[direction][key]
            assert (0 if v[0]>=v[1] else 1)==out[direction+'_prediction'][key]
    assert out['correct']==(out['forward_prediction']['dcpmi']==out['label'])
    assert out['agree']==(out['forward_prediction']['dcpmi']==out['reverse_prediction']['lm'])
    assert len({out['reverse_prediction'][key] for key in ('lm','avg','pmi','dcpmi')})==1

def f(row):return row['forward']['dcpmi'][0]-row['forward']['dcpmi'][1]
def r(row):return row['reverse']['lm'][0]-row['reverse']['lm'][1]
dev=[x for x in a['rows'] if x['split']=='dev']
sf=statistics.median(abs(f(x)) for x in dev) or 1.0
sr=statistics.median(abs(r(x)) for x in dev) or 1.0
assert a['unlabeled_dev_scales']=={'forward':sf,'reverse':sr}
points=0
for split in ('dev','test'):
    rows=[x for x in a['rows'] if x['split']==split];assert len(rows)==500
    for direction in ('forward','reverse'):
        for method in rows[0][direction]:
            assert sum(x[direction+'_prediction'][method]==x['label'] for x in rows)==a['full_correct_counts'][split][direction][method]
    for selector in ('reciprocal','forward_margin','reverse_margin','forward_lm_margin'):
        if selector=='reciprocal':key=lambda x:(not x['agree'],-min(abs(f(x))/sf,abs(r(x))/sr),x['id'])
        elif selector=='forward_margin':key=lambda x:(-abs(f(x)),x['id'])
        elif selector=='reverse_margin':key=lambda x:(-abs(r(x)),x['id'])
        else:key=lambda x:(-abs(x['forward']['lm'][0]-x['forward']['lm'][1]),x['id'])
        order=sorted(rows,key=key)
        assert [x['id'] for x in order[:250]]==a['accepted_at50'][split][selector]
        for i,n in enumerate(range(50,501,50)):
            saved=a['curves'][split][selector][i];correct=sum(x['correct'] for x in order[:n])
            assert saved=={'coverage':n//5,'accepted':n,'correct':correct,'precision':correct/n};points+=1
    completion=json.loads((R/'results/registered-descriptive-completion.json').read_text())['splits'][split]
    order=sorted(rows,key=lambda x:(-abs(r(x)),x['id']))
    for i,n in enumerate(range(50,501,50)):
        correct=sum(x['reverse_prediction']['lm']==x['label'] for x in order[:n]);assert completion['reverse_predicting_margin_queue'][i]['correct']==correct
    for relation in ('cause','effect'):
        subset=[x for x in rows if x['relation']==relation];v=completion['relations'][relation]
        assert v=={'count':len(subset),'forward_dcpmi_errors':sum(not x['correct'] for x in subset),'reverse_lm_errors':sum(x['reverse_prediction']['lm']!=x['label'] for x in subset),'disagreements':sum(not x['agree'] for x in subset)}
assert a['primary']['precision_difference']==a['curves']['test']['reciprocal'][4]['precision']-a['curves']['test']['forward_margin'][4]['precision']
print(f'Passed {len(seal["files"])} scientific seals,1000score/prediction rows,{points}queuepoints and registered descriptive completion.')
print('Scope: saved public score arithmetic. Raw-token/model inference and dataset-mirror correspondence are not independently rechecked in this release.')
