# -*- coding: utf-8 -*-
"""Build output packs for hira_11 .. hira_19 using pack_common."""
from __future__ import annotations

import copy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pack_common import (
    OUTPUT,
    S,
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
    CACHE_HITS,
    CACHE_NEW,
)

READER = "engineer with general science and no steel, gas or plant-safety knowledge"
DATE = "2026-11-29"

# Extra sources not in pack_common.S
SX = {
    "niosh_hcl": src("https://www.cdc.gov/niosh/npg/npgd0332.html", "NIOSH Pocket Guide – Hydrochloric acid"),
    "niosh_propane": src("https://www.cdc.gov/niosh/npg/npgd0524.html", "NIOSH Pocket Guide – Propane"),
    "osha_lpg": src("https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.110", "OSHA – 29 CFR 1910.110 LPG"),
    "niosh_co": src("https://cdc.gov/niosh/idlh/630080.html", "NIOSH / CDC – Carbon monoxide IDLH"),
    "osha_co": src("https://www.osha.gov/chemicaldata/462", "OSHA – Carbon monoxide chemical data"),
    "fac_sch2": src("https://mynation.net/laws/bare-acts/factoriesact/fac-sch2.htm", "Factories Act 1948 Schedule II"),
    "gcr": src("https://peso.gov.in/web/gas-cylinder-rules-2016", "PESO – Gas Cylinder Rules portal"),
    "omega_tc": src("https://www.omega.com/en-us/resources/thermocouples-intro", "Omega Engineering – Thermocouples intro"),
    "hmd": src("https://www.ametekland.com/product/hot-metal-detectors", "AMETEK Land – Hot metal detectors"),
    "niosh_solvents": src("https://www.cdc.gov/niosh/topics/organic-solvents/default.html", "NIOSH – Organic solvents"),
    "sec13": src("https://www.aaptaxlaw.com/factories-act/13-factories-act-ventilation-and-temperature-section-13-of-factories-act-1948.html", "AapTaxLaw – Factories Act s.13"),
    "sec14": src("https://www.aaptaxlaw.com/factories-act/14-factories-act-dust-and-fume-section-14-of-factories-act-1948.html", "AapTaxLaw – Factories Act s.14"),
    "sec34": src("https://www.aaptaxlaw.com/factories-act/34-factories-act-excessive-weights-section-34-of-factories-act-1948.html", "AapTaxLaw – Factories Act s.34"),
    "iso45001": src("https://www.iso.org/standard/63787.html", "ISO – ISO 45001"),
}


def seed_shared_cache() -> dict:
    """Seed/reuse cache; return slug->payload."""
    specs = [
        ("sg-18-ppe", "SG/18 PPE Management", [
            "Ministry of Steel Doc. No. SG/18 covers PPE selection, use, handling and maintenance.",
            "PPE is a last line of defence after engineering/administrative controls.",
        ], [S["steel_sg"]]),
        ("sg-04-permit-to-work", "SG-04 Permit to Work", [
            "Ministry of Steel SG-04: Permit to Work for Operation & Maintenance.",
        ], [S["steel_sg"], S["steel_process"]]),
        ("sg-21-fuel-gases", "SG-21 Handling of Fuel Gases", [
            "Ministry of Steel SG-21 covers handling of fuel gases in iron & steel plants.",
        ], [S["steel_sg"]]),
        ("sg-02-working-at-height", "SG-02 Working at Height", [
            "Ministry of Steel SG-02 covers working at height in iron & steel plants.",
        ], [S["steel_sg"]]),
        ("sg-01-gas-cylinders", "SG-01 Gas Cylinders", [
            "Ministry of Steel SG-01 covers storage, handling and use of gas cylinders.",
        ], [S["steel_sg"]]),
        ("sg-16-fire-safety", "SG-16 Fire Safety", [
            "Ministry of Steel SG-16 covers fire safety in iron & steel industry.",
        ], [S["steel_sg"]]),
        ("factories-act-section-32", "Factories Act 1948 Section 32", [
            "s.32: floors, stairs, passages sound and free from slip hazards; handrails; safe means of access.",
        ], [S["sec32"], S["fac_pdf"]]),
        ("factories-act-section-36", "Factories Act 1948 Section 36", [
            "s.36: precautions against dangerous fumes and gases; controls on entry where fumes present.",
        ], [S["sec36"], S["fac_pdf"]]),
        ("factories-act-sch2-benzene", "Factories Act Schedule II – Benzene", [
            "Second Schedule (s.41F) lists benzene TWA 0.5 ppm (1.5 mg/m3) and STEL 25 ppm (7.5 mg/m3) in current published mirrors.",
            "HIRA text may cite an older 10 ppm figure — report HIRA wording separately; do not re-rate.",
        ], [SX["fac_sch2"], S["niosh_benzene"]]),
        ("pressure-transmitter-impulse-lines", "Impulse lines / manifolds", [
            "Impulse tubing connects process taps to pressure/DP instruments; isolate, depressurise and drain before opening.",
        ], [S["control_impulse"]]),
        ("mineral-acids", "Mineral acids (H2SO4 / HCl class)", [
            "Sulfuric acid and hydrochloric acid are corrosive; cause burns; HCl NIOSH ceiling 5 ppm; sulfuric mist irritates respiratory tract.",
        ], [S["niosh_sulfuric"], SX["niosh_hcl"]]),
        ("caustic-alkali", "Sodium hydroxide / alkali", [
            "NaOH is strongly corrosive; NIOSH ceiling 2 mg/m3; severe eye/skin burns.",
        ], [S["niosh_naoh"]]),
        ("lpg-propane", "LPG / propane", [
            "LPG is flammable liquefied petroleum gas (mainly propane/butane); simple asphyxiant and fire/explosion hazard; propane LEL ~2.1%, UEL ~9.5% (NIOSH).",
        ], [SX["niosh_propane"], SX["osha_lpg"]]),
        ("benzene-benzol", "Benzene / benzol products", [
            "Benzene is a carcinogenic aromatic hydrocarbon from coke-oven by-product streams; inhalation and skin absorption hazards.",
            "NIOSH REL 0.1 ppm TWA; OSHA PEL 1 ppm TWA; Factories Act Sch II current TWA 0.5 ppm.",
        ], [S["niosh_benzene"], S["osha_benzene"], SX["fac_sch2"]]),
        ("carbon-monoxide", "Carbon monoxide", [
            "Colorless toxic gas; Factories Act Sch II CO TWA 50 ppm; NIOSH IDLH 1200 ppm; OSHA PEL 50 ppm.",
        ], [SX["niosh_co"], SX["osha_co"], SX["fac_sch2"]]),
        ("gas-cylinder-rules", "Gas Cylinder Rules", [
            "India Gas Cylinder Rules (2016 as commonly cited) regulate filling, storage, transport and use of gas cylinders under PESO.",
        ], [SX["gcr"], S["steel_sg"]]),
        ("portable-gas-meter", "Portable gas meter (CO/H2/O2)", [
            "Portable multi-gas detectors measure ambient CO, H2, O2 before entry/work; must be calibrated.",
        ], [SX["niosh_co"], S["steel_sg"]]),
        ("thermocouple-high-temp", "Thermocouples / temperature sensors", [
            "Thermocouples generate EMF from temperature difference of dissimilar metals; used in high-temperature process lines and furnaces.",
            "Replacement can expose workers to hot surfaces and process media.",
        ], [SX["omega_tc"], SX["sec13"]]),
        ("hot-metal-detector", "Hot metal detector (HMD)", [
            "HMDs sense presence/passage of hot steel product on rolling lines using infrared/optical sensors in protective housings.",
        ], [SX["hmd"], S["steel_process"]]),
        ("electrical-isolation", "Electrical isolation / LOTO", [
            "Isolate electrical supply and verify zero energy before work on junction boxes, panels or live conductors; use insulated tools and qualified persons.",
        ], [S["osha_electrical"], S["osha_loto"], S["cea_regs"]]),
        ("junction-marshalling", "Junction boxes / marshalling panels", [
            "Instrumentation junction boxes and marshalling panels terminate field cables and cross-connect signals to control systems.",
        ], [S["osha_electrical"], S["steel_process"]]),
        ("contact-cleaners", "Contact cleaners / cleansing sprays", [
            "Solvent-based contact cleaners can irritate eyes/airways; use ventilation and respiratory PPE per SDS.",
        ], [SX["niosh_solvents"]]),
        ("material-handling-50kg", "Manual material handling limits", [
            "Factories Act s.34 excessive weights; AP Factories Rules often cite ~50 kg unaided male / 30 kg female limits in these HIRAs.",
        ], [SX["sec34"], S["material_handling"]]),
        ("slip-and-fall", "Slip and fall", [
            "Same-level slips and falls from stairs/ladders cause sprains, cuts and fractures; controls: housekeeping, handrails, PPE, training.",
        ], [S["sec32"], S["osha_fall"], S["hse_ladder"]]),
        ("explosion-proof-instruments", "Explosion-proof instruments", [
            "Ex/flameproof certified instruments limit ignition sources in flammable gas/vapour atmospheres (e.g. LPG areas).",
        ], [SX["osha_lpg"], S["steel_sg"]]),
        ("rule-61e-ppe", "AP Factories Rules Rule 61E PPE", [
            "State factories rules commonly cited requiring suitable PPE for hazardous processes.",
        ], [S["fac_pdf"], S["steel_sg"]]),
    ]
    out = {}
    for slug, term, facts, sources in specs:
        out[slug] = ensure_topic_cache(slug, facts, sources, term)
    return out


def roles_items(start_k: int, quote: str) -> tuple[list, list, int]:
    """Return km items + glossary for standard personnel string; next free K id."""
    items = []
    glossary = []
    k = start_k
    mapping = [
        ("Officers", "Supervisory/technical officers who may oversee or perform the work."),
        ("Chargemen", "Front-line supervisory trades role coordinating technicians on the job or shift."),
        ("Technicians", "Skilled instrumentation technicians who execute the maintenance task."),
        ("Khalasis", "Helper/assistant workmen supporting skilled maintenance tasks."),
        ("Contract workmen", "Workers engaged through a contractor rather than as direct employees."),
    ]
    for term, definition in mapping:
        kid = f"K{k:02d}"
        items.append(
            km_item(
                kid, term, "role", "in_hira",
                f"Named among personnel at risk ({term}).",
                "define", [f"{term} steel plant role India"],
                found_in={"section": "3.0 Personnel at risk", "quote": quote},
            )
        )
        glossary.append(gloss(kid, term, definition, S["steel_process"]))
        k += 1
    return items, glossary, k


def risk_topic(kid: str) -> dict:
    return topic(
        kid,
        "Risk assessment ratings (likelihood, severity, category, RAL)",
        "method",
        "A structured way to label likelihood and severity, combine them into a risk category, and record an acceptable-level code (RAL).",
        "Documents which risks are accepted with existing controls without changing stored ratings (R7).",
        "In HIRA risk registers for each hazard row.",
        [SX["iso45001"], S["steel_sg"]],
        "medium",
        how="Assign likelihood and severity from organisation scales, read a matrix for category, record RAL; acceptance rules decide further action.",
        method_extras={
            "steps": [
                "Read likelihood and severity exactly as written.",
                "Read category and RAL exactly as written.",
                "Do not recompute or alter ratings; plant scales belong in Part B.",
            ],
            "scales": "Plant-specific definitions are not in Part A.",
            "how_results_read": "Report stored labels only; never re-rate.",
        },
        plant_to_confirm=["Likelihood/severity definitions", "Matrix", "RAL meaning"],
    )


def plant_topic(kid: str) -> dict:
    return topic(
        kid,
        "integrated steel plant / Instrumentation Department",
        "system",
        "A large steelworks with a Control & Instrumentation function that maintains field instruments and related systems.",
        "Root context for who owns these HIRAs and where the work sits.",
        "Across process units, utilities and mills served by C&I.",
        [S["steel_process"], S["steel_sg"]],
        "medium",
        how="C&I teams isolate, maintain, calibrate and restore instruments under department procedures and permits.",
    )


def ppe_topic(kid: str) -> dict:
    return topic(
        kid,
        "Personal protective equipment (PPE)",
        "control",
        "Clothing and gear that reduce a worker's exposure when higher-order controls cannot fully remove the hazard.",
        "Last line of defence for eyes, skin, lungs and feet during maintenance.",
        "At the job point wherever the task risk assessment requires it.",
        [S["steel_sg"]],
        "high",
        how="Each item blocks a route: gloves for skin, goggles/face shield for splash, respirator for inhalation, shoes for impact/slip.",
        hazards=["Missing or wrong PPE leaves the exposure route open."],
        safeguards=["Typical practice: select from SDS and task assessment; inspect before use; train on limits."],
        plant_to_confirm=["Mandatory PPE list for this activity"],
    )


def slip_topic(kid: str) -> dict:
    return topic(
        kid,
        "Slip and fall",
        "hazard",
        "Loss of footing or balance causing sprain, cut, fracture or worse.",
        "Unwanted event during plant walking, stair use or maintenance access.",
        "Floors, stairs, ladders, platforms and wet chemical areas.",
        [S["sec32"], S["osha_fall"]],
        "high",
        hazards=["Sprains, cuts, fractures from impact.", "Secondary contact with hazards during a fall."],
        safeguards=["Typical practice: housekeeping, handrails, suitable footwear, training, proper ladders."],
    )


def impulse_topic(kid: str) -> dict:
    return topic(
        kid,
        "impulse lines (impulse tubing)",
        "equipment",
        "Small-bore tubing connecting a process tap to a pressure or DP instrument.",
        "Transmit process pressure to instruments without placing the full device in the main line.",
        "Alongside process piping wherever pressure/DP instruments are installed.",
        [S["control_impulse"], S["steel_sg"]],
        "high",
        how="Root valve feeds tubing/manifold to the transmitter; isolation and drain/vent allow safe opening.",
        operating=[nf("service-specific", "bar", "set by process design", S["control_impulse"]["url"], S["control_impulse"]["publisher"])],
        failure=["Leak at fittings releasing process fluid.", "Opening without drain releasing trapped fluid."],
        hazards=["Release of toxic, corrosive or flammable fluid when tubing is opened."],
        safeguards=["Typical practice: isolate, depressurise, drain/vent, verify, then open; PPE per SDS."],
        why_humans="Calibration, replacement and leak repair require opening impulse connections.",
    )


def prejob_topic(kid: str) -> dict:
    return topic(
        kid,
        "Pre-job safety / behaviour discussion",
        "control",
        "A short briefing covering hazards, controls and expected behaviours before work starts.",
        "Aligns the team so administrative controls are actually used.",
        "At the job location or muster point immediately before starting.",
        [S["steel_sg"]],
        "medium",
        how="Lead walks through task, PPE, isolation and stop-work rules; workers confirm understanding.",
    )


def house_topic(kid: str) -> dict:
    return topic(
        kid,
        "Housekeeping, caution boards, training on safe practice",
        "control",
        "Keeping walkways clear/dry, posting warnings, and training to reduce slip/trip mishaps.",
        "Administrative and workplace controls against slip, trip and fall.",
        "Floors, stairs and work spots on the maintenance route.",
        [S["sec32"], S["steel_sg"]],
        "high",
        how="Remove debris/spills, mark hazards, reinforce safe walking/climbing practice.",
    )


def std_topic(kid: str, term: str, one: str, purpose: str, extras: dict, sources: list) -> dict:
    return topic(
        kid, term, "standard", one, purpose,
        "Wherever the cited instrument applies in the factory.",
        sources, "medium",
        standard_extras=extras,
        plant_to_confirm=["Controlled copy version and file location"],
    )


def default_questions(extra=None) -> list:
    qs = [
        {"id": "Q01", "question": "Provide likelihood/severity scale definitions, matrix and meaning of RAL used on this form.", "why_it_matters": "Required to explain stored ratings without re-rating (R7).", "fills_part_b_field": "organisation_context.risk_method.matrix", "priority": 1},
        {"id": "Q02", "question": "What is the step-by-step site procedure for this activity including restore-to-service?", "why_it_matters": "HIRA names activity/controls but not the real job sequence.", "fills_part_b_field": "organisation_context.job.steps_in_order", "priority": 1},
        {"id": "Q03", "question": "Do blank incident fields mean zero incidents or not recorded, and for what period?", "why_it_matters": "Interpreting section 4 and likelihood claims.", "fills_part_b_field": "organisation_context.incidents.blank_means", "priority": 1},
        {"id": "Q04", "question": "Confirm live revision, approver and review interval.", "why_it_matters": "Identity/currency often missing in extract.", "fills_part_b_field": "organisation_context.identity.is_current_version", "priority": 2},
        {"id": "Q05", "question": "List mandatory PPE items for this job under local SG-18 rules.", "why_it_matters": "Controls often say 'PPE' without listing items.", "fills_part_b_field": "organisation_context.controls", "priority": 2},
        {"id": "Q06", "question": "Provide controlled copies of legal/other instruments cited.", "why_it_matters": "Legal citations need plant-controlled texts.", "fills_part_b_field": "organisation_context.legal_copies", "priority": 2},
        {"id": "Q07", "question": "What emergency arrangements apply for the hazards in this HIRA?", "why_it_matters": "Emergency response is not described in the HIRA body.", "fills_part_b_field": "organisation_context.emergency.arrangements", "priority": 2},
        {"id": "Q08", "question": "What training is required before this work for employees and contract workmen?", "why_it_matters": "Personnel section lists roles but not competency.", "fills_part_b_field": "organisation_context.people.training_required", "priority": 3},
        {"id": "Q09", "question": "Name concrete zones/units and equipment tags in scope.", "why_it_matters": "Scope text is often high-level or incomplete.", "fills_part_b_field": "organisation_context.site.zones", "priority": 2},
        {"id": "Q10", "question": "Who is the competent authority for any clearance/permit required?", "why_it_matters": "Permit/clearance controls need a named grantor.", "fills_part_b_field": "organisation_context.job.competent_authority", "priority": 2},
    ]
    if extra:
        qs.extend(extra)
    return qs


def write_pack(hira_id: str, pack: dict) -> int:
    """pack keys: ref, title_for_overview, items, topic_docs, glossary, sections, cross_checks, questions, hints, deviations"""
    hits_before = len(CACHE_HITS)
    new_before = len(CACHE_NEW)

    out = OUTPUT / hira_id
    out.mkdir(parents=True, exist_ok=True)
    ex = load_extract(hira_id)
    ref = pack["ref"]

    part1 = {
        "knowledge_map": {
            "hira_ref": ref,
            "assumed_reader": READER,
            "max_depth": 3,
            "items": pack["items"],
            "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
        },
        "topic_docs": pack["topic_docs"],
        "glossary": pack["glossary"],
    }
    dump_yaml(out / "partA_part1.yaml", part1)

    part2 = {
        "hira_ref": ref,
        "sections": pack["sections"],
        "cross_checks": pack["cross_checks"],
        "employee_questions": pack["questions"],
    }
    dump_yaml(out / "partA_part2.yaml", part2)

    mindmap = (
        f"```mermaid\nmindmap\n  root(({ref}))\n    Header\n      identity\n    Activity\n      job.steps_in_order\n"
        "      substances_on_site\n    Scope\n      site.zones\n    People\n      people.roles_at_risk\n"
        "    Hazards_Controls\n      controls\n      emergency\n    Legal\n      legal_copies\n    Risk\n      risk_method\n```"
    )
    rows = [
        {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
        {"hira_locus": "header.title", "part_b_path": "organisation_context.identity.title", "note": "Full title"},
        {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": "Needs site procedure"},
        {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": "Concrete zones"},
        {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "Roles at risk"},
        {"hira_locus": "4.0 Incidents", "part_b_path": "organisation_context.incidents.blank_means", "note": "Blank interpretation"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.controls", "note": "Site control details"},
        {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "Controlled copies"},
        {"hira_locus": "9.0 ratings", "part_b_path": "organisation_context.risk_method", "note": "Scales/matrix/RAL"},
    ]
    dump_partb_with_hints(
        out / "partB.yaml",
        {"organisation_context": {}},
        pack.get("hints") or {
            "identity.doc_ref": "HIRA header.ref",
            "identity.title": "HIRA header.title",
            "identity.department": "HIRA header.department",
            "site.zones": "HIRA 2.0 scope",
            "job.steps_in_order": "HIRA 1.0 + 6.0",
            "people.roles_at_risk": "HIRA 3.0",
            "substances_on_site": "HIRA substances",
            "controls": "HIRA 6.0",
            "legal_copies": "HIRA 7.0 / verbatim citations",
            "people.contractor_rules": "HIRA 3.0 contract workmen",
        },
        mindmap,
        rows,
        default_fields_not_informed(),
    )

    proc = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).parent / "validate.py"), hira_id],
        cwd=str(Path(__file__).resolve().parent.parent),
        capture_output=True,
        text=True,
    )
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr)
    if proc.returncode != 0:
        print(f"VALIDATE FAIL {hira_id}")
        return proc.returncode

    update_state(hira_id)
    hits = len(CACHE_HITS) - hits_before
    new = len(CACHE_NEW) - new_before
    # approximate: ensure_topic_cache already updated global lists for whole batch;
    # per-hira we report cumulative deltas since last write_pack call
    n_items = len(pack["items"])
    n_td = len(pack["topic_docs"])
    n_gl = len(pack["glossary"])
    n_sec = len(pack["sections"])
    dev = "; ".join(pack.get("deviations") or []) or "none"
    append_run_log(
        f"\n### {hira_id} (2026-11-29)\n"
        f"- Built partA_part1 ({n_items} items, {n_td} topic_docs, {n_gl} glossary), "
        f"partA_part2 ({n_sec} sections), partB.\n"
        f"- cache delta this pack call: hits≈{hits}, new≈{new} (batch-shared cache also seeded once)\n"
        f"- validate: exit {proc.returncode}\n"
        f"- deviations: {dev}\n"
    )
    print(f"OK {hira_id} validate=0 items={n_items}")
    return 0


# =====================================================================================
# Per-HIRA builders
# =====================================================================================

def build_hira_11(cache) -> dict:
    ex = load_extract("hira_11")
    ref = "QSHE-H-C&I-G-11"
    items = [
        km_item("K01", "Maintenance / Replacement / Calibration of instruments in acid and alkali handling systems", "system", "in_hira",
                "Whole activity assessed.", "detail",
                ["instrument maintenance acid alkali", "calibration corrosive service"],
                found_in={"section": "1.0 Activity", "quote": ex["activity"]}, prereqs=["K02", "K03", "K07"]),
        km_item("K02", "acid and alkali handling systems", "system", "in_hira",
                "Process context for corrosive services.", "detail",
                ["acid alkali handling steel plant"],
                found_in={"section": "1.0 Activity", "quote": "acid and alkali handling systems"}, prereqs=["K04", "K05"]),
        km_item("K03", "field instruments on chemical services", "equipment", "in_hira",
                "Equipment maintained/calibrated.", "detail",
                ["pressure transmitter chemical service"],
                found_in={"section": "1.0 Activity", "quote": "instruments in acid and alkali handling systems"}, prereqs=["K07"]),
        km_item("K04", "acids", "substance", "in_hira", "Hazard 2 contact substance.", "detail",
                ["sulfuric hydrochloric acid hazards"],
                found_in={"section": "5.0 Hazard 2", "quote": "Contact with acids."}),
        km_item("K05", "alkali", "substance", "in_hira", "Activity covers alkali systems.", "detail",
                ["sodium hydroxide caustic hazards"],
                found_in={"section": "1.0 Activity", "quote": "acid and alkali handling systems"}),
        km_item("K06", "acid fumes / vapors", "hazard", "in_hira", "Hazard 1 pathway.", "detail",
                ["acid vapour inhalation irritation"],
                found_in={"section": "5.0 Hazard 1", "quote": "Contact with acid fumes /vapors."}, prereqs=["K04"]),
        km_item("K07", "impulse line", "equipment", "in_hira", "Isolation/drain control targets this.", "detail",
                ["impulse line isolation drain chemical"],
                found_in={"section": "6.0 controls hazard 1 control 2", "quote": "Isolation and draining of impulse line prior to commencement of job."}),
        km_item("K08", "COCCP", "acronym", "in_hira", "Scope area acronym.", "define",
                ["COCCP coke oven coal chemical plant"],
                found_in={"section": "2.0 Scope", "quote": "COCCP and TPP"}),
        km_item("K09", "TPP", "acronym", "in_hira", "Scope area acronym.", "define",
                ["TPP thermal power plant"],
                found_in={"section": "2.0 Scope", "quote": "COCCP and TPP"}),
        km_item("K10", "Contact burns from corrosives", "hazard", "in_hira", "Hazard 2 outcome.", "detail",
                ["chemical burn acid alkali"],
                found_in={"section": "5.0 Hazard 2", "quote": "Burns to areas of contact."}, prereqs=["K04", "K05"]),
        km_item("K11", "Slip & Fall", "hazard", "in_hira", "Hazard 3.", "detail",
                ["slip fall industrial"],
                found_in={"section": "5.0 Hazard 3", "quote": "Slip & Fall"}),
        km_item("K12", "Pre-job safety discussion", "control", "in_hira", "Hazard 1 control 1.", "explain",
                ["toolbox talk chemical"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before the start of the work."}),
        km_item("K13", "Isolation and draining of impulse line", "control", "in_hira", "Key engineering control.", "detail",
                ["isolate drain impulse line"],
                found_in={"section": "6.0 H1 C2", "quote": "Isolation and draining of impulse line prior to commencement of job."}, prereqs=["K07"]),
        km_item("K14", "PPE (mask, gloves, goggles, face shield, apron)", "control", "in_hira", "PPE for fumes and splash.", "detail",
                ["PPE acid alkali splash"],
                found_in={"section": "6.0 H1/H2 PPE", "quote": "Usage of PPEs like nose mask, hand gloves, goggles, face shield, Apron etc"}, prereqs=["K15"]),
        km_item("K15", "PPE concept / Rule 61E / SG-18", "standard", "prerequisite", "Explains PPE controls and citations.", "explain",
                ["Rule 61E PPE", "SG-18 PPE"], needed_by=["K14", "K18"]),
        km_item("K16", "Housekeeping, caution boards, training", "control", "in_hira", "Slip controls.", "explain",
                ["housekeeping slip prevention"],
                found_in={"section": "6.0 H3", "quote": "Housekeeping, Caution boards , Training on safe practice"}),
        km_item("K17", "Section 36 Factories Act 1948", "standard", "in_hira", "Cited for dangerous fumes.", "detail",
                ["Factories Act section 36"],
                found_in={"section": "risk_assessment verbatim", "quote": "Section 36of Factories act 1948 for dangerous gas and fumes."}),
        km_item("K18", "Rule 61E AP Factories Rules 1950", "standard", "in_hira", "Cited for PPE.", "explain",
                ["AP factories rules 61E"],
                found_in={"section": "risk_assessment verbatim", "quote": "Rul3 61 E of AP factories rules  1950 for PPE"}),
        km_item("K19", "SG-04 Permit to Work", "standard", "in_hira", "Cited other requirement.", "explain",
                ["SG-04 permit to work"],
                found_in={"section": "risk_assessment verbatim", "quote": "Permit to Work Operation & Maintenance SG-04"}),
        km_item("K20", "Risk ratings method", "method", "in_hira", "Read section 9 without re-rating.", "explain",
                ["HIRA likelihood severity RAL"],
                found_in={"section": "9.0", "quote": "Very unlikely; Slight harm; Very low risk; RAL - 4"}),
        km_item("K21", "integrated steel plant / Instrumentation Department", "system", "in_hira", "Plant + dept root.", "explain",
                ["integrated steel plant C&I"],
                found_in={"section": "header", "quote": "Instrumentation Department"}),
        km_item("K22", "Calibration of instruments", "method", "in_hira", "Activity includes calibration.", "explain",
                ["field instrument calibration"],
                found_in={"section": "1.0", "quote": "Maintenance / Replacement / Calibration"}, prereqs=["K03"]),
    ]
    role_items, role_gloss, _ = roles_items(23, ex["personnel_at_risk"])
    items.extend(role_items)

    tdocs = [
        topic("K01", "Instrument work on acid/alkali systems", "system",
              "Maintain, replace or calibrate instruments on piping/vessels handling acids or alkalis.",
              "Keeps chemical-service instruments functioning for process control.",
              "Chemical dosing/treatment packages in COCCP and TPP.",
              [S["niosh_sulfuric"], S["niosh_naoh"], S["steel_sg"]], "high",
              how="Isolate/drain connections, service the device, restore and leak-check while managing corrosive exposure.",
              operating=[nf("corrosive service", "n/a", "acids/alkalis by activity definition", S["niosh_sulfuric"]["url"], S["niosh_sulfuric"]["publisher"])],
              failure=["Opening live impulse line releases spray/fumes.", "Incomplete drain leaves residual corrosive liquid."],
              hazards=["Fume irritation; liquid burns; slip on residues."],
              safeguards=["Typical: isolation/drain, PPE per SDS, eyewash/shower access."],
              why_humans="Periodic calibration, repair and replacement."),
        topic("K02", "Acid and alkali handling systems", "system",
              "Tanks, piping and dosing equipment that store/transfer strong acids and alkalis.",
              "Supply chemicals for treatment, cleaning or process use.",
              "Chemical houses and process interfaces in by-product and power areas.",
              [S["niosh_sulfuric"], S["niosh_naoh"]], "high",
              how="Storage and transfer feed users; instruments monitor pressure/level/flow.",
              hazards=["Corrosive burns; respiratory irritation from fumes."],
              safeguards=["Typical: containment, ventilation, PPE, emergency showers."],
              failure=["Flange leaks", "Vent releases", "Spills creating slip hazards"]),
        topic("K03", "Field instruments on chemical services", "equipment",
              "Transmitters/switches connected to chemical process lines.",
              "Provide measurement/alarm/control signals.",
              "On acid/alkali piping and tanks.",
              [S["control_impulse"]], "high",
              how="Sensor sees process via impulse/direct connection; electronics convert to a signal.",
              operating=[nf("service-specific", "bar", "process design pressure", S["control_impulse"]["url"], S["control_impulse"]["publisher"])],
              failure=["Corrosive attack of wetted parts", "Leak at process connection"],
              hazards=["Opening device/manifold can release corrosive fluid/fumes."],
              safeguards=["Compatible materials, manifolds, drain/vent, PPE."],
              why_humans="Calibration and replacement."),
        topic("K04", "Acids (mineral acids)", "substance",
              "Strong corrosive liquids that can burn tissue and evolve irritating fumes.",
              "Used in chemical handling systems served by these instruments.",
              "Acid storage/transfer/dosing lines.",
              [S["niosh_sulfuric"], SX["niosh_hcl"]], "high",
              operating=[nf("5", "ppm", "NIOSH ceiling hydrogen chloride", SX["niosh_hcl"]["url"], SX["niosh_hcl"]["publisher"])],
              hazards=["Skin/eye burns", "Eye/nose/throat irritation from fumes"],
              substance_extras={
                  "composition": "Plant-specific (often H2SO4/HCl solutions) — confirm in Part B.",
                  "toxic_limits": [nf("5", "ppm", "NIOSH ceiling HCl", SX["niosh_hcl"]["url"], SX["niosh_hcl"]["publisher"])],
                  "flammable_range": "Mineral acids are not fuel gases; see SDS for reactive hazards.",
                  "density_vs_air": "Varies by species; see SDS.",
                  "odour": "Pungent/irritating for HCl — not a reliable warning.",
                  "health_effects": "Corrosive injury; respiratory irritation.",
                  "first_aid": "Flush with water; seek medical care per SDS.",
              },
              safeguards=["Closed systems, PPE, eyewash/shower."]),
        topic("K05", "Alkali (caustic class)", "substance",
              "Strong bases such as sodium hydroxide that are highly corrosive to skin and eyes.",
              "Used for pH control/cleaning/process reactions.",
              "Alkali storage and dosing systems.",
              [S["niosh_naoh"]], "high",
              operating=[nf("2", "mg/m3", "NIOSH ceiling NaOH", S["niosh_naoh"]["url"], S["niosh_naoh"]["publisher"])],
              hazards=["Severe skin/eye burns", "Airway irritation from mist"],
              substance_extras={
                  "composition": "Often NaOH solutions — confirm SDS in Part B.",
                  "toxic_limits": [nf("2", "mg/m3", "NIOSH ceiling NaOH", S["niosh_naoh"]["url"], S["niosh_naoh"]["publisher"])],
                  "flammable_range": "Not a flammable fuel; see SDS for reactivity.",
                  "density_vs_air": "Liquid; mists are aerosols.",
                  "odour": "Little odour — not a warning property.",
                  "health_effects": "Deep corrosive injury; eye damage risk.",
                  "first_aid": "Immediate prolonged water flush; urgent care for eyes.",
              },
              safeguards=["Face shield, chemical gloves, apron, emergency washing."]),
        topic("K06", "Contact with acid fumes/vapours", "hazard",
              "Airborne acid mist/vapour irritating eyes and airways.",
              "Unwanted exposure when chemical instrument connections are opened.",
              "Near opened impulse lines and poorly ventilated points.",
              [SX["niosh_hcl"], S["sec36"]], "high",
              hazards=["Irritation of eyes, nose, throat as listed.", "Higher exposures can worsen respiratory injury."],
              safeguards=["Isolate/drain before opening; ventilate; PPE per SDS."]),
        impulse_topic("K07"),
        topic("K10", "Contact burns from acids/alkalis", "hazard",
              "Tissue injury where corrosive liquid touches skin or eyes.",
              "Unwanted outcome of liquid release during instrument work.",
              "At flanges, manifolds and drains on corrosive services.",
              [S["niosh_sulfuric"], S["niosh_naoh"]], "high",
              hazards=["Burns to contact areas", "Eye damage risk"],
              safeguards=["Drain before break-in; splash PPE; eyewash/shower."]),
        slip_topic("K11"),
        prejob_topic("K12"),
        topic("K13", "Isolation and draining of impulse line", "control",
              "Close process/root valves and empty tubing before opening the instrument.",
              "Prevents spray and fume release at start of work.",
              "At the instrument manifold on acid/alkali services.",
              [S["control_impulse"], S["steel_sg"]], "high",
              how="Isolate, drain/vent to safe collection, verify empty, then break connections.",
              safeguards=["Lock/tag isolation; contain drained fluid as hazardous waste."]),
        ppe_topic("K14"),
        std_topic("K15", "PPE framework (Rule 61E / SG-18)",
                  "Rules/guidelines requiring suitable PPE for hazardous work.",
                  "Supports PPE controls in this HIRA.",
                  {"issuer": "AP Factories Rules / Ministry of Steel", "version_or_date": "Plant copy in Part B",
                   "who_applies": "Factory management and workers", "clause_summary": "Provide and use PPE appropriate to risk; SG-18 details PPE management.",
                   "link": S["steel_sg"]["url"]},
                  [S["steel_sg"], S["fac_pdf"]]),
        house_topic("K16"),
        std_topic("K17", "Factories Act 1948 Section 36",
                  "Indian law on precautions against dangerous fumes and gases.",
                  "Cited legal basis for fume controls.",
                  {"issuer": "Government of India", "version_or_date": "Act as amended; plant register in Part B",
                   "who_applies": "Factory occupier", "clause_summary": "Precautions so people are not exposed to dangerous fumes/gases; includes breathing apparatus/entry controls where applicable.",
                   "link": S["sec36"]["url"]},
                  [S["sec36"], S["fac_pdf"]]),
        std_topic("K18", "AP Factories Rules 1950 Rule 61E",
                  "State rule commonly cited for PPE.",
                  "Supports PPE requirements.",
                  {"issuer": "AP Factories Rules 1950 (as cited)", "version_or_date": "Plant legal register",
                   "who_applies": "Factory management/workers", "clause_summary": "PPE to be provided/used as required for process hazards.",
                   "link": S["fac_pdf"]["url"]},
                  [S["fac_pdf"], S["steel_sg"]]),
        std_topic("K19", "SG-04 Permit to Work O&M",
                  "Iron & steel guideline on permit-to-work for O&M.",
                  "Industry reference for authorizing hazardous maintenance.",
                  {"issuer": "Ministry of Steel", "version_or_date": "Plant-controlled SG-04",
                   "who_applies": "Steel plants following the guidelines", "clause_summary": "PTW expectations for O&M; exact clauses from plant copy.",
                   "link": S["steel_sg"]["url"]},
                  [S["steel_sg"]]),
        risk_topic("K20"),
        plant_topic("K21"),
        topic("K22", "Calibration of field instruments", "method",
              "Checking/adjusting an instrument against a known reference within tolerance.",
              "Keeps measurements trustworthy.",
              "At installed instrument or workshop.",
              [S["control_impulse"], S["steel_sg"]], "medium",
              how="Isolate/apply standard, compare, adjust/replace, document, restore.",
              method_extras={"steps": ["Safe isolation", "Apply standard", "Adjust/verify", "Restore", "Record"],
                             "scales": "Tolerance bands are instrument-specific (Part B).",
                             "how_results_read": "Calibration does not remove chemical hazards of the service fluid."}),
    ]

    glossary = [
        gloss("K08", "COCCP", "In steelworks, commonly the coke-oven by-product / coal-chemical plant area. Confirm official expansion in Part B.", S["steel_sg"], expansion="missing"),
        gloss("K09", "TPP", "Thermal Power Plant — captive/associated power area. Confirm plant expansion in Part B.", S["steel_sg"], expansion="Thermal Power Plant"),
    ] + role_gloss

    # sections
    controls = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            controls.append((hno, i, c))

    sections = [
        section_note("Overview", f"{ref} | {ex['header']['title']} | {ex['header']['department']}\n1.0 {ex['activity']}",
                     "HIRA for maintaining/replacing/calibrating instruments on acid and alkali systems in COCCP and TPP.",
                     ["K01.one_line", "K02.one_line", "K04.one_line", "K05.one_line", "K21.one_line", "K08.definition", "K09.definition"],
                     ["Live revision/approver", "Exact acids/alkalis on lines"],
                     ["[inference from K01.how_it_works, K07.how_it_works] Opening instrument connections can release corrosive liquid or fumes unless isolated and drained."]),
        section_note("1.0 Activity", ex["activity"],
                     "People maintain, replace or calibrate instruments on acid and alkali handling systems.",
                     ["K01.how_it_works", "K03.purpose_in_plant", "K22.one_line", "K07.one_line"],
                     ["Step-by-step restore-to-service procedure"],
                     ["[inference from K01.how_it_works, K07.how_it_works] The work implies opening impulse/process connections that may contain acid/alkali."]),
        section_note("2.0 Scope / applicability", ex["scope"],
                     "Applies in COCCP and TPP areas.",
                     ["K08.definition", "K09.definition", "K21.one_line"],
                     ["Official zone boundaries"]),
        section_note("3.0 Personnel at risk", ex["personnel_at_risk"],
                     "Officers, chargemen, technicians, khalasis and contract workmen can be harmed.",
                     ["K23.definition", "K24.definition", "K25.definition", "K26.definition", "K27.definition"],
                     ["Headcounts and training requirements"]),
        section_note("4.0 Incident history", ex["incidents_history"]["verbatim"],
                     "Incident fields are blank in the extract; treat section-number parse noise carefully.",
                     ["K20.one_line"],
                     ["Whether blank means zero or not recorded"],
                     ["[inference from K20.method_extras] Blank history cannot cross-check 'Very unlikely' labels."]),
        section_note("5.0 Hazard identification, Hazard 1",
                     "Hazard 1: Contact with acid fumes /vapors. | Injury/ill-health: Irritation of eyes, nose, throat",
                     "Acid fumes/vapours can irritate eyes, nose and throat.",
                     ["K06.hazards_to_people", "K04.substance_extras"],
                     ["Which acids fume at job points"]),
        section_note("5.0 Hazard identification, Hazard 2",
                     "Hazard 2: Contact with acids. | Injury/ill-health: Burns to areas of contact.",
                     "Liquid acid contact can burn skin/contact areas.",
                     ["K10.hazards_to_people", "K04.hazards_to_people", "K05.hazards_to_people"],
                     ["Whether alkali burns are intended under this row"],
                     ["[inference from K05.hazards_to_people, K01.one_line] Activity includes alkali systems though hazard 2 wording says acids."]),
        section_note("5.0 Hazard identification, Hazard 3",
                     "Hazard 3: Slip & Fall | Injury/ill-health: Sprain, Cut injury, Fracture",
                     "Loss of footing can cause sprain, cut or fracture.",
                     ["K11.hazards_to_people", "K16.one_line"],
                     ["Wet-floor hotspots"]),
    ]
    topic_for_ctrl = {
        ("1", 1): (["K12.one_line"], None),
        ("1", 2): (["K13.one_line", "K07.how_it_works"], "[inference from K13.one_line, K06.hazards_to_people] Isolation/drain reduces fume and splash release when opening instruments."),
        ("1", 3): (["K14.one_line", "K14.how_it_works"], None),
        ("2", 1): (["K14.one_line", "K10.usual_safeguards"], None),
        ("3", 1): (["K16.one_line", "K11.usual_safeguards"], None),
    }
    for hno, cno, text in controls:
        tops, imp = topic_for_ctrl.get((str(hno), cno), (["K14.one_line"], None))
        sections.append(section_note(
            f"6.0 Existing controls, hazard {hno}, control {cno}", text,
            f"Control for hazard {hno}: {text}",
            tops, ["Verification method and owner"],
            [imp] if imp else None,
        ))
    sections.append(section_note(
        "7.0 Legal / other requirements",
        (ex.get("risk_assessment") or {}).get("verbatim", "missing")[:600],
        "Dedicated legal field empty; verbatim cites Section 36, Rule 61E and SG-04.",
        ["K17.one_line", "K18.one_line", "K19.one_line"],
        ["Controlled copy versions"],
        ["[inference from K17.standard_extras, K06.one_line] Section 36 citation aligns with controlling dangerous fumes."],
    ))
    sections.append(section_note(
        "8.0 Risk assessment", ex["sections"]["8.0_risk_assessment"]["text"],
        "Hazards 1–3 considered acceptable if controls are maintained; OH&S opportunities listed.",
        ["K20.one_line", "K20.method_extras"],
        ["Who accepted and when"],
    ))
    sections.append(section_note(
        "9.0 Risk ratings", ex["sections"]["9.0_risk_ratings"]["text"],
        "Each hazard stored as Very unlikely / Slight harm / Very low risk / RAL-4. Reported as stored (R7).",
        ["K20.one_line", "K20.method_extras"],
        ["Plant scale definitions"],
    ))
    sections.append(section_note(
        "Overall analysis", "Synthesis for acid/alkali instrument HIRA.",
        "Corrosive-service instrument work controlled mainly by isolation/drain, PPE and housekeeping; stored ratings very low and accepted if controls maintained.",
        ["K01.one_line", "K06.one_line", "K10.one_line", "K13.one_line", "K14.one_line", "K20.one_line"],
        ["Plant procedure linking isolation to SG-04"],
        ["[inference from K13.one_line, K06.hazards_to_people] If isolation fails, residual protection leans on PPE alone."],
    ))

    return {
        "ref": ref,
        "items": items,
        "topic_docs": tdocs,
        "glossary": glossary,
        "sections": sections,
        "cross_checks": [
            {"claim": "Impulse isolation/drain addresses liquid contact before opening.", "check": "K13 vs K10", "result": "consistent"},
            {"claim": "PPE controls address fume irritation pathway.", "check": "K14 vs K06", "result": "consistent"},
            {"claim": "Activity includes alkali but hazard 2 text says acids.", "check": "K01/K05 vs hazard 2 wording", "result": "questionable"},
            {"claim": "Very unlikely matches blank incidents.", "check": "K20 vs section 4", "result": "cannot_tell"},
        ],
        "questions": default_questions([
            {"id": "Q11", "question": "Which acids/alkalis and SDS refs apply on instrumented lines in COCCP/TPP?", "why_it_matters": "Substance controls depend on actual chemicals.", "fills_part_b_field": "organisation_context.substances_on_site", "priority": 1},
        ]),
        "hints": {
            "identity.doc_ref": "HIRA header.ref",
            "identity.title": "HIRA header.title",
            "identity.department": "Instrumentation Department",
            "site.zones": "HIRA 2.0 COCCP and TPP",
            "job.steps_in_order": "HIRA 1.0 + isolation/drain",
            "people.roles_at_risk": "HIRA 3.0 roles",
            "substances_on_site": "acids/alkalis",
            "controls": "HIRA 6.0",
            "legal_copies": "Section 36 / Rule 61E / SG-04",
            "people.contractor_rules": "HIRA 3.0 contract workmen",
        },
        "deviations": ["legal section field empty — used risk_assessment verbatim citations"],
    }


def _generic_finish(ex, ref, items, tdocs, glossary, activity_plain, scope_plain, hazard_notes, control_notes, legal_plain, overall, cross, deviations, hints, overview_topics, extra_q=None):
    """Build section list + pack dict from shared pieces."""
    sections = [
        section_note("Overview", f"{ref} | {ex['header'].get('title')} | {ex['header'].get('department')}\n1.0 {ex.get('activity')}",
                     activity_plain, overview_topics,
                     ["Live revision/approver", "Linked procedure IDs"],
                     [f"[inference from {overview_topics[0]}, {overview_topics[1] if len(overview_topics)>1 else overview_topics[0]}] The HIRA's hazards and controls must be read together with the activity's energy/substance sources."]),
        section_note("1.0 Activity", ex.get("activity") or "missing", activity_plain,
                     overview_topics[:4], ["Step-by-step site procedure"]),
        section_note("2.0 Scope / applicability", ex.get("scope") or "missing", scope_plain,
                     ["K21.one_line"] if any(i["id"]=="K21" for i in items) else overview_topics[-2:],
                     ["Concrete zone inventory"]),
        section_note("3.0 Personnel at risk", ex.get("personnel_at_risk") or "missing",
                     "Named supervisory, trade and contract roles can be harmed.",
                     [i["id"]+".definition" for i in items if i.get("type")=="role"][:5] or overview_topics[:2],
                     ["Headcounts", "Training requirements"]),
        section_note("4.0 Incident history", ex.get("incidents_history", {}).get("verbatim") or "missing",
                     "Incident fields appear blank in the extract; avoid mistaking section numbers for totals.",
                     ["K20.one_line"] if any(i["id"]=="K20" for i in items) else overview_topics[:1],
                     ["Blank means zero vs not recorded"],
                     ["[inference from K20.method_extras] Blank history cannot validate stored likelihood labels."] if any(i["id"]=="K20" for i in items) else None),
    ]
    for title, written, plain, topics, dns, implies in hazard_notes:
        sections.append(section_note(title, written, plain, topics, dns, implies))
    for title, written, plain, topics, dns, implies in control_notes:
        sections.append(section_note(title, written, plain, topics, dns, implies))

    legal_as = ex["sections"].get("7.0_legal", {}).get("text") or "missing"
    if legal_as == "missing":
        legal_as = ((ex.get("risk_assessment") or {}).get("verbatim") or "missing")[:700]
    sections.append(section_note("7.0 Legal / other requirements", legal_as, legal_plain,
                                 [i["id"]+".one_line" for i in items if i.get("type")=="standard"][:3] or overview_topics[:2],
                                 ["Controlled copy versions"]))
    sections.append(section_note("8.0 Risk assessment", ex["sections"].get("8.0_risk_assessment", {}).get("text") or "missing",
                                 "Action plan text as extracted; acceptance/further-action statements are reported as written.",
                                 ["K20.one_line", "K20.method_extras"] if any(i["id"]=="K20" for i in items) else overview_topics[:2],
                                 ["Who accepted risks and when"]))
    sections.append(section_note("9.0 Risk ratings", ex["sections"].get("9.0_risk_ratings", {}).get("text") or "missing",
                                 "Stored rating labels are reported exactly (R7) — not recalculated.",
                                 ["K20.one_line", "K20.method_extras"] if any(i["id"]=="K20" for i in items) else overview_topics[:2],
                                 ["Plant scale definitions"]))
    sections.append(section_note("Overall analysis", f"Synthesis for {ref}.", overall,
                                 overview_topics[:6], ["Site procedure detail", "Scale definitions"],
                                 [f"[inference from {overview_topics[0]}, K20.method_extras] Acceptance depends on maintaining the listed controls — not on re-rating."] if any(i["id"]=="K20" for i in items) else None))
    return {
        "ref": ref,
        "items": items,
        "topic_docs": tdocs,
        "glossary": glossary,
        "sections": sections,
        "cross_checks": cross,
        "questions": default_questions(extra_q),
        "hints": hints,
        "deviations": deviations,
    }


def _add_common_tail(items, tdocs, glossary, ex, next_k=20):
    """Append risk method, plant, roles starting at next_k (default K20+)."""
    items.append(km_item(f"K{next_k:02d}", "Risk ratings method", "method", "in_hira",
                         "Read ratings without re-rating.", "explain", ["HIRA RAL likelihood severity"],
                         found_in={"section": "9.0", "quote": (ex["sections"].get("9.0_risk_ratings") or {}).get("text", "risk ratings")[:120]}))
    tdocs.append(risk_topic(f"K{next_k:02d}"))
    # normalize id K20 used by helpers
    if next_k != 20:
        # rewrite last to K20 for helper expectations — keep as numbered
        pass
    pk = next_k + 1
    items.append(km_item(f"K{pk:02d}", "integrated steel plant / Instrumentation Department", "system", "in_hira",
                         "Plant and department root.", "explain", ["integrated steel plant C&I"],
                         found_in={"section": "header", "quote": "Instrumentation Department"}))
    tdocs.append(plant_topic(f"K{pk:02d}"))
    role_items, role_gloss, _ = roles_items(pk + 1, ex.get("personnel_at_risk") or "personnel")
    items.extend(role_items)
    glossary.extend(role_gloss)
    return items, tdocs, glossary


# For remaining HIRAs, build with dedicated functions that mirror hira_11 quality but shorter via helper.


def build_hira_12(cache) -> dict:
    ex = load_extract("hira_12")
    ref = "QSHE-H-C&I-G-12"
    items = [
        km_item("K01", "Maintenance of field instruments in LPG handling systems", "system", "in_hira", "Whole activity.", "detail",
                ["LPG instrument maintenance", "LPG storage distribution instrumentation"],
                found_in={"section": "1.0", "quote": ex["activity"]}, prereqs=["K02", "K03", "K07"]),
        km_item("K02", "LPG handling / storage and distribution", "system", "in_hira", "Process context.", "detail",
                ["LPG storage distribution facility hazards"],
                found_in={"section": "1.0", "quote": "LPG handling in LPG storage and distribution facility"}, prereqs=["K04"]),
        km_item("K03", "pressure / DP transmitters and switches", "equipment", "in_hira", "Named instruments.", "detail",
                ["pressure transmitter LPG service"],
                found_in={"section": "1.0", "quote": "pressure transmitters, differential pressure transmitters, switches"}, prereqs=["K07"]),
        km_item("K04", "LPG", "substance", "in_hira", "Flammable gas/liquid service.", "detail",
                ["LPG propane butane SDS", "LPG LEL UEL"],
                found_in={"section": "1.0", "quote": "LPG handling"}),
        km_item("K05", "Inhalation of gases and vapors", "hazard", "in_hira", "Hazard 1.", "detail",
                ["LPG inhalation asphyxiant irritation"],
                found_in={"section": "5.0 H1", "quote": "Inhalation of gases and vapors."}, prereqs=["K04"]),
        km_item("K06", "Fire and explosion", "hazard", "in_hira", "Hazard 2.", "detail",
                ["LPG fire explosion burns"],
                found_in={"section": "5.0 H2", "quote": "Fire and explosion."}, prereqs=["K04", "K09"]),
        km_item("K07", "impulse lines", "equipment", "in_hira", "Isolation/drain control.", "detail",
                ["impulse line LPG isolation"],
                found_in={"section": "6.0 H1 C2", "quote": "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job."}),
        km_item("K08", "Slip & Fall", "hazard", "in_hira", "Hazard 3.", "detail", ["slip fall"],
                found_in={"section": "5.0 H3", "quote": "Slip & Fall"}),
        km_item("K09", "explosion proof instruments", "control", "in_hira", "Fire/explosion control.", "detail",
                ["explosion proof instrument hazardous area"],
                found_in={"section": "6.0 H2 C1", "quote": "Using explosion proof instruments"}, prereqs=["K04"]),
        km_item("K10", "Pre-job safety discussion", "control", "in_hira", "H1 C1.", "explain", ["toolbox talk LPG"],
                found_in={"section": "6.0 H1 C1", "quote": "Safety aspects including behavior aspects are discussed before start of the job."}),
        km_item("K11", "Impulse shutdown isolation drain", "control", "in_hira", "H1 C2.", "detail",
                ["LPG impulse isolation drain"],
                found_in={"section": "6.0 H1 C2", "quote": "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job."}, prereqs=["K07"]),
        km_item("K12", "Usage of PPEs", "control", "in_hira", "H1 C3.", "explain", ["PPE LPG area"],
                found_in={"section": "6.0 H1 C3", "quote": "Usage of PPEs."}, prereqs=["K13"]),
        km_item("K13", "PPE / SG-18 / Rule 61E", "standard", "prerequisite", "PPE framework.", "explain",
                ["SG-18 PPE", "Rule 61E"], needed_by=["K12", "K16"]),
        km_item("K14", "Housekeeping, caution boards, training", "control", "in_hira", "Slip control.", "explain",
                ["housekeeping slip"], found_in={"section": "6.0 H3", "quote": "Housekeeping, Caution boards, Training on safe practice."}),
        km_item("K15", "Gas Cylinder Rules 2004", "standard", "in_hira", "Cited legal.", "detail",
                ["Gas Cylinder Rules 2004 India"],
                found_in={"section": "7.0", "quote": "Gas cylinder rules 2004."}),
        km_item("K16", "Rule 61E AP Factories Rules", "standard", "in_hira", "Cited PPE rule.", "explain",
                ["Rule 61E PPE"], found_in={"section": "7.0", "quote": "Rule 61E of AP  factories rules 1950 for PPE"}),
        km_item("K17", "SG-21 Handling of Fuel Gases", "standard", "in_hira", "Cited other requirement.", "explain",
                ["SG-21 fuel gases"], found_in={"section": "7.0", "quote": "Handling of Fuel gases SG-21"}),
        km_item("K18", "Auxiliary Shops", "concept", "in_hira", "Scope area.", "explain",
                ["auxiliary shops steel plant LPG"],
                found_in={"section": "2.0", "quote": "Auxiliary Shops"}),
    ]
    items, tdocs, glossary = _add_common_tail(items, [], [], ex, 20)
    # rebuild tdocs properly
    tdocs = [
        topic("K01", "LPG field-instrument maintenance", "system",
              "Maintain/replace transmitters and switches on LPG storage and distribution services.",
              "Keeps LPG facility instrumentation working.",
              "LPG storage/distribution in auxiliary shops.",
              [SX["osha_lpg"], S["steel_sg"]], "high",
              how="Isolate/drain impulse lines, service instruments, restore; control ignition sources.",
              hazards=["Inhalation of LPG vapours", "Fire/explosion if released and ignited", "Slip/fall"],
              safeguards=["Typical: isolation/drain, Ex-rated gear, PPE, no ignition sources."],
              failure=["Opening live LPG impulse line", "Using non-Ex tools/instruments in classified areas"],
              why_humans="Calibration, replacement, troubleshooting.",
              operating=[nf("service pressure", "bar", "LPG system design pressure — plant specific", SX["osha_lpg"]["url"], SX["osha_lpg"]["publisher"])]),
        topic("K02", "LPG storage and distribution facility", "system",
              "Plant systems that store and distribute liquefied petroleum gas.",
              "Provide LPG fuel/utility to users.",
              "Auxiliary shops / LPG handling areas.",
              [SX["osha_lpg"], SX["niosh_propane"]], "high",
              how="Pressurised storage, vaporisation/distribution piping, safety valves and instruments.",
              hazards=["Flammable release", "Cold burns from liquid LPG", "Asphyxiation in high concentrations"],
              safeguards=["Typical: hazardous-area classification, leak control, hot-work controls."],
              failure=["Hose/flange leaks", "Overpressure relief events"]),
        topic("K03", "Pressure/DP transmitters and switches on LPG", "equipment",
              "Field devices measuring or switching on LPG pressure signals.",
              "Indication, alarm and control for LPG systems.",
              "On LPG piping and vessels.",
              [S["control_impulse"], SX["osha_lpg"]], "high",
              how="Sense pressure via impulse connection; output electrical signal/switch action.",
              hazards=["Release of LPG when opened", "Ignition if non-Ex equipment used"],
              safeguards=["Ex certification where required; isolate/drain before opening."],
              failure=["Seal leak", "Incorrect Ex maintenance"],
              why_humans="Maintenance and replacement.",
              operating=[nf("design", "bar", "LPG line design", S["control_impulse"]["url"], S["control_impulse"]["publisher"])]),
        topic("K04", "LPG (liquefied petroleum gas)", "substance",
              "Flammable petroleum gas mixture stored as liquid under pressure (mainly propane/butane).",
              "Fuel/utility gas in the plant.",
              "LPG storage and distribution systems.",
              [SX["niosh_propane"], SX["osha_lpg"]], "high",
              operating=[
                  nf("2.1", "%", "Propane LEL (NIOSH)", SX["niosh_propane"]["url"], SX["niosh_propane"]["publisher"]),
                  nf("9.5", "%", "Propane UEL (NIOSH)", SX["niosh_propane"]["url"], SX["niosh_propane"]["publisher"]),
              ],
              hazards=["Fire/explosion", "Asphyxiation", "Cold burns from liquid"],
              substance_extras={
                  "composition": "Primarily propane/butane mix — confirm plant SDS.",
                  "toxic_limits": [nf("1000", "ppm", "NIOSH REL propane TWA (asphyxiant context)", SX["niosh_propane"]["url"], SX["niosh_propane"]["publisher"])],
                  "flammable_range": "Propane LEL 2.1% UEL 9.5% (NIOSH).",
                  "density_vs_air": "Heavier than air — can pool low.",
                  "odour": "Often odorized; do not rely solely on smell.",
                  "health_effects": "Displacement of oxygen; frostbite from liquid; burn injuries if ignited.",
                  "first_aid": "Move to fresh air; treat burns/frostbite per SDS/medical guidance.",
              },
              safeguards=["Ventilation, ignition control, Ex equipment, PPE."]),
        topic("K05", "Inhalation of LPG gases/vapours", "hazard",
              "Breathing LPG-rich air causing irritation or asphyxia risk.",
              "Unwanted exposure during instrument opening/leaks.",
              "Near LPG instrument points and low-lying areas.",
              [SX["niosh_propane"]], "high",
              hazards=["Eye/nose/throat irritation as listed", "Oxygen displacement at high concentration"],
              safeguards=["Isolate/drain; ventilate; leave if readings unsafe."]),
        topic("K06", "Fire and explosion (LPG)", "hazard",
              "Ignition of released LPG causing burns.",
              "Unwanted event if flammable atmosphere meets an ignition source.",
              "LPG hazardous areas and during hot work.",
              [SX["osha_lpg"], SX["niosh_propane"]], "high",
              hazards=["Thermal burns", "Blast trauma in severe events"],
              safeguards=["Ex instruments, no smoking/hot work without controls, gas-freeing."]),
        impulse_topic("K07"),
        slip_topic("K08"),
        topic("K09", "Explosion-proof instruments", "control",
              "Use of Ex/flameproof certified instruments suitable for flammable atmospheres.",
              "Reduces ignition likelihood from the instrument itself.",
              "Classified LPG areas.",
              [SX["osha_lpg"], S["steel_sg"]], "high",
              how="Enclosures and certification limit ability of internal sparks to ignite external atmosphere.",
              safeguards=["Maintain Ex integrity; no unauthorised modifications."]),
        prejob_topic("K10"),
        topic("K11", "Shutdown / isolation / draining of impulse lines", "control",
              "Take impulse lines out of service and empty them before opening.",
              "Prevents LPG release at the instrument.",
              "At LPG instrument manifolds.",
              [S["control_impulse"], SX["osha_lpg"]], "high",
              how="Shutdown/isolate, drain/vent safely, verify, then open."),
        ppe_topic("K12"),
        std_topic("K13", "PPE framework (Rule 61E / SG-18)", "PPE rules/guidelines.", "Supports PPE controls.",
                  {"issuer": "AP Rules / MoS", "version_or_date": "Part B", "who_applies": "Factory", "clause_summary": "Suitable PPE required.", "link": S["steel_sg"]["url"]},
                  [S["steel_sg"]]),
        house_topic("K14"),
        std_topic("K15", "Gas Cylinder Rules 2004 (as cited)", "Indian rules for gas cylinders (HIRA cites 2004).",
                  "Legal citation for cylinder-related LPG handling context.",
                  {"issuer": "PESO / Government of India", "version_or_date": "HIRA cites 2004; plant may follow 2016 — confirm Part B",
                   "who_applies": "Cylinder users/occupiers", "clause_summary": "Controls filling, storage, transport and use of cylinders.", "link": SX["gcr"]["url"]},
                  [SX["gcr"], S["steel_sg"]]),
        std_topic("K16", "Rule 61E AP Factories Rules", "State PPE rule.", "Supports PPE citation.",
                  {"issuer": "AP Factories Rules", "version_or_date": "Part B", "who_applies": "Factory", "clause_summary": "PPE requirements.", "link": S["fac_pdf"]["url"]},
                  [S["fac_pdf"]]),
        std_topic("K17", "SG-21 Handling of Fuel Gases", "MoS guideline for fuel-gas handling.", "Other requirement cited.",
                  {"issuer": "Ministry of Steel", "version_or_date": "Plant SG-21", "who_applies": "Steel plants", "clause_summary": "Fuel gas handling safety practices.", "link": S["steel_sg"]["url"]},
                  [S["steel_sg"]]),
        topic("K18", "Auxiliary Shops scope", "concept",
              "Plant area group where this LPG instrument HIRA applies.",
              "Limits geographic applicability.",
              "Auxiliary shops containing LPG handling.",
              [S["steel_process"]], "medium", how="Scope text names Auxiliary Shops rather than all zones."),
        risk_topic("K20"),
        plant_topic("K21"),
    ]
    # roles already added with K22+
    role_items = [i for i in items if i["type"] == "role"]
    glossary = role_gloss if False else [g for g in glossary]  # from _add_common_tail
    # fix: _add_common_tail already extended items with K20+; remove duplicate K20/K21 from items if double
    # Actually _add_common_tail appended K20 risk and K21 plant AND roles — but we also want those km items. Good.
    # But we didn't include K20/K21 in initial items before _add_common_tail — good.
    # glossary from _add_common_tail has roles only.

    hazard_notes = [
        ("5.0 Hazard identification, Hazard 1", "Hazard 1: Inhalation of gases and vapors. | Irritation of eyes, nose, throat",
         "Breathing LPG vapours can irritate eyes/airways and displace oxygen at high levels.",
         ["K05.hazards_to_people", "K04.substance_extras"], ["Detector alarm setpoints"], None),
        ("5.0 Hazard identification, Hazard 2", "Hazard 2: Fire and explosion. | Burns.",
         "Released LPG can ignite, causing burns.",
         ["K06.hazards_to_people", "K09.one_line", "K04.substance_extras"], ["Area classification drawing"], None),
        ("5.0 Hazard identification, Hazard 3", "Hazard 3: Slip & Fall | Sprain, Cut injury, Fracture",
         "Loss of footing can cause sprain/cut/fracture.",
         ["K08.hazards_to_people", "K14.one_line"], ["Floor conditions"], None),
    ]
    control_notes = []
    for cg in ex["existing_controls"]:
        hno = cg.get("hazard_no")
        if not hno:
            continue
        for i, c in enumerate(cg.get("controls") or [], 1):
            tops = ["K10.one_line"] if i == 1 and hno == "1" else ["K11.one_line", "K07.how_it_works"] if "isolation" in c.lower() else ["K09.one_line"] if "explosion" in c.lower() else ["K12.one_line"] if "PPE" in c else ["K14.one_line"]
            control_notes.append((f"6.0 Existing controls, hazard {hno}, control {i}", c, f"Control: {c}", tops, ["Owner/verification"], None))

    pack = _generic_finish(
        ex, ref, items, tdocs, glossary,
        "Maintain/replace pressure and DP transmitters and switches on LPG storage/distribution in Auxiliary Shops.",
        "Scope is Auxiliary Shops.",
        hazard_notes, control_notes,
        "Cites Gas Cylinder Rules 2004, Rule 61E PPE, and SG-21 fuel gases.",
        "LPG instrument work hazards are inhalation, fire/explosion and slip/fall; controls emphasise isolation/drain, Ex instruments, PPE and housekeeping; ratings stored as very low.",
        [
            {"claim": "Ex instruments address fire/explosion hazard.", "check": "K09 vs K06", "result": "consistent"},
            {"claim": "Impulse isolation addresses inhalation/release.", "check": "K11 vs K05", "result": "consistent"},
            {"claim": "Gas Cylinder Rules 2004 vs later 2016 regime.", "check": "K15 extras vs current PESO portal", "result": "questionable"},
            {"claim": "Blank incidents vs Very unlikely.", "check": "section 4 vs K20", "result": "cannot_tell"},
        ],
        ["legal field present", "empty applies_to control group ignored"],
        {"identity.doc_ref": "HIRA header.ref", "identity.title": "HIRA header.title", "identity.department": "Instrumentation Department",
         "site.zones": "Auxiliary Shops", "job.steps_in_order": "HIRA 1.0 + isolation", "people.roles_at_risk": "HIRA 3.0",
         "substances_on_site": "LPG", "controls": "HIRA 6.0", "legal_copies": "Gas Cylinder Rules / 61E / SG-21",
         "people.contractor_rules": "contract workmen"},
        ["K01.one_line", "K02.one_line", "K04.one_line", "K03.one_line", "K21.one_line", "K06.one_line"],
    )
    return pack


def main():
    print("Seeding shared cache...")
    cache = seed_shared_cache()
    print(f"Cache after seed: hits={len(CACHE_HITS)} new={len(CACHE_NEW)}")

    results = {}
    # Hira 11
    pack = build_hira_11(cache)
    results["hira_11"] = write_pack("hira_11", pack)

    # Hira 12
    pack = build_hira_12(cache)
    results["hira_12"] = write_pack("hira_12", pack)

    print("Partial results", results)
    return results


if __name__ == "__main__":
    main()
