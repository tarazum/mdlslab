"""Offline, same-checkpoint KV round trip on synthetic facts; not network or agent autonomy."""
import argparse
import json
import os
from pathlib import Path
import time

REVISION="12fd25f77366fa6b3b4b768ec3050bf629380bac"
MODEL="HuggingFaceTB/SmolLM2-135M-Instruct"
MAX_BYTES=16*1024**2
MAX_TOKENS=256
WORDS=[("red","blue"),("green","white"),("black","yellow"),
       ("apple","pear"),("iron","gold"),("north","south"),
       ("stone","wood"),("tea","milk"),("cat","dog"),
       ("square","circle"),("day","night"),("summer","winter")]


def cases(fixture='mcq'):
    out=[]
    for i,(a,b) in enumerate(WORDS):
        if i%2:
            a,b=b,a
        q=f"\nWhat is stored in box Ruby?\nA. {a}\nB. {b}\nAnswer:"
        for j,(x,y) in enumerate(((a,b),(b,a))):
            facts=[f"Box Ruby contains {x}.",f"Box Jade contains {y}."]
            if i%2:
                facts.reverse()
            prefix="Inventory log. Answer from the inventory only.\n"+"\n".join(facts)
            options=("A","B")
            if fixture=="copy":
                prefix=f"Box Ruby contains {x}."
                q="\nBox Ruby contains"
                options=(a,b)
            out.append(dict(id=f"{2*i+j:02d}", prefix=prefix, query=q, answer="AB"[j],options=options))
    return out


def check_header(h, case):
    if h is None or (h.get("kind"),h.get("revision"),h.get("case"))!=("kv-v0",REVISION,case):
        raise ValueError("wrong kind, model revision or example")
    try:
        n=int(h["n"])
    except (KeyError,ValueError,TypeError) as e:
        raise ValueError("invalid length") from e
    if not 1<=n<=MAX_TOKENS:
        raise ValueError("cache length out of range")
    return n


def bench(args):
    import torch
    import transformers
    import safetensors
    from safetensors import safe_open
    from safetensors.torch import save_file
    from transformers import AutoTokenizer, AutoModelForCausalLM, DynamicCache
    torch.set_num_threads(2)
    torch.manual_seed(0)
    start=time.perf_counter()
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,
        trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation="eager").eval()
    load_s=time.perf_counter()-start
    def tok(s):
        return tokenizer(s,add_special_tokens=False,return_tensors="pt")["input_ids"]
    n_layers=model.config.num_hidden_layers
    n_heads=model.config.num_key_value_heads
    head_dim=model.config.hidden_size//model.config.num_attention_heads
    args.work.mkdir(parents=True,exist_ok=True)
    packets=args.work/"packets"
    if args.stage=="send":
        packets.mkdir(exist_ok=True)
    rows=[]
    # Receive arms share only questions, answer labels for scoring and the transport files.
    for c in cases(args.fixture):
        candidate=[tok(" "+word) for word in c["options"]]
        if any(z.numel()!=1 for z in candidate):
            raise ValueError("answer options are not single tokens")
        choices=[z.item() for z in candidate]
        cid=c["id"]
        a=int(cid)
        q=tok(c["query"])
        sent_id=f"{a^1:02d}" if args.stage=="swap" else cid
        packet=packets/f"{sent_id}.safetensors"
        txt=packets/f"{cid}.txt"
        start=time.perf_counter()
        with torch.inference_mode():
            if args.stage=="send":
                p=tok(c["prefix"])
                o=model(input_ids=p,use_cache=True,logits_to_keep=1)
                computed=time.perf_counter()
                tensors={}
                for k,layer in enumerate(o.past_key_values.layers):
                    for name in ("keys","values"):
                        tensors[f"{k}.{name}"]=getattr(layer,name).detach().contiguous()
                if len(tensors)!=2*n_layers:
                    raise ValueError("wrong number of cache tensors")
                save_file(tensors,packet,metadata={"revision":REVISION,"kind":"kv-v0","case":cid,"n":str(p.numel())})
                pack_s=time.perf_counter()-computed
                txt.write_text(c["prefix"],encoding="utf-8")
                rows.append(dict(id=cid,prefix_tokens=p.numel(),text_bytes=txt.stat().st_size,
                                 cache_bytes=packet.stat().st_size,prefill_s=computed-start,pack_s=pack_s))
                continue
            if args.stage in {"cache","swap"}:
                if packet.stat().st_size>MAX_BYTES:
                    raise ValueError("oversized cache")
                kv=[]
                with safe_open(packet,framework="pt",device="cpu") as fd:
                    n=check_header(fd.metadata(),sent_id)
                    expected={f"{k}.{name}" for k in range(n_layers) for name in ("keys","values")}
                    if set(fd.keys())!=expected:
                        raise ValueError("wrong layers")
                    for k in range(n_layers):
                        pair=[]
                        for name in ("keys","values"):
                            key=f"{k}.{name}"
                            sl=fd.get_slice(key)
                            if sl.get_shape()!=[1,n_heads,n,head_dim] or sl.get_dtype()!="F32":
                                raise ValueError("incompatible tensor metadata")
                            pair.append(fd.get_tensor(key))
                        kv.append(tuple(pair))
                cache=DynamicCache(kv,config=model.config)
                if cache.get_seq_length()!=n:
                    raise ValueError("cache reconstruction mismatch")
                ready=time.perf_counter()
                logits=model(input_ids=q,past_key_values=cache,use_cache=True,logits_to_keep=1).logits[0,-1]
            else:
                full=q
                if args.stage=="text":
                    p=tok(txt.read_text(encoding="utf-8"))
                    full=torch.cat([p,q],dim=1)
                ready=time.perf_counter()
                logits=model(input_ids=full,use_cache=True,logits_to_keep=1).logits[0,-1]
            finish=time.perf_counter()
            # Keep full next-token vectors only in the local test workspace for the numerical check.
            if args.stage in {"text","cache"}:
                save_file({"logits":logits.detach().contiguous()},args.work/f"{args.stage}-{cid}.safetensors")
            values=logits[choices]
            if not torch.isfinite(logits).all():
                raise ValueError("nonfinite logits")
            choice="AB"[values.argmax().item()]
            rows.append(dict(id=cid,answer=c["answer"],choice=choice,correct=choice==c["answer"],
                             read_s=ready-start,forward_s=finish-ready))
    output=dict(stage=args.stage,fixture=args.fixture,model=MODEL,revision=REVISION,torch=torch.__version__,
                transformers=transformers.__version__,safetensors=safetensors.__version__,
                model_load_s=load_s,rows=rows)
    tmp=args.work/(args.stage+".tmp")
    tmp.write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")
    tmp.replace(args.work/(args.stage+".json"))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["send","text","cache","swap","empty"])
    p.add_argument("--fixture",choices=["mcq","copy"],default="mcq")
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--work",type=Path,required=True)
    bench(p.parse_args())
