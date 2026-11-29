import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(".")
state = json.loads((ROOT / "work/state.json").read_text(encoding="utf-8"))
done = [k for k, v in state["hiras"].items() if v.get("status") == "done"]
pending = [k for k, v in state["hiras"].items() if v.get("status") != "done"]
print("state done", len(done), "pending", pending)

fails = []
for i in range(1, 37):
    hid = f"hira_{i}"
    out = ROOT / "output" / hid
    for name in ("partA_part1.yaml", "partA_part2.yaml", "partB.yaml"):
        if not (out / name).exists():
            fails.append(f"{hid} missing {name}")
    r = subprocess.run(
        ["python", "-I", "work/validate.py", hid],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        fails.append(f"{hid} validate={r.returncode}")
        for ln in r.stdout.splitlines():
            if "FAIL" in ln:
                fails.append("  " + ln)

print("validate failures", len(fails))
for f in fails[:40]:
    print(f)

# cache stats
cache_files = sorted((ROOT / "work/cache").glob("*.yaml"))
print("cache_files", len(cache_files))

# low confidence from part1s
import yaml

low = Counter()
eq_counter = Counter()
depths = Counter()
for i in range(1, 37):
    p1 = yaml.safe_load(
        (ROOT / f"output/hira_{i}/partA_part1.yaml").read_text(encoding="utf-8")
    )
    for item in p1.get("knowledge_map", {}).get("items") or []:
        depths[item.get("depth")] += 1
    for td in p1.get("topic_docs") or []:
        if td.get("confidence") == "low":
            low[td.get("term", td.get("id"))] += 1
    p2 = yaml.safe_load(
        (ROOT / f"output/hira_{i}/partA_part2.yaml").read_text(encoding="utf-8")
    )
    guide = p2.get("hira_reading_guide") if isinstance(p2.get("hira_reading_guide"), dict) else p2
    for eq in guide.get("employee_questions") or []:
        q = (eq.get("question") or "").strip()
        # normalize lightly
        key = q[:80]
        eq_counter[key] += 1

print("depth_totals", dict(depths))
print("low_confidence_top")
for term, n in low.most_common(15):
    print(f"  {n}x {term}")
print("common_questions_top")
for q, n in eq_counter.most_common(12):
    print(f"  {n}x {q}")
