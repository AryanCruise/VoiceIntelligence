# -*- coding: utf-8 -*-
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
for i in range(2, 11):
    p = root / "work" / f"hira_{i}" / "hira_extracted.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    out = root / "work" / f"hira_{i}" / "_summary.txt"
    lines = []
    h = d["header"]
    lines.append(f"REF: {h.get('ref')}")
    lines.append(f"TITLE: {h.get('title')}")
    lines.append(f"DEPT: {h.get('department')}")
    lines.append(f"DATE: {h.get('issue_date')}")
    lines.append(f"ACTIVITY: {d.get('activity')}")
    lines.append(f"SCOPE: {d.get('scope')}")
    lines.append(f"PERSONNEL: {d.get('personnel_at_risk')}")
    lines.append(f"INCIDENTS: {json.dumps(d.get('incidents_history'), ensure_ascii=False)}")
    lines.append("HAZARDS:")
    for hz in d.get("hazard_identification") or []:
        lines.append("  " + json.dumps(hz, ensure_ascii=False)[:800])
    lines.append("CONTROLS:")
    for c in d.get("existing_controls") or []:
        lines.append("  " + json.dumps(c, ensure_ascii=False)[:800])
    lines.append("LEGAL: " + json.dumps(d.get("legal_requirements"), ensure_ascii=False))
    lines.append("OTHER: " + json.dumps(d.get("other_requirements"), ensure_ascii=False))
    lines.append("RISK_ASSESS: " + json.dumps(d.get("risk_assessment"), ensure_ascii=False)[:1200])
    lines.append("RATINGS:")
    for r in d.get("risk_ratings") or []:
        lines.append("  " + json.dumps(r, ensure_ascii=False)[:500])
    lines.append("DEVIATIONS:")
    for dev in d.get("deviations") or []:
        lines.append(f"  {dev}")
    lines.append("SECTIONS:")
    for k, v in (d.get("sections") or {}).items():
        lines.append(f"  {k}: {json.dumps(v, ensure_ascii=False)[:900]}")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"hira_{i}: {out.stat().st_size} bytes")
