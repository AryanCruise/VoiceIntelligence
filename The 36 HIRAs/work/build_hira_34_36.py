# -*- coding: utf-8 -*-
"""Build hira_34, hira_35, hira_36 packs."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_remaining_30_36 import (
    SX,
    common_glossary,
    default_questions,
    finalize,
    t_dust,
    t_electrical,
    t_handling,
    t_housekeeping,
    t_permit,
    t_plant,
    t_ppe,
    t_prejob,
    t_risk,
    t_slip,
)
from pack_common import CACHE_HITS, CACHE_NEW, S, gloss, km_item, load_extract, nf, section_note, topic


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


def build_34():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_34")
    ref = "QSHE-H-C&I-G-34"
    items = [
        km_item("K01", ex["activity"][:120] + "...", "system", "in_hira", "Whole activity.", "detail",
                ["PRDS control valve maintenance calibration"], found_in={"section": "1.0", "quote": ex["activity"][:200]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "PRDS control valves / positioner / pressure transmitter", "equipment", "in_hira", "Named equipment.", "detail",
                ["PRDS control valve positioner"], found_in={"section": "1.0", "quote": "PRDS control valves"}),
        km_item("K03", "Low oxygen / high temperature / high noise / high-rise platform", "concept", "in_hira", "Environment described.", "detail",
                ["oxygen deficient area heat noise platform"], found_in={"section": "1.0", "quote": "less Oxygen level, high Temperature, high Noise"}),
        km_item("K04", "QSHE-P-Q-C&I-03 work procedure", "method", "in_hira", "Cited calibration procedure.", "explain",
                ["instrument calibration procedure"], found_in={"section": "1.0", "quote": "QSHE-P-Q-C&I-03"}),
        km_item("K05", "High Temperature, Pressure, Noise", "hazard", "in_hira", "Hazard 1.", "detail",
                ["heat pressure noise burns hearing"], found_in={"section": "5.0 H1", "quote": "High Temperature, Pressure, Noise"}),
        km_item("K06", "Lack of Oxygen and Dehydration", "hazard", "in_hira", "Hazard 2.", "detail",
                ["oxygen deficiency dehydration"], found_in={"section": "5.0 H2", "quote": "Lack of Oxygen and Dehydration"}),
        km_item("K07", "Sudden movement of Valve and Dampers", "hazard", "in_hira", "Hazard 3.", "detail",
                ["valve crush injury moving parts"], found_in={"section": "5.0 H3", "quote": "Sudden movement of Valve and Dampers"}),
        km_item("K08", "Slip & Fall on monkey ladder / platform", "hazard", "in_hira", "Hazard 4.", "detail",
                ["monkey ladder fall from height"], found_in={"section": "5.0 H4", "quote": "monkey ladder"}),
        km_item("K09", "30-minute work / fresh-air breaks", "control", "in_hira", "Time/hydration controls.", "detail",
                ["work rest cycle heat oxygen"], found_in={"section": "6.0", "quote": "30 minute"}),
        km_item("K10", "Isolation and depressurising of control valve", "control", "in_hira", "Energy isolation.", "detail",
                ["control valve isolation depressurize"], found_in={"section": "6.0 H3", "quote": "Depressurizing"}),
        km_item("K11", "Safety belt at height", "control", "in_hira", "Fall protection.", "explain",
                ["safety harness platform"], found_in={"section": "6.0 H4", "quote": "Safety Belt"}),
        km_item("K12", "Ear plugs / thermal insulating jackets / PPE", "control", "in_hira", "PPE suite.", "explain",
                ["hearing protection thermal jacket"], found_in={"section": "6.0", "quote": "ear plugs"}),
        km_item("K13", "Clearances / shutdowns / MSDS", "control", "in_hira", "Admin controls.", "explain",
                ["shutdown MSDS"], found_in={"section": "6.0 H1", "quote": "clearances / shutdowns"}),
        km_item("K14", "Noise 90 dB / Factories rules / SG-04 / SG-18 (verbatim)", "standard", "in_hira",
                "Legal citations in verbatim.", "detail",
                ["90 dB TWA factories noise", "SG-18"], found_in={"section": "verbatim", "quote": "90 db TWA"}),
        km_item("K15", "Risk method / RAL", "method", "in_hira", "Ratings.", "explain",
                ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        km_item("K16", "Instrumentation / contract workmen", "concept", "in_hira", "People.", "explain",
                ["instrumentation"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K17", "Integrated steel / power utilities context", "system", "prerequisite", "Root.", "explain",
                ["PRDS steam plant"], needed_by=["K01"], stop="one_sentence_explainable"),
    ]
    g_items, glossary, _ = common_glossary(18, ["PPE", "RAL", "OH&S", "QSHE", "C&I", "PRDS"])
    items.extend(g_items)

    topic_docs = [
        topic("K01", "PRDS control valve maintenance/calibration", "system",
              "Maintain, replace or calibrate PRDS valves, positioners and related pressure transmitters in harsh areas.",
              "Keeps steam conditioning control accurate and safe.", "PRDS stations (zone missing in extract)",
              [SX["thermax"], SX["forbes"]], "high",
              how="Technicians calibrate positioners/transmitters and change valves after isolation/depressurisation on high platforms.",
              hazards=["Heat, pressure release, noise, oxygen deficiency, moving parts, falls."],
              safeguards=["Shutdown/clearance, time limits, hydration, PPE, isolation, safety belt."],
              why_humans="Valves and instruments drift, leak or fail and need calibration/replacement.",
              plant_to_confirm=["PRDS tag list", "Zone"]),
        topic("K02", "PRDS control valve, positioner and pressure transmitter", "equipment",
              "Steam PRDS valve with actuator/positioner and pressure measurement for control.",
              "Reduce steam pressure and (with desuperheat) temperature to required conditions.", "Steam PRDS skids",
              [SX["thermax"], SX["forbes"]], "high",
              how="Valve throttles steam; positioner drives actuator; transmitter feeds pressure control; spray water cools steam in desuperheat designs.",
              failure=["Seat wear, packing leaks, positioner failure, transmitter drift."],
              hazards=["Stored pressure/heat if not depressurised; crush from sudden movement."],
              safeguards=["Isolate and depressurise; do not touch moving parts while live."],
              why_humans="Calibration and overhaul."),
        topic("K03", "Harsh PRDS environment (O2, heat, noise, height)", "concept",
              "Work area characterised by reduced oxygen, high temperature, high noise and elevated platforms.",
              "Explains why time limits, hydration, hearing PPE and fall protection appear.", "At PRDS platforms",
              [SX["osha_heat"], SX["osha_noise"], SX["osha_confined"], S["osha_fall"]], "medium",
              how="Enclosed/hot utility areas can deplete oxygen or dehydrate workers; steam systems are noisy; valves often above grade."),
        topic("K04", "Work procedure QSHE-P-Q-C&I-03", "method",
              "Plant-controlled calibration/work procedure referenced for this job.",
              "Defines how calibration is to be performed.", "C&I document control",
              [S["steel_sg"]], "low",
              how="Organisation procedure — contents are Part B; Part A only notes that a controlled procedure is cited.",
              method_extras={"steps": ["Follow controlled procedure as issued by the plant"], "scales": "n/a", "how_results_read": "Plant procedure governs"},
              plant_to_confirm=["Attach controlled copy of QSHE-P-Q-C&I-03"]),
        topic("K05", "High temperature, pressure and noise", "hazard",
              "Combined heat, stored pressure and noise that can burn, injure or damage hearing.",
              "Hazard 1.", "At the PRDS",
              [SX["osha_heat"], SX["osha_noise"], SX["forbes"]], "high",
              how="Hot surfaces/steam, pressurised fluid release and high dB levels harm people.",
              hazards=["Burns from heat/pressure; hearing loss."],
              operating=[nf("90", "dB", "Permissible noise level less than 90 dB TWA cited in extract verbatim (AP Factories Rule context)", SX["osha_noise"]["url"], SX["osha_noise"]["publisher"])]),
        topic("K06", "Lack of oxygen and dehydration", "hazard",
              "Breathing difficulty/headache from low oxygen and fluid loss in hot confined-ish areas.",
              "Hazard 2.", "PRDS hazard area",
              [SX["osha_confined"], SX["osha_heat"]], "high",
              how="Oxygen displacement or poor ventilation plus sweating without fluid replacement.",
              hazards=["Shortness of breath, headache; progression to serious hypoxia/heat illness."]),
        topic("K07", "Sudden movement of valves/dampers", "hazard",
              "Unintended motion of actuated valves/dampers causing crush/cut injuries.",
              "Hazard 3.", "At valve/damper",
              [SX["forbes"], S["osha_loto"]], "high",
              how="Stored pneumatic/hydraulic/spring energy or control signals move the stem while hands are nearby.",
              hazards=["Cut, crush, sprain."]),
        topic("K08", "Fall from monkey ladder / platform", "hazard",
              "Fall while climbing monkey ladders or working on elevated platforms.",
              "Hazard 4.", "High-rise PRDS platforms",
              [S["osha_fall"], S["hse_ladder"]], "high",
              how="Loss of grip/footing on ladders/platforms leads to falls.",
              hazards=["Sprain, fracture, crush, fall injuries."]),
        topic("K09", "30-minute work limit and fresh-air / hydration breaks", "control",
              "Limit continuous work to about 30 minutes with hydration and periodic exit to fresh air.",
              "Administrative control for heat and low-oxygen exposure.", "During PRDS jobs",
              [SX["osha_heat"], SX["osha_confined"]], "medium",
              how="Timers/crew rotation; carry water; exit to open space each interval.",
              operating=[nf("30", "minutes", "Working time limit stated in HIRA controls for PRDS calibration/valve change", SX["osha_heat"]["url"], SX["osha_heat"]["publisher"])],
              plant_to_confirm=["Hard stop vs guidance"]),
        topic("K10", "Isolate and depressurise control valve; do not touch moving parts", "control",
              "Energy isolation before work; keep clear of moving stems while live.",
              "Prevents crush and pressure release injuries.", "At the valve",
              [S["osha_loto"], SX["forbes"]], "high",
              how="Isolate process/actuator energy and depressurise; verify zero energy before break-in."),
        topic("K11", "Safety belt while working at height", "control",
              "Use a safety belt/harness on elevated work.", "Fall protection PPE.", "Platforms/monkey ladders",
              [S["osha_fall"]], "high", how="Anchor approved harness/belt before ladder/platform work."),
        topic("K12", "Ear plugs, gloves, goggles, thermal jackets", "control",
              "Hearing, hand, eye and thermal insulating PPE.", "Reduces noise/heat injury severity.", "On the person",
              [S["steel_sg"], SX["osha_noise"]], "high", how="Wear listed PPE for the exposure."),
        topic("K13", "Clearances/shutdowns and MSDS use", "control",
              "Obtain clearances/shutdowns and follow MSDS.", "Authorisation and substance info.", "Permit desk / workplace",
              [S["steel_sg"]], "high", how="Shutdown granted; MSDS consulted for materials present."),
        topic("K14", "Noise 90 dB and SG-04/SG-18 / Factories citations", "standard",
              "Noise limit and permit/PPE guidelines cited in extract verbatim.",
              "Legal/other backdrop.", "PRDS maintenance",
              [SX["osha_noise"], S["steel_sg"], S["fac_pdf"]], "medium",
              how="Verbatim cites <90 dB TWA (AP Factories Rule context), Factories Act sections, SG-04 and SG-18.",
              standard_extras={"issuer": "AP Factories Rules / Factories Act / Ministry of Steel", "version_or_date": "as cited in extract", "who_it_applies_to": "Factories / steel sector", "clause_summary": "Noise limit, PPE, PTW.", "link": S["steel_sg"]["url"]},
              operating=[nf("90", "dB", "Permissible noise level less than 90 dB TWA as quoted in HIRA verbatim", SX["osha_noise"]["url"], SX["osha_noise"]["publisher"])]),
        t_risk("K15"),
        topic("K16", "Instrumentation employees and contract workmen", "concept",
              "Populations at risk.", "Who may be harmed.", "C&I crews",
              [S["steel_sg"]], "medium", how="Employees and contractors."),
        t_plant("K17", "Steam/utilities areas of an integrated works"),
    ]

    sections = [
        section_note("Overview", f"{ref} | PRDS valve HIRA | {ex['activity'][:180]}",
                     "HIRA for PRDS valve/positioner/PT maintenance in low-O2, hot, noisy, elevated areas per procedure QSHE-P-Q-C&I-03.",
                     ["K01.one_line", "K02.one_line", "K23.definition", "K21.definition"],
                     ["Scope zone", "True title (header noisy)"],
                     ["[inference from K03.one_line, K09.operating_conditions] Time limits and hydration exist because the environment itself is a hazard driver."]),
        section_note("1.0 Activity", ex["activity"],
                     "Maintain/replace/calibrate PRDS valves including positioner and pressure transmitter work in a harsh elevated area, per QSHE-P-Q-C&I-03.",
                     ["K01.how_it_works", "K02.one_line", "K04.one_line"], ["Attach procedure"]),
        section_note("2.0 Scope / applicability", ex.get("scope") or "missing",
                     "Scope missing in extract.", ["K17.one_line"], ["Zone list"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Instrumentation employees and contract workmen.", ["K16.one_line"], ["Training"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank.", ["K15.one_line"], ["Blank meaning"]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "High Temperature, Pressure, Noise | Burn due to heat and pressure, hearing loss.",
                     "Heat/pressure can burn; noise can cause hearing loss.",
                     ["K05.hazards_to_people", "K12.one_line", "K14.operating_conditions"], ["Measured noise at point"]),
        section_note("5.0 Hazard identification, Hazard 2",
                     "Lack of Oxygen and Dehydration | Difficulty breathing..., Headache",
                     "Low oxygen and dehydration can cause breathing difficulty and headache.",
                     ["K06.hazards_to_people", "K09.one_line"], ["O2 alarm setpoints"]),
        section_note("5.0 Hazard identification, Hazard 3",
                     "Sudden movement of Valve and Dampers | Cut/Crush/Sprain",
                     "Unexpected valve/damper motion can cut, crush or sprain.",
                     ["K07.hazards_to_people", "K10.one_line"], ["Actuator energy type"]),
        section_note("5.0 Hazard identification, Hazard 4",
                     "Slip & Fall on monkey ladder/platform | Sprain/fracture/fall",
                     "Falls from ladders/platforms cause serious injuries.",
                     ["K08.hazards_to_people", "K11.one_line"], ["Anchor points"]),
    ]

    def mapper(h, i, text):
        tl = text.lower()
        if "30" in tl or "hydrat" in tl or "fresh air" in tl or "water" in tl:
            return text, ["K09.operating_conditions", "K06.one_line"], ["Enforcement rules"], None
        if "depressur" in tl or "moving parts" in tl or "isolation of the control" in tl:
            return text, ["K10.one_line", "K07.hazards_to_people"], ["Isolation points"], None
        if "safety belt" in tl:
            return text, ["K11.one_line", "K08.one_line"], ["Harness standard"], None
        if "ear" in tl or "thermal" in tl or "goggles" in tl or "gloves" in tl:
            return text, ["K12.one_line", "K18.definition"], ["PPE list"], None
        if "msds" in tl or "clearance" in tl or "shutdown" in tl:
            return text, ["K13.one_line"], ["Permit type"], None
        if "housekeeping" in tl or "caution" in tl:
            return text, ["K08.one_line"], ["Training"], None
        return text, ["K13.one_line"], ["Owner"], None

    sections += _ctrl_sections(ex, mapper)
    sections += [
        section_note("7.0 Legal / other requirements",
                     ex["risk_assessment"].get("verbatim") or "see verbatim",
                     "Structured legal list empty; verbatim cites noise <90 dB TWA, Factories Act, SG-04/SG-18.",
                     ["K14.one_line", "K14.operating_conditions"], ["Controlled copies"]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Hazards 1–4 acceptable; controls adequate; OH&S Nil.",
                     ["K15.one_line", "K19.definition"], ["Who accepted"]),
        section_note("9.0 Risk ratings", str(ex.get("risk_ratings")),
                     "All four hazards rated low risk / RAL-4 with Very Unlikely or Unlikely and Moderate harm. Unchanged (R7).",
                     ["K15.one_line", "K19.definition"], ["Scale definitions"]),
        section_note("Overall analysis", "PRDS harsh-area instrument HIRA.",
                     "Strong administrative time/hydration controls plus isolation and fall PPE. Scope missing. Do not re-rate.",
                     ["K01.one_line", "K09.operating_conditions", "K10.one_line", "K15.one_line"],
                     ["Zone + O2 monitoring rules"],
                     ["[inference from K06.hazards_to_people, K09.operating_conditions] Fresh-air breaks target the hypoxia/dehydration pathway."]),
    ]
    cross = [
        {"claim": "30-minute limit addresses hypoxia/heat.", "check": "K09 vs K06.", "result": "consistent"},
        {"claim": "Depressurise addresses pressure/movement injuries.", "check": "K10 vs K05/K07.", "result": "consistent"},
        {"claim": "Scope zones listed.", "check": "Extract scope missing.", "result": "cannot_tell"},
    ]
    return finalize("hira_34", ref, items, topic_docs, glossary, sections, cross, default_questions([
        {"id": "Q09", "question": "Provide QSHE-P-Q-C&I-03 controlled copy and PRDS zone/tag list.",
         "why_it_matters": "Procedure and scope are organisation-specific.",
         "fills_part_b_field": "organisation_context.identity.linked_procedures", "priority": 1},
    ]), "PRDS valve calibration/replacement steps", "missing — confirm PRDS zones",
                    {"site.zones": "scope missing"},
                    ["Header title noisy; scope missing; legal from verbatim.",
                     "Cached prds-control-valve topic."], hits_b, new_b)


def build_35():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_35")
    ref = "QSHE-H-C&I-G-35"
    # Weak extract: 0 hazards/controls — build from activity + title + other_requirements + risk narrative
    items = [
        km_item("K01", ex["activity"], "system", "in_hira", "Whole activity.", "detail",
                ["hot air gate cold air damper boiler feeder floor"], found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "Hot Air Gate / Cold Air Gate", "equipment", "in_hira", "Named gates.", "detail",
                ["pulverizer hot air gate"], found_in={"section": "1.0", "quote": "Hot Air Gate"}),
        km_item("K03", "Hot Air Damper / Cold Air Damper", "equipment", "in_hira", "Named dampers.", "detail",
                ["mill hot cold air damper"], found_in={"section": "1.0", "quote": "Hot Air Dampers"}),
        km_item("K04", "Limit Switches on feeder floor of boilers", "equipment", "in_hira", "Named instruments.", "explain",
                ["limit switch damper gate"], found_in={"section": "1.0", "quote": "Limit Switches in feeder floor"}),
        km_item("K05", "Boiler feeder floor dust and flue gas exposure (from title)", "hazard", "in_hira",
                "Title states dust and flue gas exposure though hazard table empty.", "detail",
                ["coal dust flue gas boiler feeder"], found_in={"section": "header title", "quote": ex["header"].get("title", "")}),
        km_item("K06", "SG-21 / SG-18 / SG-16", "standard", "in_hira", "Cited other requirements.", "explain",
                ["SG-21 SG-18 SG-16"], found_in={"section": "7.0/other", "quote": str(ex.get("other_requirements"))}),
        km_item("K07", "Risk acceptance narrative for hazards 1–3", "method", "in_hira",
                "Risk text refers to hazards 1–3 though table empty.", "explain",
                ["HIRA risk acceptance"], found_in={"section": "8.0", "quote": "hazards 1 and 2 and 3"}),
        km_item("K08", "all zones of the plant", "system", "in_hira", "Scope.", "explain",
                ["plant wide boilers"], found_in={"section": "2.0", "quote": ex["scope"]}),
        km_item("K09", "Instrumentation / contract workmen", "concept", "in_hira", "People.", "explain",
                ["instrumentation"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K10", "Integrated steel / captive power boilers context", "system", "prerequisite", "Root.", "explain",
                ["boiler pulverizer steel plant"], needed_by=["K01"], stop="one_sentence_explainable"),
        km_item("K11", "Flue gas (general)", "substance", "prerequisite", "Title mentions flue gas.", "detail",
                ["boiler flue gas CO hazards"], needed_by=["K05"]),
        km_item("K12", "Coal / mill dust", "substance", "prerequisite", "Feeder floor dust.", "explain",
                ["coal dust irritation"], needed_by=["K05"]),
    ]
    g_items, glossary, _ = common_glossary(13, ["PPE", "RAL", "OH&S", "QSHE", "C&I"])
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Maintenance of boiler feeder-floor air gates/dampers/limit switches", "system",
              "Maintain or replace hot/cold air gates, dampers and limit switches on boiler feeder floors.",
              "Keeps pulveriser primary-air isolation and temperature control devices operable.", "Boiler feeder floors (stated all zones)",
              [S["steel_process"], S["steel_sg"]], "medium",
              how="Gates isolate hot/cold air; dampers modulate flow/temperature; limit switches prove position; technicians service them in dusty feeder floors.",
              hazards=["Dust and flue-gas exposure; possible heat/moving dampers — details missing in extract hazard table."],
              safeguards=["Typical: permit, isolation, dust/gas PPE, SG guidelines cited."],
              why_humans="Actuators, switches and seals fail or need adjustment.",
              plant_to_confirm=["Boiler IDs", "Missing hazard/control tables"]),
        topic("K02", "Hot air gate / cold air gate", "equipment",
              "Shutoff gates that isolate hot or cold primary air to a coal pulveriser/mill.",
              "Safety isolation of air paths when mills stop or trip conditions occur.", "Pulveriser air ducts at feeder floor",
              [S["steel_process"]], "medium",
              how="Powered gates open/close to admit or block hot/cold air; interlocks often tie to mill status/temperature.",
              failure=["Gate jams, actuator failure, false limit indication."],
              hazards=["Moving gate parts; hot air if isolation incomplete; dust."],
              safeguards=["Shutdown/isolation before work; PPE."],
              why_humans="Mechanical/electrical repairs and limit switch setting."),
        topic("K03", "Hot/cold air dampers", "equipment",
              "Modulating dampers proportioning hot and cold air to control mill outlet temperature and airflow.",
              "Process control of pulveriser drying/temperature.", "Primary air ducting",
              [S["steel_process"]], "medium",
              how="Linked dampers adjust mix of hot and cold air under temperature/flow control.",
              failure=["Damper sticking, position feedback faults."],
              hazards=["Moving blades; heat; dust."],
              safeguards=["Isolate drives; prove zero energy."],
              why_humans="Actuator and linkage maintenance."),
        topic("K04", "Limit switches on gates/dampers", "equipment",
              "Switches that indicate open/closed (or position) of gates and dampers to control systems.",
              "Prove device position for interlocks and operator displays.", "Mounted on gate/damper actuators",
              [S["steel_process"], S["osha_electrical"]], "medium",
              how="Mechanical actuation closes electrical contacts at end positions.",
              hazards=["Electrical contact during adjustment; awkward access in dusty floors."],
              safeguards=["Isolate power; PPE."],
              why_humans="Adjustment, replacement, cable repairs."),
        topic("K05", "Dust and flue gas exposure on feeder floor", "hazard",
              "Breathing dust and possible flue-gas constituents while working on boiler feeder floors.",
              "Title of the HIRA highlights this exposure though the hazard table is empty in the extract.", "Boiler feeder floors",
              [SX["niosh_dust"], S["steel_sg"]], "medium",
              how="Coal dust from feeders and flue-gas leaks can enter the breathing zone during maintenance.",
              hazards=["Irritation of eyes/nose/throat; flue gas may include CO and other combustion products — confirm on site."]),
        topic("K06", "SG-21, SG-18, SG-16", "standard",
              "Ministry of Steel guidelines on fuel gases, PPE and fire safety cited as other requirements.",
              "Industry guidance backdrop for this job.", "Cited for boiler/fuel-related instrument work",
              [S["steel_sg"]], "high",
              how="SG-21 fuel gases, SG-18 PPE, SG-16 fire safety expectations.",
              standard_extras={"issuer": "Ministry of Steel", "version_or_date": "as in sector guidelines PDF", "who_it_applies_to": "Iron & steel sector", "clause_summary": "Fuel gas, PPE, fire safety.", "link": S["steel_sg"]["url"]}),
        t_risk("K07"),
        topic("K08", "All zones of the plant", "system",
              "Scope stated as all plant zones (where such boiler feeder instruments exist).",
              "Geographic applicability.", "Plant-wide boilers",
              [S["steel_sg"]], "medium", how="Captive power/process boilers may exist in multiple zones."),
        topic("K09", "Instrumentation employees and contract workmen", "concept",
              "Populations at risk.", "Who may be harmed.", "C&I crews",
              [S["steel_sg"]], "medium", how="Employees and contractors."),
        t_plant("K10", "Boiler/pulveriser areas of an integrated works"),
        topic("K11", "Flue gas (general)", "substance",
              "Combustion product gas leaving a boiler; may contain CO2, N2, O2, CO, SOx/NOx and particulates depending on fuel/firing.",
              "Named exposure in the HIRA title.", "Boiler ducts/flues near feeder floors if leaks occur",
              [S["steel_sg"], SX["niosh_dust"]], "medium",
              how="Flue gas is drawn through ducts; leaks expose workers to asphyxiant/toxic constituents.",
              hazards=["Asphyxiation/CO poisoning risk if CO present; irritation."],
              substance_extras={
                  "composition": "Plant- and fuel-specific; often CO2/N2-rich with residual O2 and pollutants.",
                  "toxic_limits": [nf("50", "ppm", "CO TWA if CO present — Factories Act Schedule II reference used generally", "https://mynation.net/laws/bare-acts/factoriesact/fac-sch2.htm", "Factories Act Schedule II")],
                  "flammable_range": "Not primarily a fuel gas stream; treat leaks case-by-case.",
                  "density_vs_air": "Often denser components present — do not assume safe layering.",
                  "odour": "Variable; do not rely on smell for CO.",
                  "health_effects_by_dose": "Irritation; CO effects if present.",
                  "first_aid": "Fresh air; emergency care for suspected inhalation.",
              },
              plant_to_confirm=["Actual flue gas MSDS / monitoring"]),
        topic("K12", "Coal / mill dust", "substance",
              "Airborne coal and mill dust common on feeder floors.",
              "Dust exposure driver.", "Feeder floors",
              [SX["niosh_dust"], S["steel_sg"]], "medium",
              how="Handling coal feed creates respirable and inhalable dust.",
              hazards=["Eye/nose/throat irritation; fire/explosion dust hazard in some conditions."]),
    ]

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')}",
                     "HIRA for hot/cold air gates, dampers and limit switches on boiler feeder floors. Extract has EMPTY hazard and control tables — best-effort from activity/title/other requirements.",
                     ["K01.one_line", "K02.one_line", "K05.one_line", "K15.definition"],
                     ["Full hazard identification", "Existing controls list", "Risk ratings"],
                     ["[inference from K05.one_line, K06.one_line] Title and SG citations imply dust/flue-gas and PPE/fire/fuel-gas themes even without a filled hazard table."]),
        section_note("1.0 Activity", ex["activity"],
                     "Maintain/replace hot and cold air gates, dampers and limit switches on boiler feeder floors.",
                     ["K01.how_it_works", "K02.one_line", "K03.one_line", "K04.one_line"], ["Boiler list"]),
        section_note("2.0 Scope / applicability", ex["scope"], "All zones of the plant.",
                     ["K08.one_line", "K10.one_line"], ["Which boilers actually in scope"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Instrumentation employees and contract workmen.", ["K09.one_line"], ["Training"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields missing/blank.", ["K07.one_line"], ["Blank meaning"]),
        section_note("5.0 Hazard identification", "missing",
                     "No hazard rows extracted. Title indicates dust and flue gas exposure on feeder floors of boilers.",
                     ["K05.hazards_to_people", "K11.hazards_to_people", "K12.one_line"],
                     ["Authoritative hazard table"],
                     ["[inference from K05.one_line] Using title as the only hazard cue is a deviation forced by empty extract."]),
        section_note("6.0 Existing controls", "missing",
                     "No controls extracted. Other requirements cite SG-21, SG-18 and SG-16 as guidance backdrop only — not a substitute for site controls (R6).",
                     ["K06.one_line"], ["Actual control list"]),
        section_note("7.0 Legal / other requirements",
                     str(ex.get("other_requirements")),
                     "Cites Safety Guidelines SG-21 (fuel gases), SG-18 (PPE), SG-16 (fire safety).",
                     ["K06.one_line", "K06.standard_extras"], ["Controlled copies"]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Narrative says hazards 1–3 acceptable and controls adequate, but hazard/control tables are missing in extract — consistency cannot be fully checked.",
                     ["K07.one_line", "K14.definition"], ["Completed tables"],
                     ["[inference from K07.one_line] Acceptance text without listed hazards is incomplete documentation in the extract."]),
        section_note("9.0 Risk ratings", "missing",
                     "No ratings extracted — not invented (R7).", ["K07.one_line"], ["Rating table"]),
        section_note("Overall analysis", "Weak extract boiler feeder-floor instruments HIRA.",
                     "Pack built from activity, title and SG citations. Hazards/controls/ratings missing — logged deviation; continued.",
                     ["K01.one_line", "K05.one_line", "K06.one_line"], ["Re-extract source document"],
                     ["[inference from K02.how_it_works, K05.one_line] Feeder-floor gate/damper work is credible dust/flue exposure work even without a filled table."]),
    ]
    cross = [
        {"claim": "Hazard table populated.", "check": "Extract empty.", "result": "cannot_tell"},
        {"claim": "SG citations present for fuel gas/PPE/fire.", "check": "other_requirements.", "result": "consistent"},
        {"claim": "Risk narrative vs missing hazards.", "check": "Section 8 vs 5.", "result": "questionable"},
    ]
    return finalize("hira_35", ref, items, topic_docs, glossary, sections, cross, default_questions([
        {"id": "Q09", "question": "Provide the missing hazard identification, existing controls and risk rating tables for this HIRA.",
         "why_it_matters": "Extract has 0 hazards/controls/ratings; pack is best-effort only.",
         "fills_part_b_field": "organisation_context.controls", "priority": 1},
    ]), "boiler feeder-floor instrument maintenance steps", "all zones of the plant", {},
                    ["CRITICAL weak extract: 0 hazards, 0 controls, 0 ratings — best-effort from activity/title/SG citations; continued per instructions.",
                     "Cached boiler-air-gates-dampers topic."], hits_b, new_b)


def build_36():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_36")
    ref = "QSHE-H-C&I-G-36"
    items = [
        km_item("K01", ex["activity"][:140] + "...", "system", "in_hira", "Whole activity.", "detail",
                ["belt scale coal conveyor load cell tachometer"], found_in={"section": "1.0", "quote": ex["activity"][:220]}, prereqs=["K02", "K03"]),
        km_item("K02", "Belt Scales of Coal Conveyor CC63 and CC64", "equipment", "in_hira", "Named equipment.", "detail",
                ["conveyor belt scale coal"], found_in={"section": "1.0", "quote": "Belt Scales of Coal Conveyor CC63 and CC64"}),
        km_item("K03", "Load cells and Tachometer", "equipment", "in_hira", "Named components.", "detail",
                ["belt scale load cell tachometer"], found_in={"section": "1.0", "quote": "Load cells, and Tachometer"}),
        km_item("K04", "QSHE-P-Q-C&I-03", "method", "in_hira", "Cited procedure.", "explain",
                ["calibration procedure"], found_in={"section": "1.0", "quote": "QSHE-P-Q-C&I-03"}),
        km_item("K05", "Exposure to dust", "hazard", "in_hira", "Hazard 1.", "detail",
                ["coal dust"], found_in={"section": "5.0 H1", "quote": "Exposure to dust"}),
        km_item("K06", "Material handling (hazard 2 controls)", "hazard", "prerequisite",
                "Controls for tools/tackles/lifting.", "explain", ["material handling"], needed_by=["K01"]),
        km_item("K07", "Housekeeping/slip (hazard 3)", "hazard", "prerequisite",
                "Housekeeping control block.", "explain", ["housekeeping slip"], needed_by=["K01"]),
        km_item("K08", "Conveyor motion / energy (implied by shutdown & ratings hazard 4)", "hazard", "prerequisite",
                "Ratings include hazard 4; shutdown control implies conveyor energy.", "detail",
                ["conveyor lockout belt scale"], needed_by=["K01"]),
        km_item("K09", "Dust mask / goggles PPE", "control", "in_hira", "Dust PPE.", "explain",
                ["dust mask goggles"], found_in={"section": "6.0 H1", "quote": "dust mask"}),
        km_item("K10", "Shutdown / work permit", "control", "in_hira", "Energy control.", "detail",
                ["conveyor LOTO permit"], found_in={"section": "6.0 H1", "quote": "Shutdown / Work permit"}),
        km_item("K11", "Proper tools/tackles / material handling training", "control", "in_hira", "Handling controls.", "explain",
                ["material handling training"], found_in={"section": "6.0 H2", "quote": "Safety training on material handling"}),
        km_item("K12", "Housekeeping / caution / training", "control", "in_hira", "H3 control.", "explain",
                ["housekeeping"], found_in={"section": "6.0 H3", "quote": "Housekeeping"}),
        km_item("K13", "Risk method / RAL", "method", "in_hira", "Four ratings present.", "explain",
                ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        km_item("K14", "TPP / all areas of plant", "system", "in_hira", "Scope/context.", "explain",
                ["thermal power plant coal conveyor"], found_in={"section": "2.0 / title", "quote": ex["scope"]}),
        km_item("K15", "Instrumentation / contract workmen", "concept", "in_hira", "People.", "explain",
                ["instrumentation"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K16", "Integrated plant / TPP coal handling", "system", "prerequisite", "Root.", "explain",
                ["coal handling plant belt conveyor"], needed_by=["K01"], stop="one_sentence_explainable"),
    ]
    g_items, glossary, _ = common_glossary(17, ["PPE", "RAL", "OH&S", "QSHE", "C&I", "TPP"])
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Belt scale maintenance/calibration on CC63/CC64", "system",
              "Maintain, replace or calibrate belt scales on coal conveyors CC63 and CC64 including load cells and tachometer, per QSHE-P-Q-C&I-03.",
              "Keeps coal mass-flow measurement accurate for TPP/fuel accounting.", "Coal conveyors CC63/CC64 (TPP)",
              [SX["thayer"], SX["siemens"], SX["msha"]], "high",
              how="Weighbridge load cells measure belt load; tachometer measures speed; integrator computes rate. Work requires conveyor isolation.",
              hazards=["Coal dust, handling of components, slips, unexpected belt motion if not locked out."],
              safeguards=["Shutdown/permit, dust PPE, proper tackles, housekeeping, LOTO."],
              why_humans="Calibration drift and component failures require periodic work.",
              plant_to_confirm=["Conveyor lockout points"]),
        topic("K02", "Coal conveyor belt scale (CC63/CC64)", "equipment",
              "In-motion scale weighing coal on a belt conveyor.",
              "Measures mass flow for process and commercial control.", "On conveyors CC63 and CC64",
              [SX["thayer"], SX["siemens"]], "high",
              how="Load cells under weigh idlers sense belt load; speed sensor provides belt velocity; electronics compute flow/total.",
              failure=["Build-up, misalignment, load-cell damage, speed sensor slip."],
              hazards=["Working beside conveyors — entanglement if not locked out; dust."],
              safeguards=["LOTO/block against motion before work."],
              why_humans="Calibration and mechanical/electrical repairs."),
        topic("K03", "Load cells and tachometer (speed sensor)", "equipment",
              "Force sensors and belt-speed sensor used by the belt scale.",
              "Provide the two signals needed for mass-flow calculation.", "At weighbridge and belt/tail pulley area",
              [SX["thayer"], SX["siemens"], SX["blh"]], "high",
              how="Load cells output force proportional to load; tachometer/encoder measures belt travel/speed.",
              failure=["Cable damage, contamination, mechanical binding, encoder slip."],
              hazards=["Handling cells; access near moving belt if not isolated."],
              safeguards=["Permit/shutdown; lifting aids."],
              why_humans="Replacement and calibration."),
        topic("K04", "Work procedure QSHE-P-Q-C&I-03", "method",
              "Plant-controlled procedure for calibration/work.",
              "Governs how calibration is done.", "C&I document control",
              [S["steel_sg"]], "low",
              how="Follow plant procedure — contents are Part B.",
              method_extras={"steps": ["Use controlled procedure"], "scales": "n/a", "how_results_read": "Plant-defined"},
              plant_to_confirm=["Attach procedure"]),
        t_dust("K05"),
        t_handling("K06"),
        t_slip("K07"),
        topic("K08", "Unexpected conveyor motion / stored energy", "hazard",
              "Belt movement or stored tension that can entangle or strike a worker during scale work.",
              "Implied by shutdown/permit controls and a fourth rated hazard without extracted hazard text.", "At the conveyor",
              [SX["msha"]], "high",
              how="Energised drives or residual belt tension move the belt; workers in the weighbridge area can be caught.",
              hazards=["Entanglement, crush, struck-by."],
              safeguards=["Lock-out, tag-out, try-out, block against motion."]),
        t_ppe("K09"),
        topic("K10", "Shutdown / work permit before belt-scale work", "control",
              "Take shutdown/permit as applicable before starting.",
              "Ensures conveyor energy is controlled.", "Permit desk / conveyor MCC",
              [SX["msha"], S["steel_sg"]], "high",
              how="Isolate electrical energy, lock/tag, try, and block belt motion before accessing scale parts."),
        topic("K11", "Proper tools/tackles and material-handling training", "control",
              "Use correct lifting tools and trained methods for handling instruments/equipment.",
              "Reduces handling injuries.", "During component change",
              [S["material_handling"], S["steel_sg"]], "high", how="Select rated tackles; trained persons lift."),
        t_housekeeping("K12"),
        t_risk("K13"),
        topic("K14", "TPP coal conveyors / all plant areas scope wording", "system",
              "Thermal power plant coal conveyors; scope text says all areas of plant.",
              "Locates CC63/CC64 work.", "TPP coal handling",
              [S["steel_sg"]], "medium", how="Coal conveyors feed boilers; belt scales sit on selected conveyors."),
        topic("K15", "Instrumentation employees and contract workmen", "concept",
              "Populations at risk.", "Who may be harmed.", "C&I crews",
              [S["steel_sg"]], "medium", how="Employees and contractors."),
        t_plant("K16", "TPP / coal handling linked to the works"),
    ]

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')}",
                     "HIRA for belt-scale maintenance/calibration on coal conveyors CC63/CC64 (TPP), including load cells and tachometer.",
                     ["K01.one_line", "K02.one_line", "K03.one_line", "K22.definition"],
                     ["Full hazard texts for 2–4"],
                     ["[inference from K10.one_line, K08.hazards_to_people] Shutdown/permit is central because belt motion is life-critical near conveyors."]),
        section_note("1.0 Activity", ex["activity"],
                     "Maintain/replace/calibrate belt scales on CC63/CC64 including load cells and tachometer per QSHE-P-Q-C&I-03.",
                     ["K01.how_it_works", "K02.one_line", "K03.one_line", "K04.one_line"], ["Attach procedure"]),
        section_note("2.0 Scope / applicability", ex["scope"],
                     "Wording says all areas of plant (conveyors named in activity).",
                     ["K14.one_line", "K22.definition"], ["Confirm only CC63/CC64 vs plant-wide"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Instrumentation employees and contract workmen.", ["K15.one_line"], ["Training"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank.", ["K13.one_line"], ["Blank meaning"]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Exposure to dust | Irritation of eyes, nose and throat",
                     "Dust can irritate eyes, nose and throat.", ["K05.hazards_to_people", "K09.one_line"], ["Dust monitoring"]),
        section_note("5.0 Hazard identification (hazards 2–4 text incomplete)",
                     "Controls/ratings imply handling, housekeeping and a fourth hazard; only dust fully extracted.",
                     "H2 handling, H3 housekeeping/slip, H4 likely conveyor energy — confirm with plant.",
                     ["K06.one_line", "K07.one_line", "K08.one_line"], ["Authoritative hazard statements"]),
    ]

    def mapper(h, i, text):
        tl = text.lower()
        if "dust" in tl or "goggle" in tl or "ppe" in tl:
            return text, ["K09.one_line", "K17.definition"], ["PPE list"], None
        if "permit" in tl or "shutdown" in tl:
            return text, ["K10.one_line", "K08.hazards_to_people"], ["LOTO points"], [
                "[inference from K08.how_it_works, K10.one_line] Permit/shutdown must include proving the belt cannot move."
            ]
        if "tackl" in tl or "tool" in tl or "material handling" in tl:
            return text, ["K11.one_line", "K06.one_line"], ["Tackle certificates"], None
        if "housekeeping" in tl:
            return text, ["K12.one_line", "K07.one_line"], ["Training"], None
        return text, ["K10.one_line"], ["Owner"], None

    sections += _ctrl_sections(ex, mapper)
    sections += [
        section_note("7.0 Legal / other requirements", "missing",
                     "No legal citations extracted.", ["K13.one_line"], ["Any conveyor electrical rules used"]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Hazards 1–4 acceptable; controls adequate; OH&S Nil.",
                     ["K13.one_line", "K18.definition"], ["Who accepted"]),
        section_note("9.0 Risk ratings", ex["sections"]["9.0_risk_ratings"]["text"],
                     "Four hazards all Very Unlikely / Slight / Very low / RAL-4. Unchanged (R7).",
                     ["K13.one_line", "K18.definition"], ["Hazard 4 statement text", "Scale definitions"]),
        section_note("Overall analysis", "Coal belt-scale HIRA.",
                     "Dust PPE + handling + housekeeping + shutdown/permit. Fourth hazard rated but not fully extracted — do not invent its text; do not re-rate.",
                     ["K01.one_line", "K10.one_line", "K13.one_line"], ["Full hazard 2–4 text"],
                     ["[inference from K02.how_it_works, K10.one_line] Belt-scale work without LOTO would be inconsistent with conveyor safety practice."]),
    ]
    cross = [
        {"claim": "Dust PPE addresses dust irritation.", "check": "K09 vs K05.", "result": "consistent"},
        {"claim": "Four ratings but only one full hazard statement.", "check": "Extract completeness.", "result": "questionable"},
        {"claim": "Scale definitions.", "check": "Not in HIRA.", "result": "cannot_tell"},
    ]
    return finalize("hira_36", ref, items, topic_docs, glossary, sections, cross, default_questions([
        {"id": "Q09", "question": "Provide hazard statements 2–4 and confirm CC63/CC64 LOTO points.",
         "why_it_matters": "Ratings list four hazards; extract only details dust fully.",
         "fills_part_b_field": "organisation_context.job.stop_work_triggers", "priority": 1},
    ]), "belt scale calibration/replacement steps", "all areas / TPP CC63-CC64", {},
                    ["Hazard 2–4 text incomplete vs four ratings; inferred from controls.",
                     "Cached belt-scale-load-cell topic."], hits_b, new_b)
