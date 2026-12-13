"""Synthetic same-checkpoint transfer accounting; not a LatentMAS replication."""
import argparse
import json
import random
from pathlib import Path
from statistics import median
from time import perf_counter

def estimate(full,prefill,reuse,encode,decode,received,text_bytes,kv_bytes):
    if not full or not len(full)==len(reuse)==len(received):
        raise ValueError("mismatched query counts")
    out={"text_cold_ms":1000*sum(full),"text_reuse_ms":1000*(prefill+sum(reuse)),
         "kv_cold_ms":1000*(prefill+encode+decode+sum(received)),
         "kv_warm_ms":1000*(encode+decode+sum(received))}
    for name,ms in list(out.items()):
        for label,mbit in (("100mbit",100),("1gbit",1000),("10gbit",10000)):
            payload=kv_bytes if name.startswith("kv_") else text_bytes
            copies=len(full) if name=="text_cold_ms" else 1
            out[f"{name[:-3]}_{label}_ms"]=ms+8*payload*copies/(mbit*1000)
    return out

def benchmark(model_path):
    import torch, transformers, safetensors
    from safetensors.torch import save,load
    from transformers import AutoTokenizer,AutoModelForCausalLM,DynamicCache
    torch.set_num_threads(2)
    torch.manual_seed(0)
    rng=random.Random(42)
    tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,
      trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation="eager").eval()
    def tok(s):
        return tokenizer(s,return_tensors="pt",add_special_tokens=False).input_ids
    def timed(fn):
        start=perf_counter()
        y=fn()
        return y,perf_counter()-start
    def prefix(p):
        out=model(input_ids=p,use_cache=True,logits_to_keep=1)
        return [(layer.keys,layer.values) for layer in out.past_key_values.layers]
    def query(q,pairs):
        context=DynamicCache(pairs,config=model.config)
        return model(input_ids=q,past_key_values=context,use_cache=True,logits_to_keep=1).logits
    def full(p,q):
        return model(input_ids=torch.cat((p,q),dim=1),use_cache=True,logits_to_keep=1).logits
    def payload(pairs):
        return save({f"{i}.{j}":v.contiguous() for i,pair in enumerate(pairs) for j,v in enumerate(pair)})
    def accept(raw,n):
        tensors=load(raw)
        return [(tensors[f"{i}.0"],tensors[f"{i}.1"]) for i in range(n)]
    queries=[tok(q) for q in ("\nRuby contains","\nThe object stored in Jade is","\nWhich object is in Ruby?\nAnswer:",
                              "\nWhich object is in Jade?\nAnswer:")]
    rows=[]
    def check(a,b):
        if not torch.isfinite(a).all() or not torch.isfinite(b).all():
            raise ValueError("nonfinite logits")
        return (a-b).abs().max().item()
    with torch.inference_mode():
        full(tok("Crate Ruby contains wood."),queries[0])
        for rep in range(5):
            sizes=[6,30,60]
            rng.shuffle(sizes)
            for n in sizes:
                note="An inventory log.\n"+"".join(f"Case {100+rep*n+i} is empty.\n" for i in range(n))
                note+="Crate Ruby contains wood.\nCrate Jade contains iron."
                p=tok(note)
                results={}
                order=["text_cold","text_reuse","kv"]
                rng.shuffle(order)
                for arm in order:
                    if arm=="text_cold":
                        results[arm]=[timed(lambda:full(p,q)) for q in queries]
                    elif arm=="text_reuse":
                        pairs,tx_prefill=timed(lambda:prefix(p))
                        results[arm]=[timed(lambda:query(q,pairs)) for q in queries]
                    else:
                        pair2,kv_prefill=timed(lambda:prefix(p))
                        raw,encode=timed(lambda:payload(pair2))
                        received,decode=timed(lambda:accept(raw,len(pair2)))
                        results[arm]=[timed(lambda:query(q,received)) for q in queries]
                outA,tA=zip(*results["text_cold"])
                outB,tB=zip(*results["text_reuse"])
                outC,tC=zip(*results["kv"])
                max_delta=max(max(check(a,b),check(a,c)) for a,b,c in zip(outA,outB,outC))
                agreement=all(a.argmax()==b.argmax()==c.argmax() for a,b,c in zip(outA,outB,outC))
                if not agreement or max_delta>1e-3:
                    raise ValueError(f"counterfactual invalid: {max_delta=}, {agreement=}")
                # Text reuse and KV pay independently measured prefill, rather than assuming identical durations.
                metrics={}
                for k in (1,4):
                    costs=estimate(tA[:k],kv_prefill,tB[:k],encode,decode,tC[:k],len(note.encode()),len(raw))
                    for key in list(costs):
                        if key.startswith("text_reuse_"):
                            costs[key]+=1000*(tx_prefill-kv_prefill)
                    metrics[str(k)]=costs
                rows.append(dict(filler_lines=n,rep=rep,prefix_tokens=p.numel(),bytes_text=len(note.encode()),
                  bytes_kv=len(raw),tx_prefill_ms=1000*tx_prefill,kv_prefill_ms=1000*kv_prefill,
                  pack_ms=1000*encode,load_ms=1000*decode,max_logit_delta=max_delta,agreement=agreement,metrics=metrics))
                print(f"trial {rep} n={n} prefix={p.numel()} parity={agreement}",flush=True)
    aggregate={}
    for n in sorted({r["filler_lines"] for r in rows}):
        a=[r for r in rows if r["filler_lines"]==n]
        aggregate[str(n)]={f:median(x[f] for x in a) for f in ("prefix_tokens","bytes_text","bytes_kv","tx_prefill_ms",
                                                              "kv_prefill_ms","pack_ms","load_ms")}
        aggregate[str(n)]["metrics"]={k:{f:median(row["metrics"][k][f] for row in a)
                                         for f in a[0]["metrics"][k]} for k in ("1","4")}
    return dict(runtime={"torch":torch.__version__,"transformers":transformers.__version__,
                         "safetensors":safetensors.__version__},summary=aggregate,rows=rows)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.write_text(json.dumps(benchmark(a.model),indent=2,allow_nan=False)+"\n")
