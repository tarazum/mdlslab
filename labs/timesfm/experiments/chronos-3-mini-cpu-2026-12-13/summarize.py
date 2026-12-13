"""Validate identical completed windows and produce a compact machine-readable result."""
import json
import statistics as st
import sys
from pathlib import Path

ARMS = ("naive", "regression", "regression-event", "chronos", "chronos-event", "timesfm", "timesfm-event")
root = Path(sys.argv[1])
output = {"groups": ["all", "event", "ordinary"], "runs": {}}
expected = None
for arm in ARMS:
    data = json.loads((root / f"{arm}.json").read_text())
    rows = data.pop("windows")
    signature = [(r["origin"], r["event"]) for r in rows]
    assert data["arm"] == arm and not data["smoke"] and len(rows) == 24
    if expected is None:
        expected = signature
    assert signature == expected, arm
    stats = {}
    for name in output["groups"]:
        sub = [r for r in rows if name == "all" or r["event"] == (name == "event")]
        assert len(sub) == {"all": 24, "event": 8, "ordinary": 16}[name]
        stats[name] = {metric: round(st.mean(r[metric] for r in sub), 6) for metric in ("pinball", "coverage", "width")}
    data["first_inference_ms"] = round(1000*rows[0]["infer_s"], 3)
    data["warm_median_ms"] = round(1000*st.median(r["infer_s"] for r in rows[1:]), 3)
    data["stats"] = stats
    data["windows"] = [[r["origin"],r["event"],round(r["pinball"],6),round(r["coverage"],6),
                        round(r["width"],6),round(r["infer_s"],6)] for r in rows]
    output["runs"][arm] = data
output["window_fields"] = ["origin", "event", "pinball", "coverage", "width", "infer_s"]
print(json.dumps(output, separators=(",", ":"), allow_nan=False))
