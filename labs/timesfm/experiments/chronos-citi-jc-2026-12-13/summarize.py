import json
from pathlib import Path
from statistics import mean, median
import sys
from citi import ARMS, DAYS, HOLIDAYS

root=Path(sys.argv[1])
runs={}
dates=None
for arm in ARMS:
    d=json.loads((root/f"{arm}.json").read_text())
    info,rows=d["protocol"],d["rows"]
    seq=[(r["date"],r["holiday"]) for r in rows]
    assert not info["smoke"] and info["arm"]==arm and len(rows)==DAYS
    assert dates is None or seq==dates
    dates=seq
    assert [day for day,h in seq if h]==sorted(HOLIDAYS)
    subsets={"all":rows,"holiday":[r for r in rows if r["holiday"]],
             "ordinary":[r for r in rows if not r["holiday"]]}
    runs[arm]={"protocol":info,"median_seconds":median(r["seconds"] for r in rows[1:]),
               "groups":{g:{k:round(mean(r[k] for r in subset),6)
                            for k in ["pinball","mae","coverage","width"]} for g,subset in subsets.items()},
               "windows":[[r["date"],r["holiday"],round(r["pinball"],5),round(r["mae"],5),
                           round(r["coverage"],5),round(r["width"],5),round(r["seconds"],6)] for r in rows]}
print(json.dumps({"window_fields":["date","holiday","pinball","mae","coverage","width","seconds"],
                 "runs":runs},separators=(",",":"),allow_nan=False))
