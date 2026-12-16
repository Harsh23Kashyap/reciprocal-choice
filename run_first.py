"""One frozen inference pass. Refuses to overwrite any scientific call log."""
from pathlib import Path
import json, hashlib, time, traceback
from model_scores import load, encode, key, score_batch
R=Path(__file__).resolve().parent

def main():
    results=R/'results';results.mkdir(exist_ok=True)
    log=results/'first-calls-private.jsonl';out=results/'first-scores.json'
    assert not log.exists() and not out.exists(), 'First-run output already exists; no automatic rerun'
    frozen=json.loads((R/'FREEZE.json').read_text())
    for path,digest in frozen['files'].items():
        assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest,path
    rows=json.loads((R/'data/prepared-private.json').read_text())
    tokenizer,model=load();queries={};mapping=[]
    for row in rows:
        maprow={'id':row['id'],'split':row['split'],'relation':row['relation'],'options':[]}
        for option in row['options']:
            m={}
            for name,(source,target) in option.items():
                s,t=encode(tokenizer,source,target);k=key(s,t)
                queries.setdefault(k,(s,t));m[name]=k
            maprow['options'].append(m)
        mapping.append(maprow)
    todo=list(queries.items());start=time.time();saved={}
    print(f'Frozen inference: {len(rows)}rows/{len(todo)}unique token-pairs on CPU',flush=True)
    with log.open('x') as f:
        for begin in range(0,len(todo),4):
            batch=todo[begin:begin+4];scores=score_batch(model,[v for k,v in batch])
            for (k,(s,t)),score in zip(batch,scores):
                f.write(json.dumps({'key':k,'source_tokens':s,'target_tokens':t,**score},separators=(',',':'))+'\n')
                saved[k]={k2:v for k2,v in score.items() if k2!='token_logp'}
            f.flush()
            if begin%200==0:print(f'Calls {min(begin+4,len(todo))}/{len(todo)},elapsed{time.time()-start:.1f}s',flush=True)
    out.write_text(json.dumps({'complete':True,'rows':mapping,'scores':saved,
        'unique_calls':len(todo),'elapsed_seconds':time.time()-start,
        'precision':'CPUfloat32model, float64 logsumexp/sum','runtime':'batch4/2threads/eager/no generation'},separators=(',',':'))+'\n')
    print('Terminal complete; no label analysis performed by runner',flush=True)
if __name__=='__main__':
    try:main()
    except Exception:
        (R/'results').mkdir(exist_ok=True)
        p=R/'results/first-error.txt'
        with p.open('x') as f:f.write(traceback.format_exc())
        raise
