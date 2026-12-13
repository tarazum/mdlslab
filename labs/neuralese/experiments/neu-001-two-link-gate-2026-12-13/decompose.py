"""Two staged text decisions with an independently labeled oracle control."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from series import build

def experiment(model_dir):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    torch.set_num_threads(2)
    torch.manual_seed(0)
    model=AutoModelForCausalLM.from_pretrained(model_dir,local_files_only=True,
      trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation="eager").eval()
    tok=AutoTokenizer.from_pretrained(model_dir,local_files_only=True,trust_remote_code=False)
    flag={"enable_thinking":False} if model.config.model_type=="qwen3" else {}
    def choose(body,opts,stub):
        base=tok.apply_chat_template([{"role":"system","content":"Answer from the provided lookup table. Return the value, not its position."},
         {"role":"user","content":body}],tokenize=False,add_generation_prompt=True,**flag)
        p=tok(base+stub,add_special_tokens=False,return_tensors="pt").input_ids
        ids=[tok(" "+x,add_special_tokens=False).input_ids for x in opts]
        assert all(len(x)==1 for x in ids)
        y=model(input_ids=p,logits_to_keep=1,use_cache=False).logits[0,-1,[x[0] for x in ids]]
        assert torch.isfinite(y).all()
        return opts[y.argmax().item()]
    fixture=build()
    rows=[]
    with torch.inference_mode():
        for row in fixture:
            badges=sorted(k for k,v in row["colors"])
            gold=dict(row["links"])[row["target"]]
            evidence_a="Beacon | Badge\n"+"\n".join(" | ".join(x) for x in row["links"])
            evidence_b="Badge | Color\n"+"\n".join(" | ".join(x) for x in row["colors"])
            def second(b):
                return choose(f"{evidence_b}\nWhich color is in the row for badge {b}? Choose {' or '.join(row['opts'])}.",
                              row["opts"],"The color is")
            start=perf_counter()
            selected=choose(f"{evidence_a}\nWhich badge is in the row for beacon {row['target']}? Choose {' or '.join(badges)}.",
                            badges,"The badge is")
            answer=second(selected)
            ms=1000*(perf_counter()-start)
            oracle_answer=second(gold) if gold!=selected else answer
            rows.append(dict(id=row["id"],hop1=selected==gold,chain=answer==row["answer"],
                             hop2_given_correct_input=oracle_answer==row["answer"],prediction=answer,ms=ms))
            if len(rows)%8==0:
                print(f"decomposition: {len(rows)}/{len(fixture)}",flush=True)
    return dict(n=len(rows),hop1=sum(x["hop1"] for x in rows),chain=sum(x["chain"] for x in rows),
                hop2_given_correct_input=sum(x["hop2_given_correct_input"] for x in rows),
                swap_changes=sum(a["prediction"]!=b["prediction"] for a,b in zip(rows[::2],rows[1::2])),
                total_median_ms=median(x["ms"] for x in rows))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    r=experiment(a.model)
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps(r),flush=True)
