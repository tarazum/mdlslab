"""Three offline roles. Only the terminal scorer reads the answer key."""
import argparse
import json
from pathlib import Path
import statistics as st
import time

WRITER_REV = "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
BRIDGE_REV = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
SLOTS = (("red","blue"),("green","white"),("black","yellow"),
         ("pink","brown"),("orange","purple"),("gray","silver"),
         ("white","red"),("yellow","blue"),("brown","green"),
         ("purple","black"),("silver","pink"),("orange","gray"))
MAX_TOKENS=256
MAX_BYTES=16*1024**2
DEMO = """Read the inventory. Answer with a single color.
Crate Sun contains tan.
Crate Sky contains violet.
The star points to Crate Sun.
Q: What color is in Crate Sky?
A: violet
Q: What color is in the crate the star points to?
A: tan

New inventory:
"""

def make_note(i, x, y):
    if x==y or {x,y}!=set(SLOTS[i]):
        raise ValueError("invalid pair")
    facts=[f"Crate Ruby contains {x}.",f"Crate Jade contains {y}."]
    if i%2:
        facts.reverse()
    mark="Jade" if i%2 else "Ruby"
    return "\n".join(facts+[f"The moon points to Crate {mark}."])

def queries(i):
    mark="Ruby" if i%2 else "Jade"
    return (f"\nQ: What color is in Crate {mark}?\nA:",
            "\nQ: What color is in the crate the moon points to?\nA:")

def allowed_packet_dir(path):
    if not path.is_dir() or any(p.suffix!=".safetensors" or p.is_symlink() or not p.is_file() for p in path.iterdir()):
        raise ValueError("expected an isolated packet-only directory")

def write_json(path,x):
    path.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def run(args):
    import torch
    from safetensors import safe_open
    from safetensors.torch import save_file
    from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache
    torch.set_num_threads(2)
    torch.manual_seed(0)
    model=AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,
      trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation="eager").eval()
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    def tok(s):
        return tokenizer(s,return_tensors="pt",add_special_tokens=False).input_ids
    def candidates(i):
        z=[tok(" "+w) for w in SLOTS[i]]
        if any(x.numel()!=1 for x in z):
            raise ValueError("not a single-token label")
        return [x.item() for x in z]
    rows=[]
    if args.stage in ("latent","swap"):
        allowed_packet_dir(args.packets)
        if args.text is not None:
            raise ValueError("text forbidden in the latent process invocation")
    n_layers=model.config.num_hidden_layers
    dims=(model.config.num_key_value_heads,model.config.hidden_size//model.config.num_attention_heads)
    with torch.inference_mode():
        for i in range(len(SLOTS)):
            ids=candidates(i)
            if args.stage=="write":
                # Constrained generation: one model chooses the original order.
                stem="Write a simple inventory note. Crate Ruby contains"
                start=time.perf_counter()
                scores=model(input_ids=tok(stem),logits_to_keep=1).logits[0,-1,ids]
                x,y=sorted(zip(scores.tolist(),SLOTS[i]),reverse=True)
                pair=[x[1],y[1]]
                dt=time.perf_counter()-start
                for j in range(2):
                    vals=pair if j==0 else pair[::-1]
                    cid=f"{2*i+j:02d}"
                    (args.text/f"{cid}.txt").write_text(make_note(i,*vals),encoding="utf-8")
                    rows.append(dict(id=cid,answers=[vals[1-i%2],vals[i%2]],writer_s=dt if j==0 else 0))
                continue
            for j in range(2):
                cid=f"{2*i+j:02d}"
                if args.stage in ("encode","text"):
                    note=(args.text/f"{cid}.txt").read_text(encoding="utf-8")
                    prefix=tok(DEMO+note)
                if args.stage=="encode":
                    start=time.perf_counter()
                    kv=model(input_ids=prefix,use_cache=True,logits_to_keep=1).past_key_values
                    encode_s=time.perf_counter()-start
                    p=args.packets/f"{cid}.safetensors"
                    tensors={f"{k}.{name}":getattr(layer,name).detach().contiguous()
                             for k,layer in enumerate(kv.layers) for name in ("keys","values")}
                    save_file(tensors,p,metadata=dict(kind="kv-v0",rev=BRIDGE_REV,id=cid,n=str(prefix.numel())))
                    rows.append(dict(id=cid,text_bytes=len(note.encode()),cache_bytes=p.stat().st_size,
                                     prefill_s=encode_s,pack_s=time.perf_counter()-start-encode_s))
                    continue
                for k,q in enumerate(queries(i)):
                    q_ids=tok(q)
                    cache=None
                    start=time.perf_counter()
                    if args.stage=="text":
                        q_ids=torch.cat([prefix,q_ids],dim=1)
                    if args.stage in ("latent","swap"):
                        pid=cid if args.stage=="latent" else f"{int(cid)^1:02d}"
                        p=args.packets/f"{pid}.safetensors"
                        if not 0<p.stat().st_size<=MAX_BYTES:
                            raise ValueError("packet size")
                        with safe_open(p,framework="pt",device="cpu") as f:
                            m=f.metadata() or {}
                            n=int(m.get("n","0"))
                            if (m.get("kind"),m.get("rev"),m.get("id"))!=("kv-v0",BRIDGE_REV,pid) or not 0<n<=MAX_TOKENS:
                                raise ValueError("packet header")
                            names=[[f"{z}.keys",f"{z}.values"] for z in range(n_layers)]
                            if set(f.keys())!={name for keys in names for name in keys}:
                                raise ValueError("packet fields")
                            for name in f.keys():
                                field=f.get_slice(name)
                                if field.get_shape()!=[1,dims[0],n,dims[1]] or field.get_dtype()!="F32":
                                    raise ValueError("packet tensor")
                            tensors=[tuple(f.get_tensor(name) for name in keys) for keys in names]
                            cache=DynamicCache(tensors,config=model.config)
                            if cache.get_seq_length()!=n:
                                raise ValueError("cache sequence length")
                    ready=time.perf_counter()
                    scores=model(input_ids=q_ids,past_key_values=cache,use_cache=True,logits_to_keep=1).logits[0,-1,ids]
                    dt=time.perf_counter()-ready
                    rows.append(dict(id=cid,k=k,prediction=SLOTS[i][scores.argmax().item()],logits=scores.tolist(),
                                     read_s=ready-start,forward_s=dt))
    write_json(args.out,rows)

def score(work):
    def read(name):
        return json.loads((work/f"{name}.json").read_text(encoding="utf-8"))
    truth={r["id"]:r["answers"] for r in read("write")}
    def index(name):
        return {(x["id"],x["k"]):x for x in read(name)}
    arms={a:index(a) for a in ("text","latent","swap","empty")}
    expected={(cid,k) for cid in truth for k in (0,1)}
    if len(truth)!=2*len(SLOTS) or any(set(v)!=expected for v in arms.values()):
        raise ValueError("incomplete run")
    def med(xs):
        return st.median(xs)
    encoded=read("encode")
    groups={}
    for k,label in enumerate(("direct","two_hop")):
        keys=sorted(key for key in expected if key[1]==k)
        groups[label]={"n":len(keys)}
        a,b,c,d=(arms[x] for x in ("text","latent","swap","empty"))
        for arm,out in arms.items():
            groups[label][arm]=dict(correct=sum(out[key]["prediction"]==truth[key[0]][k] for key in keys),
                receiver_ms=1000*med(out[key]["read_s"]+out[key]["forward_s"] for key in keys))
        groups[label].update(
          agreements=sum(a[key]["prediction"]==b[key]["prediction"] for key in keys),
          swap_changed=sum(b[key]["prediction"]!=c[key]["prediction"] for key in keys),
          label_logit_max_abs=max(abs(x-y) for key in keys for x,y in zip(a[key]["logits"],b[key]["logits"])))
    write_json(work/"results.json",dict(writer_revision=WRITER_REV,bridge_revision=BRIDGE_REV,
      groups=groups,transfer_median=dict(text_bytes=med(r["text_bytes"] for r in encoded),
      kv_bytes=med(r["cache_bytes"] for r in encoded),encoder_ms=1000*med(r["prefill_s"]+r["pack_s"] for r in encoded))))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("write","encode","text","latent","swap","empty","score"))
    for name in ("model","text","packets","out","work"):
        p.add_argument("--"+name,type=Path)
    a=p.parse_args()
    if a.stage=="score":
        score(a.work)
    else:
        run(a)
