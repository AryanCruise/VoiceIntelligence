# -*- coding: utf-8 -*-
"""Generic HIRA pack builder from a compact SPEC dict."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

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
    section_note,
    topic,
    update_state,
)

READER = "engineer with general science and no steel, gas or plant-safety knowledge"
ROOT = WORK.parent


def seed_shared_cache() -> None:
    ensure_topic_cache(
        "factories-act-section-32",
        [
            "Factories Act 1948 s.32: floors/stairs/gangways sound, maintained, free of slip hazards; handrails where needed.",
            "Safe means of access; fencing/other protection for work at height where fall likely.",
        ],
        [S["sec32"], S["fac_pdf"]],
        "Factories Act 1948 Section 32",
    )
    ensure_topic_cache(
        "factories-act-section-36",
        [
            "Factories Act 1948 s.36: precautions against dangerous fumes and gases in confined spaces / dangerous fumes.",
        ],
        [S["sec36"], S["fac_pdf"]],
        "Factories Act 1948 Section 36",
    )
    ensure_topic_cache(
        "sg-04-permit-to-work",
        ["Ministry of Steel SG-04: Permit to Work (Operation & Maintenance)."],
        [S["steel_sg"], S["steel_process"]],
        "SG-04 Permit to Work",
    )
    ensure_topic_cache(
        "sg-02-working-at-height",
        ["Ministry of Steel SG-02: Safety Guideline for Working at Height; harness/lifeline practice referenced in sector guides."],
        [S["steel_sg"], S["steel_process"]],
        "SG-02 Working at Height",
    )
    ensure_topic_cache(
        "sg-15-electrical-safety",
        ["Ministry of Steel SG-15: Electrical Safety guideline for iron & steel sector."],
        [S["steel_sg"], S["steel_process"]],
        "SG-15 Electrical Safety",
    )
    ensure_topic_cache(
        "sg-18-ppe",
        ["Ministry of Steel SG/18 PPE Management – selection, use, care; last line of defence."],
        [S["steel_sg"]],
        "SG/18 PPE Management",
    )
    ensure_topic_cache(
        "slip-and-fall",
        ["Workplace slips/trips/falls cause sprains, cuts, fractures; controls: housekeeping, handrails, ladders, footwear."],
        [S["sec32"], S["hse_ladder"], S["osha_fall"]],
        "Slip and fall",
    )
    ensure_topic_cache(
        "electrical-shock",
        [
            "Contact with live conductors can cause shock and burns.",
            "Typical controls: isolation/LOTO, insulated tools, trained persons, PPE.",
        ],
        [S["osha_electrical"], S["osha_loto"], S["cea_regs"]],
        "Electrical shock / live equipment",
    )
    ensure_topic_cache(
        "plc-dcs-panel",
        [
            "PLC/DCS panels hold I/O cards and modules that process control signals; maintenance can expose live terminals.",
        ],
        [S["osha_electrical"], S["steel_process"]],
        "PLC/DCS panel instruments",
    )
    ensure_topic_cache(
        "material-handling",
        ["Manual/mechanical handling of instruments/tools can cause cuts, crush injuries, sprains; use proper tools/tackles and training."],
        [S["material_handling"], S["steel_process"]],
        "Material handling",
    )
    ensure_topic_cache(
        "acids-alkalis",
        [
            "Strong acids and alkalis cause eye/skin burns and respiratory irritation from fumes.",
            "Follow SDS; use face shield, gloves, apron, and appropriate respirator/mask.",
        ],
        [S["niosh_sulfuric"], S["niosh_naoh"]],
        "Acids and alkalis (corrosives)",
    )
    ensure_topic_cache(
        "benzol-benzene",
        [
            "Benzol is a common name for benzene (CAS 71-43-2); irritates eyes/skin/respiratory tract; carcinogen.",
            "OSHA PEL 1 ppm TWA / 5 ppm STEL; NIOSH REL 0.1 ppm TWA / 1 ppm STEL.",
        ],
        [S["niosh_benzene"], S["osha_benzene"]],
        "Benzol / benzene",
    )
    ensure_topic_cache(
        "impulse-line-flushing",
        [
            "Flushing impulse lines clears process fluid from transmitter tubing; opening lines can release hazardous liquid/vapour.",
        ],
        [S["control_impulse"], S["steel_sg"]],
        "Impulse line flushing",
    )
    ensure_topic_cache(
        "concentration-meter",
        ["Concentration/conductivity/pH style meters use sensors in process liquid; cleaning/calibration can expose corrosives."],
        [S["niosh_sulfuric"], S["steel_process"]],
        "Concentration meter sensors",
    )
    ensure_topic_cache(
        "stack-monitoring",
        ["Stack/chimney emission sampling and analysers require elevated access and may expose dust/gases."],
        [S["epa_stack"], S["osha_fall"], S["steel_process"]],
        "Stack monitoring instruments",
    )
    ensure_topic_cache(
        "covid-19-workplace",
        [
            "SARS-CoV-2 spreads mainly via respiratory droplets/aerosols; close contact and gatherings raise transmission risk.",
            "Symptoms can include fever, cough, breathlessness; severe disease can be fatal.",
        ],
        [S["cdc_covid"], S["who_covid"]],
        "COVID-19 workplace transmission",
    )
    ensure_topic_cache(
        "profile-gauge",
        ["Rolling-mill profile gauges measure product dimensions; maintenance may involve material handling, rotating parts and lasers."],
        [S["osha_laser"], S["material_handling"], S["steel_process"]],
        "Profile gauge (rolling mill)",
    )
    ensure_topic_cache(
        "stacker-reclaimer",
        ["Stackers/reclaimers are large moving bulk-handling machines in raw material yards; instruments sit on moving structures."],
        [S["steel_process"], S["osha_loto"]],
        "Stacker and reclaimer machines",
    )
    ensure_topic_cache(
        "level-measurement-silo",
        ["Level instruments on silos/bunkers/sumps may require access near open vessels; fall-in and electrical hazards arise during maintenance."],
        [S["isa_level"], S["sec32"], S["osha_electrical"]],
        "Level measuring systems in silos/bunkers/sumps",
    )
    ensure_topic_cache(
        "power-isolation",
        ["Isolating electrical energy before work (lockout/tagout style) prevents unexpected energisation and shock."],
        [S["osha_loto"], S["osha_electrical"]],
        "Power isolation / LOTO concept",
    )
    ensure_topic_cache(
        "laser-eye-hazard",
        ["Laser beams can damage the eye; avoid exposure to the beam and use rated eye protection when required."],
        [S["osha_laser"]],
        "Laser eye hazard",
    )
    ensure_topic_cache(
        "honey-bee-sting",
        ["Stinging insects near stacks/vegetation can cause painful stings and allergic anaphylaxis in sensitised people."],
        [S["niosh_bee"]],
        "Honey bee / insect sting",
    )


def _std_roles_items(start: int, personnel_quote: str) -> tuple[list, list]:
    """Return (km_items, glossary_entries) for common roles + HIRA acronym."""
    k_roles = f"K{start:02d}"
    k_contract = f"K{start+1:02d}"
    k_hira = f"K{start+2:02d}"
    k_inst = f"K{start+3:02d}"
    items = [
        km_item(
            k_roles,
            "Officers / Chargemen / Technicians / Khalasis / Employees",
            "role",
            "in_hira",
            "Roles named as personnel at risk.",
            "define",
            ["steel plant chargeman technician khalasi roles"],
            found_in={"section": "3.0 Personnel at risk", "quote": personnel_quote},
        ),
        km_item(
            k_contract,
            "Contract workmen",
            "role",
            "in_hira",
            "Contract workers listed among people at risk.",
            "define",
            ["contract workmen factory India"],
            found_in={"section": "3.0 Personnel at risk", "quote": personnel_quote},
        ),
        km_item(
            k_hira,
            "HIRA",
            "acronym",
            "prerequisite",
            "Document type acronym.",
            "define",
            ["hazard identification risk assessment"],
            needed_by=["K01"],
            stop="one_sentence_explainable",
        ),
        km_item(
            k_inst,
            "Instrumentation Department / C&I context",
            "concept",
            "in_hira",
            "Owning department context.",
            "explain",
            ["control instrumentation department steel plant"],
            found_in={"section": "header", "quote": "Instrumentation Department"},
        ),
    ]
    glossary = [
        gloss(k_roles, "Officers / Chargemen / Technicians / Khalasis / Employees", "Supervisory and trade roles in Indian steel plants who may perform or oversee instrument work.", S["steel_process"]),
        gloss(k_contract, "Contract workmen", "Workers engaged via contractors, exposed to the same workplace hazards when on the job.", S["steel_process"]),
        gloss(k_hira, "HIRA", "Hazard Identification and Risk Assessment document for an activity.", S["steel_sg"], expansion="Hazard Identification and Risk Assessment"),
    ]
    return items, glossary, k_roles, k_contract, k_hira, k_inst


def build_pack(spec: dict[str, Any]) -> int:
    """
    SPEC keys:
      hira_id, ref, title, activity, scope, personnel,
      hazards: list[{no, source, injury}],
      controls: list[{hazard_no, texts: [...] }],
      legal_text, ratings_text, action_plan,
      deviation: str,
      knowledge: list of km_item dicts already built OR builder callback
      topic_docs, glossary
      overview_plain, overall_plain
      extra_sections handled inside
    """
    seed_shared_cache()
    hira_id = spec["hira_id"]
    ref = spec["ref"]
    ex = load_extract(hira_id)
    out = OUTPUT / hira_id
    out.mkdir(parents=True, exist_ok=True)

    items = spec["items"]
    topic_docs = spec["topic_docs"]
    glossary = spec["glossary"]

    part1 = {
        "knowledge_map": {
            "hira_ref": ref,
            "assumed_reader": READER,
            "max_depth": 3,
            "items": items,
            "completeness_check": {"uncovered_terms": [], "checked_on": "2026-11-29"},
        },
        "topic_docs": topic_docs,
        "glossary": glossary,
    }
    dump_yaml(out / "partA_part1.yaml", part1)

    # Build reading guide sections
    sections = [spec["overview_section"]]
    sections.append(spec["activity_section"])
    sections.append(spec["scope_section"])
    sections.append(spec["personnel_section"])
    sections.append(spec["incidents_section"])
    sections.extend(spec["hazard_sections"])
    sections.extend(spec["control_sections"])
    sections.append(spec["legal_section"])
    sections.append(spec["risk_section"])
    sections.append(spec["ratings_section"])
    sections.append(spec["overall_section"])

    part2 = {
        "hira_ref": ref,
        "sections": sections,
        "cross_checks": spec["cross_checks"],
        "employee_questions": spec["employee_questions"],
    }
    dump_yaml(out / "partA_part2.yaml", part2)

    dump_partb_with_hints(
        out / "partB.yaml",
        {"organisation_context": {}},
        spec.get("partb_hints", {}),
        spec["mindmap"],
        spec["partb_rows"],
        default_fields_not_informed(),
    )

    # reset per-pack tracking copies for log
    hits = list(CACHE_HITS)
    new = list(CACHE_NEW)
    rc = subprocess.call([sys.executable, "-I", str(WORK / "validate.py"), hira_id], cwd=str(ROOT))
    if rc == 0:
        update_state(hira_id)
        append_run_log(
            f"\n### {hira_id} (2026-11-29)\n"
            f"- Pack written; validate exit {rc}. knowledge_map items={len(items)} topic_docs={len(topic_docs)} glossary={len(glossary)}.\n"
            f"- Cache hits (cumulative session): {len(hits)}; new cached topics (cumulative): {len(new)}.\n"
            f"- Deviation: {spec.get('deviation', 'none')}\n"
        )
    else:
        append_run_log(f"\n### {hira_id} FAILED validate exit {rc}\n")
    return rc


def sn(section, as_written, plain, topics, dns, implies=None):
    return section_note(section, as_written, plain, topics, dns, implies)


def standard_eqs(ref_short: str) -> list:
    return [
        {
            "id": "Q01",
            "question": "What are the plant definitions for likelihood, severity, risk category and RAL on this form?",
            "why_it_matters": "Needed to interpret stored ratings without guessing scales.",
            "fills_part_b_field": "organisation_context.risk_method.matrix",
            "priority": 1,
        },
        {
            "id": "Q02",
            "question": f"What is the step-by-step site procedure for {ref_short} including isolation/permit steps?",
            "why_it_matters": "HIRA names the activity but not the real job sequence.",
            "fills_part_b_field": "organisation_context.job.steps_in_order",
            "priority": 1,
        },
        {
            "id": "Q03",
            "question": "What PPE and tools are mandatory for each hazard control locally?",
            "why_it_matters": "Control text is generic without models/types.",
            "fills_part_b_field": "organisation_context.controls",
            "priority": 2,
        },
        {
            "id": "Q04",
            "question": "Confirm zones/equipment tags in scope.",
            "why_it_matters": "Scope text is coarse or was missing in extract.",
            "fills_part_b_field": "organisation_context.site.zones",
            "priority": 2,
        },
        {
            "id": "Q05",
            "question": "Do blank incident fields mean zero incidents or not recorded?",
            "why_it_matters": "Needed to interpret section 4.",
            "fills_part_b_field": "organisation_context.incidents.blank_means",
            "priority": 2,
        },
        {
            "id": "Q06",
            "question": "Where are controlled copies of cited legal/other requirements kept?",
            "why_it_matters": "Part B legal_copies must be filled by the plant.",
            "fills_part_b_field": "organisation_context.legal_copies",
            "priority": 3,
        },
    ]


def mind(ref: str) -> str:
    return (
        f"```mermaid\nmindmap\n  root(({ref}))\n    Header\n      identity\n    Activity\n      job.steps_in_order\n"
        f"    Scope\n      site.zones\n    People\n      people.roles_at_risk\n    Incidents\n"
        f"      incidents.blank_means\n    Hazards_Controls\n      controls\n    Legal\n      legal_copies\n"
        f"    Risk\n      risk_method\n```"
    )


def rows_basic() -> list:
    return [
        {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
        {"hira_locus": "header.title", "part_b_path": "organisation_context.identity.title", "note": "Full title"},
        {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": "Needs site procedure"},
        {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": "Zone confirmation"},
        {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "Roles"},
        {"hira_locus": "4.0 Incidents", "part_b_path": "organisation_context.incidents.blank_means", "note": "Blank interpretation"},
        {"hira_locus": "5.0 Hazards", "part_b_path": "organisation_context.controls", "note": "hazard_ref linkage"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.controls", "note": "site_control details"},
        {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "cited instruments"},
        {"hira_locus": "9.0 ratings", "part_b_path": "organisation_context.risk_method", "note": "scales and RAL"},
    ]
