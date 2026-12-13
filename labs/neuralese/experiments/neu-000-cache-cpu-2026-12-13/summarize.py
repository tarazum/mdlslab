import json
from pathlib import Path
from statistics import median
import sys

from safetensors.torch import load_file

root=Path(sys.argv[1])
runs={a:json.loads((root/f"{a}.json").read_text()) for a in ("send","text","cache","swap","empty")}
ids=[f"{i:02d}" for i in range(24)]
for arm in runs.values():
    assert [r["id"] for r in arm["rows"]]==ids
    assert arm["revision"]==runs["send"]["revision"]
max_diff=[]
for i in ids:
    text=load_file(root/f"text-{i}.safetensors")["logits"]
    cache=load_file(root/f"cache-{i}.safetensors")["logits"]
    max_diff.append(float((text-cache).abs().max()))
tr,cr,sr=[runs[a]["rows"] for a in ("text","cache","swap")]
equal=sum(t["choice"]==c["choice"] for t,c in zip(tr,cr))
flips=sum(c["choice"]!=s["choice"] for c,s in zip(cr,sr))
lens=runs["send"]["rows"]
med=lambda rows,k:median(x[k] for x in rows)
out=dict(model=runs["send"]["model"],revision=runs["send"]["revision"],n=24,matched_answers=equal,
         swapped_choice_changes=flips,max_all_vocab_logit_abs_diff=max(max_diff),
         max_all_vocab_diff_by_case=dict(zip(ids,max_diff)),
         med_text_bytes=med(lens,"text_bytes"),med_cache_bytes=med(lens,"cache_bytes"),
         med_source_prefill_ms=1000*med(lens[1:],"prefill_s"),med_packet_write_ms=1000*med(lens[1:],"pack_s"),
         arms={a:dict(correct=sum(row["correct"] for row in runs[a]["rows"]),
                      median_receive_ms=1000*median(row["read_s"]+row["forward_s"] for row in runs[a]["rows"][1:]))
               for a in ("text","cache","swap","empty")},runs=runs)
print(json.dumps(out,allow_nan=False,indent=2))
