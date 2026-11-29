# -*- coding: utf-8 -*-
"""Shared helpers for HIRA context packs (Part A + Part B scaffold)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
OUTPUT = ROOT / "output"
CACHE = WORK / "cache"
DATE = "2026-11-29"

# Track cache usage for run summary
CACHE_HITS: list[str] = []
CACHE_NEW: list[str] = []


class LiteralStr(str):
    pass


def _literal_representer(dumper, data):
    if "\n" in data:
        return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", data)


yaml.add_representer(LiteralStr, _literal_representer)


def src(url: str, publisher: str) -> dict:
    return {"url": url, "publisher": publisher, "date_read": DATE}


def nf(value: str, unit: str, basis: str, url: str, publisher: str) -> dict:
    return {
        "value": value,
        "unit": unit,
        "basis": basis,
        "source": src(url, publisher),
    }


# Canonical public sources used across packs
S = {
    "steel_sg": src(
        "https://www.steel.gov.in/sites/default/files/2025-02/Safety%20Guidelines%20For%20Iron%20%26%20Steel%20Sector.pdf",
        "Ministry of Steel, Government of India – Safety Guidelines for Iron & Steel Sector",
    ),
    "steel_process": src(
        "https://www.steel.gov.in/sites/default/files/2025-02/Process%20Based%20Safety%20Guidelines%20_Ministry%20of%20Steel%20Book_25-07-2024_compressed_0.pdf",
        "Ministry of Steel – Process Based Safety Guidelines for Iron & Steel Sector",
    ),
    "fac_pdf": src(
        "https://dgfasli.gov.in/public/Admin/Cms/AllPdf/factories-act-1948.pdf",
        "DGFASLI / Government of India – Factories Act 1948",
    ),
    "sec32": src(
        "https://www.aaptaxlaw.com/factories-act/32-factories-act-floors-stairs-and-means-of-access-section-32-of-factories-act-1948.html",
        "AapTaxLaw – Factories Act 1948 Section 32 text",
    ),
    "sec36": src(
        "https://www.aaptaxlaw.com/factories-act/36-factories-act-precautions-against-dangerous-fumes-gases-etc-section-36-of-factories-act-1948.html",
        "AapTaxLaw – Factories Act 1948 Section 36 text",
    ),
    "niosh_benzene": src(
        "https://www.cdc.gov/niosh/npg/npgd0049.html",
        "NIOSH Pocket Guide – Benzene (benzol)",
    ),
    "osha_benzene": src(
        "https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XVII/part-1910/section-1910.1028",
        "eCFR – OSHA 29 CFR 1910.1028 Benzene",
    ),
    "niosh_sulfuric": src(
        "https://www.cdc.gov/niosh/npg/npgd0577.html",
        "NIOSH Pocket Guide – Sulfuric acid",
    ),
    "niosh_naoh": src(
        "https://www.cdc.gov/niosh/npg/npgd0565.html",
        "NIOSH Pocket Guide – Sodium hydroxide",
    ),
    "osha_electrical": src(
        "https://www.osha.gov/electrical-safety",
        "OSHA – Electrical safety overview",
    ),
    "osha_loto": src(
        "https://www.osha.gov/control-hazardous-energy",
        "OSHA – Control of hazardous energy (lockout/tagout)",
    ),
    "osha_fall": src(
        "https://www.osha.gov/fall-protection",
        "OSHA – Fall protection",
    ),
    "cdc_covid": src(
        "https://www.cdc.gov/covid/index.html",
        "CDC – COVID-19",
    ),
    "who_covid": src(
        "https://www.who.int/health-topics/coronavirus",
        "WHO – Coronavirus disease (COVID-19)",
    ),
    "control_impulse": src(
        "https://control.com/textbook/continuous-pressure-measurement/pressure-sensor-accessories/",
        "Control.com (Lessons In Industrial Instrumentation) – Pressure sensor accessories",
    ),
    "isa_level": src(
        "https://www.isa.org/intech-home/2019/march-april/features/a-guide-to-level-measurement",
        "ISA InTech – A guide to level measurement",
    ),
    "hse_ladder": src(
        "https://www.hse.gov.uk/work-at-height/ladders.htm",
        "UK HSE – Safe use of ladders and stepladders",
    ),
    "cea_regs": src(
        "https://cea.nic.in/wp-content/uploads/notification/2020/08/MeasuresRelatingtoSafetyandElectricSupplyRegulations2010.pdf",
        "CEA – Measures relating to Safety and Electric Supply Regulations",
    ),
    "epa_stack": src(
        "https://www.epa.gov/emc",
        "US EPA – Emission Measurement Center",
    ),
    "osha_laser": src(
        "https://www.osha.gov/laser-hazards",
        "OSHA – Laser hazards",
    ),
    "niosh_bee": src(
        "https://www.cdc.gov/niosh/topics/insects/default.html",
        "NIOSH / CDC – Insects and scorpions (stinging insects)",
    ),
    "material_handling": src(
        "https://www.osha.gov/material-handling",
        "OSHA – Materials handling and storage",
    ),
}


def load_extract(hira_id: str) -> dict:
    path = WORK / hira_id / "hira_extracted.json"
    return json.loads(path.read_text(encoding="utf-8"))


def cache_load(slug: str) -> dict | None:
    path = CACHE / f"{slug}.yaml"
    if path.exists():
        CACHE_HITS.append(slug)
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    return None


def cache_save(slug: str, payload: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{slug}.yaml"
    if not path.exists():
        CACHE_NEW.append(slug)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False, allow_unicode=True)


def dump_yaml(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(
            data,
            f,
            sort_keys=False,
            allow_unicode=True,
            width=100,
            default_flow_style=False,
        )


def km_item(
    kid: str,
    term: str,
    typ: str,
    origin: str,
    why: str,
    depth: str,
    hints: list[str],
    *,
    found_in: dict | None = None,
    needed_by: list[str] | None = None,
    prereqs: list[str] | None = None,
    stop: str | None = None,
) -> dict:
    item: dict[str, Any] = {
        "id": kid,
        "term": term,
        "type": typ,
        "origin": origin,
        "why_needed": why,
        "depth": depth,
        "search_hints": hints,
    }
    if origin == "in_hira":
        item["found_in"] = found_in or {"section": "missing", "quote": term}
    if origin == "prerequisite":
        item["needed_by"] = needed_by or []
    if prereqs:
        item["prerequisites"] = prereqs
    if stop:
        item["stop_reason"] = stop
    return item


def topic(
    kid: str,
    term: str,
    typ: str,
    one_line: str,
    purpose: str,
    where: str,
    sources: list[dict],
    confidence: str = "medium",
    *,
    how: str | None = None,
    operating: list | None = None,
    failure: list | None = None,
    hazards: list | None = None,
    safeguards: list | None = None,
    why_humans: str | None = None,
    substance_extras: dict | None = None,
    standard_extras: dict | None = None,
    method_extras: dict | None = None,
    confusions: list | None = None,
    related: list | None = None,
    plant_to_confirm: list | None = None,
) -> dict:
    d: dict[str, Any] = {
        "id": kid,
        "term": term,
        "type": typ,
        "one_line": one_line,
        "purpose_in_plant": purpose,
        "where_in_plant": where,
        "sources": sources,
        "confidence": confidence,
        "plant_to_confirm": plant_to_confirm if plant_to_confirm is not None else [],
    }
    if how is not None:
        d["how_it_works"] = how
    if operating is not None:
        d["operating_conditions"] = operating
    if failure is not None:
        d["failure_modes"] = failure
    if hazards is not None:
        d["hazards_to_people"] = hazards
    if safeguards is not None:
        d["usual_safeguards"] = safeguards
    if why_humans is not None:
        d["why_humans_work_on_it"] = why_humans
    if substance_extras is not None:
        d["substance_extras"] = substance_extras
    if standard_extras is not None:
        d["standard_extras"] = standard_extras
    if method_extras is not None:
        d["method_extras"] = method_extras
    if confusions is not None:
        d["common_confusions"] = confusions
    if related is not None:
        d["related"] = related
    return d


def gloss(kid: str, term: str, definition: str, source: dict, expansion: str | None = None) -> dict:
    g = {"id": kid, "term": term, "definition": definition, "source": source}
    if expansion is not None:
        g["expansion"] = expansion
    return g


def section_note(
    section: str,
    as_written: str,
    plain: str,
    topics: list[str],
    does_not_say: list[str],
    implies: list[str] | None = None,
) -> dict:
    d = {
        "section": section,
        "as_written": as_written,
        "plain_meaning": plain,
        "topics_used": topics,
        "does_not_say": does_not_say,
    }
    if implies:
        d["implies"] = implies
    return d


def partb_scaffold(hints: dict[str, str] | None = None) -> dict:
    """organisation_context with all values 'missing' and hint comments via YAML dump helper elsewhere."""
    hints = hints or {}
    # Values only — hints applied when dumping as text
    return {
        "organisation_context": {
            "identity": {
                "doc_ref": "missing",
                "title": "missing",
                "department": "missing",
                "issue_date": "missing",
                "current_revision": "missing",
                "is_current_version": "missing",
                "approver": "missing",
                "review_interval": "missing",
                "linked_procedures": [
                    {
                        "proc_id": "missing",
                        "title": "missing",
                        "acronym_expansions": ["missing"],
                        "file_ref": "missing",
                    }
                ],
            },
            "site": {
                "zones": [
                    {
                        "zone_name": "missing",
                        "units_inside": ["missing"],
                        "gas_systems_present": ["missing"],
                        "access_rules": "missing",
                    }
                ],
                "layout_refs": ["missing"],
                "equipment_tags": ["missing"],
            },
            "job": {
                "steps_in_order": ["missing"],
                "permit_process": "missing",
                "competent_authority": "missing",
                "team_and_duration": "missing",
                "stop_work_triggers": ["missing"],
            },
            "people": {
                "roles_at_risk": ["missing"],
                "training_required": ["missing"],
                "contractor_rules": "missing",
            },
            "substances_on_site": [
                {
                    "topic_id": "missing",
                    "local_name": "missing",
                    "actual_composition": "missing",
                    "msds_ref": "missing",
                    "where_found": ["missing"],
                }
            ],
            "controls": [
                {
                    "control_id": "missing",
                    "hazard_ref": "missing",
                    "text": "missing",
                    "type": "missing",
                    "owner": "missing",
                    "how_verified": "missing",
                    "frequency": "missing",
                    "equipment_or_ppe": ["missing"],
                    "parameters": [
                        {
                            "value": "missing",
                            "unit": "missing",
                            "basis": "missing",
                            "source": {
                                "url": "missing",
                                "publisher": "missing",
                                "date_read": "missing",
                            },
                        }
                    ],
                }
            ],
            "risk_method": {
                "likelihood_scale": [{"name": "missing", "definition": "missing"}],
                "severity_scale": [{"name": "missing", "definition": "missing"}],
                "matrix": "missing",
                "category_definitions": [{"name": "missing", "definition": "missing"}],
                "RAL_meaning": "missing",
                "acceptance_rule": "missing",
                "procedure_ref": "missing",
                "rated_by_and_date": "missing",
            },
            "incidents": {
                "summary": "missing",
                "blank_means": "missing",
                "causes_and_actions": ["missing"],
                "near_misses": ["missing"],
            },
            "emergency": {"arrangements": "missing", "contacts": ["missing"]},
            "legal_copies": [
                {
                    "instrument": "missing",
                    "version": "missing",
                    "clause_text_or_file": "missing",
                }
            ],
        }
    }


def dump_partb_with_hints(path: Path, partb: dict, hint_map: dict[str, str], mindmap: str, rows: list, fields_not: list) -> None:
    """Write partB.yaml with # hint comments like hira_1."""
    oc = partb["organisation_context"]

    def hint(path_key: str) -> str:
        h = hint_map.get(path_key)
        return f"  # hint: {h}" if h else ""

    lines = ["organisation_context:"]
    # identity
    lines.append("  identity:")
    for k in (
        "doc_ref",
        "title",
        "department",
        "issue_date",
        "current_revision",
        "is_current_version",
        "approver",
        "review_interval",
    ):
        h = hint_map.get(f"identity.{k}")
        suf = f"  # hint: {h}" if h else ""
        lines.append(f"    {k}: missing{suf}")
    lines.append("    linked_procedures:")
    lines.append("    - proc_id: missing")
    lines.append("      title: missing")
    lines.append("      acronym_expansions:")
    lines.append("      - missing")
    lines.append("      file_ref: missing")
    lines.append("  site:")
    hz = hint_map.get("site.zones", "HIRA scope zones")
    lines.append(f"    zones:  # hint: {hz}")
    lines.append("    - zone_name: missing")
    lines.append("      units_inside:")
    lines.append("      - missing")
    lines.append("      gas_systems_present:")
    lines.append("      - missing")
    lines.append("      access_rules: missing")
    lines.append("    layout_refs:")
    lines.append("    - missing")
    lines.append("    equipment_tags:")
    lines.append("    - missing")
    lines.append("  job:")
    js = hint_map.get("job.steps_in_order", "HIRA activity + controls")
    lines.append(f"    steps_in_order:  # hint: {js}")
    lines.append("    - missing")
    for k in ("permit_process", "competent_authority", "team_and_duration"):
        h = hint_map.get(f"job.{k}")
        suf = f"  # hint: {h}" if h else ""
        lines.append(f"    {k}: missing{suf}")
    sw = hint_map.get("job.stop_work_triggers", "stop conditions")
    lines.append(f"    stop_work_triggers:  # hint: {sw}")
    lines.append("    - missing")
    lines.append("  people:")
    pr = hint_map.get("people.roles_at_risk", "HIRA personnel")
    lines.append(f"    roles_at_risk:  # hint: {pr}")
    lines.append("    - missing")
    tr = hint_map.get("people.training_required", "training controls")
    lines.append(f"    training_required:  # hint: {tr}")
    lines.append("    - missing")
    h = hint_map.get("people.contractor_rules")
    suf = f"  # hint: {h}" if h else ""
    lines.append(f"    contractor_rules: missing{suf}")
    subh = hint_map.get("substances_on_site", "substances named in HIRA")
    lines.append(f"  substances_on_site:  # hint: {subh}")
    lines.append("  - topic_id: missing")
    lines.append("    local_name: missing")
    lines.append("    actual_composition: missing")
    lines.append("    msds_ref: missing")
    lines.append("    where_found:")
    lines.append("    - missing")
    ch = hint_map.get("controls", "HIRA existing controls")
    lines.append(f"  controls:  # hint: {ch}")
    lines.append("  - control_id: missing")
    lines.append("    hazard_ref: missing")
    lines.append("    text: missing")
    lines.append("    type: missing")
    lines.append("    owner: missing")
    lines.append("    how_verified: missing")
    lines.append("    frequency: missing")
    lines.append("    equipment_or_ppe:")
    lines.append("    - missing")
    lines.append("    parameters:")
    lines.append("    - value: missing")
    lines.append("      unit: missing")
    lines.append("      basis: missing")
    lines.append("      source:")
    lines.append("        url: missing")
    lines.append("        publisher: missing")
    lines.append("        date_read: missing")
    lines.append("  risk_method:")
    lines.append("    likelihood_scale:  # hint: HIRA risk ratings likelihood labels")
    lines.append("    - name: missing")
    lines.append("      definition: missing")
    lines.append("    severity_scale:  # hint: HIRA severity labels")
    lines.append("    - name: missing")
    lines.append("      definition: missing")
    lines.append("    matrix: missing  # hint: HIRA risk category / RAL")
    lines.append("    category_definitions:  # hint: HIRA risk categories")
    lines.append("    - name: missing")
    lines.append("      definition: missing")
    lines.append("    RAL_meaning: missing  # hint: HIRA RAL value")
    lines.append("    acceptance_rule: missing  # hint: HIRA risk control action plan")
    lines.append("    procedure_ref: missing  # hint: risk method procedure not cited")
    lines.append("    rated_by_and_date: missing  # hint: not stated in HIRA")
    lines.append("  incidents:")
    lines.append("    summary: missing  # hint: HIRA 4.0 blank incident counts")
    lines.append("    blank_means: missing  # hint: HIRA 4.0 blank fields")
    lines.append("    causes_and_actions:")
    lines.append("    - missing")
    lines.append("    near_misses:")
    lines.append("    - missing")
    lines.append("  emergency:")
    lines.append("    arrangements: missing  # hint: not stated in HIRA")
    lines.append("    contacts:")
    lines.append("    - missing")
    lh = hint_map.get("legal_copies", "HIRA legal / other requirements")
    lines.append(f"  legal_copies:  # hint: {lh}")
    lines.append("  - instrument: missing")
    lines.append("    version: missing")
    lines.append("    clause_text_or_file: missing")

    # hira_to_partB_map via yaml dump of remaining
    hmap = {
        "hira_to_partB_map": {
            "mindmap": mindmap,
            "rows": rows,
            "fields_not_informed_by_hira": fields_not,
        }
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n" + yaml.safe_dump(hmap, sort_keys=False, allow_unicode=True, width=100)
    path.write_text(text, encoding="utf-8")


def update_state(hira_id: str) -> None:
    state_path = WORK / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["last_updated"] = DATE
    state["hiras"][hira_id] = {
        "status": "done",
        "source": state["hiras"].get(hira_id, {}).get("source", "missing"),
        "stages_done": ["ingest", "partA_part1", "partA_part2", "partB", "validate"],
    }
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def append_run_log(line: str) -> None:
    log = WORK / "run_log.md"
    with log.open("a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def default_fields_not_informed() -> list[str]:
    return [
        "organisation_context.identity.current_revision",
        "organisation_context.identity.is_current_version",
        "organisation_context.identity.approver",
        "organisation_context.identity.review_interval",
        "organisation_context.identity.linked_procedures",
        "organisation_context.site.layout_refs",
        "organisation_context.site.equipment_tags",
        "organisation_context.job.team_and_duration",
        "organisation_context.people.training_required",
        "organisation_context.people.contractor_rules",
        "organisation_context.risk_method.likelihood_scale",
        "organisation_context.risk_method.severity_scale",
        "organisation_context.risk_method.matrix",
        "organisation_context.risk_method.category_definitions",
        "organisation_context.risk_method.RAL_meaning",
        "organisation_context.risk_method.procedure_ref",
        "organisation_context.risk_method.rated_by_and_date",
        "organisation_context.incidents.causes_and_actions",
        "organisation_context.incidents.near_misses",
        "organisation_context.emergency.arrangements",
        "organisation_context.emergency.contacts",
    ]


def ensure_topic_cache(slug: str, key_facts: list[str], sources: list[dict], term: str) -> dict:
    existing = cache_load(slug)
    if existing:
        return existing
    payload = {
        "term": term,
        "key_facts": key_facts,
        "sources": sources,
        "researched_on": DATE,
    }
    cache_save(slug, payload)
    return payload
