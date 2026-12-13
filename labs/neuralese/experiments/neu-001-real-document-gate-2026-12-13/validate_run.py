import json
from pathlib import Path
import real
p=Path(".")
cases=real.select_hotpot(json.loads((p/"hotpot-first100.json").read_text()))+json.loads((p/"technical.json").read_text())
j=json.loads((p/"journal.json").read_text())
report=json.loads((p/"results.json").read_text())
assert j["model"]==report["model"]
assert j["signature"]==report["signature"]
assert len(j["rows"])==33
assert {(r["id"],r["arm"]) for r in j["rows"]}=={(c["id"],a) for a in real.ARMS for c in cases}
assert report["summary"]==real.summarize(cases,j["rows"])
print("33 distinct calls; aggregate recomputation matches.")
