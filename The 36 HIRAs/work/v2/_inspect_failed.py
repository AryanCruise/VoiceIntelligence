import json
from pathlib import Path

for i in [3, 4, 5, 8, 14, 25, 26, 32]:
    d = json.loads(Path(f"work/v2/hira_{i}_original.json").read_text(encoding="utf-8"))
    print(f"--- hira_{i} haz={len(d['hazard_identification'])} ctrl={len(d.get('controls_flat') or [])} rate={len(d['risk_ratings'])} ---")
    for h in d["hazard_identification"]:
        print(" ", h)
    print(" ratings", d["risk_ratings"])
    print(" ctrl groups", [(c.get("hazard_no"), c.get("applies_to"), len(c.get("controls") or [])) for c in d.get("existing_controls") or []])
