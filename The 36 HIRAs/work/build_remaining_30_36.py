# -*- coding: utf-8 -*-
"""
Build output packs for hira_30 .. hira_36.
Compact generator following pack_common + hira_20/29 patterns.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pack_common import (
    CACHE_HITS,
    CACHE_NEW,
    OUTPUT,
    S,
    WORK,
    append_run_log,
    default_fields_not_informed,
    dump_partb_with_hints,
    dump_yaml,
    ensure_topic_cache,
    gloss,
    km_item,
    load_extract,
    nf,
    section_note,
    src,
    topic,
    update_state,
)

ROOT = Path(__file__).resolve().parent.parent
READER = "engineer with general science and no steel, gas or plant-safety knowledge"
DATE = "2026-11-29"

# Extra sources
SX = {
    "ametek": src(
        "https://www.ametek-land.com/-/media/AmetekLandInstruments/Documentation/Industries/Steel/AMETEK_Land_Liquid_Metal_Temperature_Measurement_Application_Note_Rev_2_EN.pdf",
        "AMETEK Land – Liquid metal temperature measurement",
    ),
    "hen": src(
        "https://www.heraeus-electro-nite.com/dam/jcr:434922de-a99b-415b-bb62-ebb7a0af120f/celoxforon-lineprocesscontrolinmodernsteelmaking-rudimaes%20-%20clean.pdf",
        "Heraeus Electro-Nite – Celox / immersion lance",
    ),
    "amepa": src("https://amepa.com/produkte/esd/", "AMEPA – Electromagnetic Slag Detection"),
    "dbm_slag": src("https://dbmsteel.com/ladle-slag-detection-methods/", "DBM Steel – Ladle slag detection methods"),
    "thermax": src(
        "https://www.thermaxglobal.com/industrial-products/steam-accessories/steam-distribution/pressure-reducing-and-desuperheating-system",
        "Thermax – PRDS",
    ),
    "forbes": src(
        "https://www.forbesmarshall.com/wp-content/uploads/2024/10/Pressure-Reducing-and-Desuperheating-Valves.pdf",
        "Forbes Marshall – PRDS valves",
    ),
    "foundry": src(
        "https://www.foundrymag.com/issues-and-ideas/article/21924815/handling-the-heat-of-weighing-foundry-ladles",
        "Foundry Mag – Crane ladle weighing in heat",
    ),
    "blh": src("https://docs.blhnobel.com/?id=2931", "BLH Nobel – Weighing systems servicing"),
    "msha": src(
        "https://www.msha.gov/sites/default/files/Alerts%20and%20Hazards/Belt%20Conveyor%20Safety%20Alert.pdf",
        "MSHA – Belt conveyor safety alert",
    ),
    "thayer": src(
        "https://www.thayerscale.com/conveyor-belt-scale-calibration-guide-for-accuracy/",
        "Thayer Scale – Belt scale calibration guide",
    ),
    "siemens": src(
        "https://cache.industry.siemens.com/dl/files/602/109812602/att_1111576/v1/Calibration_and_verification_of_Belt_Conveyor_Scales.pdf",
        "Siemens – Belt conveyor scale calibration",
    ),
    "osha_heat": src("https://www.osha.gov/heat-exposure", "OSHA – Heat exposure"),
    "osha_noise": src("https://www.osha.gov/noise", "OSHA – Occupational noise"),
    "niosh_dust": src("https://www.cdc.gov/niosh/topics/dust/", "NIOSH – Dust topics"),
    "ispat_sms": src("https://www.ispatguru.com/basic-oxygen-furnace/", "IspatGuru – BOF / steelmaking"),
    "ispat_bf": src("https://www.ispatguru.com/blast-furnace-and-its-design/", "IspatGuru – Blast furnace"),
    "osha_confined": src("https://www.osha.gov/confined-spaces", "OSHA – Confined spaces / oxygen deficiency context"),
}


def seed_shared() -> None:
    ensure_topic_cache("sg-18-ppe", ["SG/18 PPE management – Ministry of Steel."], [S["steel_sg"]], "SG-18 PPE")
    ensure_topic_cache("sg-04-permit-to-work", ["SG/04 Permit to Work – Ministry of Steel."], [S["steel_sg"]], "SG-04 PTW")
    ensure_topic_cache("slip-and-fall", ["Slips/trips/falls cause cuts, sprains, fractures."], [S["sec32"], S["osha_fall"]], "Slip and fall")
    ensure_topic_cache(
        "manual-temp-lance",
        [
            "Manual immersion temperature lances dip disposable thermocouple tips into liquid iron/steel.",
            "Operators work near radiant heat, splash and fumes; tips are consumable.",
        ],
        [SX["ametek"], SX["hen"]],
        "Manual temperature lance",
    )
    ensure_topic_cache(
        "auto-temp-lance",
        [
            "Automatic lances immerse probes into liquid metal by machine; still need maintenance in hot, dusty SMS areas.",
            "Regular lance/cable/contact-block checks are required for reliable readings.",
        ],
        [SX["hen"], SX["ametek"]],
        "Automatic temperature lance",
    )
    ensure_topic_cache(
        "crane-ladle-weighing",
        [
            "Crane/ladle weighing uses load cells on hot-metal or steel ladle cranes, often with heat shielding and remote displays.",
            "Maintenance includes load cells, calibration weights, giant displays and telemetry.",
        ],
        [SX["foundry"], SX["blh"]],
        "Crane ladle / overload weighing",
    )
    ensure_topic_cache(
        "slag-detection-system",
        [
            "Slag detection systems (electromagnetic or optical) detect slag in ladle-to-tundish transfer to limit carry-over.",
            "Sensors/electronics near SMS require isolation and dust/electrical precautions during maintenance.",
        ],
        [SX["amepa"], SX["dbm_slag"]],
        "Slag detection system",
    )
    ensure_topic_cache(
        "prds-control-valve",
        [
            "PRDS reduces steam pressure and temperature together using a control valve and desuperheating spray.",
            "Maintenance involves hot, noisy, sometimes oxygen-deficient areas and high platforms.",
        ],
        [SX["thermax"], SX["forbes"]],
        "PRDS control valve",
    )
    ensure_topic_cache(
        "boiler-air-gates-dampers",
        [
            "Hot/cold air gates and dampers on pulveriser/feeder floors control primary-air temperature and isolate mills.",
            "Limit switches confirm gate/damper position; feeder floors have dust and flue-gas exposure.",
        ],
        [S["steel_process"], S["steel_sg"]],
        "Boiler hot/cold air gates and dampers",
    )
    ensure_topic_cache(
        "belt-scale-load-cell",
        [
            "Belt scales weigh material on conveyors using load cells and a speed sensor/tachometer.",
            "Calibration and load-cell work require conveyor isolation (LOTO) and dust PPE on coal conveyors.",
        ],
        [SX["thayer"], SX["siemens"], SX["msha"]],
        "Conveyor belt scale",
    )
    ensure_topic_cache(
        "sg-21-fuel-gases",
        ["SG/21 Handling of Fuel Gases."],
        [S["steel_sg"]],
        "SG-21",
    )
    ensure_topic_cache(
        "sg-16-fire-safety",
        ["SG/16 Fire Safety – Ministry of Steel sector guidelines."],
        [S["steel_sg"]],
        "SG-16 Fire Safety",
    )


def t_risk(kid):
    return topic(
        kid, "HIRA risk rating method", "method",
        "Scores likelihood and severity into a risk category and RAL code.",
        "Explains ratings without changing them (R7).",
        "OH&S risk procedures.",
        [S["steel_sg"]], "medium",
        how="Select likelihood/severity from plant scales, read matrix, assign RAL. Scales are Part B.",
        method_extras={"steps": ["Identify", "Score", "Classify", "Accept/monitor"], "scales": "Plant-specific", "how_results_read": "RAL acceptability is organisation-defined."},
        plant_to_confirm=["Matrix and RAL definitions"],
    )


def t_plant(kid, where="Integrated steelworks"):
    return topic(
        kid, "Integrated steel plant / C&I context", "system",
        "Linked ironmaking–steelmaking–utilities site where instrumentation maintains field devices.",
        "Root context for C&I maintenance HIRAs.",
        where,
        [S["steel_sg"], SX["ispat_sms"]], "high",
        how="Process units share utilities; C&I keeps measurement and control devices working under operations clearance.",
    )


def t_prejob(kid):
    return topic(kid, "Pre-job safety discussion", "control",
                 "Short briefing on hazards, controls and behaviours before work starts.",
                 "Aligns the crew before tools come out.", "Job site / permit office",
                 [S["steel_sg"]], "medium", how="Supervisor-led talk; often recorded on the permit.")


def t_ppe(kid):
    return topic(kid, "Usage of PPE", "control",
                 "Wearing required personal protective equipment for residual risk.",
                 "Last layer of defence.", "On the person during the job",
                 [S["steel_sg"]], "high", how="Select from plant PPE matrix for the hazards present.")


def t_housekeeping(kid):
    return topic(kid, "Housekeeping, caution boards, training", "control",
                 "Keep floors clear, post warnings, and use trained people to reduce slips and mishaps.",
                 "Supports slip/fall and general safe practice.", "Work platforms and access routes",
                 [S["osha_fall"], S["steel_sg"]], "medium", how="Clean floors, signs and training reduce incidents.")


def t_permit(kid):
    return topic(kid, "Work permit / clearance / shutdown", "control",
                 "Formal permission or shutdown before starting maintenance.",
                 "Prevents unofficial work on live equipment.", "Permit desk / operations control",
                 [S["steel_sg"]], "high", how="Authorised person issues permit after isolations/conditions are met.")


def t_slip(kid):
    return topic(kid, "Slip and fall", "hazard",
                 "Loss of footing leading to same-level or lower-level fall injuries.",
                 "Named or implied hazard on platforms and mill floors.", "Platforms, stairs, monkey ladders",
                 [S["osha_fall"], S["sec32"]], "high",
                 how="Low friction, clutter or missing edge protection causes falls.",
                 hazards=["Sprain, cut, fracture, crush."])


def t_dust(kid):
    return topic(kid, "Exposure to dust / particulate", "hazard",
                 "Inhaling or contacting airborne dust that irritates eyes, nose and throat.",
                 "Common in SMS, crane bays, boiler feeder floors and coal conveyors.", "Dusty process areas",
                 [SX["niosh_dust"], S["steel_sg"]], "high",
                 how="Disturbing settled dust or process emissions raises particulate in the breathing zone.",
                 hazards=["Irritation of eyes, nose, throat; chronic lung risk depends on dust type (Part B)."])


def t_hot_surface(kid):
    return topic(kid, "Contact with hot surfaces / hot conditions", "hazard",
                 "Skin contact with hot equipment or work in high radiant/ambient heat causing burns.",
                 "Dominant hazard for temperature-lance maintenance near liquid metal.", "SMS ladle/furnace areas",
                 [SX["osha_heat"], SX["ametek"]], "high",
                 how="Stored heat in lance tubes and radiant heat from liquid metal transfer energy to skin/clothing.",
                 hazards=["Burns at contact areas; heat illness in hot conditions."])


def t_electrical(kid):
    return topic(kid, "Electrical hazard during instrument work", "hazard",
                 "Shock or arc from energised circuits, panels or poorly earthed junction boxes.",
                 "Present when maintaining powered sensors, displays and panels.", "Instrument JB/panels",
                 [S["osha_electrical"], S["osha_loto"]], "high",
                 how="Contact with live conductors or failed earthing exposes the body to current.",
                 hazards=["Electric shock, burns."])


def t_handling(kid):
    return topic(kid, "Equipment / material handling", "hazard",
                 "Manual lifting and tool use that can cut, strain or crush.",
                 "Applies when moving instruments, load cells or calibration weights.", "At the equipment",
                 [S["material_handling"], S["steel_sg"]], "medium",
                 how="Overexertion, dropped loads and sharp edges injure hands/body.",
                 hazards=["Cuts, sprains, fractures."],
                 operating=[nf("50", "kg", "Example per-person lift limit stated in some plant HIRAs (organisation rule)", S["material_handling"]["url"], S["material_handling"]["publisher"])])


def common_glossary(start, keys):
    items, gl = [], []
    i = start
    bank = {
        "PPE": ("Personal Protective Equipment", "Worn equipment reducing residual exposure.", S["steel_sg"]),
        "RAL": ("Risk Acceptable Level", "Organisation code for risk acceptability; meaning is Part B.", S["steel_sg"]),
        "OH&S": ("Occupational Health and Safety", "Health and safety management context.", S["steel_sg"]),
        "QSHE": ("Quality, Safety, Health and Environment", "Document-prefix acronym.", S["steel_sg"]),
        "C&I": ("Control and Instrumentation", "Instrumentation discipline in the doc number.", S["steel_sg"]),
        "SMS": ("Steel Melting Shop", "Steelmaking area of an integrated works.", SX["ispat_sms"]),
        "FR": ("Flame Retardant / Fire Resistant", "Clothing resisting ignition/heat.", S["steel_sg"]),
        "PRDS": ("Pressure Reducing and Desuperheating Station", "Steam pressure and temperature conditioning system.", SX["thermax"]),
        "JB": ("Junction Box", "Enclosure for cable terminations.", S["osha_electrical"]),
        "TPP": ("Thermal Power Plant", "Power generation area often linked to a steelworks.", S["steel_sg"]),
    }
    for key in keys:
        kid = f"K{i:02d}"
        exp, definition, source = bank[key]
        term = "F.R. Coats" if key == "FR" else key
        items.append(km_item(kid, term, "acronym", "in_hira", f"Appears as {term}.", "define", [term],
                             found_in={"section": "header/controls", "quote": term}))
        gl.append(gloss(kid, term, definition, source, exp))
        i += 1
    return items, gl, i


def default_questions(extra=None):
    qs = [
        {"id": "Q01", "question": "Is this the live controlled revision and who approved it?",
         "why_it_matters": "Need currency before relying on controls.",
         "fills_part_b_field": "organisation_context.identity.is_current_version", "priority": 1},
        {"id": "Q02", "question": "Provide likelihood/severity scales, matrix and RAL meaning.",
         "why_it_matters": "Ratings lack scale definitions (R7).",
         "fills_part_b_field": "organisation_context.risk_method.matrix", "priority": 1},
        {"id": "Q03", "question": "What does blank incident history mean?",
         "why_it_matters": "Interpret section 4.0.",
         "fills_part_b_field": "organisation_context.incidents.blank_means", "priority": 2},
        {"id": "Q04", "question": "List exact zones/units and equipment tags in scope.",
         "why_it_matters": "Scope text is coarse or missing.",
         "fills_part_b_field": "organisation_context.site.zones", "priority": 2},
        {"id": "Q05", "question": "Describe permit/clearance process and competent authority.",
         "why_it_matters": "Permission mentioned without workflow.",
         "fills_part_b_field": "organisation_context.job.permit_process", "priority": 1},
        {"id": "Q06", "question": "What emergency arrangements apply for this job?",
         "why_it_matters": "HIRA omits rescue details.",
         "fills_part_b_field": "organisation_context.emergency.arrangements", "priority": 2},
        {"id": "Q07", "question": "Provide controlled copies of cited legal/guideline instruments.",
         "why_it_matters": "Confirm controlled copy in force.",
         "fills_part_b_field": "organisation_context.legal_copies", "priority": 2},
        {"id": "Q08", "question": "What training and contractor rules are mandatory?",
         "why_it_matters": "Contract workmen listed.",
         "fills_part_b_field": "organisation_context.people.training_required", "priority": 2},
    ]
    if extra:
        qs.extend(extra)
    return qs


def write_partb(out, ref, hint_map, activity_hint, scope_hint):
    mindmap = (
        f"```mermaid\nmindmap\n  root(({ref}))\n    Header\n      identity\n    Activity\n      job.steps_in_order\n"
        f"    Scope\n      site.zones\n    People\n      people.roles_at_risk\n    Controls\n      controls\n"
        f"    Legal\n      legal_copies\n    Risk\n      risk_method\n```"
    )
    rows = [
        {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
        {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": activity_hint},
        {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": scope_hint},
        {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "personnel at risk"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.controls", "note": "existing controls"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.job.permit_process", "note": "permit/clearance"},
        {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "cited instruments"},
        {"hira_locus": "9.0 ratings", "part_b_path": "organisation_context.risk_method", "note": "scales/RAL"},
    ]
    hints = {
        "identity.doc_ref": "HIRA header.ref",
        "identity.title": "HIRA title",
        "identity.department": "Instrumentation Department",
        "site.zones": scope_hint,
        "job.steps_in_order": activity_hint,
        "job.permit_process": "permit/clearance controls",
        "people.roles_at_risk": "HIRA 3.0",
        "controls": "HIRA 6.0",
        "legal_copies": "HIRA 7.0 / other requirements",
    }
    hints.update(hint_map)
    dump_partb_with_hints(out / "partB.yaml", {"organisation_context": {}}, hints, mindmap, rows, default_fields_not_informed())


def control_sections(controls_list, topic_for_ctrl):
    """controls_list: list of (hazard_no, controls:[str]). topic_for_ctrl(h,i,text)->(plain, topics, dns, implies?)"""
    secs = []
    for block in controls_list:
        h = block.get("hazard_no") or block.get("applies_to") or "?"
        for i, text in enumerate(block.get("controls") or [], 1):
            plain, topics, dns, implies = topic_for_ctrl(str(h), i, text)
            secs.append(section_note(
                f"6.0 Existing controls, hazard {h}, control {i}", text, plain, topics, dns, implies,
            ))
    return secs


def finalize(hira_id, ref, items, topic_docs, glossary, sections, cross_checks, questions,
             activity_hint, scope_hint, hint_map, deviations, hits_before, new_before):
    out = OUTPUT / hira_id
    out.mkdir(parents=True, exist_ok=True)
    dump_yaml(out / "partA_part1.yaml", {
        "knowledge_map": {
            "hira_ref": ref, "assumed_reader": READER, "max_depth": 3,
            "items": items, "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
        },
        "topic_docs": topic_docs, "glossary": glossary,
    })
    dump_yaml(out / "partA_part2.yaml", {
        "hira_ref": ref, "sections": sections, "cross_checks": cross_checks, "employee_questions": questions,
    })
    write_partb(out, ref, hint_map, activity_hint, scope_hint)
    proc = subprocess.run([sys.executable, "-I", str(WORK / "validate.py"), hira_id], cwd=str(ROOT), capture_output=True, text=True)
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        return proc.returncode, 0, 0
    update_state(hira_id)
    hits = len(CACHE_HITS) - hits_before
    new = len(CACHE_NEW) - new_before
    lines = [f"### {hira_id} ({ref})", f"- validate: exit 0; items={len(items)}; topic_docs={len(topic_docs)}; glossary={len(glossary)}",
             f"- cache: hits~={hits}, new~={new}"]
    if deviations:
        lines.append("- deviations:")
        lines.extend(f"  - {d}" for d in deviations)
    append_run_log("\n".join(lines) + "\n")
    return 0, hits, new


# ===================== HIRA 30 =====================
def build_30():
    hits_b, new_b = len(CACHE_HITS), len(CACHE_NEW)
    ex = load_extract("hira_30")
    ref = "QSHE-H-C&I-G-30"
    items = [
        km_item("K01", ex["activity"], "system", "in_hira", "Whole activity.", "detail",
                ["manual temperature lance maintenance liquid steel"], found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "Manual Temperature lances", "equipment", "in_hira", "Named equipment.", "detail",
                ["immersion thermocouple lance steel"], found_in={"section": "1.0", "quote": "Manual Temperature lances"}, prereqs=["K03"]),
        km_item("K03", "Liquid Iron / Liquid Steel temperature measurement", "system", "in_hira", "Process purpose of the lance.", "explain",
                ["liquid steel temperature immersion"], found_in={"section": "1.0", "quote": "Liquid Iron/Liquid Steel Temperature"}, needed_by=None),
        km_item("K04", "SMS1 and SMS2", "system", "in_hira", "Scope zones.", "explain",
                ["steel melting shop"], found_in={"section": "2.0", "quote": "SMS1 and SMS2"}, prereqs=["K15"]),
        km_item("K05", "Contact with hot surfaces", "hazard", "in_hira", "Hazard 1.", "detail",
                ["hot surface burn industrial"], found_in={"section": "5.0 H1", "quote": "Contact with hot surfaces."}),
        km_item("K06", "Exposure to hot conditions", "hazard", "in_hira", "Hazard 2.", "detail",
                ["heat stress radiant heat steel plant"], found_in={"section": "5.0 H2", "quote": "Exposure to hot conditions."}),
        km_item("K07", "Cooling of lance before work", "control", "in_hira", "Cool-down control.", "explain",
                ["equipment cooldown before maintenance"], found_in={"section": "6.0 H1 C2", "quote": "cooling of lance"}),
        km_item("K08", "F.R. Coats, dust masks, leather gloves", "control", "in_hira", "Heat/dust PPE.", "explain",
                ["flame retardant coat steel plant PPE"], found_in={"section": "6.0", "quote": "F.R. Coats"}),
        km_item("K09", "Pre-job safety discussion", "control", "in_hira", "Briefing control.", "explain",
                ["toolbox talk"], found_in={"section": "6.0 H1 C1", "quote": "Safety aspects"}),
        km_item("K10", "Section 36 / Section 22 Factories Act (from verbatim)", "standard", "in_hira",
                "Legal citations in risk verbatim.", "explain", ["Factories Act section 36", "section 22 machinery"],
                found_in={"section": "7.0/verbatim", "quote": "Section 36 of Factories act 1948"}),
        km_item("K11", "SG-04 / SG-18", "standard", "in_hira", "Cited guidelines in verbatim.", "explain",
                ["SG-04 permit", "SG-18 PPE"], found_in={"section": "verbatim", "quote": "SG-04 / SG-18"}),
        km_item("K12", "Risk method / RAL", "method", "in_hira", "Read ratings.", "explain",
                ["HIRA RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        km_item("K13", "Instrumentation dept employees & contract workmen", "concept", "in_hira", "People at risk.", "explain",
                ["instrumentation department"], found_in={"section": "3.0", "quote": ex["personnel_at_risk"]}),
        km_item("K14", "Normal PPEs", "concept", "in_hira", "Baseline PPE plus extras.", "define",
                ["PPE"], found_in={"section": "6.0", "quote": "normal PPE's"}),
        km_item("K15", "Integrated steel plant", "system", "prerequisite", "Root context.", "explain",
                ["integrated steel plant"], needed_by=["K04"], stop="one_sentence_explainable"),
    ]
    g_items, glossary, _ = common_glossary(16, ["PPE", "RAL", "OH&S", "QSHE", "C&I", "SMS", "FR"])
    # Fix K03 origin - it's in_hira; km_item already set. K03 shouldn't have needed_by.
    items[2].pop("needed_by", None)
    items.extend(g_items)

    topic_docs = [
        topic("K01", "Repair/replacement of manual temperature lances", "system",
              "Maintain or replace hand-held immersion lances used to measure liquid iron/steel temperature.",
              "Keeps SMS temperature measurement capability available.", "SMS1 and SMS2",
              [SX["ametek"], SX["hen"]], "high",
              how="Disposable thermocouple tips on a lance are immersed briefly into liquid metal; the lance and cables need repair/replacement between uses.",
              hazards=["Burns from hot lance surfaces and radiant heat.", "Splash/fume exposure during related operations."],
              safeguards=["Cool-down time, FR clothing, gloves, dust masks, pre-job brief."],
              why_humans="Tips, cables and contact blocks wear or contaminate and need change-out.",
              plant_to_confirm=["Lance OEM", "Cool-down criteria"]),
        topic("K02", "Manual temperature lance", "equipment",
              "A hand-held pole that carries a disposable immersion thermocouple into liquid iron or steel.",
              "Gives bath temperature for process control.", "Ladle/furnace areas in SMS",
              [SX["ametek"], SX["hen"]], "high",
              how="Operator dips tip 30–40 cm into metal (typical practice literature); tip is usually single- or few-use.",
              operating=[nf("30 to 40", "cm", "Typical immersion depth cited in immersion-probe practice literature", SX["hen"]["url"], SX["hen"]["publisher"])],
              failure=["Cable/contact contamination causes temperature error; bent lances."],
              hazards=["Hot surfaces after use; proximity to liquid metal heat."],
              safeguards=["Cool before maintenance; heat PPE."],
              why_humans="Repair cables, holders and replace damaged lances.",
              plant_to_confirm=["Tip type"]),
        topic("K03", "Liquid iron/steel temperature measurement", "system",
              "Measuring the temperature of molten iron or steel for process control.",
              "Critical quality and safety process parameter in steelmaking.", "SMS vessels and ladles",
              [SX["ametek"], SX["ispat_sms"]], "high",
              how="Immersion thermocouples or continuous sensors read bath temperature for operator/automation decisions."),
        topic("K04", "SMS1 and SMS2 (steel melting shops)", "system",
              "Two steelmaking shop areas where liquid iron/steel is processed.",
              "Defines where lance maintenance is done.", "Steelmaking zone",
              [SX["ispat_sms"], S["steel_sg"]], "medium",
              how="BOF/EAF and secondary metallurgy units produce and treat liquid steel."),
        t_hot_surface("K05"),
        topic("K06", "Exposure to hot conditions", "hazard",
              "Working in high radiant or ambient heat that can cause burn injuries or heat illness.",
              "Hazard 2 for lance work near liquid metal areas.", "SMS floors",
              [SX["osha_heat"], SX["ametek"]], "high",
              how="Radiant heat and hot air raise skin and core temperature.",
              hazards=["Burn injuries; heat stress."]),
        topic("K07", "Allow lance to cool before work", "control",
              "Wait until the lance has cooled enough before handling for repair.",
              "Prevents contact burns from stored heat.", "At the lance storage/repair point",
              [SX["osha_heat"], SX["hen"]], "high",
              how="Time delay after use until surfaces are safe to touch; exact criteria are plant-specific."),
        topic("K08", "FR coats, dust masks, leather gloves (+ normal PPE)", "control",
              "Heat- and dust-oriented PPE layered on top of standard kit.",
              "Reduces burn and dust irritation severity.", "On the person",
              [S["steel_sg"], SX["osha_heat"]], "high",
              how="Flame-retardant coat, dust mask and leather gloves limit heat and particulate contact."),
        t_prejob("K09"),
        topic("K10", "Factories Act ss.36 and 22 (as cited in extract verbatim)", "standard",
              "Indian factories provisions on dangerous fumes and work near machinery in motion.",
              "Legal backdrop quoted in the document verbatim block.", "Cited for SMS maintenance context",
              [S["sec36"], S["fac_pdf"]], "medium",
              how="s.36 addresses dangerous fumes; s.22 addresses work on/near machinery in motion.",
              standard_extras={"issuer": "Government of India", "version_or_date": "Factories Act 1948", "who_it_applies_to": "Factories", "clause_summary": "s.36 fumes; s.22 machinery in motion.", "link": S["sec36"]["url"]}),
        topic("K11", "SG-04 Permit to Work and SG-18 PPE", "standard",
              "Ministry of Steel guidelines for permits and PPE management.",
              "Cited other requirements in extract verbatim.", "Maintenance under PTW/PPE programmes",
              [S["steel_sg"]], "high",
              how="SG-04 frames permit expectations; SG-18 frames PPE programmes.",
              standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG-04 / SG-18 in sector PDF", "who_it_applies_to": "Iron & steel sector", "clause_summary": "PTW and PPE management.", "link": S["steel_sg"]["url"]}),
        t_risk("K12"),
        topic("K13", "Instrumentation employees and contract workmen", "concept",
              "Direct C&I staff and contractor workers who may do the job.",
              "Defines populations at risk.", "SMS instrumentation crews",
              [S["steel_sg"]], "medium", how="Both groups can be assigned under plant contractor rules."),
        t_plant("K15", "SMS and linked units"),
    ]
    # K14 is define -> glossary only; already in glossary via PPE - but K14 is separate define item
    glossary_extra = [gloss("K14", "Normal PPEs", "Baseline personal protective equipment required on site before job-specific extras.", S["steel_sg"], "Personal Protective Equipment (baseline)")]
    glossary = glossary_extra + glossary

    # Fix: K03 type system with explain needs topic - have it. K14 define - glossary only OK.

    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')} | {ex['activity']}",
                     "HIRA for repairing/replacing manual temperature lances used on liquid iron/steel in SMS1/SMS2.",
                     ["K01.one_line", "K02.one_line", "K04.one_line", "K20.definition" if False else "K16.definition"],
                     ["Issue date", "Approver"],
                     ["[inference from K02.how_it_works, K05.hazards_to_people] The maintenance hazard is residual heat in equipment used near liquid metal."]),
    ]
    # fix overview topics - use K16 for QSHE
    sections[0]["topics_used"] = ["K01.one_line", "K02.one_line", "K04.one_line", "K19.definition", "K20.definition"]
    # Wait glossary starts at K16: PPE=K16, RAL=K17, OH&S=K18, QSHE=K19, C&I=K20, SMS=K21, FR=K22
    sections[0]["topics_used"] = ["K01.one_line", "K02.one_line", "K04.one_line", "K19.definition", "K20.definition"]

    sections += [
        section_note("1.0 Activity", ex["activity"],
                     "Repair or replace manual immersion temperature lances for liquid iron/steel.",
                     ["K01.how_it_works", "K02.purpose_in_plant", "K03.one_line"],
                     ["Exact restore-to-service steps"],
                     ["[inference from K02.why_humans_work_on_it] Work includes cables/holders/tips, not only the pole."]),
        section_note("2.0 Scope / applicability", ex["scope"],
                     "Applies in SMS1 and SMS2.", ["K04.one_line", "K15.one_line", "K21.definition"],
                     ["Which vessels/stands inside each SMS"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Instrumentation employees and contract workmen are at risk.",
                     ["K13.one_line"], ["Headcounts / contractor rules"]),
        section_note("4.0 Incident history", ex["sections"]["4.0_incidents"]["text"],
                     "Incident fields blank in extract.", ["K12.one_line"],
                     ["Blank means zero or not recorded"],
                     ["[inference from K12.method_extras] Blank history cannot validate likelihood labels."]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Hazard 1: Contact with hot surfaces. | Burns to areas of contact",
                     "Touching a still-hot lance or related hot metal can burn skin at the contact area.",
                     ["K05.hazards_to_people", "K07.one_line"], ["Measured cool-down temperature criterion"]),
        section_note("5.0 Hazard identification, Hazard 2",
                     "Hazard 2: Exposure to hot conditions. | Burn injuries",
                     "Working in high heat can cause burn injuries even without direct contact.",
                     ["K06.hazards_to_people", "K08.one_line"], ["WBGT / work-rest rules if any"]),
    ]
    for block in ex["existing_controls"]:
        h = block["hazard_no"]
        for i, text in enumerate(block["controls"], 1):
            if "cooling" in text.lower():
                topics = ["K07.one_line", "K05.one_line"]
            elif "F.R." in text or "PPE" in text:
                topics = ["K08.one_line", "K16.definition", "K22.definition"]
            else:
                topics = ["K09.one_line"]
            sections.append(section_note(
                f"6.0 Existing controls, hazard {h}, control {i}", text,
                "As written: " + text, topics, ["Verification method / owner"],
            ))
    sections += [
        section_note("7.0 Legal / other requirements",
                     ex["risk_assessment"].get("verbatim") or "missing in structured legal list; see verbatim",
                     "Extract's structured legal list is empty; verbatim cites Factories Act ss.36 & 22 and SG-04/SG-18.",
                     ["K10.one_line", "K11.one_line"],
                     ["Controlled copies"],
                     ["[inference from K10.one_line, K11.one_line] Legal citations live in the verbatim block even though structured legal_requirements is empty."]),
        section_note("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                     "Hazards 1 and 2 called acceptable; existing controls adequate; OH&S opportunities Nil.",
                     ["K12.one_line", "K17.definition"], ["Who accepted and when"]),
        section_note("9.0 Risk ratings", ex["sections"]["9.0_risk_ratings"]["text"],
                     "Both hazards: Very unlikely / Slight harm / Very low risk / RAL-4. Unchanged (R7).",
                     ["K12.one_line", "K17.definition"], ["Scale definitions"]),
        section_note("Overall analysis", "Manual lance HIRA heat-focused.",
                     "Controls emphasise cool-down and heat PPE. Ratings are very low / RAL-4. Do not re-rate.",
                     ["K01.one_line", "K07.one_line", "K08.one_line", "K12.one_line"],
                     ["Cool-down acceptance criteria"],
                     ["[inference from K05.hazards_to_people, K07.one_line] Cool-down directly targets contact-burn pathway in hazard 1."]),
    ]
    # Fix glossary id references - K16=PPE ... K22=FR. Overview used K19 QSHE K20 C&I - OK.

    cross = [
        {"claim": "Cool-down control addresses hot-surface burns.", "check": "K07 vs K05.", "result": "consistent"},
        {"claim": "FR coat/gloves address hot-conditions burns.", "check": "K08 vs K06.", "result": "consistent"},
        {"claim": "Likelihood scale definitions.", "check": "Not in HIRA.", "result": "cannot_tell"},
    ]
    return finalize("hira_30", ref, items, topic_docs, glossary, sections, cross, default_questions([
        {"id": "Q09", "question": "What cool-down time/temperature is mandatory before lance handling?",
         "why_it_matters": "Control states 'sufficient time' without a number.",
         "fills_part_b_field": "organisation_context.job.stop_work_triggers", "priority": 1},
    ]), "manual lance repair steps", "SMS1 and SMS2", {},
        ["Structured legal_requirements empty; citations taken from risk_assessment.verbatim.",
         "Cache: manual-temp-lance new; SG-04/SG-18/slip reused where applicable."], hits_b, new_b)


# Continue in same file for 31-36 - importlib style via functions below
exec(open(Path(__file__).resolve().parent / "_build_31_36_part.py", encoding="utf-8").read() if False else "pass")


def main():
    seed_shared()
    results = {}
    # Only 30 here; 31-36 loaded from sibling module if present
    code, hits, new = build_30()
    results["hira_30"] = {"exit": code, "cache_hits": hits, "cache_new": new}
    print("RESULTS", results)
    return 0 if code == 0 else 1


if __name__ == "__main__":
    # Prefer importing extended builders
    try:
        from build_hira_31_36 import build_all_31_36
    except ImportError:
        build_all_31_36 = None
    seed_shared()
    results = {}
    for fn_name, fn in [("hira_30", build_30)]:
        print(f"===== Building {fn_name} =====")
        code, hits, new = fn()
        results[fn_name] = {"exit": code, "cache_hits": hits, "cache_new": new}
        if code != 0:
            print(f"STOP on {fn_name}")
            break
    if build_all_31_36 and all(r["exit"] == 0 for r in results.values()):
        more = build_all_31_36(seed_shared_already=True)
        results.update(more)
    print(json.dumps(results, indent=2))
    raise SystemExit(0 if all(r["exit"] == 0 for r in results.values()) else 1)
