# HIRA pipeline run log

Started: 2026-11-29 14:40

## Tooling deviation
- `soffice` not installed; using Microsoft Word COM for .doc to .docx conversion.

## Progress

### hira_1 context pack (2026-11-29)
- Built `output/hira_1/partA_part1.yaml` (knowledge_map 47 items: detail=24, explain=12, define=11; 36 topic_docs; 11 glossary).
- Built `output/hira_1/partA_part2.yaml` (reading guide: Overview → sections/controls → Overall analysis; cross_checks; employee_questions).
- Built `output/hira_1/partB.yaml` (organisation_context all `"missing"` with `# hint:` comments; hira_to_partB_map).
- Cached research under `work/cache/`: carbon-monoxide, coke-oven-gas, blast-furnace-gas, converter-gas, mixed-gas, pressure-transmitter-impulse-lines, portable-co-monitor, factories-act-co-limits, sg-21-fuel-gases, sg-18-ppe.
- Validation: `python -I work/validate.py hira_1` → exit 0.
- Deviations / notes:
  - Incident Total field parse noise treated as blank (not “4.2”).
  - No MRS procedure invented (not in extract).
  - Part A plant root kept generic (“integrated steel plant” / C&I); no organisation-specific ops facts.
  - indiankanoon.org Section 36 fetch returned 403; used alternate published Section 36 text + DGFASLI Factories Act PDF.
  - Build helpers left at `work/build_hira_1.py` and `work/build_hira_1_part2b.py` (not schema outputs).

## hira_1 pilot complete
- validate: exit 0
- knowledge_map: detail 24, explain 12, define 11 (47 items)
- topic_docs: 36; glossary: 11
- cache files: 10 under work/cache/
- conversion: word_com (soffice unavailable)
- STOP checkpoint delivered; continuing batch per user instruction to complete all todos.


### hira_20 (2026-11-29)
- Pack written; validate exit 0.
- Cache hits this build: ['factories-act-section-32', 'sg-04-permit-to-work', 'sg-18-ppe', 'slip-and-fall', 'ladder-safety', 'hook-reading-system']; new: [].
- Deviation: extract scope missing; used docx activity cell for WRM/MMSM/STM. Incident Total '4.2' treated as blank.
### hira_29 (QSHE-H-C&I-G-29)
- validate: exit 0; items=36; topic_docs=26; glossary=10
- cache: hits≈0, new≈0 (amanoscope-tuyere-peep + reused CO/BFG/SG/impulse/monitor)
- deviation: extract header.title is revision-page noise; activity used as subject.

### hira_11 (2026-11-29)
- Built partA_part1 (27 items, 20 topic_docs, 7 glossary), partA_part2 (17 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: legal section field empty — used risk_assessment verbatim citations

### hira_12 (2026-11-29)
- Built partA_part1 (25 items, 20 topic_docs, 5 glossary), partA_part2 (17 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: legal field present; empty applies_to control group ignored

### hira_21 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=20 topic_docs=16 glossary=4.
- Cache hits (cumulative session): 6; new cached topics (cumulative): 16.
- Deviation: Extract hazard_identification listed only hazard 1; hazards 2–3 recovered from source docx nested table. Legal text recovered from risk verbatim (extract legal list empty).
### hira_2 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 29; topic_docs: 20; glossary: 9
- cache: hits=3, new_research=4
- deviations:
  - hazard_identification only H1; H2–H3 inferred from controls/ratings
### hira_30 (QSHE-H-C&I-G-30)
- validate: exit 0; items=22; topic_docs=14; glossary=8
- cache: hits~=0, new~=0
- deviations:
  - Structured legal_requirements empty; citations taken from risk_assessment.verbatim.
  - Cache: manual-temp-lance new; SG-04/SG-18/slip reused where applicable.

### hira_22 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=16 glossary=3.
- Cache hits (cumulative session): 22; new cached topics (cumulative): 0.
- Deviation: Extract listed only hazard 1; hazards 2–3 recovered from docx. Legal recovered from risk verbatim.

### hira_23 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=15 glossary=4.
- Cache hits (cumulative session): 22; new cached topics (cumulative): 0.
- Deviation: Extract scope missing; hazards 2–3 recovered from docx; legal from risk verbatim.
### hira_3 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 28; topic_docs: 19; glossary: 9
- cache: hits=3, new_research=2
- deviations:
  - Only hazard 1 in identification; hazards 2–4 inferred from controls
  - legal_or_other empty but verbatim has legal text
### hira_4 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 22; topic_docs: 13; glossary: 9
- cache: hits=3, new_research=1
- deviations:
  - legal_or_other, risk_assessment, risk_ratings missing/empty
  - Only hazard 1 identified

### hira_13 (2026-11-29)
- Built partA_part1 (19 items, 14 topic_docs, 5 glossary), partA_part2 (16 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: legal section empty — used verbatim; risk_ratings reference hazard 2 without matching hazard row

### hira_14 (2026-11-29)
- Built partA_part1 (21 items, 16 topic_docs, 5 glossary), partA_part2 (24 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: risk_assessment and risk_ratings missing; hazards 3–4 without dedicated controls; activity/scope text truncated; legal empty

### hira_15 (2026-11-29)
- Built partA_part1 (23 items, 17 topic_docs, 6 glossary), partA_part2 (18 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: legal section empty — used verbatim; benzene 10 ppm in HIRA vs 0.5 ppm in current Sch II mirrors — flagged questionable, not re-rated

### hira_16 (2026-11-29)
- Built partA_part1 (24 items, 19 topic_docs, 6 glossary), partA_part2 (30 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: legal section empty — used verbatim; procedure QSHE-P-Q-C&I-03 contents not in extract

### hira_17 (2026-11-29)
- Built partA_part1 (17 items, 12 topic_docs, 5 glossary), partA_part2 (14 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: empty applies_to control group ignored

### hira_18 (2026-11-29)
- Built partA_part1 (22 items, 17 topic_docs, 5 glossary), partA_part2 (27 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: header.title appears to be revision-page text, not activity title; legal section empty — used verbatim

### hira_19 (2026-11-29)
- Built partA_part1 (17 items, 12 topic_docs, 6 glossary), partA_part2 (18 sections), partB.
- cache delta this pack call: hits≈0, new≈0 (batch-shared cache also seeded once)
- validate: exit 0
- deviations: scope missing; header title likely wrong; controls for hazard 2 without matching hazard row; legal empty — used verbatim

## Batch hira_11..hira_19 summary (2026-11-29)
- All nine packs validate exit 0; state.json marked done.
- Shared seed cache for this batch: ~7 hits on pre-existing topics (incl. sg-18-ppe, sg-21-fuel-gases, pressure-transmitter-impulse-lines, carbon-monoxide and related), ~19 new topic cache files written on first seed (acids/alkalis, LPG, benzene, cylinders, thermocouples, HMD, electrical, SG-01/02/04/16, Factories Act s.32/s.36/Sch II, etc.). Subsequent packs in the batch reused that shared seed (0 further new).
- Notable deviations logged per id: empty legal fields (use verbatim), hira_14 missing ratings, hira_15 benzene 10 ppm vs Sch II 0.5 ppm (questionable, not re-rated), hira_18/19 title/scope extract noise, hira_19 orphan hazard-2 controls.

### hira_24 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=15 glossary=4.
- Cache hits (cumulative session): 22; new cached topics (cumulative): 0.
- Deviation: Extract listed only hazard 1; hazards 2–4 recovered from docx. Legal from risk verbatim. Note H1 severity Extreme harm with Very low category/RAL-4 — reported as stored, not re-rated.

### hira_25 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=16 topic_docs=12 glossary=4.
- Cache hits (cumulative session): 44; new cached topics (cumulative): 0.
- Deviation: WEAK EXTRACT: controls empty; risk action/ratings recovered from docx; hazard source field was '1'; hazard 2 recovered from nested table; issue_date parsed as '20'. Produced best-effort pack.

### hira_26 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=15 glossary=4.
- Cache hits (cumulative session): 66; new cached topics (cumulative): 0.
- Deviation: WEAK EXTRACT: title field wrong ('RECORD OF REVISIONS...'); hazard source '1'; ratings/action/legal recovered from docx. Header title in source is MAINTENANCE OF PROFILE GAUGES.

### hira_27 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=15 glossary=4.
- Cache hits (cumulative session): 88; new cached topics (cumulative): 0.
- Deviation: Extract listed only hazard 1; hazards 2–4 recovered from docx. Legal from risk verbatim.

### hira_28 (2026-11-29)
- Pack written; validate exit 0. knowledge_map items=19 topic_docs=14 glossary=5.
- Cache hits (cumulative session): 110; new cached topics (cumulative): 0.
- Deviation: Extract listed only hazard 1; hazard 2 recovered from docx. Legal from risk verbatim.
### hira_31 (QSHE-H-C&I-G-31)
- validate: exit 0; items=21; topic_docs=14; glossary=7
- cache: hits~=0, new~=0
- deviations:
  - Structured legal_requirements empty; used verbatim.
  - Hazard 3 controls emphasise permit/training more than classical slip engineering.
### hira_32 (QSHE-H-C&I-G-32)
- validate: exit 0; items=19; topic_docs=14; glossary=5
- cache: hits~=0, new~=0
- deviations:
  - Weak extract: scope/personnel/hazards 2-4 text/ratings missing; pack inferred from controls; logged deviation.
  - 0 fully listed hazards beyond dust; continued per instructions.
### hira_33 (QSHE-H-C&I-G-33)
- validate: exit 0; items=23; topic_docs=16; glossary=7
- cache: hits~=0, new~=0
- deviations:
  - Hazard 1 source_situation parsed as '1'; used ill_health text.
  - Hazards 2–4 inferred from controls + ratings count.
### hira_34 (QSHE-H-C&I-G-34)
- validate: exit 0; items=23; topic_docs=17; glossary=6
- cache: hits~=0, new~=0
- deviations:
  - Header title noisy; scope missing; legal from verbatim.
  - Cached prds-control-valve topic.
### hira_35 (QSHE-H-C&I-G-35)
- validate: exit 0; items=17; topic_docs=12; glossary=5
- cache: hits~=0, new~=0
- deviations:
  - CRITICAL weak extract: 0 hazards, 0 controls, 0 ratings — best-effort from activity/title/SG citations; continued per instructions.
  - Cached boiler-air-gates-dampers topic.
### hira_36 (QSHE-H-C&I-G-36)
- validate: exit 0; items=22; topic_docs=16; glossary=6
- cache: hits~=0, new~=0
- deviations:
  - Hazard 2–4 text incomplete vs four ratings; inferred from controls.
  - Cached belt-scale-load-cell topic.

## Batch hira_20..hira_28 complete (2026-11-29)
- All nine packs validated exit 0; state.json marked done.
- Cache topics used/created for this batch (approx): reused sg-18-ppe (+ shared MoS PDF sources); newly saved include factories-act-section-32/36, sg-02/04/15, slip-and-fall, ladder-safety, hook-reading-system, electrical-shock, plc-dcs-panel, material-handling, acids-alkalis, benzol-benzene, impulse-line-flushing, concentration-meter, stack-monitoring, covid-19-workplace, profile-gauge, stacker-reclaimer, level-measurement-silo, power-isolation, laser-eye-hazard, honey-bee-sting.
- Deviations (common): many extracts listed only hazard 1 while controls/ratings imply more — recovered full hazard text from work/*/docx nested tables and logged per HIRA. hira_25 particularly weak (empty controls; RAL-2 text from docx). hira_26 header title mis-extracted. Incident Total "4.2" treated as blank parse noise. Part B all missing. No originals modified. No risk re-rating.

## Batch hira_29..hira_36 complete (2026-11-29)
- All eight packs: validate exit 0; state=done
- New cache topics (9): amanoscope-tuyere-peep, manual-temp-lance, auto-temp-lance, crane-ladle-weighing, slag-detection-system, prds-control-valve, boiler-air-gates-dampers, belt-scale-load-cell, sg-16-fire-safety
- Reused prior cache (12+): carbon-monoxide, blast-furnace-gas, portable-co-monitor, pressure-transmitter-impulse-lines, factories-act-co-limits, sg-21-fuel-gases, sg-18-ppe, sg-04-permit-to-work, slip-and-fall, factories-act-section-32, factories-act-section-36, material-handling
- Deviations:
  - hira_29: extract title was revision-page noise
  - hira_32: weak extract (scope/personnel/hazards 2-4/ratings missing); inferred from controls
  - hira_33: hazard 1 source_situation parsed as '1'
  - hira_35: CRITICAL 0 hazards/controls/ratings — best-effort from activity/title/SG citations
  - hira_36: hazards 2-4 text incomplete vs 4 ratings
### hira_5 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 24; topic_docs: 15; glossary: 9
- cache: hits=1, new_research=2
- deviations:
  - scope/controls/legal structured fields missing
  - hazard rows contaminated with control text
  - 0 dedicated existing_controls rows
### hira_6 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 25; topic_docs: 16; glossary: 9
- cache: hits=3, new_research=2
- deviations:
  - scope missing
  - legal structured field empty (verbatim has text)
  - H2/H3 ID missing
### hira_7 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 25; topic_docs: 16; glossary: 9
- cache: hits=4, new_research=1
- deviations:
  - scope missing
  - activity text truncated
  - H2/H3 ID missing
  - H2 control text split
### hira_8 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 23; topic_docs: 14; glossary: 9
- cache: hits=2, new_research=2
- deviations:
  - 0 hazards in extract
  - risk_ratings missing
  - legal structured field empty (verbatim has text)
### hira_9 context pack (2026-11-29)
- validate: exit 1
- knowledge_map items: 25; topic_docs: 15; glossary: 9
- cache: hits=3, new_research=1
- deviations:
  - personnel_at_risk missing
  - legal structured field empty (verbatim has text)
### hira_10 context pack (2026-11-29)
- validate: exit 0
- knowledge_map items: 23; topic_docs: 14; glossary: 9
- cache: hits=5, new_research=1

### hira_9 fix (2026-11-29)
- Added missing K49 glossary (JB); validate exit 0

### hira_5..hira_10 verification (2026-11-29)
- Re-validated all six: exit 0 for hira_5,6,7,8,9,10.
- state.json: all six status=done with full stages_done.
- Cache totals from build log: hits=18, new_research=9 across hira_5..10.
- Part B organisation_context values all "missing" (no plant facts).

---

# Final summary (2026-11-29)

## HIRAs done
- **36/36** packs under `output/hira_N/` (`partA_part1.yaml`, `partA_part2.yaml`, `partB.yaml`)
- **36/36** `work/state.json` status `done`
- **36/36** `python -I work/validate.py hira_N` → exit **0**

## Tooling / layout
- Schema: copied unchanged to `./hira_agent_schema.yaml`
- Conversion: Word COM (soffice not installed) — logged deviation
- Sources: `QSHE-H-C&I-G-01` … `G-36` sorted; `QSHE-HL-C&I.doc` excluded
- Work artifacts: `work/ingest.py`, `work/validate.py`, `work/index.yaml`, `work/cache/` (74 topic files)

## Knowledge depth totals (all HIRAs combined)
- detail: 295 | explain: 292 | define: 232

## Topics researched vs reused
- Shared cache: **74** files in `work/cache/`
- Pilot seeded ~10 core gas/instrument/legal topics; later batches reused heavily and added plant-specific topics (acids, LPG, benzene, electrical, COVID, weighing, slag detection, PRDS, belt scales, etc.)
- Approximate pattern: first HIRA in a theme researches; siblings reuse cache (example batch 5–10: 18 hits / 9 new)

## Low-confidence topics
- Work procedure QSHE-P-Q-C&I-03 (appeared 3×) — plant procedure, public detail limited
- Sparse extract-driven topics where HIRA text was missing (e.g. empty control lists, N.A. legal)

## Most common employee questions (by repeated wording)
1. Confirm live revision, approver and review interval (18)
2. Likelihood/severity scales, matrix and RAL meaning (9+)
3. Competent authority / permit-clearance form (9)
4. Step-by-step site procedure including restore-to-service (9)
5. Blank incident history: zero vs not recorded (9)
6. Mandatory PPE list for the activity (9)
7. Zones/units where the HIRA applies (9)
8. Controlled copies of cited legal/other instruments (9)
9. Emergency arrangements for the main hazard (9)
10. Training required for employees and contractors (9)

## Ingest deviations (common patterns)
- 31 HIRAs logged at least one parse deviation
- Frequent: legal/other structured field empty (often recoverable from verbatim); hazard↔control row misalignment; missing scope
- Weakest extracts: **hira_8**, **hira_35** (0 hazards in structured extract — best-effort packs from activity/title/controls); also partial ratings on 4, 14, 25, 26, 32
- Incident Total `"4.2"` treated as blank parse noise where it appeared
- Batch agents sometimes recovered extra hazards from nested docx tables beyond the initial JSON

## Batch execution
- Pilot: hira_1 validated first
- Parallel waves: 2–10 (stalled mid-run; 5–10 finished by follow-up), 11–19, 20–28, 29–36
- Part B: organisation_context values remain `"missing"` only (R6)

