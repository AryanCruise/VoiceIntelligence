import json
import subprocess
from pathlib import Path

state = json.loads(Path("work/state.json").read_text(encoding="utf-8"))
done = sorted(
    [k for k, v in state["hiras"].items() if v.get("status") == "done"],
    key=lambda x: int(x.split("_")[1]),
)
pending = sorted(
    [k for k, v in state["hiras"].items() if v.get("status") != "done"],
    key=lambda x: int(x.split("_")[1]),
)
packs = [
    p.name
    for p in Path("output").glob("hira_*")
    if (p / "partA_part1.yaml").exists()
    and (p / "partA_part2.yaml").exists()
    and (p / "partB.yaml").exists()
]
print("done", len(done), done)
print("pending", pending)
print("packs", len(packs), sorted(packs, key=lambda x: int(x.split("_")[1])))
for hid in ["hira_11", "hira_14", "hira_19"]:
    r = subprocess.run(
        ["python", "-I", "work/validate.py", hid],
        capture_output=True,
        text=True,
    )
    fails = [ln for ln in r.stdout.splitlines() if "FAIL" in ln]
    print(hid, "exit", r.returncode, "fails", len(fails))
