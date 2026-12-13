"""Post-hoc explanatory counts only; does not change the preregistered gate."""
import json
from pathlib import Path
import real
cases={x["id"]:x for x in real.select_hotpot(json.loads(Path("hotpot-first100.json").read_text()))+
       json.loads(Path("technical.json").read_text())}
rows=json.loads(Path("journal.json").read_text())["rows"]
out={}
for r in rows:
    c=cases[r["id"]]
    if r["arm"]!="full": continue
    p=real.parse_reply(r["result"])
    g=real.grade(c,"full",p)
    grp=out.setdefault(c["suite"],dict(full_cases=0,answer_correct=0,correct_but_not_joint=0,
            correct_answer_bearing_doc_only=0,correct_both_gold_plus_extra=0))
    grp["full_cases"]+=1
    if not g["correct"]: continue
    grp["answer_correct"]+=1
    if g["joint"]: continue
    grp["correct_but_not_joint"]+=1
    cited={x.strip().upper() for x in p["citations"]}
    if c["suite"]=="hotpot" and cited=={c["omit"]}:
        grp["correct_answer_bearing_doc_only"]+=1
    if set(c["gold"])<cited:
        grp["correct_both_gold_plus_extra"]+=1
Path("diagnostics.json").write_text(json.dumps(out,indent=2)+"\n")
