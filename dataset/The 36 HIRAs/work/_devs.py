import json
from pathlib import Path

devs = []
for i in range(1, 37):
    d = json.loads(Path(f"work/hira_{i}/hira_extracted.json").read_text(encoding="utf-8"))
    if d.get("deviations"):
        devs.append((f"hira_{i}", d["header"]["ref"], d["deviations"]))
print("hiras_with_ingest_devs", len(devs))
for hid, ref, dlist in devs:
    print(hid, ref, ";", "; ".join(dlist[:4]))
