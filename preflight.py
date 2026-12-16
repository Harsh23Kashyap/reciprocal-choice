"""Input, source transformation and dummy-only numerical checks before freezing."""
from pathlib import Path
import ast,hashlib,json,math,xml.etree.ElementTree as ET
import torch
import torch.nn.functional as F
from prepare import examples
from model_scores import load,encode,score_batch,MODEL
R=Path(__file__).resolve().parent
rows=examples();tree=ast.parse((R/'upstream/data_loaders.py').read_text())
selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('load_examples_copa','load_examples_copa_rev')]
assert len(selected)==2
scope={'ET':ET};exec(compile(ast.Module(body=selected,type_ignores=[]),'pinned-copa-loader-fixture','exec'),scope)
for split in ('dev','test'):
    path=str(R/f'sources/copa-mirror/datasets/copa-{split}.xml')
    originals={'forward':scope['load_examples_copa'](path),'reverse':scope['load_examples_copa_rev'](path)}
    own=[x for x in rows if x['split']==split]
    for direction,reference in originals.items():
        for x,y in zip(own,reference):
            assert x['label']==y['label']
            for a,b in zip(x['options'],y['options']):
                assert a[direction]==[b['premise'],b['hypothesis']]
                assert a[direction+'_domain']==[b['uncond_premise'],b['uncond_hypothesis']]
tok,model=load();queries={};max_tokens=0
for row in rows:
    for option in row['options']:
        for name,(s,t) in option.items():
            a,b=encode(tok,s,t);max_tokens=max(max_tokens,len(a)+len(b));queries[json.dumps([a,b])]=True
# Fixed vocabulary IDs, not benchmark text. This is the only inference before freeze.
pairs=[([100,200,300],[400,500]),([600],[700,800,900]),([100,200,300],[400,500])]
batch=score_batch(model,pairs);solo=score_batch(model,[pairs[0]])[0]
assert abs(batch[0]['logp']-solo['logp'])<1e-4
assert batch[0]==batch[2]
with torch.inference_mode():
    s,t=pairs[0];z=model(torch.tensor([s+t]),use_cache=False).logits[0]
    manual=[]
    for pos,token in enumerate(t,start=len(s)-1):
        values=z[pos].double().tolist();m=max(values)
        manual.append(values[token]-m-math.log(math.fsum(math.exp(v-m) for v in values)))
assert max(abs(a-b) for a,b in zip(manual,solo['token_logp']))<1e-10
# Confirm original shifted-label float32 CE agrees to the declared tolerance.
labels=torch.tensor([s+t]);labels[:,:len(s)]=-100
ce=F.cross_entropy(z[:-1],labels[0,1:],reduction='sum').item()
assert abs(ce+solo['logp'])<1e-4
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in MODEL.iterdir() if p.name in ('model.safetensors','config.json','tokenizer.json','tokenizer_config.json','vocab.json','merges.txt')}
report={'passed':True,'source_transform_rows':1000,'directions':2,'dummy_only_inference':True,'unique_token_queries':len(queries),'maximum_sequence_tokens':max_tokens,'dummy_batched_solo_difference':abs(batch[0]['logp']-solo['logp']),'dummy_manual_max_difference':max(abs(a-b) for a,b in zip(manual,solo['token_logp'])),'original_float32_ce_difference':abs(ce+solo['logp']),'model_snapshot':MODEL.name,'model_files':hashes,'no_benchmark_scores_before_freeze':True}
(R/'PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
