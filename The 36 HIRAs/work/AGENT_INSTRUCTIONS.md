# HIRA pack processor instructions

Workspace root: c:\Users\msree\OneDrive\Desktop\projects\VoiceIntelligence\The 36 HIRAs
Schema: hira_agent_schema.yaml (do not modify)
Never modify 36 HIRAs/ originals.

For each assigned hira_N:
1. Read work/hira_N/hira_extracted.json. If hazards empty, log deviation in work/run_log.md and still produce best-effort pack from whatever text exists; do not stop the batch.
2. Build knowledge_map (assumed_reader as specified, max_depth 3, completeness uncovered_terms []). Cover activity, process, equipment, substances, hazards, controls, standards, acronyms/roles, plant+dept root. R4: general knowledge only.
3. Before researching a topic, check work/cache/<slug>.yaml — REUSE content (adapt K-ids). After research, SAVE to cache. Copy final into this HIRA's partA_part1.yaml.
4. Write output/hira_N/partA_part1.yaml (knowledge_map, topic_docs, glossary).
5. Write output/hira_N/partA_part2.yaml from part1+extracted only (no new web research). Overview → sections with hazards/controls broken out → Overall analysis. topics_used as K-id.field. implies start with [inference from ...].
6. Write output/hira_N/partB.yaml: organisation_context all "missing" with # hint comments; hira_to_partB_map with mindmap/rows/fields_not_informed_by_hira. Use template objects in lists so paths exist.
7. Run: python -I work/validate.py hira_N — fix until exit 0.
8. Update work/state.json: set that hira status to done and stages_done list. Append brief line to work/run_log.md.

Reference quality: output/hira_1/ and work/build_hira_1.py, work/build_hira_1_part2b.py

Prefer paraphrased research from standards/regulators/SDS. date_read 2026-11-29. number_fact always has source.
