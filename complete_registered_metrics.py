"""Complete registered descriptive endpoints omitted by the frozen analyzer.

Added after the primary result was known. The original analysis is untouched.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parent
a=json.loads((R/'results/first-analysis.json').read_text())
result={'provenance':'Added after primary known to complete registered separate reverse-predicting queue and relation-specific endpoints; no scoring/ranking or first analysis changed.','splits':{}}
for split in ['dev','test']:
 rows=[x for x in a['rows'] if x['split']==split]
 order=sorted(rows,key=lambda x:(-abs(x['reverse']['lm'][0]-x['reverse']['lm'][1]),x['id']))
 result['splits'][split]={'reverse_predicting_margin_queue':[],'relations':{}}
 for coverage in range(10,101,10):
  n=coverage*5;c=sum(x['reverse_prediction']['lm']==x['label'] for x in order[:n])
  result['splits'][split]['reverse_predicting_margin_queue'].append({'coverage':coverage,'accepted':n,'correct':c,'precision':c/n})
 for relation in ['cause','effect']:
  subset=[x for x in rows if x['relation']==relation]
  result['splits'][split]['relations'][relation]={'count':len(subset),'forward_dcpmi_errors':sum(not x['correct'] for x in subset),'reverse_lm_errors':sum(x['reverse_prediction']['lm']!=x['label'] for x in subset),'disagreements':sum(not x['agree'] for x in subset)}
with (R/'results/registered-descriptive-completion.json').open('x') as f:f.write(json.dumps(result,indent=2)+'\n')
print('Registered descriptive endpoints completed separately; first outputs retained')
