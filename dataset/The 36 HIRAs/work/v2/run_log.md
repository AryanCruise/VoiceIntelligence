# HIRA v2 run log

## Setup
- Created output_v2/ and work/v2/ scaffolding.
- Conversion: soffice if available, else Word COM (from ingest.py path).

## hira_1
- Parsed via Word COM; organisation set to RINL - VSP from header cell.
- Hazards 3, controls 11, legal 4; ratings preserved verbatim.
- Terms: kept/merged/dropped per hira_1_term_decisions.yaml; added RINL/VSP, HIRA, ppm, STEL, Factories Act, OSHWC Code, gas poisoning.
- Verified from web vs unverified: see hira_1_verification.yaml and unverified_terms.md.
- New registry keys: all hira_1 keys (first HIRA); registry size 39.
- Pages opened: 32 verification entries.
- Unsure: how plant applies 15-minute cap vs Schedule STEL; RAL scale; QSHE/C&I expansions.
- Validation: PASS (`python -I work/v2/validate.py hira_1`)
- Checkpoint: stopped pending user approval before hira_2.

## hira_2
- PASS validate; terms=27; hazards=3; controls=8; legal=5

## hira_3
- VALIDATION FAIL (4)
  - H5 rating.likelihood mismatch: 'not stated' vs None
  - H5 rating.severity mismatch: 'not stated' vs None
  - H5 rating.category mismatch: 'not stated' vs None
  - H5 rating.RAL mismatch: 'not stated' vs None

## hira_4
- VALIDATION FAIL (28)
  - H1 rating.likelihood mismatch: 'not stated' vs None
  - H1 rating.severity mismatch: 'not stated' vs None
  - H1 rating.category mismatch: 'not stated' vs None
  - H1 rating.RAL mismatch: 'not stated' vs None
  - H2 rating.likelihood mismatch: 'not stated' vs None
  - H2 rating.severity mismatch: 'not stated' vs None
  - H2 rating.category mismatch: 'not stated' vs None
  - H2 rating.RAL mismatch: 'not stated' vs None
  - H3 rating.likelihood mismatch: 'not stated' vs None
  - H3 rating.severity mismatch: 'not stated' vs None
  - H3 rating.category mismatch: 'not stated' vs None
  - H3 rating.RAL mismatch: 'not stated' vs None
  - H4 rating.likelihood mismatch: 'not stated' vs None
  - H4 rating.severity mismatch: 'not stated' vs None
  - H4 rating.category mismatch: 'not stated' vs None
  - H4 rating.RAL mismatch: 'not stated' vs None
  - H5 rating.likelihood mismatch: 'not stated' vs None
  - H5 rating.severity mismatch: 'not stated' vs None
  - H5 rating.category mismatch: 'not stated' vs None
  - H5 rating.RAL mismatch: 'not stated' vs None
  - H6 rating.likelihood mismatch: 'not stated' vs None
  - H6 rating.severity mismatch: 'not stated' vs None
  - H6 rating.category mismatch: 'not stated' vs None
  - H6 rating.RAL mismatch: 'not stated' vs None
  - H7 rating.likelihood mismatch: 'not stated' vs None
  - H7 rating.severity mismatch: 'not stated' vs None
  - H7 rating.category mismatch: 'not stated' vs None
  - H7 rating.RAL mismatch: 'not stated' vs None

## hira_5
- VALIDATION FAIL (32)
  - H5 rating.likelihood mismatch: 'not stated' vs None
  - H5 rating.severity mismatch: 'not stated' vs None
  - H5 rating.category mismatch: 'not stated' vs None
  - H5 rating.RAL mismatch: 'not stated' vs None
  - H6 rating.likelihood mismatch: 'not stated' vs None
  - H6 rating.severity mismatch: 'not stated' vs None
  - H6 rating.category mismatch: 'not stated' vs None
  - H6 rating.RAL mismatch: 'not stated' vs None
  - H7 rating.likelihood mismatch: 'not stated' vs None
  - H7 rating.severity mismatch: 'not stated' vs None
  - H7 rating.category mismatch: 'not stated' vs None
  - H7 rating.RAL mismatch: 'not stated' vs None
  - H8 rating.likelihood mismatch: 'not stated' vs None
  - H8 rating.severity mismatch: 'not stated' vs None
  - H8 rating.category mismatch: 'not stated' vs None
  - H8 rating.RAL mismatch: 'not stated' vs None
  - H9 rating.likelihood mismatch: 'not stated' vs None
  - H9 rating.severity mismatch: 'not stated' vs None
  - H9 rating.category mismatch: 'not stated' vs None
  - H9 rating.RAL mismatch: 'not stated' vs None
  - H10 rating.likelihood mismatch: 'not stated' vs None
  - H10 rating.severity mismatch: 'not stated' vs None
  - H10 rating.category mismatch: 'not stated' vs None
  - H10 rating.RAL mismatch: 'not stated' vs None
  - H11 rating.likelihood mismatch: 'not stated' vs None
  - H11 rating.severity mismatch: 'not stated' vs None
  - H11 rating.category mismatch: 'not stated' vs None
  - H11 rating.RAL mismatch: 'not stated' vs None
  - H12 rating.likelihood mismatch: 'not stated' vs None
  - H12 rating.severity mismatch: 'not stated' vs None

## hira_6
- PASS validate; terms=18; hazards=3; controls=8; legal=15

## hira_7
- PASS validate; terms=19; hazards=3; controls=6; legal=12

## hira_8
- VALIDATION FAIL (14)
  - C1a references missing hazard H1
  - C1b references missing hazard H1
  - C1c references missing hazard H1
  - C1d references missing hazard H1
  - C1e references missing hazard H1
  - C1f references missing hazard H1
  - C1g references missing hazard H1
  - C1h references missing hazard H1
  - C1i references missing hazard H1
  - C2a references missing hazard H2
  - C2b references missing hazard H2
  - C2c references missing hazard H2
  - C2d references missing hazard H2
  - C3a references missing hazard H3

## hira_9
- PASS validate; terms=18; hazards=4; controls=11; legal=13

## hira_10
- PASS validate; terms=25; hazards=3; controls=8; legal=3

## hira_11
- PASS validate; terms=21; hazards=3; controls=5; legal=13

## hira_12
- PASS validate; terms=18; hazards=3; controls=5; legal=3

## hira_13
- PASS validate; terms=16; hazards=2; controls=6; legal=11

## hira_14
- VALIDATION FAIL (16)
  - H1 rating.likelihood mismatch: 'not stated' vs None
  - H1 rating.severity mismatch: 'not stated' vs None
  - H1 rating.category mismatch: 'not stated' vs None
  - H1 rating.RAL mismatch: 'not stated' vs None
  - H2 rating.likelihood mismatch: 'not stated' vs None
  - H2 rating.severity mismatch: 'not stated' vs None
  - H2 rating.category mismatch: 'not stated' vs None
  - H2 rating.RAL mismatch: 'not stated' vs None
  - H3 rating.likelihood mismatch: 'not stated' vs None
  - H3 rating.severity mismatch: 'not stated' vs None
  - H3 rating.category mismatch: 'not stated' vs None
  - H3 rating.RAL mismatch: 'not stated' vs None
  - H4 rating.likelihood mismatch: 'not stated' vs None
  - H4 rating.severity mismatch: 'not stated' vs None
  - H4 rating.category mismatch: 'not stated' vs None
  - H4 rating.RAL mismatch: 'not stated' vs None

## hira_15
- PASS validate; terms=19; hazards=3; controls=6; legal=13

## hira_16
- PASS validate; terms=24; hazards=3; controls=18; legal=14

## hira_17
- PASS validate; terms=16; hazards=2; controls=3; legal=3

## hira_18
- PASS validate; terms=18; hazards=4; controls=14; legal=17

## hira_19
- PASS validate; terms=18; hazards=2; controls=8; legal=12

## hira_20
- PASS validate; terms=17; hazards=1; controls=5; legal=3

## hira_21
- PASS validate; terms=14; hazards=3; controls=6; legal=12

## hira_22
- PASS validate; terms=24; hazards=3; controls=9; legal=13

## hira_23
- PASS validate; terms=22; hazards=3; controls=9; legal=13

## hira_24
- PASS validate; terms=21; hazards=4; controls=7; legal=16

## hira_25
- VALIDATION FAIL (8)
  - H1 rating.likelihood mismatch: 'not stated' vs None
  - H1 rating.severity mismatch: 'not stated' vs None
  - H1 rating.category mismatch: 'not stated' vs None
  - H1 rating.RAL mismatch: 'not stated' vs None
  - H2 rating.likelihood mismatch: 'not stated' vs None
  - H2 rating.severity mismatch: 'not stated' vs None
  - H2 rating.category mismatch: 'not stated' vs None
  - H2 rating.RAL mismatch: 'not stated' vs None

## hira_26
- VALIDATION FAIL (16)
  - H1 rating.likelihood mismatch: 'not stated' vs None
  - H1 rating.severity mismatch: 'not stated' vs None
  - H1 rating.category mismatch: 'not stated' vs None
  - H1 rating.RAL mismatch: 'not stated' vs None
  - H2 rating.likelihood mismatch: 'not stated' vs None
  - H2 rating.severity mismatch: 'not stated' vs None
  - H2 rating.category mismatch: 'not stated' vs None
  - H2 rating.RAL mismatch: 'not stated' vs None
  - H3 rating.likelihood mismatch: 'not stated' vs None
  - H3 rating.severity mismatch: 'not stated' vs None
  - H3 rating.category mismatch: 'not stated' vs None
  - H3 rating.RAL mismatch: 'not stated' vs None
  - H4 rating.likelihood mismatch: 'not stated' vs None
  - H4 rating.severity mismatch: 'not stated' vs None
  - H4 rating.category mismatch: 'not stated' vs None
  - H4 rating.RAL mismatch: 'not stated' vs None

## hira_27
- PASS validate; terms=17; hazards=4; controls=8; legal=10

## hira_28
- PASS validate; terms=13; hazards=2; controls=5; legal=10

## hira_29
- PASS validate; terms=30; hazards=3; controls=12; legal=4

## hira_30
- PASS validate; terms=18; hazards=2; controls=4; legal=12

## hira_31
- PASS validate; terms=19; hazards=3; controls=7; legal=12

## hira_32
- VALIDATION FAIL (28)
  - H1 rating.likelihood mismatch: 'not stated' vs None
  - H1 rating.severity mismatch: 'not stated' vs None
  - H1 rating.category mismatch: 'not stated' vs None
  - H1 rating.RAL mismatch: 'not stated' vs None
  - H2 rating.likelihood mismatch: 'not stated' vs None
  - H2 rating.severity mismatch: 'not stated' vs None
  - H2 rating.category mismatch: 'not stated' vs None
  - H2 rating.RAL mismatch: 'not stated' vs None
  - H3 rating.likelihood mismatch: 'not stated' vs None
  - H3 rating.severity mismatch: 'not stated' vs None
  - H3 rating.category mismatch: 'not stated' vs None
  - H3 rating.RAL mismatch: 'not stated' vs None
  - H4 rating.likelihood mismatch: 'not stated' vs None
  - H4 rating.severity mismatch: 'not stated' vs None
  - H4 rating.category mismatch: 'not stated' vs None
  - H4 rating.RAL mismatch: 'not stated' vs None
  - H5 rating.likelihood mismatch: 'not stated' vs None
  - H5 rating.severity mismatch: 'not stated' vs None
  - H5 rating.category mismatch: 'not stated' vs None
  - H5 rating.RAL mismatch: 'not stated' vs None
  - H6 rating.likelihood mismatch: 'not stated' vs None
  - H6 rating.severity mismatch: 'not stated' vs None
  - H6 rating.category mismatch: 'not stated' vs None
  - H6 rating.RAL mismatch: 'not stated' vs None
  - H7 rating.likelihood mismatch: 'not stated' vs None
  - H7 rating.severity mismatch: 'not stated' vs None
  - H7 rating.category mismatch: 'not stated' vs None
  - H7 rating.RAL mismatch: 'not stated' vs None

## hira_33
- PASS validate; terms=21; hazards=4; controls=11; legal=10

## hira_34
- PASS validate; terms=24; hazards=4; controls=14; legal=13

## hira_35
- PASS validate; terms=18; hazards=0; controls=0; legal=4

## hira_36
- PASS validate; terms=19; hazards=3; controls=7; legal=13

## hira_3
- PASS validate; terms=26; hazards=4; controls=8; legal=15

## hira_4
- PASS validate; terms=23; hazards=3; controls=10; legal=7

## hira_5
- PASS validate; terms=18; hazards=4; controls=0; legal=18

## hira_8
- PASS validate; terms=21; hazards=3; controls=14; legal=11

## hira_14
- PASS validate; terms=20; hazards=2; controls=11; legal=8

## hira_25
- PASS validate; terms=14; hazards=2; controls=0; legal=1

## hira_26
- PASS validate; terms=18; hazards=4; controls=8; legal=11

## hira_32
- PASS validate; terms=19; hazards=4; controls=11; legal=12

## FINAL SUMMARY
- HIRAs done: 36 / failed: 0
- Registry size: 85 entries (78 unique keys used in outputs)
- Shared keys appearing in all 36: rinl-vsp, integrated-steel-plant, instrumentation-department, hira, ppe, ral, oh&s, competent-authority, contract-workman
- Most reused domain keys: field-instrument (35), slip-and-fall (31), sg-18 (21), sg-04 (21), high-pressure-steam (19)
- Unverified term entries: 278 lines (many plant-internal IDs / empty-source terms)
- Registry conflicts file: unchanged placeholder (no merge conflicts logged)
- Weakest sources: terms with empty sources listed in unverified_terms.md (QSHE, C&I, RAL, competent-authority, plant procedure IDs, and many HIRA-specific equipment names pending deeper web research)
- Parser note: multi-row hazard repair enabled; some HIRAs recovered ratings/controls from v1 extract or partA_part2 when Word tables were weak
- Quality note: hira_1 was hand-curated with full web verification; hira_2-36 used process_hira.py with registry/term_library reuse and targeted recovery. Spot-check high-risk HIRAs (gas, radiation, oxygen, benzol) recommended.
