"""Frozen synthetic two-link benchmark with local transport and recurrence probes."""
import argparse
import hashlib
import json
from pathlib import Path
import random
from statistics import median
from time import perf_counter

GATE=26
STEPS=4
OPTS=("red","blue","green","white","black","yellow","pink","brown","orange","purple","gray","silver")
NAMES=("Rook","Lark","Kite","Swan","Wren","Dove","Jay","Ibis","Heron","Crane","Finch","Tern","Gull","Swift","Owl","Raven")
INSTRUCTION=("Follow exactly two links: find the badge assigned to the beacon; then find the color of that badge. "
             "Example: beacon Moon maps to badge R; badge R maps to cyan; therefore Moon maps to cyan. "
             "Choose one offered color. Output the color, not its letter.")
def build():
    rng=random.Random(736802)
    out=[]
    for i in range(16):
        opts=sorted(rng.sample(OPTS,2))
        beacons=[NAMES[i],NAMES[(i+7)%len(NAMES)]]
        badges=rng.sample(list("KLMNPQSTVW"),2)
        table=[(b,c) for b,c in zip(badges,opts)]
        rng.shuffle(table)
        pos=rng.randrange(2)
        lead=rng.randrange(2)
        reverse=rng.choice((False,True))
        for j in range(2):
            left=(lead+j)%2
            links=[(beacons[pos],badges[left]),(beacons[1-pos],badges[1-left])]
            if reverse:
                links.reverse()
            out.append(dict(id=f"{2*i+j:02d}",pair=i,opts=opts,target=beacons[pos],
                            links=links,colors=table,answer=opts[left]))
    return out

def prompt(row,kind):
    l,c=row["links"],row["colors"]
    if kind=="empty":
        evidence="No evidence provided."
    elif kind=="table":
        evidence="Beacon | Badge\n"+"\n".join(" | ".join(p) for p in l)+"\nBadge | Color\n"+"\n".join(" | ".join(p) for p in c)
    elif kind=="prose":
        evidence=" ".join([f"Beacon {a} maps to badge {b}." for a,b in l]+[f"Badge {a} is {b}." for a,b in c])
    else:
        raise ValueError(kind)
    return evidence+f"\nQuestion: What color is associated with beacon {row['target']}? Choose {row['opts'][0]} or {row['opts'][1]}."

def score_rows(fixture, rows):
    truth={x["id"]:x["answer"] for x in fixture}
    groups={}
    for r in rows:
        g=groups.setdefault(r["arm"],{})
        if r["id"] not in truth or r["id"] in g:
            raise ValueError("unknown or duplicate case")
        g[r["id"]]=r
    if not groups or any(set(v)!=set(truth) for v in groups.values()):
        raise ValueError("missing cases")
    return {a:dict(correct=sum(rs[c]["prediction"]==y for c,y in truth.items()),
                   ms_median=median(r["ms"] for r in rs.values())) for a,rs in groups.items()}

def benchmark(args):
    import torch, transformers, safetensors
    from safetensors.torch import save,load
    from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache
    torch.set_num_threads(2)
    torch.manual_seed(0)
    model=AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,trust_remote_code=False,
      dtype=torch.float32,attn_implementation="eager",use_safetensors=True).eval()
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    def tok(s):
        return tokenizer(s,return_tensors="pt",add_special_tokens=False).input_ids
    def chat(row,kind):
        extra = {"enable_thinking": False} if model.config.model_type == "qwen3" else {}
        return tokenizer.apply_chat_template([dict(role="system",content=INSTRUCTION),
          dict(role="user",content=prompt(row,kind))],tokenize=False,add_generation_prompt=True,**extra)
    def allowed(row):
        ids=[tok(" "+c) for c in row["opts"]]
        if any(t.numel()!=1 for t in ids):
            raise ValueError("answer option not one token")
        return [t.item() for t in ids]
    def run(ids,cache=None,hidden=False):
        kw=dict(use_cache=True,logits_to_keep=1,output_hidden_states=hidden)
        if cache is not None:
            kw["past_key_values"]=cache
        return model(input_ids=ids,**kw)
    def state(z):
        return [(x.keys,x.values) for x in z.past_key_values.layers]
    def restore(kv):
        return DynamicCache(kv,config=model.config)
    final=tok("\nFinal color:")
    scratch=tok("Working:")
    fixture=build()
    case_ids={r["id"]:r for r in fixture}
    fingerprint=hashlib.sha256(json.dumps(fixture,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    results=[]
    rng=random.Random(66012)
    embedding_rms=model.get_input_embeddings().weight.detach().float().square().mean().sqrt().item()
    def add(row, arm, logits, start, size=None, reference=None):
        ms=(perf_counter()-start)*1000
        if not torch.isfinite(logits).all():
            raise ValueError("non-finite scores")
        local=logits[0,-1,allowed(row)]
        obj=dict(id=row["id"],arm=arm,prediction=row["opts"][local.argmax().item()],ms=ms)
        if size is not None:
            obj["packet_bytes"]=size
        if reference is not None:
            obj["max_label_delta"]=(local-reference).abs().max().item()
        results.append(obj)
    with torch.inference_mode():
        run(tok("A one-token warmup"))
        for row in fixture:
            if args.stage=="gate":
                kinds=["table","prose","empty"]
                rng.shuffle(kinds)
                for kind in kinds:
                    p=tok(chat(row,kind))
                    start=perf_counter()
                    add(row,kind,run(torch.cat([p,final],dim=1)).logits,start)
            elif args.stage=="transfer":
                rendered=chat(row,"table")
                pre,suffix=rendered.split("\nQuestion:",1)
                t=tok("\nQuestion:"+suffix)
                prefix=tok(pre)
                tail=torch.cat([t,final],dim=1)
                if not torch.equal(torch.cat([prefix,t],dim=1),tok(rendered)):
                    raise ValueError("token boundary changes text baseline")
                start=perf_counter()
                text=run(torch.cat([prefix,tail],dim=1)).logits
                add(row,"text",text,start)
                for arm in ("kv","swap"):
                    if arm=="kv":
                        source=prefix
                    else:
                        swaprow=case_ids[f"{int(row['id'])^1:02d}"]
                        source=tok(chat(swaprow,"table").split("\nQuestion:",1)[0])
                    start=perf_counter()
                    pairs=state(run(source))
                    data=save({f"{i}.{j}":v.contiguous() for i,pr in enumerate(pairs) for j,v in enumerate(pr)})
                    if source.numel()>256 or len(data)>64*1024**2:
                        raise ValueError("cache size")
                    raw=load(data)
                    carried=[(raw[f"{i}.0"],raw[f"{i}.1"]) for i in range(len(pairs))]
                    for candidate,original in zip(carried,pairs):
                        if any(a.shape!=b.shape or a.dtype!=torch.float32 for a,b in zip(candidate,original)):
                            raise ValueError("cache metadata")
                    scored=run(tail,restore(carried)).logits
                    add(row,arm,scored,start,size=len(data),reference=text[0,-1,allowed(row)] if arm=="kv" else None)
            elif args.stage=="steps":
                p=tok(chat(row,"table"))
                kinds=["direct0","marker0","text4","latent4","zero4"]
                rng.shuffle(kinds)
                for arm in kinds:
                    start=perf_counter()
                    if arm=="direct0":
                        add(row,arm,run(torch.cat([p,final],dim=1)).logits,start)
                        continue
                    out=run(torch.cat([p,scratch],dim=1),hidden=arm in ("latent4","zero4"))
                    if arm=="text4":
                        for _ in range(STEPS):
                            logits=out.logits[0,-1].clone()
                            logits[tokenizer.all_special_ids]=-float("inf")
                            out=run(logits.argmax().view(1,1),out.past_key_values)
                    if arm in ("latent4","zero4"):
                        for _ in range(STEPS):
                            h=out.hidden_states[-1][:,-1:,:]
                            z=(h/h.square().mean().sqrt().clamp_min(1e-8))*embedding_rms if arm=="latent4" else torch.zeros_like(h)
                            out=model(inputs_embeds=z,past_key_values=out.past_key_values,use_cache=True,
                                      output_hidden_states=True,logits_to_keep=1)
                    add(row,arm,run(final,out.past_key_values).logits,start)
            if int(row["id"])%8==7:
                print(f"{args.stage}: {int(row['id'])+1}/{len(fixture)}",flush=True)
    result=dict(stage=args.stage,model=args.revision,fixture_sha256=fingerprint,n=len(fixture),gate=GATE,
        versions=dict(torch=torch.__version__,transformers=transformers.__version__,safetensors=safetensors.__version__),
        summary=score_rows(fixture,results),rows=results)
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result["summary"],indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("gate","transfer","steps"))
    p.add_argument("--model",required=True)
    p.add_argument("--revision",required=True)
    p.add_argument("--out",type=Path,required=True)
    benchmark(p.parse_args())
