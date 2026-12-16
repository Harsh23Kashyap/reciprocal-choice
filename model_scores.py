"""CPU-only teacher-forced scoring; no reference labels enter this module."""
from pathlib import Path
import hashlib, json, os
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
MODEL = Path.home()/'.cache/huggingface/hub/models--openai-community--gpt2/snapshots/607a30d783dfa663caf39e06633721c8d4cfcd7e'

def load():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL, local_files_only=True,
        torch_dtype=torch.float32, attn_implementation='eager').to('cpu').eval()
    return tokenizer, model

def encode(tokenizer, source, target):
    s = tokenizer.encode(source, add_special_tokens=False)
    t = tokenizer.encode(target, add_special_tokens=False)
    assert s and t and len(s)+len(t) <= 1024
    return s, t

def key(source, target):
    return hashlib.sha256(json.dumps([source,target],separators=(',',':')).encode()).hexdigest()

def score_batch(model, pairs):
    size = max(len(s)+len(t) for s,t in pairs)
    ids = torch.zeros((len(pairs),size), dtype=torch.long)
    mask = torch.zeros_like(ids)
    for i,(s,t) in enumerate(pairs):
        ids[i,:len(s)+len(t)] = torch.tensor(s+t)
        mask[i,:len(s)+len(t)] = 1
    with torch.inference_mode():
        logits = model(input_ids=ids, attention_mask=mask, use_cache=False).logits
        # float64 aggregation of float32 model logits; original implementation used float32 CE.
        out=[]
        for i,(s,t) in enumerate(pairs):
            selected=logits[i,len(s)-1:len(s)+len(t)-1].double()
            tok=torch.tensor(t)[:,None]
            logs=(selected.gather(1,tok).squeeze(1)-torch.logsumexp(selected,dim=1)).tolist()
            out.append({'token_logp':logs,'logp':sum(logs),'tokens':len(t)})
    return out
