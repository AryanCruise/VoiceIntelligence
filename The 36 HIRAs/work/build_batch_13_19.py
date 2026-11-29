# -*- coding: utf-8 -*-
"""Build output packs for hira_13 .. hira_19."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pack_common import (
    S,
    gloss,
    km_item,
    load_extract,
    nf,
    section_note,
    topic,
)
from build_batch_11_19 import (
    SX,
    CACHE_HITS,
    CACHE_NEW,
    _add_common_tail,
    _generic_finish,
    house_topic,
    impulse_topic,
    plant_topic,
    ppe_topic,
    prejob_topic,
    risk_topic,
    seed_shared_cache,
    slip_topic,
    std_topic,
    write_pack,
)


def build_hira_13(cache) -> dict:
    ex = load_extract("hira_13")
    ref = "QSHE-H-C&I-G-13"
    items = [
        km_item("K01", "Walking on floor and climbing stairs/ladders during maintenance", "system", "in_hira",
                "Whole activity.", "detail", ["plant walking slip fall", "stair ladder access maintenance"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "plant floor / shop floor walking", "concept", "in_hira", "Primary movement mode.", "explain",
                ["industrial floor slip trip"], found_in={"section": "1.0", "quote": "Walking in the plant, shop floor"}),
        km_item("K03", "staircases and ladders", "equipment", "in_hira", "Climbing equipment/routes.", "detail",
                ["industrial staircase handrail", "portable ladder safe use"],
                found_in={"section": "1.0", "quote": "climbing up and down staircases and ladders"}),
        km_item("K04", "Slip and Fall", "hazard", "in_hira", "Sole identified hazard.", "detail",
                ["slip fall sprain fracture"], found_in={"section": "5.0", "quote": "Slip and Fall"}),
        km_item("K05", "Use of PPEs", "control", "in_hira", "PPE control.", "explain", ["PPE footwear industrial"],
                found_in={"section": "6.0", "quote": "Use of PPEs."}, prereqs=["K10"]),
        km_item("K06", "Pre-job safety discussion", "control", "in_hira", "Briefing control.", "explain", ["toolbox talk"],
                found_in={"section": "6.0", "quote": "Safety aspects including behavior aspects are discussed before start of the job."}),
        km_item("K07", "Hand rails", "control", "in_hira", "Stair access control.", "explain", ["handrail Factories Act 32"],
                found_in={"section": "6.0", "quote": "Use of hand rails"}, prereqs=["K11"]),
        km_item("K08", "Good housekeeping / caution boards / training", "control", "in_hira", "Slip prevention.", "explain",
                ["housekeeping caution boards"], found_in={"section": "6.0", "quote": "Housekeeping"}),
        km_item("K09", "Section 32 Factories Act 1948", "standard", "in_hira", "Cited for access.", "detail",
                ["Factories Act section 32"], found_in={"section": "legal verbatim", "quote": "Section 32 of factories act 1948 for access"}),
        km_item("K10", "SG-18 PPE Management", "standard", "in_hira", "Cited PPE guideline.", "explain",
                ["SG-18 PPE"], found_in={"section": "legal verbatim", "quote": "SG-18(PPE Management)"}),
        km_item("K11", "SG-02 Working at height", "standard", "in_hira", "Cited height guideline.", "explain",
                ["SG-02 working at height"], found_in={"section": "legal verbatim", "quote": "Working at height SG-02"}),
        km_item("K12", "all zones of the plant", "concept", "in_hira", "Scope.", "explain",
                ["plant-wide access HIRA"], found_in={"section": "2.0", "quote": "all zones of the plant"}),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    tdocs = [
        topic("K01", "Walking and climbing during instrumentation maintenance", "system",
              "Moving on floors and using stairs/ladders while doing maintenance jobs.",
              "Necessary access to reach instruments across the plant.",
              "All plant zones where instrumentation staff walk and climb.",
              [S["sec32"], S["hse_ladder"], S["osha_fall"]], "high",
              how="Workers walk routes and use fixed stairs or ladders to reach job points; footing failures cause injury.",
              hazards=["Slip/fall injuries: muscle pull, sprains, fracture, cuts"],
              safeguards=["Housekeeping, handrails, PPE, proper ladders, pre-job briefing."],
              failure=["Wet/uneven floors", "Missing handrail use", "Improper ladder"],
              why_humans="Instruments are distributed; access is unavoidable."),
        topic("K02", "Shop-floor walking", "concept",
              "Pedestrian movement on industrial floors.",
              "Reach workplaces and equipment.",
              "Plant floors and gangways.",
              [S["sec32"], S["osha_fall"]], "medium", how="Workers traverse marked/unmarked routes carrying tools."),
        topic("K03", "Staircases and ladders", "equipment",
              "Fixed stairs and portable/fixed ladders used for vertical access.",
              "Provide means of access between levels.",
              "Throughout plant structures.",
              [S["sec32"], S["hse_ladder"]], "high",
              how="Stairs with handrails; ladders set securely with three points of contact.",
              hazards=["Falls from height", "Missed footing"],
              safeguards=["Handrails, inspect ladders, correct angle/footing."],
              failure=["Damaged rungs", "Unsecured ladder"],
              why_humans="Maintenance often requires level changes.",
              operating=[nf("n/a", "n/a", "access equipment duty rating is equipment-specific", S["hse_ladder"]["url"], S["hse_ladder"]["publisher"])]),
        slip_topic("K04"),
        ppe_topic("K05"),
        prejob_topic("K06"),
        topic("K07", "Hand rails", "control",
              "Use handrails when climbing/descending stairs.",
              "Reduces fall likelihood on stairs.",
              "Stairways on access routes.",
              [S["sec32"]], "high", how="Maintain grip on handrail while moving on stairs."),
        house_topic("K08"),
        std_topic("K09", "Factories Act 1948 Section 32",
                  "Law on floors, stairs and means of access.", "Cited legal basis for this HIRA.",
                  {"issuer": "Government of India", "version_or_date": "Part B", "who_applies": "Factory",
                   "clause_summary": "Floors/stairs sound and slip-free; handrails; safe access; fencing where work at height.",
                   "link": S["sec32"]["url"]}, [S["sec32"], S["fac_pdf"]]),
        std_topic("K10", "SG-18 PPE", "MoS PPE guideline.", "Cited other requirement.",
                  {"issuer": "Ministry of Steel", "version_or_date": "Part B", "who_applies": "Steel plants",
                   "clause_summary": "PPE management system.", "link": S["steel_sg"]["url"]}, [S["steel_sg"]]),
        std_topic("K11", "SG-02 Working at height", "MoS working-at-height guideline.", "Cited other requirement.",
                  {"issuer": "Ministry of Steel", "version_or_date": "Part B", "who_applies": "Steel plants",
                   "clause_summary": "Controls for work at height.", "link": S["steel_sg"]["url"]}, [S["steel_sg"]]),
        topic("K12", "All zones scope", "concept",
              "HIRA applies plant-wide.", "Defines geographic breadth.", "All plant zones.",
              [S["steel_process"]], "medium", how="Scope text says all zones of the plant."),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    # Note: extract has risk ratings for hazard 1 and 2 but only 1 hazard id — deviation
    controls = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no") or cg.get("applies_to") or "?"
        for i, c in enumerate(cg.get("controls") or [], 1):
            controls.append((str(hno), i, c))
    hazard_notes = [
        ("5.0 Hazard identification, Hazard 1", "Hazard 1: Slip and Fall | Muscle pull /sprains/fracture/cut.",
         "Slipping or falling can cause muscle pull, sprains, fracture or cuts.",
         ["K04.hazards_to_people"], ["Fall height assumptions"], None),
    ]
    # If ratings mention hazard 2, note deviation in overall
    control_notes = []
    for hno, i, c in controls:
        tops = ["K06.one_line"] if "behavior" in c.lower() or "Safety aspects" in c else ["K05.one_line"] if "PPE" in c else ["K07.one_line"] if "hand rail" in c.lower() or "handrail" in c.lower() else ["K08.one_line"]
        control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], None))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Walking on plant floors and climbing stairs/ladders while doing maintenance jobs, plant-wide.",
        "All zones of the plant.",
        hazard_notes, control_notes,
        "Cites Factories Act s.32 for access, SG-02 working at height, SG-18 PPE (from risk_assessment verbatim).",
        "Access/movement HIRA with slip/fall as core hazard; controls are briefing, PPE, handrails and housekeeping; ratings reported as stored.",
        [
            {"claim": "Handrail/PPE/housekeeping address slip/fall injuries.", "check": "K04 vs K05/K07/K08", "result": "consistent"},
            {"claim": "Section 32 citation matches access/handrail theme.", "check": "K09 vs K07", "result": "consistent"},
            {"claim": "Risk ratings list hazard 2 while hazard_identification has only hazard 1.", "check": "extract risk_ratings vs hazards", "result": "questionable"},
            {"claim": "Blank incidents vs likelihood.", "check": "section 4 vs K20", "result": "cannot_tell"},
        ],
        ["legal section empty — used verbatim", "risk_ratings reference hazard 2 without matching hazard row"],
        {"identity.doc_ref": "header.ref", "identity.title": "header.title", "identity.department": "Instrumentation Department",
         "site.zones": "all zones", "job.steps_in_order": "walking/climbing during maintenance", "people.roles_at_risk": "HIRA 3.0",
         "substances_on_site": "none named", "controls": "HIRA 6.0", "legal_copies": "s.32 / SG-02 / SG-18",
         "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K03.one_line", "K04.one_line", "K09.one_line", "K21.one_line", "K11.one_line"],
    )


def build_hira_14(cache) -> dict:
    ex = load_extract("hira_14")
    ref = "QSHE-H-C&I-G-14"
    items = [
        km_item("K01", "Installation/fabrication/repair of instrumentation items", "system", "in_hira", "Whole activity.", "detail",
                ["instrument installation fabrication", "impulse line laying junction box"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "impulse lines", "equipment", "in_hira", "Named work item.", "detail",
                ["impulse tubing installation"], found_in={"section": "1.0", "quote": "Laying/repair of impulse lines"}),
        km_item("K03", "Junction box / pull box / canopy / instrument stand", "equipment", "in_hira", "Named hardware.", "detail",
                ["instrument junction box installation"], found_in={"section": "1.0", "quote": "Junction box, pull box, canopy, instrument stand"}),
        km_item("K04", "Slip and Fall", "hazard", "in_hira", "Hazard 1.", "detail", ["slip fall"],
                found_in={"section": "5.0 H1", "quote": "Slip and Fall"}),
        km_item("K05", "Contact with live wires", "hazard", "in_hira", "Hazard 2.", "detail",
                ["electrical shock burns live wires"], found_in={"section": "5.0 H2", "quote": "Contact with live wires"}),
        km_item("K06", "Material handling", "hazard", "in_hira", "Hazard 3.", "detail",
                ["manual material handling injury"], found_in={"section": "5.0 H3", "quote": "Material handling"}),
        km_item("K07", "Gas cylinders / Oxygen cylinder", "hazard", "in_hira", "Hazard 4.", "detail",
                ["oxygen cylinder burn hazard welding"], found_in={"section": "5.0 H4", "quote": "Gas cylinders/Oxygen cylinder"}),
        km_item("K08", "Electrical isolation / earthing / insulated tools", "control", "in_hira", "Electrical controls.", "detail",
                ["electrical isolation LOTO insulated tools"], found_in={"section": "6.0 H2", "quote": "Electrical supply is to be isolated."}),
        km_item("K09", "PPE", "control", "in_hira", "PPE listed.", "explain", ["PPE shoes gloves dust mask"],
                found_in={"section": "6.0", "quote": "Use of PPEs like shoes, hand gloves, dust mask, etc."}),
        km_item("K10", "Clearance/Permit from competent authority", "control", "in_hira", "Permit control.", "explain",
                ["permit to work clearance"], found_in={"section": "6.0 H2", "quote": "Proper clearance/Permit to be taken from competent authority as applicable."}),
        km_item("K11", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before start of the job."}),
        km_item("K12", "Housekeeping / hand rails", "control", "in_hira", "Slip controls.", "explain",
                ["housekeeping handrails"], found_in={"section": "6.0 H1", "quote": "Ensuring good housekeeping at the work spot."}),
        km_item("K13", "CEA / electrical safety practices", "standard", "prerequisite", "Electrical work context.", "explain",
                ["CEA electrical safety regulations"], needed_by=["K05", "K08"]),
        km_item("K14", "Gas cylinder / oxygen safety", "concept", "prerequisite", "Explains hazard 4.", "detail",
                ["oxygen cylinder fire hazard"], needed_by=["K07"]),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    tdocs = [
        topic("K01", "Instrumentation installation/fabrication/repair", "system",
              "Lay/repair impulse lines and install/repair junction boxes, pull boxes, canopies and stands.",
              "Builds and maintains the physical infrastructure for field instruments.",
              "All sections (scope text truncated in extract).",
              [S["steel_process"], S["osha_electrical"], S["control_impulse"]], "high",
              how="Fabricate/route tubing and enclosures, terminate cables, mount stands; may involve electrical and hot-work energies.",
              hazards=["Slip/fall", "Electric shock/burns", "Handling injuries", "Cylinder/oxygen fire burns"],
              safeguards=["Briefing, PPE, isolation, permits, housekeeping, qualified electrical workers."],
              failure=["Working live", "Poor housekeeping", "Unsafe lifting"],
              why_humans="New installs and repairs are manual craft work."),
        impulse_topic("K02"),
        topic("K03", "Junction box / pull box / canopy / instrument stand", "equipment",
              "Enclosures and supports for field wiring and instruments.",
              "Protect terminations and support instruments.",
              "Throughout plant instrument installations.",
              [S["osha_electrical"], S["steel_process"]], "high",
              how="Boxes terminate cables; stands support transmitters; canopies weather-protect devices.",
              hazards=["Contact with energised conductors inside boxes", "Handling/crush injuries while mounting"],
              safeguards=["Isolate supply; qualified persons; lifting aids."],
              failure=["Undetected live circuits", "Insecure mounting"],
              why_humans="Installation and repair require opening and handling these items."),
        slip_topic("K04"),
        topic("K05", "Contact with live wires", "hazard",
              "Touching energised conductors causing shock or burns.",
              "Unwanted event during JB/panel/cable work.",
              "At junction boxes and supply points.",
              [S["osha_electrical"], S["osha_loto"], S["cea_regs"]], "high",
              hazards=["Electric shock", "Electrical burns"],
              safeguards=["Isolate, verify dead, insulated tools, rubber gloves, qualified persons."]),
        topic("K06", "Material handling injuries", "hazard",
              "Cut, crush, muscle pull or sprain while lifting/moving materials.",
              "Unwanted outcome of manual handling during install/repair.",
              "At work spots where tubing, boxes and stands are moved.",
              [S["material_handling"], SX["sec34"]], "high",
              hazards=["Cut/crush injury", "Muscle pull/sprains"],
              safeguards=["Proper tools/tackles, team lifts, training."]),
        topic("K07", "Gas/oxygen cylinder burn hazard", "hazard",
              "Fire/burn risk associated with gas cylinders especially oxygen during fabrication.",
              "Unwanted event if cylinders are mishandled near ignition/oil.",
              "Where cutting/welding gases support fabrication.",
              [SX["gcr"], S["steel_sg"]], "high",
              hazards=["Burns from fire/explosion or oxygen-enriched fire"],
              safeguards=["Cylinder rules, keep oils away from oxygen, secure cylinders, trained users."]),
        topic("K08", "Electrical isolation, earthing, insulated tools", "control",
              "Make circuits safe before work and use insulating methods.",
              "Prevents shock/burns from live parts.",
              "At electrical supply and JB/panels.",
              [S["osha_loto"], S["osha_electrical"], S["cea_regs"]], "high",
              how="Isolate supply, verify, earth as required, use insulated tools and rubber gloves."),
        ppe_topic("K09"),
        topic("K10", "Clearance / Permit", "control",
              "Obtain clearance/permit from competent authority before applicable electrical/install work.",
              "Administrative gate for hazardous energy work.",
              "Before starting jobs requiring PTW.",
              [S["steel_sg"]], "medium", how="Request, receive and close permit per plant procedure."),
        prejob_topic("K11"),
        house_topic("K12"),
        std_topic("K13", "Electrical safety regulations (CEA / general)",
                  "Rules and practices for safe work on electrical apparatus.",
                  "Background for live-wire controls.",
                  {"issuer": "CEA / general electrical safety practice", "version_or_date": "Part B",
                   "who_applies": "Electrical workers", "clause_summary": "Safe isolation, competent persons, protective equipment.",
                   "link": S["cea_regs"]["url"]}, [S["cea_regs"], S["osha_electrical"]]),
        topic("K14", "Oxygen/gas cylinder safety concept", "concept",
              "Cylinders store compressed gases; oxygen strongly supports combustion.",
              "Explains hazard 4 in fabrication contexts.",
              "Wherever cylinders support hot work.",
              [SX["gcr"], S["steel_sg"]], "high",
              how="Store/secure upright; control ignition; keep oxygen away from oils/grease."),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Slip and Fall | Muscle pull /sprains/fracture", "Footing failures cause musculoskeletal and cut injuries.",
         ["K04.hazards_to_people"], ["Routes used"], None),
        ("5.0 Hazard 2", "Contact with live wires | Shock, burns", "Energised conductors can shock or burn.",
         ["K05.hazards_to_people", "K08.one_line"], ["Voltage levels"], None),
        ("5.0 Hazard 3", "Material handling | Cut, crush, muscle pull, sprains", "Manual handling can injure.",
         ["K06.hazards_to_people"], ["Weight limits practiced"], None),
        ("5.0 Hazard 4", "Gas cylinders/Oxygen cylinder | Burns", "Cylinder/oxygen mishaps can cause burns.",
         ["K07.hazards_to_people", "K14.one_line"], ["Which gases used on these jobs"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            tops = ["K11.one_line"] if "behavior" in c.lower() or "Safety aspects" in c else ["K08.one_line"] if "Electrical" in c or "earth" in c.lower() or "insulated" in c.lower() or "Rubber" in c else ["K10.one_line"] if "clearance" in c.lower() or "Permit" in c else ["K09.one_line"] if "PPE" in c else ["K12.one_line"]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], None))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Install/fabricate/repair impulse lines, junction/pull boxes, canopies and instrument stands.",
        ex.get("scope") or "all sections including (truncated in extract)",
        hazard_notes, control_notes,
        "Legal/risk sections largely missing in extract — plant must confirm citations in Part B.",
        "Fabrication/install HIRA covering slip, electricity, handling and cylinders; electrical isolation and PPE dominate controls; risk ratings missing in extract.",
        [
            {"claim": "Electrical isolation controls address live-wire hazard.", "check": "K08 vs K05", "result": "consistent"},
            {"claim": "Hazards 3–4 lack dedicated control rows in extract.", "check": "existing_controls vs hazards 3–4", "result": "questionable"},
            {"claim": "Risk ratings/assessment missing.", "check": "extract risk_ratings empty", "result": "cannot_tell"},
        ],
        ["risk_assessment and risk_ratings missing", "hazards 3–4 without dedicated controls", "activity/scope text truncated", "legal empty"],
        {"identity.doc_ref": "header.ref", "identity.title": "header.title", "identity.department": "Instrumentation Department",
         "site.zones": "all sections including (truncated)", "job.steps_in_order": "install/fabricate/repair steps",
         "people.roles_at_risk": "HIRA 3.0", "substances_on_site": "oxygen/gas cylinders if used", "controls": "HIRA 6.0",
         "legal_copies": "not extracted — confirm", "people.contractor_rules": "contract workmen",
         "job.competent_authority": "HIRA clearance/permit wording", "job.permit_process": "HIRA clearance/permit"},
        ["K01.one_line", "K03.one_line", "K05.one_line", "K08.one_line", "K21.one_line", "K04.one_line"],
        extra_q=[{"id": "Q11", "question": "Provide the missing risk ratings and method for hazards 1–4.", "why_it_matters": "Extract has empty risk_ratings.", "fills_part_b_field": "organisation_context.risk_method.rated_by_and_date", "priority": 1}],
    )


def build_hira_15(cache) -> dict:
    ex = load_extract("hira_15")
    ref = "QSHE-H-C&I-G-15"
    items = [
        km_item("K01", "Maintenance of instruments in Benzol products systems", "system", "in_hira", "Whole activity.", "detail",
                ["benzol instrument maintenance", "benzene byproduct instrumentation"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K07"]),
        km_item("K02", "Benzol products systems", "system", "in_hira", "Process context.", "detail",
                ["benzol recovery plant coke oven"], found_in={"section": "1.0", "quote": "Benzol products systems"}, prereqs=["K04"]),
        km_item("K03", "field instruments on benzol service", "equipment", "in_hira", "Equipment maintained.", "detail",
                ["instrument calibration benzol"], found_in={"section": "1.0", "quote": "instruments in Benzol products systems"}, prereqs=["K07"]),
        km_item("K04", "Benzene / benzol products", "substance", "in_hira", "Primary toxic substance.", "detail",
                ["benzene SDS carcinogen", "benzol coke oven byproduct"],
                found_in={"section": "1.0 / legal", "quote": "Benzol products / benzene"}),
        km_item("K05", "Contact with fumes / vapors", "hazard", "in_hira", "Hazard 1.", "detail",
                ["benzene vapour inhalation"], found_in={"section": "5.0 H1", "quote": "Contact with fumes /vapors."}, prereqs=["K04"]),
        km_item("K06", "Contact with hazardous Liquid", "hazard", "in_hira", "Hazard 2.", "detail",
                ["benzene liquid skin contact"], found_in={"section": "5.0 H2", "quote": "Contact with hazardous Liquid."}, prereqs=["K04"]),
        km_item("K07", "impulse line", "equipment", "in_hira", "Isolation/drain target.", "detail",
                ["impulse line benzol"], found_in={"section": "6.0 H1 C2", "quote": "Isolation and draining of impulse line prior to commencement of job."}),
        km_item("K08", "Slip & Fall", "hazard", "in_hira", "Hazard 3.", "detail", ["slip fall"],
                found_in={"section": "5.0 H3", "quote": "Slip & Fall"}),
        km_item("K09", "Pre-job safety discussion", "control", "in_hira", "H1 C1.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before the start of the work."}),
        km_item("K10", "Isolation and draining of impulse line", "control", "in_hira", "H1 C2.", "detail",
                ["isolate drain benzol"], found_in={"section": "6.0 H1 C2", "quote": "Isolation and draining of impulse line prior to commencement of job."}, prereqs=["K07"]),
        km_item("K11", "PPE + MSDS guidelines", "control", "in_hira", "PPE and SDS controls.", "detail",
                ["PPE benzene", "MSDS benzol"], found_in={"section": "6.0 H2", "quote": "Following Guidelines of MSDS for relevant material while working"}),
        km_item("K12", "Housekeeping / caution / training", "control", "in_hira", "Slip control.", "explain",
                ["housekeeping"], found_in={"section": "6.0 H3", "quote": "Housekeeping, Caution boards , Training on safe practice"}),
        km_item("K13", "Factories Act Second Schedule benzene limit", "standard", "in_hira", "Cited exposure limit.", "detail",
                ["Factories Act schedule II benzene"], found_in={"section": "legal verbatim", "quote": "Exposure to benzene maximum 10 ppm TWA. Second schedule of factories Act."}),
        km_item("K14", "SG-04 / SG-18", "standard", "in_hira", "Cited guidelines.", "explain",
                ["SG-04 SG-18"], found_in={"section": "legal verbatim", "quote": "SG-04, PPE Management- SG 18"}),
        km_item("K15", "COCCP", "acronym", "in_hira", "Scope.", "define", ["COCCP"], found_in={"section": "2.0", "quote": "COCCP"}),
        km_item("K16", "MSDS", "method", "in_hira", "Cited control method.", "explain", ["SDS sections workplace"],
                found_in={"section": "6.0 H2", "quote": "Following Guidelines of MSDS"}),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    glossary = [gloss("K15", "COCCP", "Coke-oven by-product / coal-chemical plant area (confirm official expansion).", S["steel_sg"], expansion="missing")] + glossary
    tdocs = [
        topic("K01", "Instrument work on benzol product systems", "system",
              "Maintain/replace/calibrate instruments on benzol product services.",
              "Keeps by-product chemical instrumentation functioning.",
              "COCCP benzol systems.",
              [S["niosh_benzene"], S["steel_sg"]], "high",
              how="Isolate/drain impulse lines, service instruments, follow SDS, restore.",
              hazards=["Vapour inhalation", "Liquid contact burns/irritation", "Slip/fall"],
              safeguards=["Isolation/drain, PPE, SDS, housekeeping."],
              failure=["Opening live benzol connections"],
              why_humans="Calibration and replacement."),
        topic("K02", "Benzol products systems", "system",
              "Process systems recovering/handling benzol (BTX) products from coke-oven by-products.",
              "Produce/handle aromatic chemical products.",
              "COCCP by-product area.",
              [S["niosh_benzene"], S["steel_process"]], "high",
              how="Absorption/distillation and storage/transfer of benzol products with instruments on lines.",
              hazards=["Benzene exposure", "Flammability"],
              safeguards=["Closed systems, ventilation, PPE, exposure monitoring."],
              failure=["Leaks at seals/instruments"]),
        topic("K03", "Instruments on benzol service", "equipment",
              "Field instruments connected to benzol product lines.",
              "Measure/control the process.",
              "On benzol piping/vessels in COCCP.",
              [S["control_impulse"], S["niosh_benzene"]], "high",
              how="Impulse/process connection to sensor; service requires break-in.",
              hazards=["Release of benzene-containing fluid/vapour"],
              safeguards=["Isolate/drain; PPE; SDS."],
              failure=["Leak on opening"],
              why_humans="Maintenance/calibration.",
              operating=[nf("process", "bar", "design of benzol service", S["control_impulse"]["url"], S["control_impulse"]["publisher"])]),
        topic("K04", "Benzene / benzol products", "substance",
              "Aromatic hydrocarbon products containing benzene; carcinogenic and flammable.",
              "By-product chemical stream in coke-oven plants.",
              "Benzol product systems in COCCP.",
              [S["niosh_benzene"], S["osha_benzene"], SX["fac_sch2"]], "high",
              operating=[
                  nf("0.5", "ppm", "Factories Act Sch II benzene TWA (current published mirrors)", SX["fac_sch2"]["url"], SX["fac_sch2"]["publisher"]),
                  nf("0.1", "ppm", "NIOSH REL benzene TWA", S["niosh_benzene"]["url"], S["niosh_benzene"]["publisher"]),
                  nf("1", "ppm", "OSHA PEL benzene TWA", S["osha_benzene"]["url"], S["osha_benzene"]["publisher"]),
              ],
              hazards=["Inhalation systemic toxicity/carcinogenicity", "Skin absorption", "Eye/airway irritation", "Fire"],
              substance_extras={
                  "composition": "Benzol products are BTX-rich mixtures — confirm plant composition/SDS.",
                  "toxic_limits": [
                      nf("0.5", "ppm", "Factories Act Sch II TWA (published mirrors)", SX["fac_sch2"]["url"], SX["fac_sch2"]["publisher"]),
                      nf("25", "ppm", "Factories Act Sch II STEL (published mirrors)", SX["fac_sch2"]["url"], SX["fac_sch2"]["publisher"]),
                  ],
                  "flammable_range": "Benzene LEL ~1.2% UEL ~7.8% (NIOSH) — confirm SDS.",
                  "density_vs_air": "Vapour denser than air near spills.",
                  "odour": "Sweet aromatic — not a safe warning for chronic exposure.",
                  "health_effects": "Acute irritation/CNS effects; chronic haematological cancer risk.",
                  "first_aid": "Fresh air; remove contaminated clothing; medical care per SDS.",
              },
              safeguards=["Exposure control, PPE, medical surveillance as required."],
              confusions=["HIRA cites 10 ppm TWA; current Sch II mirrors list 0.5 ppm TWA — plant must confirm which controlled text applies (do not re-rate)."]),
        topic("K05", "Fume/vapour contact (benzol)", "hazard",
              "Airborne benzol/benzene vapours irritating eyes/airways and posing systemic risk.",
              "Unwanted exposure during instrument opening.",
              "Near opened connections and vents.",
              [S["niosh_benzene"]], "high",
              hazards=["Irritation of eyes, nose, throat", "Systemic benzene exposure"],
              safeguards=["Isolate/drain; respiratory PPE per SDS; ventilation."]),
        topic("K06", "Hazardous liquid contact (benzol)", "hazard",
              "Skin/eye contact with benzol liquids causing irritation/burns pathway as listed.",
              "Unwanted splash/contact during break-in.",
              "At manifolds and drains.",
              [S["niosh_benzene"]], "high",
              hazards=["Burns/irritation to contact areas", "Skin absorption"],
              safeguards=["Gloves, face shield, apron; SDS first aid."]),
        impulse_topic("K07"),
        slip_topic("K08"),
        prejob_topic("K09"),
        topic("K10", "Isolation and draining of impulse line", "control",
              "Empty and isolate tubing before opening.", "Prevents vapour/liquid release.", "At benzol instrument manifolds.",
              [S["control_impulse"], S["niosh_benzene"]], "high", how="Isolate, drain to safe collection, verify, open."),
        topic("K11", "PPE and MSDS follow-through", "control",
              "Wear listed PPE and follow the material SDS.",
              "Controls residual exposure after isolation.",
              "At the job point.",
              [S["niosh_benzene"], S["steel_sg"]], "high",
              how="Select PPE from SDS; follow handling/first-aid guidance."),
        house_topic("K12"),
        std_topic("K13", "Factories Act Second Schedule – benzene",
                  "Statutory workplace exposure schedule including benzene.",
                  "Cited exposure limit instrument.",
                  {"issuer": "Factories Act 1948 Sch II", "version_or_date": "Confirm plant controlled text — HIRA says 10 ppm TWA; published mirrors show 0.5 ppm TWA",
                   "who_applies": "Factories", "clause_summary": "Permissible levels of chemical substances; benzene listed with TWA/STEL.",
                   "link": SX["fac_sch2"]["url"]}, [SX["fac_sch2"], S["fac_pdf"]]),
        std_topic("K14", "SG-04 / SG-18", "MoS PTW and PPE guidelines.", "Cited other requirements.",
                  {"issuer": "Ministry of Steel", "version_or_date": "Part B", "who_applies": "Steel plants",
                   "clause_summary": "PTW for O&M; PPE management.", "link": S["steel_sg"]["url"]}, [S["steel_sg"]]),
        topic("K16", "MSDS / SDS method", "method",
              "Manufacturer document describing substance hazards and controls.",
              "Informs PPE and handling during benzol work.",
              "Referenced at the job via plant SDS library.",
              [S["niosh_benzene"]], "high",
              how="Read hazards, PPE, first aid and spill guidance before break-in.",
              method_extras={"steps": ["Obtain current SDS", "Identify PPE/controls", "Apply during job", "Use first-aid guidance if exposure"],
                             "scales": "Exposure limits on SDS may differ from Factories Act — plant legal register decides.",
                             "how_results_read": "SDS is guidance for the substance; plant procedures still govern the job."}),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Contact with fumes /vapors | Irritation of eyes, nose, throat",
         "Benzol vapours can irritate eyes/airways.", ["K05.hazards_to_people", "K04.substance_extras"], ["Monitoring methods"], None),
        ("5.0 Hazard 2", "Contact with hazardous Liquid | Burns/Irritation",
         "Liquid contact can irritate/burn skin areas.", ["K06.hazards_to_people", "K04.hazards_to_people"], ["Which liquids"], None),
        ("5.0 Hazard 3", "Slip & Fall | Sprain, Cut, Fracture", "Footing failures cause injuries.",
         ["K08.hazards_to_people", "K12.one_line"], ["Floor conditions"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            tops = ["K09.one_line"] if "behavior" in c.lower() or "Safety aspects" in c else ["K10.one_line", "K07.how_it_works"] if "Isolation" in c else ["K11.one_line", "K16.one_line"] if "MSDS" in c or "PPE" in c or "PPEs" in c else ["K12.one_line"]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"],
                                  ["[inference from K10.one_line, K05.hazards_to_people] Isolation/drain reduces vapour release before PPE is relied on."] if "Isolation" in c else None))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Maintain/replace/calibrate instruments on benzol product systems in COCCP.",
        "COCCP.",
        hazard_notes, control_notes,
        "Cites benzene exposure (HIRA text 10 ppm TWA) under Factories Act Second Schedule, plus SG-04 and SG-18.",
        "Benzol instrument HIRA focuses on vapour/liquid exposure and slip/fall; isolation/drain, PPE/SDS and housekeeping are key; benzene limit citation needs plant confirmation vs current Sch II.",
        [
            {"claim": "Isolation/drain addresses vapour/liquid release.", "check": "K10 vs K05/K06", "result": "consistent"},
            {"claim": "HIRA 10 ppm TWA vs current Sch II 0.5 ppm TWA mirrors.", "check": "K13 extras vs HIRA quote", "result": "questionable"},
            {"claim": "Blank incidents vs Very unlikely.", "check": "section 4 vs K20", "result": "cannot_tell"},
        ],
        ["legal section empty — used verbatim", "benzene 10 ppm in HIRA vs 0.5 ppm in current Sch II mirrors — flagged questionable, not re-rated"],
        {"identity.doc_ref": "header.ref", "identity.title": "header.title", "identity.department": "Instrumentation Department",
         "site.zones": "COCCP", "job.steps_in_order": "HIRA 1.0 + isolation/drain", "people.roles_at_risk": "HIRA 3.0",
         "substances_on_site": "benzol/benzene products", "controls": "HIRA 6.0", "legal_copies": "Sch II benzene / SG-04 / SG-18",
         "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K04.one_line", "K05.one_line", "K10.one_line", "K15.definition", "K21.one_line"],
        extra_q=[{"id": "Q11", "question": "Which benzene TWA does the plant apply (HIRA 10 ppm vs current Sch II 0.5 ppm) and where is the controlled text?", "why_it_matters": "Cross-check found a questionable limit mismatch.", "fills_part_b_field": "organisation_context.legal_copies", "priority": 1}],
    )


def build_hira_16(cache) -> dict:
    ex = load_extract("hira_16")
    ref = "QSHE-H-C&I-G-16"
    items = [
        km_item("K01", "Maintenance/calibration of gas analyzers including calibration cylinders", "system", "in_hira", "Whole activity.", "detail",
                ["gas analyzer calibration cylinders", "process analyzer maintenance"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "gas analyzers", "equipment", "in_hira", "Primary equipment.", "detail",
                ["process gas analyzer maintenance"], found_in={"section": "1.0", "quote": "gas analyzers"}),
        km_item("K03", "calibration gas cylinders", "equipment", "in_hira", "Handled during calibration.", "detail",
                ["calibration gas cylinder handling"], found_in={"section": "1.0", "quote": "calibration gas cylinders"}),
        km_item("K04", "calibration gases (CO, H2, mixtures)", "substance", "in_hira", "Gases in cylinders/sample.", "detail",
                ["calibration gas CO H2 hazards"], found_in={"section": "6.0", "quote": "portable gas meter (CO, H2, O2 )"}),
        km_item("K05", "Inhalation of gases and vapors", "hazard", "in_hira", "Hazard 1.", "detail",
                ["gas poisoning analyzer room"], found_in={"section": "5.0 H1", "quote": "Inhalation of gases and vapors."}),
        km_item("K06", "Gas cylinder handling", "hazard", "in_hira", "Hazard 2.", "detail",
                ["cylinder handling crush burn"], found_in={"section": "5.0 H2", "quote": "Gas cylinder handling and usage"}),
        km_item("K07", "Slip & Fall", "hazard", "in_hira", "Hazard 3.", "detail", ["slip fall"],
                found_in={"section": "5.0 H3", "quote": "Slip & Fall"}),
        km_item("K08", "Portable gas meter (CO, H2, O2)", "control", "in_hira", "Atmosphere check.", "detail",
                ["portable multi gas detector"], found_in={"section": "6.0 H1 C3", "quote": "calibrated portable gas meter (CO, H2, O2 )"}),
        km_item("K09", "Clearances / shutdowns / sample isolation", "control", "in_hira", "Work authorisation & isolation.", "detail",
                ["analyzer clearance sample isolation"], found_in={"section": "6.0 H1 C2", "quote": "necessary clearances / shutdowns"}),
        km_item("K10", "Cylinder handling controls (trolley, soap test, no flames)", "control", "in_hira", "Cylinder safety.", "detail",
                ["gas cylinder trolley soap leak test"], found_in={"section": "6.0 H2", "quote": "Cylinder is to be transported in a trolley"}),
        km_item("K11", "Ventilation / wait 5 minutes after door open", "control", "in_hira", "Room entry control.", "detail",
                ["analyzer room ventilation entry delay"], found_in={"section": "6.0 H1 C4", "quote": "only enter the room after 5 minutes"}),
        km_item("K12", "Gas Cylinder Rules 2016 / SG-01 / SG-18 / Section 36 / Sch II CO", "standard", "in_hira", "Legal citations.", "detail",
                ["Gas Cylinder Rules 2016", "Section 36 factories", "SG-01 gas cylinders"],
                found_in={"section": "legal verbatim", "quote": "Gas cylinder rules 2016."}),
        km_item("K13", "QSHE-P-Q-C&I-03 work procedure", "method", "in_hira", "Named calibration procedure.", "explain",
                ["instrument calibration procedure"], found_in={"section": "1.0", "quote": "work procedure vide Ref: QSHE-P-Q-C&I-03"}),
        km_item("K14", "PPE", "control", "in_hira", "PPE usage.", "explain", ["PPE analyzer work"],
                found_in={"section": "6.0", "quote": "Usage of PPEs"}),
        km_item("K15", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before start of the job."}),
        km_item("K16", "Housekeeping / caution / training", "control", "in_hira", "Slip control.", "explain",
                ["housekeeping"], found_in={"section": "6.0 H3", "quote": "Housekeeping, Caution boards , Training on safe practice"}),
        km_item("K17", "Carbon monoxide", "substance", "prerequisite", "Named in meter and Sch II.", "detail",
                ["carbon monoxide exposure limits"], needed_by=["K04", "K08", "K12"]),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    glossary = [gloss("K13", "QSHE-P-Q-C&I-03", "Plant work procedure referenced for analyzer calibration; contents are Part B.", S["steel_sg"], expansion="missing")] + glossary
    tdocs = [
        topic("K01", "Gas analyzer maintenance with calibration cylinders", "system",
              "Maintain/replace/calibrate gas analyzers and handle their calibration cylinders.",
              "Keeps gas analysis trustworthy for process/safety decisions.",
              "Analyzer rooms/panels across the plant.",
              [SX["gcr"], SX["niosh_co"], S["steel_sg"]], "high",
              how="Clearances/shutdowns, atmosphere checks, sample isolation, calibrate with cylinders, store cylinders safely.",
              operating=[nf("5", "minutes", "HIRA administrative wait after opening door before entry", S["steel_sg"]["url"], S["steel_sg"]["publisher"])],
              hazards=["Gas poisoning/irritation", "Cylinder handling injuries", "Slip/fall"],
              safeguards=["PTW/clearance, portable gas meter, ventilation, trolley transport, PPE."],
              failure=["Entering without atmosphere check", "Dropping cylinders"],
              why_humans="Analyzers drift and cylinders must be changed."),
        topic("K02", "Gas analyzers", "equipment",
              "Instruments that measure composition of process or ambient gases.",
              "Provide readings for control, compliance or safety.",
              "Analyzer shelters/rooms and field analyzer panels.",
              [S["epa_stack"], S["steel_process"]], "high",
              how="Sample conditioning and detectors measure target gases; calibration gases check accuracy.",
              hazards=["Sample line gases", "Calibration gas release in rooms"],
              safeguards=["Isolate samples; ventilate; meter checks."],
              failure=["Sample leak into room"],
              why_humans="Calibration and repair."),
        topic("K03", "Calibration gas cylinders", "equipment",
              "Pressurised cylinders containing known gas mixtures for analyzer calibration.",
              "Provide reference gas to the analyzer.",
              "Cylinder stores and analyzer rooms.",
              [SX["gcr"], S["steel_sg"]], "high",
              how="Regulator feeds calibration gas; unused cylinders stored secured.",
              hazards=["Physical crush/impact", "Gas release", "Fire with flammable mixtures"],
              safeguards=["Trolley transport, valve closed, leak check, no flames, return to cylinder room."],
              failure=["Dropping/rolling cylinders", "Heat exposure"],
              why_humans="Cylinders are changed and moved for calibration.",
              operating=[nf("high", "bar", "cylinder fill pressure is cylinder-specific — see stamp/SDS", SX["gcr"]["url"], SX["gcr"]["publisher"])]),
        topic("K04", "Calibration / sample gases", "substance",
              "Gases such as CO, H2, O2 mixtures used for calibration or present in samples.",
              "Enable analyzer verification; may be toxic/flammable.",
              "Cylinders and sample lines.",
              [SX["niosh_co"], SX["gcr"]], "high",
              hazards=["Toxic inhalation (e.g. CO)", "Flammability (e.g. H2)", "Oxygen deficiency/enrichment"],
              substance_extras={
                  "composition": "Mixture-specific — confirm cylinder labels/SDS in Part B.",
                  "toxic_limits": [nf("50", "ppm", "CO TWA commonly cited via Factories Act Sch II / OSHA PEL", SX["osha_co"]["url"], SX["osha_co"]["publisher"])],
                  "flammable_range": "Depends on mixture (H2 very wide flammable range) — see SDS.",
                  "density_vs_air": "Mixture-dependent.",
                  "odour": "CO odorless; do not rely on smell.",
                  "health_effects": "CO poisoning; H2 asphyxiant/flammable; O2 enrichment fire risk.",
                  "first_aid": "Fresh air; emergency response for CO poisoning per SDS/medical.",
              },
              safeguards=["Metering, ventilation, cylinder discipline."],
              operating=[nf("50", "ppm", "CO 8-h TWA (Factories Act Sch II / OSHA PEL references)", SX["fac_sch2"]["url"], SX["fac_sch2"]["publisher"])]),
        topic("K05", "Inhalation / gas poisoning", "hazard",
              "Breathing toxic or oxygen-displacing gases in analyzer areas.",
              "Unwanted exposure during calibration/maintenance.",
              "Analyzer rooms and near sample points.",
              [SX["niosh_co"], S["sec36"]], "high",
              hazards=["Gas poisoning", "Eye/nose/throat irritation"],
              safeguards=["Portable meter, wait/ventilate, isolate samples, PPE."]),
        topic("K06", "Cylinder handling injuries", "hazard",
              "Burns, cuts, crush, muscle injuries from cylinder movement/use.",
              "Unwanted physical harm while moving/using cylinders.",
              "Between cylinder room and analyzer room.",
              [SX["gcr"], S["material_handling"]], "high",
              hazards=["Crush/cut", "Muscle pull", "Burns if fire"],
              safeguards=["Trolley, no rolling on stairs, valve closed, no flames."]),
        slip_topic("K07"),
        topic("K08", "Portable gas meter (CO/H2/O2)", "control",
              "Calibrated portable detector used to check ambient conditions before work.",
              "Verifies atmosphere is safe to start.",
              "At analyzer room/job point.",
              [SX["niosh_co"], S["steel_sg"]], "high",
              how="Bump-test/calibrate meter; sample air; interpret CO/H2/O2 readings against plant limits.",
              operating=[nf("calibrated", "n/a", "HIRA requires appropriate calibrated meter", S["steel_sg"]["url"], S["steel_sg"]["publisher"])]),
        topic("K09", "Clearances, shutdowns, sample isolation", "control",
              "Authorisations and isolation of sample lines as required per analyzer.",
              "Prevents unexpected gas release and coordinates with operations.",
              "Before maintenance/calibration.",
              [S["steel_sg"]], "medium", how="Obtain clearance/shutdown; isolate samples; proceed per procedure."),
        topic("K10", "Cylinder handling controls", "control",
              "Soap leak check, no heat/flames/phones, trolley transport, valve closed, return to store.",
              "Prevents cylinder incidents.",
              "During cylinder movement and use.",
              [SX["gcr"], S["steel_sg"]], "high",
              how="Follow listed HIRA cylinder rules step by step."),
        topic("K11", "Ventilation and delayed entry", "control",
              "Keep door open/ventilated; wait 5 minutes after opening before entry.",
              "Allows atmospheres to dilute before occupancy.",
              "Analyzer rooms.",
              [S["sec36"], S["steel_sg"]], "medium",
              how="Open door, wait 5 minutes as written, ensure ventilation, then enter if meter OK.",
              operating=[nf("5", "minutes", "HIRA-stated wait after door opened", S["steel_sg"]["url"], S["steel_sg"]["publisher"])]),
        std_topic("K12", "Gas Cylinder Rules 2016 / Factories Act s.36 / Sch II CO / SG-01 / SG-18",
                  "Bundle of legal/other instruments cited for this HIRA.",
                  "Provide statutory and guideline backdrop.",
                  {"issuer": "PESO / Factories Act / Ministry of Steel", "version_or_date": "Part B controlled copies",
                   "who_applies": "Factory", "clause_summary": "Cylinder rules; dangerous fumes precautions; CO exposure schedule; SG-01 cylinders; SG-18 PPE.",
                   "link": SX["gcr"]["url"]}, [SX["gcr"], S["sec36"], SX["fac_sch2"], S["steel_sg"]]),
        topic("K13", "Work procedure QSHE-P-Q-C&I-03", "method",
              "Plant procedure referenced for calibration work.",
              "Defines how calibration is to be performed.",
              "Used whenever this HIRA activity is done.",
              [S["steel_sg"]], "low",
              how="Follow the controlled procedure steps (contents are organisation-specific — Part B).",
              method_extras={"steps": ["Obtain controlled copy", "Follow steps", "Record results"], "scales": "missing", "how_results_read": "Procedure text is Part B; not invented here."},
              plant_to_confirm=["Full procedure text and revision"]),
        ppe_topic("K14"),
        prejob_topic("K15"),
        house_topic("K16"),
        topic("K17", "Carbon monoxide", "substance",
              "Toxic colorless gas often present in process/calibration contexts.",
              "May appear in samples or mixtures; monitored before work.",
              "Analyzer environments and CO-bearing processes.",
              [SX["niosh_co"], SX["osha_co"], SX["fac_sch2"]], "high",
              operating=[nf("50", "ppm", "CO TWA Factories Act Sch II / OSHA PEL", SX["fac_sch2"]["url"], SX["fac_sch2"]["publisher"]),
                         nf("1200", "ppm", "NIOSH IDLH CO", SX["niosh_co"]["url"], SX["niosh_co"]["publisher"])],
              hazards=["Chemical asphyxiation / poisoning"],
              substance_extras={
                  "composition": "CO",
                  "toxic_limits": [nf("50", "ppm", "TWA Sch II / OSHA PEL", SX["osha_co"]["url"], SX["osha_co"]["publisher"])],
                  "flammable_range": "LEL 12.5% UEL 74% (OSHA)",
                  "density_vs_air": "Slightly lighter than air",
                  "odour": "Odorless",
                  "health_effects": "Headache to fatal poisoning with rising dose",
                  "first_aid": "Fresh air; emergency medical care for serious exposure",
              },
              safeguards=["Detection, ventilation, exposure limits, PPE as required."]),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Inhalation of gases and vapors | Gas poisoning, irritation",
         "Toxic/irritant gases can poison or irritate during analyzer work.",
         ["K05.hazards_to_people", "K17.substance_extras", "K08.one_line"], ["Alarm setpoints"], None),
        ("5.0 Hazard 2", "Gas cylinder handling | Burns, cuts, crush, sprains",
         "Moving/using cylinders can cause physical injuries and fire burns.",
         ["K06.hazards_to_people", "K10.one_line"], ["Cylinder inventory"], None),
        ("5.0 Hazard 3", "Slip & Fall | Sprain, cut, fracture", "Footing failures cause injuries.",
         ["K07.hazards_to_people", "K16.one_line"], ["Routes"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            cl = c.lower()
            if "behavior" in cl or "safety aspects" in cl:
                tops = ["K15.one_line"]
            elif "portable gas meter" in cl or "ambient" in cl:
                tops = ["K08.one_line", "K17.one_line"]
            elif "5 minutes" in cl or "ventilation" in cl or "door" in cl:
                tops = ["K11.one_line", "K11.operating_conditions"]
            elif "clearance" in cl or "shutdown" in cl or "sample" in cl:
                tops = ["K09.one_line"]
            elif "cylinder" in cl or "soap" in cl or "trolley" in cl or "flame" in cl or "hydrogen" in cl:
                tops = ["K10.one_line", "K03.how_it_works"]
            elif "ppe" in cl:
                tops = ["K14.one_line"]
            elif "housekeeping" in cl:
                tops = ["K16.one_line"]
            else:
                tops = ["K01.one_line"]
            implies = None
            if "5 minutes" in cl:
                implies = ["[inference from K11.operating_conditions, K05.hazards_to_people] The 5-minute wait is an administrative dilution step and still needs meter confirmation per other controls."]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], implies))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Maintain/calibrate gas analyzers plant-wide, including handling calibration cylinders under procedure QSHE-P-Q-C&I-03.",
        "All areas of plant.",
        hazard_notes, control_notes,
        "Cites Gas Cylinder Rules 2016, Factories Act s.36, Sch II CO, SG-01 and SG-18 (verbatim; legal field empty).",
        "Analyzer/cylinder HIRA combines toxic atmosphere controls (meter, wait, ventilation, isolation) with strict cylinder handling; ratings stored as very low/low and accepted if controls maintained.",
        [
            {"claim": "Portable meter + ventilation controls address inhalation hazard.", "check": "K08/K11 vs K05", "result": "consistent"},
            {"claim": "Cylinder trolley/soap/no-flame controls address hazard 2.", "check": "K10 vs K06", "result": "consistent"},
            {"claim": "Hazard 3 rated 'low risk' while others 'very low' — scales undefined.", "check": "K20 vs section 9 labels", "result": "cannot_tell"},
        ],
        ["legal section empty — used verbatim", "procedure QSHE-P-Q-C&I-03 contents not in extract"],
        {"identity.doc_ref": "header.ref", "identity.title": "header.title", "identity.department": "Instrumentation Department",
         "identity.linked_procedures": "QSHE-P-Q-C&I-03", "site.zones": "all areas", "job.steps_in_order": "analyzer calibration + cylinder handling",
         "people.roles_at_risk": "HIRA 3.0", "substances_on_site": "calibration gases / CO", "controls": "HIRA 6.0",
         "legal_copies": "GCR 2016 / s.36 / Sch II / SG-01 / SG-18", "people.contractor_rules": "contract workmen",
         "job.stop_work_triggers": "gas meter readings / unsafe atmosphere"},
        ["K01.one_line", "K02.one_line", "K03.one_line", "K08.one_line", "K17.one_line", "K21.one_line"],
        extra_q=[{"id": "Q11", "question": "Provide controlled copy of QSHE-P-Q-C&I-03 and analyzer-specific clearance forms.", "why_it_matters": "Procedure is cited but not included.", "fills_part_b_field": "organisation_context.identity.linked_procedures", "priority": 1}],
    )


def build_hira_17(cache) -> dict:
    ex = load_extract("hira_17")
    ref = "QSHE-H-C&I-G-17"
    items = [
        km_item("K01", "Maintenance/replacement of thermocouples in high-temperature process medium", "system", "in_hira", "Whole activity.", "detail",
                ["thermocouple replacement high temperature", "furnace temperature sensor maintenance"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "thermocouples / temperature sensors", "equipment", "in_hira", "Equipment replaced.", "detail",
                ["thermocouple working principle"], found_in={"section": "1.0", "quote": "thermocouples/Temperature sensors"}),
        km_item("K03", "high temperature process medium / furnace", "system", "in_hira", "Energy source for heat hazard.", "detail",
                ["high temperature process line furnace"], found_in={"section": "1.0 / H2", "quote": "high temperature of the medium / steps of Furnace"}),
        km_item("K04", "Heat", "hazard", "in_hira", "Hazard 1 burns.", "detail", ["thermal burn hot surface"],
                found_in={"section": "5.0 H1", "quote": "Heat | Burns"}),
        km_item("K05", "Slip and Fall while climbing furnace steps", "hazard", "in_hira", "Hazard 2.", "detail",
                ["furnace stair slip fall"], found_in={"section": "5.0 H2", "quote": "Slip and Fall while climbing steps of Furnace"}),
        km_item("K06", "PPE", "control", "in_hira", "Heat PPE.", "explain", ["heat resistant PPE"],
                found_in={"section": "6.0 H1 C2", "quote": "Use of PPEs"}),
        km_item("K07", "Hand rails on furnace stairs", "control", "in_hira", "Fall control.", "explain",
                ["handrail furnace stairs"], found_in={"section": "6.0 H2", "quote": "Use of hand rails while climbing and getting down the stairs"}),
        km_item("K08", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before start of the job."}),
        km_item("K09", "Factories Act sections 13 and 14", "standard", "in_hira", "Cited legal.", "detail",
                ["Factories Act section 13 temperature", "section 14 dust fume"],
                found_in={"section": "7.0", "quote": "Section 13 and 14 of factories act 1948."}),
        km_item("K10", "Rule 61E / SG-04 / SG-18", "standard", "in_hira", "PPE and PTW citations.", "explain",
                ["Rule 61E", "SG-04", "SG-18"], found_in={"section": "7.0", "quote": "Rule 61 E of AP factories rules 1950 for PPE."}),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    tdocs = [
        topic("K01", "High-temperature thermocouple maintenance", "system",
              "Replace/maintain temperature sensors on hot process lines and furnaces.",
              "Keeps temperature measurement available for process control.",
              "Plant areas with high-temperature thermocouples.",
              [SX["omega_tc"], SX["sec13"], S["steel_process"]], "high",
              how="Access sensor location (often via furnace stairs), cool/isolate as required, withdraw/replace thermocouple, restore.",
              hazards=["Thermal burns", "Slip/fall on furnace steps"],
              safeguards=["PPE, handrails, briefing, permits as required."],
              failure=["Contact with hot surfaces", "Missed footing on stairs"],
              why_humans="Thermocouples age, drift or fail in hot service."),
        topic("K02", "Thermocouples / temperature sensors", "equipment",
              "Sensors that measure temperature, commonly via thermoelectric EMF of dissimilar metals.",
              "Provide temperature signals for control and protection.",
              "In wells/thermowells on hot process lines and furnaces.",
              [SX["omega_tc"]], "high",
              how="Hot junction sees process temperature; extension leads carry signal to instruments.",
              hazards=["Hot metal contact when withdrawing", "Process fluid release if well fails"],
              safeguards=["Allow cool-down where possible; PPE; follow isolation rules."],
              failure=["Open circuit", "Well leak"],
              why_humans="Periodic replacement.",
              operating=[nf("high", "deg C", "process-specific — often hundreds of deg C", SX["omega_tc"]["url"], SX["omega_tc"]["publisher"])]),
        topic("K03", "High-temperature process / furnace context", "system",
              "Process lines and furnaces containing hot media requiring temperature measurement.",
              "Produce/process hot materials in steelmaking and related units.",
              "Wherever high-temperature thermocouples are installed.",
              [S["steel_process"], SX["sec13"]], "high",
              how="Hot media flow in lines/furnaces; sensors penetrate via wells; access often via stairs/platforms.",
              hazards=["Radiant/conductive heat burns", "Falls on access stairs"],
              safeguards=["Heat PPE, handrails, cool-down, PTW."],
              failure=["Unexpected hot discharge"]),
        topic("K04", "Heat burns", "hazard",
              "Tissue burns from hot surfaces or media.",
              "Unwanted outcome when contacting hot equipment during sensor work.",
              "At thermocouple locations on hot lines/furnaces.",
              [SX["sec13"], SX["omega_tc"]], "high",
              hazards=["Burns"],
              safeguards=["PPE, cool-down, barriers."]),
        topic("K05", "Slip/fall on furnace steps", "hazard",
              "Falling while climbing furnace stairs during the job.",
              "Unwanted access incident.",
              "Furnace stairways.",
              [S["sec32"], S["osha_fall"]], "high",
              hazards=["Muscle pull, sprains, fracture, cuts"],
              safeguards=["Handrails, suitable footwear, housekeeping."]),
        ppe_topic("K06"),
        topic("K07", "Use of hand rails on stairs", "control",
              "Hold handrails when climbing/descending furnace stairs.",
              "Reduces fall likelihood.",
              "Furnace steps.",
              [S["sec32"]], "high", how="Maintain handrail contact while moving."),
        prejob_topic("K08"),
        std_topic("K09", "Factories Act sections 13 and 14",
                  "s.13 ventilation/temperature; s.14 dust/fume.",
                  "Cited legal backdrop for thermal/environmental conditions.",
                  {"issuer": "Government of India", "version_or_date": "Part B", "who_applies": "Factory",
                   "clause_summary": "Maintain reasonable temperature/ventilation; prevent inhalation of dust/fume where practicable.",
                   "link": SX["sec13"]["url"]}, [SX["sec13"], SX["sec14"], S["fac_pdf"]]),
        std_topic("K10", "Rule 61E / SG-04 / SG-18",
                  "PPE rule and MoS PTW/PPE guidelines.",
                  "Cited other requirements.",
                  {"issuer": "AP Rules / Ministry of Steel", "version_or_date": "Part B", "who_applies": "Factory",
                   "clause_summary": "PPE required; PTW for O&M; PPE management.", "link": S["steel_sg"]["url"]}, [S["steel_sg"], S["fac_pdf"]]),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Heat | Burns", "Hot surfaces/media can burn.", ["K04.hazards_to_people", "K02.operating_conditions"], ["Cool-down rules"], None),
        ("5.0 Hazard 2", "Slip and Fall on furnace steps | Muscle pull/sprains/fracture/cuts",
         "Falling on furnace stairs can injure.", ["K05.hazards_to_people", "K07.one_line"], ["Stair condition"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            tops = ["K08.one_line"] if "behavior" in c.lower() or "Safety aspects" in c else ["K06.one_line"] if "PPE" in c else ["K07.one_line"]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], None))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Replace/maintain thermocouples and temperature sensors on high-temperature process media, including furnace access.",
        ex.get("scope") or "all areas with high-temperature thermocouples",
        hazard_notes, control_notes,
        "Cites Factories Act s.13/14, Rule 61E, SG-04 and SG-18.",
        "High-temp sensor HIRA: heat burns and furnace-stair falls controlled by briefing, PPE and handrails; ratings very low if controls maintained.",
        [
            {"claim": "PPE addresses heat burns.", "check": "K06 vs K04", "result": "consistent"},
            {"claim": "Handrails address furnace-stair falls.", "check": "K07 vs K05", "result": "consistent"},
            {"claim": "s.13/14 citation relevance to thermocouple burns is indirect.", "check": "K09 vs K04", "result": "questionable"},
        ],
        ["empty applies_to control group ignored"],
        {"identity.doc_ref": "header.ref", "identity.title": "header.title", "identity.department": "Instrumentation Department",
         "site.zones": "areas with high-temp thermocouples", "job.steps_in_order": "thermocouple replacement steps",
         "people.roles_at_risk": "HIRA 3.0", "substances_on_site": "hot process media", "controls": "HIRA 6.0",
         "legal_copies": "s.13/14 / 61E / SG-04 / SG-18", "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K02.one_line", "K04.one_line", "K05.one_line", "K21.one_line", "K09.one_line"],
    )


def build_hira_18(cache) -> dict:
    ex = load_extract("hira_18")
    ref = "QSHE-H-C&I-G-18"
    # Title extract wrong; activity is JB/marshalling
    items = [
        km_item("K01", "Maintenance of junction boxes and marshalling panels", "system", "in_hira", "Whole activity.", "detail",
                ["junction box marshalling panel maintenance"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "junction boxes", "equipment", "in_hira", "Named equipment.", "detail",
                ["instrumentation junction box"], found_in={"section": "1.0", "quote": "junction boxes"}),
        km_item("K03", "marshalling panels", "equipment", "in_hira", "Named equipment.", "detail",
                ["marshalling panel instrumentation"], found_in={"section": "1.0", "quote": "marshaling  panels"}),
        km_item("K04", "Contact with live wires", "hazard", "in_hira", "Hazard 1.", "detail",
                ["electrical shock"], found_in={"section": "5.0 H1", "quote": "Contact with live wires"}),
        km_item("K05", "Inhaling cleansing sprays (Orion 77, contact cleaners)", "hazard", "in_hira", "Hazard 2.", "detail",
                ["contact cleaner solvent inhalation"], found_in={"section": "5.0 H2", "quote": "Inhaling cleansing sprays"}),
        km_item("K06", "Material handling", "hazard", "in_hira", "Hazard 3.", "detail",
                ["manual handling 50 kg"], found_in={"section": "5.0 H3", "quote": "Material handling."}),
        km_item("K07", "Slip & Fall", "hazard", "in_hira", "Hazard 4.", "detail", ["slip fall"],
                found_in={"section": "5.0 H4", "quote": "Slip & Fall"}),
        km_item("K08", "Electrical isolation / shutdown / earthing / insulated tools / rubber gloves", "control", "in_hira", "Electrical controls.", "detail",
                ["electrical isolation marshalling panel"], found_in={"section": "6.0 H1", "quote": "Electrical supply is to be isolated."}),
        km_item("K09", "Dust mask PPE for cleaners", "control", "in_hira", "Spray inhalation control.", "explain",
                ["respirator contact cleaner"], found_in={"section": "6.0 H2", "quote": "Usage of PPE like dust mask"}),
        km_item("K10", "Material handling 50 kg limit / tools / training", "control", "in_hira", "Handling controls.", "detail",
                ["manual handling 50 kg limit"], found_in={"section": "6.0 H3", "quote": "Weight for lifting should not be more than 50 Kgs per man."}),
        km_item("K11", "Housekeeping / caution / training", "control", "in_hira", "Slip control.", "explain",
                ["housekeeping"], found_in={"section": "6.0 H4", "quote": "Housekeeping, Caution boards , Training on safe practice"}),
        km_item("K12", "CEA regulations / Factories Act s.34 / Rule 57 / Rule 61E / s.32 / SG-16", "standard", "in_hira", "Legal bundle.", "detail",
                ["CEA regulations electrical", "Factories Act section 34 excessive weights"],
                found_in={"section": "legal verbatim", "quote": "CEA Regulations clause 3, 19"}),
        km_item("K13", "Contact cleaners / Orion 77", "substance", "in_hira", "Named cleansing sprays.", "detail",
                ["electrical contact cleaner SDS"], found_in={"section": "5.0 H2", "quote": "Orion 77, Contact cleaners"}),
        km_item("K14", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before the start of the work."}),
        km_item("K15", "Qualified people only for electrical work", "control", "in_hira", "Competence control.", "explain",
                ["qualified electrical worker"], found_in={"section": "6.0 H1 C5", "quote": "Qualified people only to be allowed to work on electrical installations."}),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    tdocs = [
        topic("K01", "JB and marshalling panel maintenance", "system",
              "Maintain instrumentation junction boxes and marshalling panels.",
              "Keeps field wiring terminations and cross-connects serviceable.",
              "All zones of the plant.",
              [S["osha_electrical"], S["cea_regs"], S["steel_process"]], "high",
              how="Isolate as required, open enclosures, clean/terminate/repair, restore earthing and covers.",
              hazards=["Shock/burns", "Solvent spray inhalation", "Handling injuries", "Slip/fall"],
              safeguards=["Isolation, qualified persons, PPE, lifting limits, housekeeping."],
              failure=["Working live", "Poor ventilation with cleaners"],
              why_humans="Fault finding, terminations and cleaning."),
        topic("K02", "Junction boxes", "equipment",
              "Enclosures where field instrument cables are terminated/spliced.",
              "Protect and organise field wiring.",
              "Near field instruments across the plant.",
              [S["osha_electrical"]], "high",
              how="Terminals join cables; covers and glands protect against environment and contact.",
              hazards=["Live terminals"],
              safeguards=["Isolate; verify dead; insulated tools."],
              failure=["Undetected energy"],
              why_humans="Termination repairs and inspections."),
        topic("K03", "Marshalling panels", "equipment",
              "Panels that marshal many field signals to control system I/O.",
              "Organised cross-connection of instrumentation signals.",
              "Control rooms / rack rooms / local equipment rooms.",
              [S["osha_electrical"], S["steel_process"]], "high",
              how="Terminal rows interconnect field cables to system cables.",
              hazards=["Live terminals", "Handling heavy panel doors/modules"],
              safeguards=["Isolation; qualified persons; two-person lifts where needed."],
              failure=["Working on energised marshalled circuits"],
              why_humans="Fault finding and modifications."),
        topic("K04", "Contact with live wires", "hazard",
              "Shock/burns from energised conductors.",
              "Unwanted event when working in JB/panels.",
              "Inside enclosures.",
              [S["osha_electrical"], S["osha_loto"]], "high",
              hazards=["Shock", "Burns"],
              safeguards=["Isolate, shutdown, earth, insulated tools, rubber gloves, qualified people."]),
        topic("K05", "Inhaling cleansing sprays", "hazard",
              "Airway/eye irritation from solvent contact cleaners such as Orion 77.",
              "Unwanted exposure during cleaning of contacts.",
              "At open JB/panels when spraying cleaners.",
              [SX["niosh_solvents"]], "high",
              hazards=["Irritation to eyes, nose, throat"],
              safeguards=["Dust mask/respirator per SDS; ventilate; minimise spray."]),
        topic("K06", "Material handling", "hazard",
              "Cut/crush/fracture/sprain from lifting/moving materials.",
              "Unwanted handling injury.",
              "During panel/JB work and equipment moves.",
              [S["material_handling"], SX["sec34"]], "high",
              hazards=["Cut, crush, fracture, muscle pull, sprains"],
              safeguards=["Tools/tackles; ≤50 kg per man as written; training."],
              operating=[nf("50", "kg", "HIRA stated max unaided lift per man", SX["sec34"]["url"], SX["sec34"]["publisher"])]),
        slip_topic("K07"),
        topic("K08", "Electrical isolation controls", "control",
              "Isolate supply, take shutdown, earth JBs/panels, use insulated tools and rubber gloves.",
              "Prevents contact with live parts.",
              "Before opening energised enclosures.",
              [S["osha_loto"], S["cea_regs"]], "high",
              how="Follow isolation/verify-dead sequence; use insulating PPE/tools."),
        topic("K09", "Dust mask for cleaners", "control",
              "Wear dust mask (or better respirator per SDS) when using cleansing sprays.",
              "Reduces inhalation of spray mist.",
              "During contact cleaning.",
              [SX["niosh_solvents"], S["steel_sg"]], "medium", how="Don suitable respiratory PPE before spraying."),
        topic("K10", "Material handling controls including 50 kg limit", "control",
              "Use proper tools/tackles; do not lift more than 50 kg per man; train workers.",
              "Reduces handling injuries.",
              "During lifts.",
              [SX["sec34"], S["material_handling"]], "high",
              how="Plan lift; use tackle; respect stated weight limit.",
              operating=[nf("50", "kg", "HIRA max per man; AP Rules often cite related limits", SX["sec34"]["url"], SX["sec34"]["publisher"])]),
        house_topic("K11"),
        std_topic("K12", "CEA regs / Factories Act s.34 / AP Rule 57 / Rule 61E / s.32 / SG-16",
                  "Bundle of electrical, lifting, PPE, access and fire citations.",
                  "Legal/other backdrop from HIRA verbatim.",
                  {"issuer": "CEA / Factories Act / AP Rules / MoS", "version_or_date": "Part B",
                   "who_applies": "Factory", "clause_summary": "Electrical safety clauses; excessive weight limits; PPE; access; fire safety SG-16.",
                   "link": S["cea_regs"]["url"]}, [S["cea_regs"], SX["sec34"], S["sec32"], S["steel_sg"]]),
        topic("K13", "Contact cleaners (e.g. Orion 77)", "substance",
              "Solvent aerosol cleaners used on electrical contacts.",
              "Remove contamination from terminals/contacts.",
              "Used during JB/panel maintenance.",
              [SX["niosh_solvents"]], "medium",
              hazards=["Irritation of eyes/airways", "Possible flammability — see SDS"],
              substance_extras={
                  "composition": "Proprietary solvent blend — confirm SDS for Orion 77 / site cleaners.",
                  "toxic_limits": [nf("missing", "ppm", "Product-specific OEL — use SDS", SX["niosh_solvents"]["url"], SX["niosh_solvents"]["publisher"])],
                  "flammable_range": "Product-specific — SDS",
                  "density_vs_air": "Often heavier vapours — SDS",
                  "odour": "Solvent odour — not a safe exposure guide",
                  "health_effects": "Irritation; dizziness possible with high exposure",
                  "first_aid": "Fresh air; SDS guidance",
              },
              safeguards=["Ventilation, PPE, SDS."],
              plant_to_confirm=["Exact products and SDS"]),
        prejob_topic("K14"),
        topic("K15", "Qualified electrical persons only", "control",
              "Only qualified people work on electrical installations.",
              "Competence barrier against shock incidents.",
              "Electrical JB/panel tasks.",
              [S["osha_electrical"], S["cea_regs"]], "high", how="Restrict task to authorised/qualified workers."),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Contact with live wires | Shock, burns", "Live parts can shock/burn.",
         ["K04.hazards_to_people", "K08.one_line"], ["Voltage levels"], None),
        ("5.0 Hazard 2", "Inhaling cleansing sprays | Irritation", "Cleaner sprays can irritate airways/eyes.",
         ["K05.hazards_to_people", "K13.substance_extras"], ["Exact products"], None),
        ("5.0 Hazard 3", "Material handling | Cut, crush, fracture, sprains", "Handling can injure.",
         ["K06.hazards_to_people", "K10.operating_conditions"], ["Actual loads"], None),
        ("5.0 Hazard 4", "Slip & Fall | Sprain, cut, fracture", "Footing failures cause injury.",
         ["K07.hazards_to_people", "K11.one_line"], ["Floor conditions"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            cl = c.lower()
            if "behavior" in cl or "safety aspects" in cl:
                tops = ["K14.one_line"]
            elif "qualified" in cl:
                tops = ["K15.one_line"]
            elif "electrical" in cl or "shut down" in cl or "earth" in cl or "insulated" in cl or "rubber" in cl:
                tops = ["K08.one_line"]
            elif "dust mask" in cl or "ppe like dust" in cl:
                tops = ["K09.one_line", "K13.one_line"]
            elif "50" in cl or "tackles" in cl or "material handling" in cl or "lifting" in cl:
                tops = ["K10.one_line", "K10.operating_conditions"]
            elif "housekeeping" in cl:
                tops = ["K11.one_line"]
            else:
                tops = ["K01.one_line"]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], None))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Maintain instrumentation junction boxes and marshalling panels plant-wide (header title in extract is a revision-block mis-read).",
        "All zones of the plant.",
        hazard_notes, control_notes,
        "Cites CEA electrical clauses, excessive-weight rules, Rule 61E, s.32 and SG-16 (verbatim).",
        "JB/marshalling HIRA centres on electrical isolation and competence, with solvent PPE, 50 kg lifting rule and housekeeping; ratings very low if controls maintained.",
        [
            {"claim": "Isolation/qualified-person controls address live-wire hazard.", "check": "K08/K15 vs K04", "result": "consistent"},
            {"claim": "50 kg limit aligns with excessive-weight legal theme.", "check": "K10 vs K12", "result": "consistent"},
            {"claim": "Header title is revision-block text, not activity title.", "check": "header.title vs activity", "result": "questionable"},
        ],
        ["header.title appears to be revision-page text, not activity title", "legal section empty — used verbatim"],
        {"identity.doc_ref": "header.ref", "identity.title": "confirm true title — extract shows revision header", "identity.department": "Instrumentation Department",
         "site.zones": "all zones", "job.steps_in_order": "JB/marshalling maintenance", "people.roles_at_risk": "HIRA 3.0",
         "substances_on_site": "contact cleaners", "controls": "HIRA 6.0", "legal_copies": "CEA / s.34 / 61E / s.32 / SG-16",
         "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K02.one_line", "K04.one_line", "K08.one_line", "K13.one_line", "K21.one_line"],
        extra_q=[{"id": "Q11", "question": "Confirm the correct document title (extract shows revision-block wording).", "why_it_matters": "Identity.title is unreliable in extract.", "fills_part_b_field": "organisation_context.identity.title", "priority": 1}],
    )


def build_hira_19(cache) -> dict:
    ex = load_extract("hira_19")
    ref = "QSHE-H-C&I-G-19"
    items = [
        km_item("K01", "Maintenance of Hot Metal Detectors (HMDs)", "system", "in_hira", "Whole activity.", "detail",
                ["hot metal detector maintenance rolling mill"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "Hot Metal Detector (HMD)", "equipment", "in_hira", "Named equipment.", "detail",
                ["hot metal detector infrared rolling"], found_in={"section": "1.0", "quote": "Hot Metal Detectors (HMDs)"}),
        km_item("K03", "rolling line / hot metal product context", "system", "prerequisite", "Where HMDs are used.", "explain",
                ["rolling mill hot metal detection"], needed_by=["K01", "K02"]),
        km_item("K04", "Slip and fall", "hazard", "in_hira", "Hazard 1 (only hazard row).", "detail",
                ["slip fall"], found_in={"section": "5.0 H1", "quote": "Slip and fall."}),
        km_item("K05", "Pre-job safety discussion", "control", "in_hira", "H1 C1.", "explain", ["toolbox talk"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before start of the job.."}),
        km_item("K06", "Good housekeeping", "control", "in_hira", "H1 C2.", "explain", ["housekeeping"],
                found_in={"section": "6.0 H1 C2", "quote": "Good housekeeping."}),
        km_item("K07", "Usage of PPEs", "control", "in_hira", "H1 C3 / H2 C2.", "explain", ["PPE"],
                found_in={"section": "6.0", "quote": "Usage of PPEs"}),
        km_item("K08", "HMD box support / stoppage of rolling / clearance / material handling training", "control", "in_hira",
                "Controls listed under hazard 2 without matching hazard row.", "detail",
                ["rolling stoppage hot metal detector maintenance"],
                found_in={"section": "6.0 H2", "quote": "Stoppage  of rolling to be ensured."}),
        km_item("K09", "Section 32 / Rule 61E / SG-04 / SG-18", "standard", "in_hira", "Legal citations.", "detail",
                ["Factories Act section 32", "SG-04", "SG-18"],
                found_in={"section": "legal verbatim", "quote": "Section 32 of Factories act 1948 for access/approach."}),
        km_item("K10", "Operation in-charge clearance", "control", "in_hira", "Permission control.", "explain",
                ["operations clearance rolling mill"],
                found_in={"section": "6.0 H2 C4", "quote": "Clearance is to be taken from Operation in-charge of respective area before start of work."}),
    ]
    items, _, glossary = _add_common_tail(items, [], [], ex, 20)
    glossary = [gloss("K02", "HMD", "Hot Metal Detector — sensor detecting hot product presence/passage.", SX["hmd"], expansion="Hot Metal Detector")] + glossary
    tdocs = [
        topic("K01", "HMD maintenance", "system",
              "Maintain hot metal detectors used on rolling/process lines.",
              "Keeps product-presence detection working for mill automation/safety interlocks.",
              "Rolling/process areas where HMDs are installed (scope missing in extract).",
              [SX["hmd"], S["steel_process"]], "high",
              how="Obtain operations clearance, stop rolling as required, secure HMD housing, maintain sensor/box, restore.",
              hazards=["Slip/fall during access", "Contact with moving/hot product if rolling not stopped"],
              safeguards=["Clearance, stoppage of rolling, housekeeping, PPE, secure mounting."],
              failure=["Working over live rolling"],
              why_humans="Sensors/housings need inspection and repair."),
        topic("K02", "Hot Metal Detector (HMD)", "equipment",
              "Device that senses hot metal product using infrared/optical methods in a protective housing.",
              "Detects presence/passage of hot product on a line.",
              "Along rolling mills and hot product conveyors.",
              [SX["hmd"], S["steel_process"]], "high",
              how="Sensor views hot product; signal goes to control system; housing protects optics/electronics.",
              hazards=["Access near moving hot product", "Handling of HMD box"],
              safeguards=["Stop line; support box; PPE."],
              failure=["Misalignment", "Housing insecure"],
              why_humans="Cleaning, alignment, repair."),
        topic("K03", "Rolling / hot product line context", "system",
              "Lines that move hot steel product where HMDs are mounted.",
              "Produce rolled/processed steel products.",
              "Mill stands and run-out areas.",
              [S["steel_process"]], "medium",
              how="Hot product travels on tables/lines; detectors signal presence to automation."),
        slip_topic("K04"),
        prejob_topic("K05"),
        topic("K06", "Good housekeeping", "control",
              "Keep the work area tidy to reduce slip/trip sources.",
              "Supports slip/fall control.",
              "Around HMD work spots.",
              [S["sec32"], S["steel_sg"]], "high", how="Clear debris/spills before and during work."),
        ppe_topic("K07"),
        topic("K08", "HMD box support, rolling stoppage, MH training", "control",
              "Keep HMD box supported; stop rolling; train on material handling.",
              "Prevents equipment drop and exposure to moving product during maintenance.",
              "At the HMD installation.",
              [SX["hmd"], S["steel_process"]], "high",
              how="Secure housing, ensure rolling stopped, use handling training practices."),
        std_topic("K09", "Section 32 / Rule 61E / SG-04 / SG-18",
                  "Access, PPE and PTW citations.",
                  "Legal/other backdrop.",
                  {"issuer": "Factories Act / AP Rules / MoS", "version_or_date": "Part B", "who_applies": "Factory",
                   "clause_summary": "Safe access; PPE; permit to work O&M; PPE management.",
                   "link": S["sec32"]["url"]}, [S["sec32"], S["steel_sg"], S["fac_pdf"]]),
        topic("K10", "Clearance from Operation in-charge", "control",
              "Get operations clearance before starting HMD work.",
              "Coordinates maintenance with line running state.",
              "Before work in the respective area.",
              [S["steel_sg"]], "high", how="Request and receive clearance from named operations authority."),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    hazard_notes = [
        ("5.0 Hazard 1", "Slip and fall | Cuts, muscle pull, fracture and sprains",
         "Footing failures cause the listed injuries.",
         ["K04.hazards_to_people", "K06.one_line"], ["Access routes to HMDs"], None),
    ]
    # Also document orphan hazard-2 controls as section notes
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no") or "?"
        for i, c in enumerate(cg.get("controls") or [], 1):
            cl = c.lower()
            if "behavior" in cl or "safety aspects" in cl:
                tops = ["K05.one_line"]
            elif "housekeeping" in cl:
                tops = ["K06.one_line"]
            elif "ppe" in cl:
                tops = ["K07.one_line"]
            elif "clearance" in cl or "operation" in cl:
                tops = ["K10.one_line"]
            elif "rolling" in cl or "hmd box" in cl or "material handling" in cl:
                tops = ["K08.one_line", "K02.one_line"]
            else:
                tops = ["K01.one_line"]
            implies = None
            if str(hno) == "2":
                implies = ["[inference from K08.one_line, K01.how_it_works] These controls imply a moving-line/hot-product exposure even though hazard identification lists only slip/fall."]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], implies))

    return _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Maintain Hot Metal Detectors (HMDs). Header title in extract looks like revision-block text; activity text is authoritative.",
        "Scope missing in extract — plant must confirm areas.",
        hazard_notes, control_notes,
        "Cites Factories Act s.32, Rule 61E, SG-04 and SG-18 (verbatim).",
        "HMD maintenance HIRA lists only slip/fall as a hazard, yet controls also require rolling stoppage and operations clearance — indicating additional line hazards to confirm in Part B; ratings very low.",
        [
            {"claim": "Housekeeping/PPE address slip/fall.", "check": "K06/K07 vs K04", "result": "consistent"},
            {"claim": "Hazard 2 controls exist without hazard 2 identification row.", "check": "extract deviations", "result": "questionable"},
            {"claim": "Scope missing.", "check": "extract scope", "result": "cannot_tell"},
        ],
        ["scope missing", "header title likely wrong", "controls for hazard 2 without matching hazard row", "legal empty — used verbatim"],
        {"identity.doc_ref": "header.ref", "identity.title": "confirm true title", "identity.department": "Instrumentation Department",
         "site.zones": "scope missing in extract", "job.steps_in_order": "HMD maintenance + rolling stoppage",
         "job.competent_authority": "Operation in-charge", "job.permit_process": "clearance from Operation in-charge",
         "people.roles_at_risk": "HIRA 3.0", "substances_on_site": "none named", "controls": "HIRA 6.0",
         "legal_copies": "s.32 / 61E / SG-04 / SG-18", "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K02.one_line", "K04.one_line", "K08.one_line", "K10.one_line", "K21.one_line"],
        extra_q=[
            {"id": "Q11", "question": "What hazard(s) do the 'hazard 2' controls (rolling stoppage, HMD box support) address, and should a hazard row be added?", "why_it_matters": "Controls exist without a matching hazard identification row.", "fills_part_b_field": "organisation_context.controls", "priority": 1},
            {"id": "Q12", "question": "Which mills/lines are in scope for HMD maintenance?", "why_it_matters": "Scope field missing.", "fills_part_b_field": "organisation_context.site.zones", "priority": 1},
        ],
    )


def main():
    print("Seeding shared cache...")
    cache = seed_shared_cache()
    print(f"Cache after seed: hits={len(CACHE_HITS)} new={len(CACHE_NEW)}")
    builders = [
        ("hira_13", build_hira_13),
        ("hira_14", build_hira_14),
        ("hira_15", build_hira_15),
        ("hira_16", build_hira_16),
        ("hira_17", build_hira_17),
        ("hira_18", build_hira_18),
        ("hira_19", build_hira_19),
    ]
    results = {}
    for hid, fn in builders:
        print(f"\n=== Building {hid} ===")
        pack = fn(cache)
        rc = write_pack(hid, pack)
        results[hid] = rc
        if rc != 0:
            print(f"STOP on {hid}")
            break
    print("RESULTS", results)
    return results


if __name__ == "__main__":
    main()
