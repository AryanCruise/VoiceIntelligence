from pathlib import Path

batch_new = [
    "amanoscope-tuyere-peep",
    "manual-temp-lance",
    "auto-temp-lance",
    "crane-ladle-weighing",
    "slag-detection-system",
    "prds-control-valve",
    "boiler-air-gates-dampers",
    "belt-scale-load-cell",
    "sg-16-fire-safety",
]
reuse = [
    "carbon-monoxide",
    "blast-furnace-gas",
    "portable-co-monitor",
    "pressure-transmitter-impulse-lines",
    "factories-act-co-limits",
    "sg-21-fuel-gases",
    "sg-18-ppe",
    "sg-04-permit-to-work",
    "slip-and-fall",
    "factories-act-section-32",
    "factories-act-section-36",
    "material-handling",
]
cache = {p.stem for p in Path(__file__).resolve().parent.joinpath("cache").glob("*.yaml")}
new_present = [s for s in batch_new if s in cache]
reuse_present = [s for s in reuse if s in cache]
print("new topics saved this batch:", new_present)
print("shared topics reused:", reuse_present)
summary = f"""
## Batch hira_29..hira_36 complete (2026-11-29)
- All eight packs: validate exit 0; state=done
- New cache topics ({len(new_present)}): {', '.join(new_present)}
- Reused prior cache ({len(reuse_present)}+): {', '.join(reuse_present)}
- Deviations:
  - hira_29: extract title was revision-page noise
  - hira_32: weak extract (scope/personnel/hazards 2-4/ratings missing); inferred from controls
  - hira_33: hazard 1 source_situation parsed as '1'
  - hira_35: CRITICAL 0 hazards/controls/ratings — best-effort from activity/title/SG citations
  - hira_36: hazards 2-4 text incomplete vs 4 ratings
"""
Path(__file__).resolve().parent.joinpath("run_log.md").open("a", encoding="utf-8").write(summary)
print("appended summary")
