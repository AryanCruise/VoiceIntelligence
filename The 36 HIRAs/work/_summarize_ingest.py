import json
from pathlib import Path

ok = weak = 0
for i in range(1, 37):
    d = json.loads(Path(f"work/hira_{i}/hira_extracted.json").read_text(encoding="utf-8"))
    if d["hazard_identification"] and d["risk_ratings"]:
        ok += 1
    else:
        weak += 1
        print(
            f"  weak hira_{i}: haz={len(d['hazard_identification'])} "
            f"ratings={len(d['risk_ratings'])}"
        )
print(f"ingested 36; strong={ok} weak/partial={weak}")
