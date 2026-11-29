# -*- coding: utf-8 -*-
"""Build hira_31 .. hira_36 packs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_remaining_30_36 import (
    SX,
    common_glossary,
    default_questions,
    finalize,
    seed_shared,
    t_dust,
    t_electrical,
    t_handling,
    t_hot_surface,
    t_housekeeping,
    t_permit,
    t_plant,
    t_ppe,
    t_prejob,
    t_risk,
    t_slip,
)
from pack_common import (
    CACHE_HITS,
    CACHE_NEW,
    S,
    gloss,
    km_item,
    load_extract,
    nf,
    section_note,
    topic,
)


def _ctrl_sections(ex, mapper):
    secs = []
    for block in ex.get("existing_controls") or []:
        h = block.get("hazard_no") or block.get("applies_to") or "?"
        for i, text in enumerate(block.get("controls") or [], 1):
            plain, topics, dns, implies = mapper(str(h), i, text)
            secs.append(section_note(
                f"6.0 Existing controls, hazard {h}, control {i}", text, plain, topics, dns, implies,
            ))
    return secs


def build_31():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_31")
    ref = "QSHE-H-C&I-G-31"
    items = [
        km_item("K01", ex["activity"], "system", "in_hira", "Whole activity.", "detail",
                ["auto temperature lance maintenance"], found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "Auto Temperature lances", "equipment", "in_hira", "Named equipment.", "detail",
                ["automatic immersion lance steel"], found_in={"section": "1.0", "quote": "Auto Temperature lances"}),
        km_item("K03", "SMS1 and SMS2", "system", "in_hira", "Scope.", "explain",
                ["steel melting shop"], found_in={"section": "2.0", "quote": ex["scope"]}),
        km_item("K04", "Contact with hot surfaces", "hazard", "in_hira", "Hazard 1.", "detail",
                ["hot surface burn"], found_in={"section": "5.0 H1", "quote": "Contact with hot surfaces."}),
        km_item("K05", "Exposure to hot conditions", "hazard", "in_hira", "Hazard 2.", "detail",
                ["heat exposure"], found_in={"section": "5.0 H2", "quote": "Exposure to hot conditions."}),
        km_item("K06", "Slip and Fall", "hazard", "in_hira", "Hazard 3.", "explain",
                ["slip fall"], found_in={"section": "5.0 H3", "quote": "Slip and Fall"}),
        km_item("K07", "Cooling of lance before work", "control", "in_hira", "Cool-down.", "explain",
                ["cooldown"], found_in={"section": "6.0", "quote": "cooling of lance"}),
        km_item("K08", "F.R. Coats, dust masks, leather gloves", "control", "in_hira", "Heat PPE.", "explain",
                ["FR coat"], found_in={"section": "6.0", "quote": "F.R. Coats"}),
        km_item("K09", "Work Permit / trained persons", "control", "in_hira", "Permit and competence.", "explain",
                ["work permit trained persons"], found_in={"section": "6.0 H3", "quote": "Work Permit"}),
        km_item("K10", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain",
                ["toolbox talk"], found_in={"section": "6.0 H1 C1", "quote": "Safety aspects"}),
        km_item("K11", "SG-04 / SG-18 / Factories Act citations", "standard", "in_hira", "Legal/other from verbatim.", "explain",
                ["SG-04", "SG-18", "Factories Act"], found_in={"section": "verbatim", "quote": "SG-04 / SG-18"}),
        km_item("K12", "Risk method / RAL", "method", "in_hira", "Ratings.", "explain",
                ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        km_item("K13", "Instrumentation / contract workmen", "concept", "in_hira", "People.", "explain",
                ["instrumentation"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K14", "Integrated steel plant", "system", "prerequisite", "Root.", "explain",
                ["steel plant"], needed_by=["K03"], stop="one_sentence_explainable"),
        km_item("K15", "PPE", "concept", "prerequisite", "For PPE controls.", "define",
                ["PPE"], needed_by=["K08", "K09"]),
    ]
    g_items, glossary, _ = common_glossary(16, ["PPE", "RAL", "OH&S", "QSHE", "C&I", "SMS", "FR"])
    # K15 define duplicates PPE - remove K15 from items and use glossary only via K16
    items = [it for it in items if it["id"] != "K15"]
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Repair/replacement of auto temperature lances", "system",
              "Maintain or replace machine-operated immersion lances measuring liquid iron/steel temperature.",
              "Keeps automated bath-temperature measurement available in SMS.", "SMS1 and SMS2",
              [SX["hen"], SX["ametek"]], "high",
              how="An automatic drive immerses probes; technicians still service lances, cables and mechanisms in hot SMS areas.",
              hazards=["Hot surfaces, radiant heat, slips near the machine."],
              safeguards=["Cool-down, FR PPE, work permit, trained persons."],
              why_humans="Mechanisms, cables and holders need repair/exchange.",
              plant_to_confirm=["Lance OEM / drive type"]),
        topic("K02", "Automatic temperature lance", "equipment",
              "A mechanised immersion lance that dips thermocouple probes into liquid metal without continuous manual dipping.",
              "Reduces routine operator exposure while still needing maintenance.", "SMS treatment/casting stations",
              [SX["hen"], SX["ametek"]], "high",
              how="Drive lowers probe into metal; contact block and cables return signal to instrumentation.",
              failure=["Drive faults, cable damage, contact contamination."],
              hazards=["Hot parts after cycles; moving machinery pinch points during service."],
              safeguards=["Isolate/permit, cool-down, trained staff."],
              why_humans="Periodic repair and exchange."),
        topic("K03", "SMS1 and SMS2", "system",
              "Steel melting shop areas 1 and 2.", "Scope of this HIRA.", "Steelmaking zone",
              [SX["ispat_sms"], S["steel_sg"]], "medium", how="Liquid steelmaking and secondary metallurgy units."),
        t_hot_surface("K04"),
        topic("K05", "Exposure to hot conditions", "hazard",
              "High radiant/ambient heat causing burn injuries.", "Hazard 2.", "SMS floors",
              [SX["osha_heat"]], "high", how="Radiant and convective heat stress/burns.", hazards=["Burn injuries."]),
        t_slip("K06"),
        topic("K07", "Lance cool-down before work", "control",
              "Allow the lance to cool before maintenance handling.", "Prevents contact burns.", "At the lance",
              [SX["osha_heat"], SX["hen"]], "high", how="Time delay after use until safe to touch."),
        topic("K08", "FR coats, dust masks, leather gloves", "control",
              "Heat/dust PPE plus normal PPE.", "Reduces burn and dust injury.", "On the person",
              [S["steel_sg"]], "high", how="FR coat and leather gloves limit heat transfer; dust mask for particulates."),
        topic("K09", "Work permit and trained persons only", "control",
              "Permit before work; only trained people on auto lances.", "Competence and authorisation control.", "Permit desk / job",
              [S["steel_sg"]], "high", how="Permit issued; training gate for who may work."),
        t_prejob("K10"),
        topic("K11", "SG-04, SG-18 and Factories Act citations", "standard",
              "Permit, PPE and factories-law references appearing in extract verbatim.",
              "Legal/other backdrop.", "Cited for SMS maintenance",
              [S["steel_sg"], S["sec36"], S["fac_pdf"]], "medium",
              how="SG-04 PTW, SG-18 PPE, Factories Act fumes/machinery clauses as quoted.",
              standard_extras={"issuer": "Ministry of Steel / GoI", "version_or_date": "as cited", "who_it_applies_to": "Factories / steel sector", "clause_summary": "PTW, PPE, dangerous fumes/machinery.", "link": S["steel_sg"]["url"]}),
        t_risk("K12"),
        topic("K13", "Instrumentation employees and contract workmen", "concept",
              "Populations at risk.", "Who may be harmed.", "SMS C&I crews",
              [S["steel_sg"]], "medium", how="Employees and contractors under plant rules."),
        t_plant("K14"),
    ]
    glossary = glossary  # from common_glossary starting K16

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')}",
                     "HIRA for auto temperature lance repair/replacement in SMS1/SMS2 with heat and slip hazards.",
                     ["K01.one_line", "K02.one_line", "K03.one_line", "K19.definition", "K20.definition"],
                     ["Issue date", "Approver"],
                     ["[inference from K02.how_it_works, K09.one_line] Automation reduces dipping exposure but maintenance still needs permit and training gates."]),
        section_note("1.0 Activity", ex["activity"],
                     "Repair or replace automatic immersion temperature lances for liquid iron/steel.",
                     ["K01.how_it_works", "K02.purpose_in_plant"], ["OEM procedure IDs"],
                     ["[inference from K02.why_humans_work_on_it] Job includes mechanisms and cables, not only probe tips."]),
        section_note("2.0 Scope / applicability", ex["scope"], "Applies in SMS1 and SMS2.",
                     ["K03.one_line", "K21.definition"], ["Units inside each SMS"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Instrumentation employees and contract workmen.", ["K13.one_line"], ["Training IDs"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank.", ["K12.one_line"], ["Blank interpretation"],
                     ["[inference from K12.method_extras] Blank history cannot validate likelihood."]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Hazard 1: Contact with hot surfaces. | Burns to areas of contact",
                     "Hot lance parts can burn skin on contact.", ["K04.hazards_to_people", "K07.one_line"], ["Cool-down criterion"]),
        section_note("5.0 Hazard identification, Hazard 2",
                     "Hazard 2: Exposure to hot conditions. | Burn injuries",
                     "Hot environment can cause burn injuries.", ["K05.hazards_to_people", "K08.one_line"], ["Work-rest rules"]),
        section_note("5.0 Hazard identification, Hazard 3",
                     "Hazard 3: Slip and Fall | Sprain, cut, fracture.",
                     "Slips/falls can cause sprain, cut or fracture.", ["K06.hazards_to_people", "K09.one_line"], ["Access method details"]),
    ]

    def mapper(h, i, text):
        tl = text.lower()
        if "cooling" in tl:
            return "Allow lance to cool before work.", ["K07.one_line"], ["Acceptance criterion"], None
        if "f.r." in tl or "ppe" in tl:
            return "Use FR coats, dust masks, leather gloves and normal PPE.", ["K08.one_line", "K16.definition", "K22.definition"], ["Exact kit"], None
        if "permit" in tl or "trained" in tl:
            return "Permit and trained persons only.", ["K09.one_line"], ["Training standard"], None
        return text, ["K10.one_line"], ["Owner/verification"], None

    sections += _ctrl_sections(ex, mapper)
    sections += [
        section_note("7.0 Legal / other requirements",
                     ex["risk_assessment"].get("verbatim") or "missing structured list",
                     "Structured legal list empty; verbatim cites Factories Act and SG-04/SG-18.",
                     ["K11.one_line"], ["Controlled copies"],
                     ["[inference from K11.one_line] Citations live in verbatim despite empty legal_requirements list."]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Hazards 1–3 acceptable; controls adequate; OH&S Nil.",
                     ["K12.one_line", "K17.definition"], ["Who accepted"]),
        section_note("9.0 Risk ratings", ex["sections"]["9.0_risk_ratings"]["text"],
                     "All three hazards Very unlikely / Slight / Very low / RAL-4. Unchanged (R7).",
                     ["K12.one_line", "K17.definition"], ["Scale definitions"]),
        section_note("Overall analysis", "Auto lance HIRA.",
                     "Same heat controls as manual lances plus permit/training for slip hazard. Do not re-rate.",
                     ["K01.one_line", "K09.one_line", "K12.one_line"], ["Drive isolation procedure"],
                     ["[inference from K02.how_it_works, K09.one_line] Training gate reflects mechanised equipment complexity."]),
    ]
    cross = [
        {"claim": "Cool-down addresses hot-surface burns.", "check": "K07 vs K04.", "result": "consistent"},
        {"claim": "Permit/training listed against slip hazard.", "check": "H3 controls vs K06.", "result": "questionable"},
        {"claim": "Scale definitions present.", "check": "Not in HIRA.", "result": "cannot_tell"},
    ]
    return finalize("hira_31", ref, items, topic_docs, glossary, sections, cross, default_questions(),
                    "auto lance repair steps", "SMS1 and SMS2", {},
                    ["Structured legal_requirements empty; used verbatim.",
                     "Hazard 3 controls emphasise permit/training more than classical slip engineering."], hits_b, new_b)


def build_32():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_32")
    ref = "QSHE-H-C&I-G-32"
    # Infer hazards 2-4 from controls (extract incomplete)
    items = [
        km_item("K01", ex["activity"], "system", "in_hira", "Whole activity.", "detail",
                ["crane ladle weighing load cell maintenance"], found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "Crane hot metal/steel ladle weighing / overload weighing", "equipment", "in_hira", "Named systems.", "detail",
                ["crane load cell ladle weighing"], found_in={"section": "1.0", "quote": "crane hot metal/steel ladle weighing"}),
        km_item("K03", "Load cells, calibration weights, giant displays, ground station", "equipment", "in_hira", "Named components.", "detail",
                ["load cell calibration weights crane display"], found_in={"section": "1.0", "quote": "load cells and handling of calibration weights"}),
        km_item("K04", "Exposure to Dust", "hazard", "in_hira", "Only fully extracted hazard.", "detail",
                ["dust irritation"], found_in={"section": "5.0 H1", "quote": "Exposure to Dust"}),
        km_item("K05", "Material handling (inferred from controls hazard 2)", "hazard", "prerequisite",
                "Controls exist for hazard 2 lifting/tools though hazard text missing.", "explain",
                ["manual handling 50 kg"], needed_by=["K01"]),
        km_item("K06", "Housekeeping / slip (inferred hazard 3 controls)", "hazard", "prerequisite",
                "Hazard 3 controls are housekeeping/training.", "explain",
                ["housekeeping slip"], needed_by=["K01"]),
        km_item("K07", "Electrical (inferred hazard 4 controls)", "hazard", "prerequisite",
                "Hazard 4 controls cite electrical safety rules.", "detail",
                ["electrical safety instrument maintenance"], needed_by=["K01"]),
        km_item("K08", "Dust masks / PPE", "control", "in_hira", "Dust PPE.", "explain",
                ["dust mask"], found_in={"section": "6.0 H1", "quote": "dust masks"}),
        km_item("K09", "Shutdown / work permit", "control", "in_hira", "Permit control.", "explain",
                ["work permit shutdown crane"], found_in={"section": "6.0", "quote": "Shutdown/ Work permit"}),
        km_item("K10", "50 kg per man lift limit", "control", "in_hira", "Numeric handling limit.", "detail",
                ["manual lifting limit 50 kg"], found_in={"section": "6.0 H2", "quote": "50 Kgs per man"}),
        km_item("K11", "Electrical safety rules / training", "control", "in_hira", "Electrical controls.", "explain",
                ["electrical safety rules"], found_in={"section": "6.0 H4", "quote": "ELECTRICAL SAFETY RULES"}),
        km_item("K12", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain",
                ["toolbox talk"], found_in={"section": "6.0 H1 C1", "quote": "Safety aspects"}),
        km_item("K13", "Risk method", "method", "prerequisite", "Ratings section missing.", "explain",
                ["HIRA risk method"], needed_by=["K01"]),
        km_item("K14", "Integrated steel plant / C&I", "system", "prerequisite", "Root.", "explain",
                ["steel plant"], needed_by=["K01"], stop="one_sentence_explainable"),
    ]
    g_items, glossary, _ = common_glossary(15, ["PPE", "RAL", "OH&S", "QSHE", "C&I"])
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Maintenance of crane ladle/overload weighing instruments", "system",
              "Maintain or replace crane weighing instruments including load cells, calibration weights, displays and telemetry.",
              "Keeps hot-metal/steel ladle mass and overload protection measurement working.", "Crane weighing installations (zone missing in extract)",
              [SX["foundry"], SX["blh"]], "high",
              how="Load cells in the crane structure sense load; signals go to displays/ground stations; calibration uses known weights.",
              hazards=["Dust, handling of heavy calibration weights, electrical work, slips."],
              safeguards=["Permit/shutdown, PPE, lift limits, electrical rules, housekeeping."],
              why_humans="Load cells and electronics drift, fail or need periodic calibration.",
              plant_to_confirm=["Crane IDs and zones"]),
        topic("K02", "Crane ladle and overload weighing system", "equipment",
              "Weighing system on cranes that lift hot-metal or steel ladles, including overload weighing.",
              "Process control of ladle mass and crane safety overload indication.", "On ladle/hot-metal cranes",
              [SX["foundry"], SX["blh"]], "high",
              how="Load cells measure force; overload logic warns/trips based on calibrated thresholds.",
              failure=["Heat damage, cable faults, zero drift."],
              hazards=["Work near cranes and hot-metal routes; dust and electrical exposure during service."],
              safeguards=["Shutdown/permit, heat/dust PPE as applicable."],
              why_humans="Calibration and component replacement."),
        topic("K03", "Load cells, calibration weights, giant displays, ground station", "equipment",
              "Sensing, reference mass, operator display and telemetry parts of the weighing system.",
              "Each part may be handled during maintenance/calibration.", "On crane and at ground station",
              [SX["blh"], SX["foundry"]], "high",
              how="Load cells deflect under load; calibration weights provide known force; displays show mass; ground station receives signals.",
              failure=["Damaged cells/cables; lost calibration.", "Display/telemetry failures."],
              hazards=["Heavy weight handling; electrical work on displays/stations."],
              safeguards=["Lift limits, proper tackles, LOTO."],
              why_humans="Periodic calibration and repairs."),
        t_dust("K04"),
        t_handling("K05"),
        t_slip("K06"),
        t_electrical("K07"),
        t_ppe("K08"),
        t_permit("K09"),
        topic("K10", "Per-person lift limit 50 kg", "control",
              "Administrative limit that one person should not lift more than 50 kg.",
              "Reduces overexertion/handling injury.", "During lifting of equipment/instruments",
              [S["material_handling"], S["steel_sg"]], "medium",
              how="Team lifts or mechanical aids used when mass exceeds the stated per-person limit.",
              operating=[nf("50", "kg", "Per-person lifting limit stated in this HIRA control text", S["material_handling"]["url"], S["material_handling"]["publisher"])],
              plant_to_confirm=["Whether 50 kg is plant policy for all lifts"]),
        topic("K11", "Electrical safety rules and training", "control",
              "Follow electrical safety rules and training when working on powered weighing gear.",
              "Reduces shock risk.", "At displays, stations and powered instruments",
              [S["osha_electrical"], S["osha_loto"]], "high",
              how="Apply isolation, PPE and trained methods per electrical rules."),
        t_prejob("K12"),
        t_risk("K13"),
        t_plant("K14"),
    ]

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')}",
                     "HIRA for crane ladle/overload weighing instrument maintenance. Extract is incomplete on scope, personnel, hazards 2–4 text and ratings.",
                     ["K01.one_line", "K02.one_line", "K03.one_line", "K17.definition"],
                     ["Scope zones", "Personnel list", "Full hazard statements", "Risk ratings"],
                     ["[inference from K05.one_line, K07.one_line] Controls for hazards 2–4 imply handling, housekeeping and electrical hazards even where hazard text is missing."]),
        section_note("1.0 Activity", ex["activity"],
                     "Maintain/replace crane weighing instruments including load cells, calibration weights, giant displays and ground-station transmission.",
                     ["K01.how_it_works", "K02.one_line", "K03.one_line"], ["Crane tag list"]),
        section_note("2.0 Scope / applicability", ex.get("scope") or "missing",
                     "Scope is missing in the extract.", ["K14.one_line"], ["Zone list"],
                     ["[inference from K02.where_in_plant] Work is expected wherever ladle/hot-metal cranes with weighing exist."]),
        section_note("3.0 Personnel at risk", ex.get("personnel_at_risk") or ":",
                     "Personnel field is effectively blank (':' parse noise).", ["K14.one_line"], ["Who is at risk"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank.", ["K13.one_line"], ["Blank meaning"]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Hazard 1: Exposure to Dust | Irritation of eyes, nose, throat",
                     "Dust can irritate eyes, nose and throat.", ["K04.hazards_to_people", "K08.one_line"], ["Dust type"]),
        section_note("5.0 Hazard identification (hazards 2–4 text missing)",
                     "Hazard rows 2–4 not present in extract; controls exist for handling, housekeeping and electrical.",
                     "Extract only fully captured dust as hazard 1; other hazards are inferred from control blocks for reading only.",
                     ["K05.one_line", "K06.one_line", "K07.one_line"],
                     ["Authoritative hazard statements for 2–4"],
                     ["[inference from K10.one_line, K11.one_line] Presence of 50 kg and electrical-rules controls implies handling and electrical hazards were intended."]),
    ]

    def mapper(h, i, text):
        tl = text.lower()
        if "dust" in tl or "ppe" in tl:
            return text, ["K08.one_line", "K15.definition"], ["PPE list"], None
        if "50" in tl:
            return "Do not lift more than 50 kg per person.", ["K10.operating_conditions", "K05.one_line"], ["Mechanical aid rules"], None
        if "electrical" in tl:
            return text, ["K11.one_line", "K07.hazards_to_people"], ["LOTO IDs"], None
        if "permit" in tl or "shutdown" in tl:
            return text, ["K09.one_line"], ["Permit type"], None
        if "housekeeping" in tl:
            return text, ["K06.one_line"], ["Inspection standard"], None
        if "tool" in tl or "tackl" in tl or "training on material" in tl:
            return text, ["K05.one_line"], ["Tackle certificates"], None
        return text, ["K12.one_line"], ["Owner"], None

    sections += _ctrl_sections(ex, mapper)
    sections += [
        section_note("7.0 Legal / other requirements", "missing",
                     "No legal citations extracted.", ["K13.one_line"], ["Any applicable electrical/factories rules used on site"]),
        section_note("8.0 Risk assessment", "missing",
                     "Risk control action plan missing in extract.", ["K13.one_line"], ["Acceptance decision"]),
        section_note("9.0 Risk ratings", "missing",
                     "No risk ratings in extract — cannot report numeric ratings; do not invent (R7).",
                     ["K13.one_line"], ["Completed rating table"]),
        section_note("Overall analysis", "Incomplete extract crane weighing HIRA.",
                     "Best-effort pack from activity + controls. Dust, handling (50 kg), housekeeping and electrical themes are present. Ratings absent — not invented.",
                     ["K01.one_line", "K10.operating_conditions", "K11.one_line"], ["Full hazard & rating tables"],
                     ["[inference from K03.how_it_works, K10.operating_conditions] Calibration-weight handling is a credible reason for the 50 kg control."]),
    ]
    cross = [
        {"claim": "Dust PPE addresses dust irritation.", "check": "K08 vs K04.", "result": "consistent"},
        {"claim": "Hazards 2–4 text missing but controls present.", "check": "Extract structure.", "result": "questionable"},
        {"claim": "Risk ratings complete.", "check": "Section 9 missing.", "result": "cannot_tell"},
    ]
    return finalize("hira_32", ref, items, topic_docs, glossary, sections, cross, default_questions([
        {"id": "Q09", "question": "Provide missing hazard statements 2–4 and the full risk rating table.",
         "why_it_matters": "Extract lacks them; agents must not invent ratings (R7).",
         "fills_part_b_field": "organisation_context.risk_method.rated_by_and_date", "priority": 1},
    ]), "crane weighing maintenance steps", "missing in extract — confirm zones",
                    {"site.zones": "scope missing in extract"},
                    ["Weak extract: scope/personnel/hazards 2-4 text/ratings missing; pack inferred from controls; logged deviation.",
                     "0 fully listed hazards beyond dust; continued per instructions."], hits_b, new_b)


def build_33():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_33")
    ref = "QSHE-H-C&I-G-33"
    items = [
        km_item("K01", "Maintenance of Slag Detection System", "system", "in_hira", "Whole activity.", "detail",
                ["slag detection system maintenance SMS"], found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03"]),
        km_item("K02", "Slag Detection System", "equipment", "in_hira", "Named system.", "detail",
                ["electromagnetic slag detection ladle"], found_in={"section": "1.0", "quote": "Slag Detection System"}),
        km_item("K03", "SMS zone", "system", "in_hira", "Scope.", "explain",
                ["steel melting shop"], found_in={"section": "2.0", "quote": "SMS zone"}),
        km_item("K04", "Inhaling particulate matter (dusts)", "hazard", "in_hira", "Hazard 1 injury text (source parse '1').", "detail",
                ["dust inhalation"], found_in={"section": "5.0 H1", "quote": "Inhaling of Particulate matter (Dusts)"}),
        km_item("K05", "Hand/tool injury (inferred hazard 2)", "hazard", "prerequisite",
                "Hazard 2 control is hand gloves.", "explain", ["hand injury gloves"], needed_by=["K01"]),
        km_item("K06", "Electrical hazard (hazard 3 controls)", "hazard", "prerequisite",
                "Extensive electrical isolation controls.", "detail", ["electrical isolation JB earthing"], needed_by=["K01"]),
        km_item("K07", "Slip/housekeeping (hazard 4)", "hazard", "prerequisite",
                "Hazard 4 housekeeping controls.", "explain", ["housekeeping slip"], needed_by=["K01"]),
        km_item("K08", "Dust mask PPE", "control", "in_hira", "Dust control.", "explain",
                ["dust mask"], found_in={"section": "6.0 H1", "quote": "dust mask"}),
        km_item("K09", "Electrical isolation / earthing / insulated tools / rubber gloves", "control", "in_hira",
                "Electrical control set.", "detail", ["LOTO earthing insulated tools"], found_in={"section": "6.0 H3", "quote": "Electrical supply is to be isolated"}),
        km_item("K10", "Shutdown / qualified people", "control", "in_hira", "Shutdown and competence.", "explain",
                ["shutdown qualified electrical"], found_in={"section": "6.0 H3", "quote": "Shut down / Qualified people"}),
        km_item("K11", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain",
                ["toolbox talk"], found_in={"section": "6.0 H1 C1", "quote": "Safety aspects"}),
        km_item("K12", "Housekeeping / caution / training", "control", "in_hira", "H4 control.", "explain",
                ["housekeeping"], found_in={"section": "6.0 H4", "quote": "Housekeeping"}),
        km_item("K13", "Risk method / RAL", "method", "in_hira", "Ratings present.", "explain",
                ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        km_item("K14", "Officers, Chargemen, Technicians, Khalasis, contract workmen", "concept", "in_hira",
                "People at risk.", "explain", ["steel plant roles"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K15", "Integrated steel plant", "system", "prerequisite", "Root.", "explain",
                ["steel plant"], needed_by=["K03"], stop="one_sentence_explainable"),
        km_item("K16", "JB (junction boxes)", "equipment", "in_hira", "Named in earthing control.", "explain",
                ["instrument junction box earthing"], found_in={"section": "6.0 H3", "quote": "earthing of JBs"}),
    ]
    g_items, glossary, _ = common_glossary(17, ["PPE", "RAL", "OH&S", "QSHE", "C&I", "SMS", "JB"])
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Maintenance of slag detection system", "system",
              "Maintain sensors/electronics that detect slag during ladle-to-tundish transfer.",
              "Keeps slag carry-over detection available for steel quality and process safety.", "SMS zone",
              [SX["amepa"], SX["dbm_slag"]], "high",
              how="Electromagnetic or optical sensors detect slag; alarms can close gates; technicians service sensors, JBs and panels.",
              hazards=["Dust, electrical shock, handling, slips."],
              safeguards=["PPE, electrical isolation, shutdown, qualified people, housekeeping."],
              why_humans="Sensors and electronics need inspection, repair and replacement.",
              plant_to_confirm=["ESD vs optical technology on site"]),
        topic("K02", "Slag detection system", "equipment",
              "System that detects slag in the steel stream, commonly electromagnetic coils at the ladle nozzle or optical viewing of the stream.",
              "Limits unwanted slag transfer into the tundish.", "Ladle slide-gate / tundish area",
              [SX["amepa"], SX["dbm_slag"]], "high",
              how="EM systems sense conductivity change when slag enters; optical systems sense emissivity/stream changes.",
              failure=["Coil damage, cabling faults, contaminated optics, threshold mis-set."],
              hazards=["Work near SMS dust/heat; electrical panels and JBs."],
              safeguards=["Shutdown, isolation, qualified electrical workers."],
              why_humans="Calibration, cable/JB work, sensor replacement."),
        topic("K03", "SMS zone", "system",
              "Steel melting shop zone.", "Scope of work.", "Steelmaking area",
              [SX["ispat_sms"]], "medium", how="Liquid steelmaking and casting-related operations."),
        t_dust("K04"),
        t_handling("K05"),
        t_electrical("K06"),
        t_slip("K07"),
        t_ppe("K08"),
        topic("K09", "Electrical isolation, earthing, insulated tools, rubber gloves", "control",
              "Make electrical equipment safe: isolate supply, earth JBs/panels, use insulated tools and rubber gloves.",
              "Prevents shock during slag-detection electrical work.", "JBs and control panels",
              [S["osha_electrical"], S["osha_loto"]], "high",
              how="LOTO isolation, verify earthing, use insulated tools and gloves."),
        topic("K10", "Shutdown and qualified people only", "control",
              "Take shutdown and allow only qualified people on electrical installations.",
              "Competence and energy control.", "At the equipment",
              [S["osha_electrical"], S["steel_sg"]], "high", how="Shutdown granted; competency gate for electrical work."),
        t_prejob("K11"),
        t_housekeeping("K12"),
        t_risk("K13"),
        topic("K14", "Officers, Chargemen, Technicians, Khalasis & contract workmen", "concept",
              "Named roles at risk including supervisory and contractor workers.",
              "Defines exposed populations.", "SMS crews",
              [S["steel_sg"]], "medium", how="Multiple trades may enter the job perimeter."),
        t_plant("K15"),
        topic("K16", "Junction boxes (JBs) and control panels", "equipment",
              "Enclosures where instrument/electrical cables terminate.",
              "Earthing and isolation apply here during maintenance.", "Near slag-detection sensors",
              [S["osha_electrical"]], "high",
              how="Terminals inside JBs connect field devices to power/signals; faulty earthing raises shock risk.",
              hazards=["Shock if live or poorly earthed."],
              safeguards=["Isolate, earth, insulated tools, rubber gloves."],
              why_humans="Cable landing, faults and inspections."),
    ]

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')}",
                     "HIRA for slag detection system maintenance in SMS zone; dust, handling, electrical and housekeeping themes.",
                     ["K01.one_line", "K02.one_line", "K03.one_line", "K20.definition"],
                     ["Technology type on site"],
                     ["[inference from K02.how_it_works, K09.one_line] Electrical isolation set implies powered sensors/panels are opened during the job."]),
        section_note("1.0 Activity", ex["activity"], "Maintain the slag detection system.",
                     ["K01.how_it_works", "K02.purpose_in_plant"], ["OEM procedure"]),
        section_note("2.0 Scope / applicability", ex["scope"], "SMS zone.",
                     ["K03.one_line", "K22.definition"], ["Units inside SMS"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Officers, chargemen, technicians, khalasis and contract workmen.",
                     ["K14.one_line"], ["Headcounts"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank.", ["K13.one_line"], ["Blank meaning"]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Hazard 1: 1 | Inhaling of Particulate matter (Dusts)",
                     "Dust inhalation hazard (source field parsed as '1' — injury text used).",
                     ["K04.hazards_to_people", "K08.one_line"], ["True hazard source wording"],
                     ["[inference from K04.one_line] Treat injury text as dust inhalation despite broken source_situation parse."]),
        section_note("5.0 Hazard identification (hazards 2–4 text weak/missing)",
                     "Ratings list four hazards; extract only details dust injury for H1; H2–H4 inferred from controls.",
                     "H2 gloves → handling; H3 electrical suite; H4 housekeeping/slip.",
                     ["K05.one_line", "K06.one_line", "K07.one_line"], ["Authoritative hazard statements"]),
    ]

    def mapper(h, i, text):
        tl = text.lower()
        if "dust" in tl:
            return text, ["K08.one_line", "K17.definition"], ["Mask type"], None
        if "glove" in tl and "rubber" not in tl:
            return text, ["K05.one_line", "K17.definition"], ["Glove type"], None
        if "electrical" in tl or "earth" in tl or "insulated" in tl or "rubber gloves" in tl or "qualified" in tl or "shut down" in tl or "shutdown" in tl or "ppes to be used" in tl:
            return text, ["K09.one_line", "K10.one_line", "K06.hazards_to_people"], ["Isolator IDs"], None
        if "housekeeping" in tl:
            return text, ["K12.one_line", "K07.one_line"], ["Training ID"], None
        return text, ["K11.one_line"], ["Owner"], None

    sections += _ctrl_sections(ex, mapper)
    sections += [
        section_note("7.0 Legal / other requirements", "missing",
                     "No legal citations extracted.", ["K13.one_line"], ["Any electrical rules cited on site"]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Hazards 1–4 acceptable; controls adequate; OH&S Nil.",
                     ["K13.one_line", "K18.definition"], ["Who accepted"]),
        section_note("9.0 Risk ratings", ex["sections"]["9.0_risk_ratings"]["text"],
                     "H1–H3 very low RAL-4; H4 low risk moderate harm RAL-4. Unchanged (R7).",
                     ["K13.one_line", "K18.definition"], ["Scale definitions"]),
        section_note("Overall analysis", "Slag detection maintenance.",
                     "Dust PPE plus strong electrical isolation theme. Hazard 1 source parse broken — used injury text. Do not re-rate.",
                     ["K01.one_line", "K09.one_line", "K13.one_line"], ["OEM + electrical one-line diagram"],
                     ["[inference from K16.how_it_works, K09.one_line] Earthing of JBs is a direct control for shock pathway."]),
    ]
    cross = [
        {"claim": "Electrical controls address electrical hazard pathway.", "check": "K09 vs K06.", "result": "consistent"},
        {"claim": "Hazard 1 source_situation parse is '1'.", "check": "Extract quality.", "result": "questionable"},
        {"claim": "Scale definitions.", "check": "Not in HIRA.", "result": "cannot_tell"},
    ]
    return finalize("hira_33", ref, items, topic_docs, glossary, sections, cross, default_questions(),
                    "slag detection maintenance steps", "SMS zone", {},
                    ["Hazard 1 source_situation parsed as '1'; used ill_health text.",
                     "Hazards 2–4 inferred from controls + ratings count."], hits_b, new_b)


def build_all_31_36(seed_shared_already=False):
    if not seed_shared_already:
        seed_shared()
    results = {}
    for name, fn in [
        ("hira_31", build_31),
        ("hira_32", build_32),
        ("hira_33", build_33),
    ]:
        print(f"===== Building {name} =====")
        code, hits, new = fn()
        results[name] = {"exit": code, "cache_hits": hits, "cache_new": new}
        if code != 0:
            return results
    # 34-36 in next module chunk executed below
    from build_hira_34_36 import build_34, build_35, build_36
    for name, fn in [("hira_34", build_34), ("hira_35", build_35), ("hira_36", build_36)]:
        print(f"===== Building {name} =====")
        code, hits, new = fn()
        results[name] = {"exit": code, "cache_hits": hits, "cache_new": new}
        if code != 0:
            break
    return results


if __name__ == "__main__":
    seed_shared()
    print(json.dumps(build_all_31_36(True), indent=2))
