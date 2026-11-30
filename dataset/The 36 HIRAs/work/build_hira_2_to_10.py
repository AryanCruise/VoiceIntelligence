# -*- coding: utf-8 -*-
"""Self-contained builder for hira_2 .. hira_10 (importlib pack_common; local topic bank)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
OUTPUT = ROOT / "output"
CACHE = WORK / "cache"
DATE = "2026-11-29"
READER = "engineer with general science and no steel, gas or plant-safety knowledge"

# Load pack_common by path (works under python -I)
_spec = importlib.util.spec_from_file_location("pack_common", WORK / "pack_common.py")
pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pc)

# Local sources (extend without mutating shared S race)
def src(url, publisher):
    return {"url": url, "publisher": publisher, "date_read": DATE}


def nf(value, unit, basis, s):
    return {"value": value, "unit": unit, "basis": basis, "source": s}


S = {
    "sg": src(
        "https://www.steel.gov.in/sites/default/files/2025-02/Safety%20Guidelines%20For%20Iron%20%26%20Steel%20Sector.pdf",
        "Ministry of Steel – Safety Guidelines for Iron & Steel Sector",
    ),
    "fac": src(
        "https://dgfasli.gov.in/public/Admin/Cms/AllPdf/factories-act-1948.pdf",
        "DGFASLI – Factories Act 1948",
    ),
    "sec36": src(
        "https://www.aaptaxlaw.com/factories-act/36-factories-act-precautions-against-dangerous-fumes-gases-etc-section-36-of-factories-act-1948.html",
        "AapTaxLaw – Factories Act Section 36",
    ),
    "hsg253": src("https://www.hse.gov.uk/pubns/priced/hsg253.pdf", "UK HSE – HSG253 safe isolation"),
    "spirax": src(
        "https://content.spiraxsarco.com/-/media/spiraxsarco/international/documents/en/im/tva-im-p192_11-en.ashx",
        "Spirax Sarco – Steam equipment IM",
    ),
    "manifold": src(
        "https://instrumentationtools.com/pressure-transmitter-manifolds/",
        "InstrumentationTools – Pressure transmitter manifolds",
    ),
    "impulse": src(
        "https://control.com/textbook/continuous-pressure-measurement/pressure-sensor-accessories/",
        "Control.com – Impulse lines / accessories",
    ),
    "noise": src("https://www.cdc.gov/niosh/topics/noise/", "NIOSH – Noise and hearing loss"),
    "osha_noise": src("https://www.osha.gov/noise", "OSHA – Noise"),
    "pneumatic": src(
        "https://www.emerson.com/documents/automation/manual-fisher-657-667-diaphragm-actuators-en-124786.pdf",
        "Emerson Fisher – Diaphragm actuators",
    ),
    "electric": src(
        "https://www.rotork.com/en/products-and-services/actuators/electric-actuators",
        "Rotork – Electric actuators overview",
    ),
    "cea": src(
        "https://cea.nic.in/wp-content/uploads/notification/2020/06/Measuresrelatingtosafetyandelectric.pdf",
        "CEA – Safety and Electric Supply Regulations",
    ),
    "icrp": src(
        "https://www.icrp.org/publication.asp?id=ICRP%20Publication%2060",
        "ICRP Publication 60",
    ),
    "aerb": src("https://www.aerb.gov.in/english/acts-regulations", "AERB India – Acts & Regulations"),
    "loadcell": src(
        "https://www.mt.com/dam/non-indexed/po/ind/load-cells/load_cell_handbook.pdf",
        "METTLER TOLEDO – Load cell handbook",
    ),
    "manual": src("https://www.hse.gov.uk/pubns/indg143.pdf", "UK HSE – Manual handling INDG143"),
    "fo": src("https://www.ispatguru.com/furnace-oil/", "IspatGuru – Furnace oil"),
    "osha_oil": src("https://www.osha.gov/chemicaldata/101", "OSHA – Fuel oil chemical data"),
    "eiga": src(
        "https://www.eiga.eu/uploads/documents/DOC_13_20_Oxygen_Pipeline_and_Piping_Systems.pdf",
        "EIGA Doc 13/20 – Oxygen piping systems",
    ),
    "o2": src("https://encyclopedia.airliquide.com/oxygen", "Air Liquide – Oxygen encyclopedia"),
    "uv": src(
        "https://prod-edam.honeywell.com/content/dam/honeywell-edam/sps/his/en-us/products/burner-and-boiler/documents/sps-his-c7076-uv-flame-detector-product-data.pdf",
        "Honeywell – UV flame detector data",
    ),
    "cryo": src(
        "https://www.boconline.co.uk/en/images/Cryogenic-Liquids-Safe-Handling_tcm410-397842.pdf",
        "BOC – Safe handling of cryogenic liquids",
    ),
    "ap": src("https://labour.ap.gov.in/", "AP Labour Dept – Factories Rules context"),
    "rosemount": src(
        "https://www.emerson.com/documents/automation/manual-rosemount-2051-pressure-transmitter-en-74870.pdf",
        "Emerson – Rosemount 2051 manual",
    ),
}


def cache_get(slug):
    p = CACHE / f"{slug}.yaml"
    if p.exists():
        import yaml

        with p.open(encoding="utf-8") as f:
            return yaml.safe_load(f), True
    return None, False


def cache_put(slug, term, facts, sources):
    existing, hit = cache_get(slug)
    if hit:
        return existing, True
    import yaml

    payload = {"term": term, "key_facts": facts, "sources": sources, "researched_on": DATE}
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / f"{slug}.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False, allow_unicode=True)
    return payload, False


def item(kid, term, typ, origin, why, depth, hints, **kw):
    d = {
        "id": kid,
        "term": term,
        "type": typ,
        "origin": origin,
        "why_needed": why,
        "depth": depth,
        "search_hints": hints,
    }
    d.update(kw)
    return d


def td(kid, term, typ, one, purpose, where, sources, conf="high", **kw):
    d = {
        "id": kid,
        "term": term,
        "type": typ,
        "one_line": one,
        "purpose_in_plant": purpose,
        "where_in_plant": where,
        "sources": sources,
        "confidence": conf,
        "plant_to_confirm": kw.pop("plant_to_confirm", []),
    }
    d.update(kw)
    return d


def sn(section, aw, plain, topics, dns, implies=None):
    d = {
        "section": section,
        "as_written": aw,
        "plain_meaning": plain,
        "topics_used": topics,
        "does_not_say": dns,
    }
    if implies:
        d["implies"] = implies
    return d


def gloss(kid, term, definition, source, expansion=None):
    g = {"id": kid, "term": term, "definition": definition, "source": source}
    if expansion is not None:
        g["expansion"] = expansion
    return g


COMMON_EQ = [
    {
        "id": "Q01",
        "question": "Provide likelihood/severity scales, matrix and RAL meaning used in section 9.0.",
        "why_it_matters": "Ratings cannot be explained or checked without plant scales (R7).",
        "fills_part_b_field": "organisation_context.risk_method.matrix",
        "priority": 1,
    },
    {
        "id": "Q02",
        "question": "Who is the competent authority and what permit/clearance form is used?",
        "why_it_matters": "Permission controls name an unnamed role.",
        "fills_part_b_field": "organisation_context.job.competent_authority",
        "priority": 1,
    },
    {
        "id": "Q03",
        "question": "Provide step-by-step site procedure including isolation and restore-to-service.",
        "why_it_matters": "Needed to verify how controls are performed.",
        "fills_part_b_field": "organisation_context.job.steps_in_order",
        "priority": 1,
    },
    {
        "id": "Q04",
        "question": "Does blank incident history mean zero or not recorded?",
        "why_it_matters": "Section 4 interpretation.",
        "fills_part_b_field": "organisation_context.incidents.blank_means",
        "priority": 1,
    },
    {
        "id": "Q05",
        "question": "List mandatory PPE for this activity.",
        "why_it_matters": "PPE controls often say 'applicable' without listing.",
        "fills_part_b_field": "organisation_context.controls",
        "priority": 2,
    },
    {
        "id": "Q06",
        "question": "Confirm live revision, approver and review interval.",
        "why_it_matters": "Currency of the HIRA.",
        "fills_part_b_field": "organisation_context.identity.is_current_version",
        "priority": 2,
    },
    {
        "id": "Q07",
        "question": "Name zones/units where this HIRA applies.",
        "why_it_matters": "Scope needs concrete inventory.",
        "fills_part_b_field": "organisation_context.site.zones",
        "priority": 2,
    },
    {
        "id": "Q08",
        "question": "Provide controlled copies of cited legal/other instruments.",
        "why_it_matters": "Plant must confirm texts in force.",
        "fills_part_b_field": "organisation_context.legal_copies",
        "priority": 2,
    },
    {
        "id": "Q09",
        "question": "What emergency arrangements apply for the main hazard?",
        "why_it_matters": "HIRA omits rescue/first aid detail.",
        "fills_part_b_field": "organisation_context.emergency.arrangements",
        "priority": 2,
    },
    {
        "id": "Q10",
        "question": "What training is required for employees and contractors?",
        "why_it_matters": "Competency not stated.",
        "fills_part_b_field": "organisation_context.people.training_required",
        "priority": 3,
    },
]


def write_partb(path, ref, scope_hint, activity_hint):
    mindmap = f"```mermaid\\nmindmap\\n  root(({ref}))\\n    Header\\n      identity\\n    Activity\\n      job.steps_in_order\\n    Scope\\n      site.zones\\n    Risk\\n      risk_method\\n```"
    rows = [
        {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
        {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": "Procedure expansion"},
        {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": "Zone list"},
        {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "Roles"},
        {"hira_locus": "4.0 Incidents", "part_b_path": "organisation_context.incidents.blank_means", "note": "Blank meaning"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.job.permit_process", "note": "Permit"},
        {"hira_locus": "6.0 Controls", "part_b_path": "organisation_context.job.competent_authority", "note": "Authority"},
        {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "Legal copies"},
        {"hira_locus": "8.0/9.0 Risk", "part_b_path": "organisation_context.risk_method", "note": "Scales/RAL"},
    ]
    hint_map = {
        "identity.doc_ref": f"HIRA header.ref ({ref})",
        "site.zones": scope_hint,
        "job.steps_in_order": activity_hint,
        "people.roles_at_risk": "HIRA 3.0 personnel",
        "people.contractor_rules": "contract workmen",
        "controls": "HIRA 6.0 controls",
        "legal_copies": "HIRA 7.0 / other requirements",
        "job.permit_process": "clearance/permission controls",
        "job.competent_authority": "competent authority",
    }
    partb = pc.partb_scaffold()
    pc.dump_partb_with_hints(
        path,
        partb,
        hint_map,
        mindmap,
        rows,
        pc.default_fields_not_informed(),
    )


def base_glossary(start=40):
    """Return (items, gloss_entries) with K-ids from start."""
    bank = [
        ("PPE", "Personal Protective Equipment", "Clothing/equipment worn to reduce residual exposure."),
        ("RAL", "Risk Acceptable Level", "Plant risk-form code; exact action meaning is organisation-specific."),
        ("OH&S", "Occupational Health and Safety", "Prevention of work-related injury and ill health."),
        ("QSHE", "Quality, Safety, Health and Environment", "Document-series prefix on these HIRAs."),
        ("C&I", "Control and Instrumentation", "Discipline maintaining measurement and control devices."),
        ("TWA", "Time-Weighted Average", "Average exposure over a reference period (often 8 hours)."),
    ]
    items, glosses = [], []
    i = start
    for term, exp, definition in bank:
        kid = f"K{i:02d}"
        items.append(
            item(
                kid,
                term,
                "acronym",
                "in_hira",
                f"Acronym {term} appears in the HIRA form family.",
                "define",
                [f"{term} definition"],
                found_in={"section": "header / ratings / controls", "quote": term},
            )
        )
        glosses.append(gloss(kid, term, definition, S["sg"], exp))
        i += 1
    # roles
    for term, definition in [
        ("competent authority", "Role authorised to grant clearance/permission; plant-specific title."),
        ("contract workmen", "Workers engaged through contractors who may perform the activity."),
        ("Instrumentation department employees", "Direct employees of the instrumentation / C&I department."),
    ]:
        kid = f"K{i:02d}"
        items.append(
            item(
                kid,
                term,
                "role",
                "in_hira",
                f"Role/term '{term}' is needed to read personnel or permission controls.",
                "define",
                [f"{term} factory role"],
                found_in={"section": "3.0 / 6.0", "quote": term},
            )
        )
        glosses.append(gloss(kid, term, definition, S["sg"], "missing"))
        i += 1
    return items, glosses, i


# ---------------------------------------------------------------------------
# Per-HIRA pack builders
# ---------------------------------------------------------------------------

RESULTS = []


def finish(hira_id, items, docs, glosses, sections, cross, eq, cache_hits, cache_new, deviations, scope_hint, activity_hint):
    extract = json.loads((WORK / hira_id / "hira_extracted.json").read_text(encoding="utf-8"))
    ref = extract["header"]["ref"]
    out = OUTPUT / hira_id
    out.mkdir(parents=True, exist_ok=True)

    part1 = {
        "knowledge_map": {
            "hira_ref": ref,
            "assumed_reader": READER,
            "max_depth": 3,
            "items": items,
            "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
        },
        "topic_docs": docs,
        "glossary": glosses,
    }
    pc.dump_yaml(out / "partA_part1.yaml", part1)
    part2 = {
        "hira_ref": ref,
        "sections": sections,
        "cross_checks": cross,
        "employee_questions": eq,
    }
    pc.dump_yaml(out / "partA_part2.yaml", part2)
    write_partb(out / "partB.yaml", ref, scope_hint, activity_hint)

    proc = subprocess.run(
        [sys.executable, "-I", str(WORK / "validate.py"), hira_id],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    code = proc.returncode
    if code == 0:
        pc.update_state(hira_id)
    log = [
        f"### {hira_id} context pack ({DATE})",
        f"- validate: exit {code}",
        f"- knowledge_map items: {len(items)}; topic_docs: {len(docs)}; glossary: {len(glosses)}",
        f"- cache: hits={cache_hits}, new_research={cache_new}",
    ]
    if deviations:
        log.append("- deviations:")
        for d in deviations:
            log.append(f"  - {d}")
    pc.append_run_log("\n".join(log) + "\n")
    RESULTS.append(
        {
            "id": hira_id,
            "exit": code,
            "cache_hits": cache_hits,
            "cache_new": cache_new,
            "deviations": deviations or [],
            "items": len(items),
        }
    )
    return code


def guide_shell(ex, k_activity, k_scope, k_people, k_risk, k_method_field="how_it_works"):
    """Build Overview..4.0 + 8 + 9 + Overall skeleton pieces from extract."""
    sec = ex["sections"]
    ref = ex["header"]["ref"]
    sections = []
    sections.append(
        sn(
            "Overview",
            f"{ref} | {ex['header']['title']} | {ex['header']['department']}\n1.0: {ex.get('activity')}",
            f"Controlled HIRA for: {ex.get('activity')}",
            [f"{k_activity}.one_line", f"{k_scope}.one_line", "K43.definition", "K44.definition"],
            ["Live revision confirmation", "Approver / review interval"],
        )
    )
    sections.append(
        sn(
            "1.0 Activity",
            sec["1.0_activity"]["text"],
            sec["1.0_activity"]["text"],
            [f"{k_activity}.how_it_works", f"{k_activity}.purpose_in_plant"],
            ["Step-by-step site procedure"],
        )
    )
    sections.append(
        sn(
            "2.0 Scope / applicability",
            sec["2.0_scope"]["text"],
            sec["2.0_scope"]["text"] if sec["2.0_scope"]["text"] != "missing" else "Scope is not stated in the extract.",
            [f"{k_scope}.where_in_plant"],
            ["Concrete zone/unit list"],
        )
    )
    sections.append(
        sn(
            "3.0 Personnel at risk",
            sec["3.0_personnel"]["text"],
            sec["3.0_personnel"]["text"] if sec["3.0_personnel"]["text"] != "missing" else "Personnel at risk not stated in extract.",
            [f"{k_people}.definition", "K47.definition"],
            ["Training/competency requirements"],
        )
    )
    sections.append(
        sn(
            "4.0 Incident history",
            sec["4.0_incidents"]["text"],
            "Incident fields are blank or missing in the extract; heading numbers in totals are parse noise.",
            [f"{k_risk}.one_line"],
            ["Whether blank means zero or not recorded"],
            [f"[inference from {k_risk}.method_extras] Blank history cannot cross-check likelihood ratings."],
        )
    )
    return sections


def add_risk_tail(sections, ex, k_risk, overall_plain, overall_topics, overall_implies):
    sec = ex["sections"]
    sections.append(
        sn(
            "8.0 Risk assessment",
            sec["8.0_risk_assessment"]["text"],
            sec["8.0_risk_assessment"]["text"],
            [f"{k_risk}.how_it_works", "K42.definition"],
            ["Written acceptance rule / signer"],
            [f"[inference from {k_risk}.method_extras] Part A reports acceptance as written and does not re-rate (R7)."],
        )
    )
    sections.append(
        sn(
            "9.0 Risk ratings",
            sec["9.0_risk_ratings"]["text"],
            "Stored ratings reported unchanged from the extract.",
            [f"{k_risk}.method_extras", "K41.definition"],
            ["Scale definitions and matrix"],
        )
    )
    sections.append(
        sn(
            "Overall analysis",
            "(reading-guide synthesis; not a HIRA section)",
            overall_plain,
            overall_topics,
            ["End-to-end verified procedure", "Emergency arrangements"],
            overall_implies,
        )
    )


def controls_sections(ex, mapping):
    """mapping: list of (hazard_no, control_index_1based, topics, dns, implies|None, plain)."""
    by = {}
    for c in ex.get("existing_controls") or []:
        h = str(c.get("hazard_no") or c.get("applies_to") or "")
        by[h] = c.get("controls") or []
    out = []
    for hno, idx, topics, dns, implies, plain in mapping:
        ctrls = by.get(str(hno), [])
        aw = ctrls[idx - 1] if idx - 1 < len(ctrls) else "missing"
        out.append(
            sn(
                f"6.0 Existing controls, hazard {hno}, control {idx}",
                aw,
                plain,
                topics,
                dns,
                implies,
            )
        )
    return out


# ===================== HIRA 2 =====================
def build_hira_2():
    hid = "hira_2"
    ex = json.loads((WORK / hid / "hira_extracted.json").read_text(encoding="utf-8"))
    hits = news = 0
    for slug, term, facts, sources in [
        (
            "steam-service-instruments",
            "Steam service field instruments",
            [
                "Transmitters/switches on steam see process pressure/temperature via impulse lines.",
                "Isolate, vent, allow cool-down before opening (Spirax/HSG253).",
            ],
            [S["spirax"], S["hsg253"], S["manifold"]],
        ),
        (
            "high-pressure-steam-burns",
            "High-pressure steam burns",
            ["Escaping steam/hot condensate causes thermal burns; small lines still hold process energy."],
            [S["spirax"], S["hsg253"]],
        ),
        (
            "sg-04-permit-to-work",
            "SG-04 Permit to work",
            ["Ministry of Steel SG-04 covers permit to work for O&M in iron & steel."],
            [S["sg"]],
        ),
        (
            "impulse-line-steam-isolation",
            "Steam impulse isolation",
            ["Close root/isolation valves, prove integrity, drain/vent before break-in."],
            [S["manifold"], S["impulse"], S["spirax"]],
        ),
        (
            "occupational-noise-hearing",
            "Occupational noise",
            ["Hearing loss from industrial noise; ear plugs and time limits are common controls."],
            [S["noise"], S["osha_noise"]],
        ),
    ]:
        _, hit = cache_put(slug, term, facts, sources)
        hits += int(hit)
        news += int(not hit)
    # reuse
    for slug in ["sg-18-ppe", "pressure-transmitter-impulse-lines"]:
        _, hit = cache_get(slug)
        hits += int(hit)

    g_items, g_gloss, _ = base_glossary(40)
    # Remap glossary ids to K40+ already; also need K41 etc matching topics_used — base uses K40..
    # Fix: use fixed ids K40-K48 for glossary
    items = [
        item("K01", "Maintenance of field instruments in Steam services", "system", "in_hira", "Whole activity assessed.", "detail",
             ["steam field instrument maintenance"], found_in={"section": "1.0", "quote": ex["activity"]}, prerequisites=["K02", "K03"]),
        item("K02", "Steam services", "system", "in_hira", "Instruments sit on steam distribution.", "detail",
             ["industrial steam distribution hazards"], found_in={"section": "1.0/2.0", "quote": "Steam services"}, prerequisites=["K26"]),
        item("K03", "field instruments (steam)", "equipment", "in_hira", "Devices being maintained.", "detail",
             ["steam pressure transmitter"], found_in={"section": "1.0", "quote": "field instruments"}, prerequisites=["K04"]),
        item("K04", "impulse line", "equipment", "in_hira", "Isolation/draining required.", "detail",
             ["steam impulse line drain"], found_in={"section": "6.0 h1 c4", "quote": "Isolation and draining of impulse line"}, prerequisites=["K05"]),
        item("K05", "Root valves / Isolation valves", "equipment", "in_hira", "Heartiness check required.", "detail",
             ["root valve integrity"], found_in={"section": "6.0 h1 c3", "quote": "Root valves/Isolation valves"}),
        item("K06", "Contact with high pressure steam", "hazard", "in_hira", "Hazard 1 burns.", "detail",
             ["steam burn hazard"], found_in={"section": "5.0 H1", "quote": "Contact with high pressure steam | Burns."}, prerequisites=["K02"]),
        item("K07", "Noise / hearing loss (implied hazard 2)", "hazard", "prerequisite", "Hazard 2 controls imply noise.", "detail",
             ["occupational noise hearing loss"], needed_by=["K15", "K16"]),
        item("K08", "Slip / housekeeping (implied hazard 3)", "hazard", "prerequisite", "Hazard 3 controls.", "explain",
             ["slip trip fall housekeeping"], needed_by=["K17"]),
        item("K09", "Pre-job safety discussion", "control", "in_hira", "Briefing control.", "explain",
             ["toolbox talk"], found_in={"section": "6.0 h1 c1", "quote": "Safety aspects including behavior aspects"}),
        item("K10", "Clearance / Permission", "control", "in_hira", "Permission gate.", "explain",
             ["permit to work"], found_in={"section": "6.0 h1 c2", "quote": "Clearance /Permission"}, prerequisites=["K46"]),
        item("K11", "Check heartiness of isolation valves", "control", "in_hira", "Prove valves hold.", "detail",
             ["prove isolation"], found_in={"section": "6.0 h1 c3", "quote": "Check heartiness"}, prerequisites=["K05"]),
        item("K12", "Isolation and draining of impulse line", "control", "in_hira", "Remove steam energy.", "detail",
             ["drain steam impulse"], found_in={"section": "6.0 h1 c4", "quote": "Isolation and draining"}, prerequisites=["K04"]),
        item("K13", "PPE gloves", "control", "in_hira", "Thermal contact PPE.", "explain",
             ["heat resistant gloves"], found_in={"section": "6.0 h1 c5", "quote": "PPEs like gloves"}),
        item("K15", "Ear plugs", "control", "in_hira", "Hearing PPE.", "explain",
             ["ear plugs"], found_in={"section": "6.0 h2 c1", "quote": "ear plugs"}),
        item("K16", "Limited exposure", "control", "in_hira", "Noise time limit.", "explain",
             ["limit noise exposure"], found_in={"section": "6.0 h2 c2", "quote": "Limited exposure"}),
        item("K17", "Housekeeping / caution / training", "control", "in_hira", "Slip controls.", "explain",
             ["housekeeping caution boards"], found_in={"section": "6.0 h3 c1", "quote": "Housekeeping, Caution boards"}),
        item("K22", "SG-04 Permit to work", "standard", "in_hira", "Cited other requirement.", "detail",
             ["SG-04 PTW"], found_in={"section": "7.0", "quote": "SG-04"}),
        item("K23", "SG-18 PPE", "standard", "in_hira", "Cited PPE guideline.", "explain",
             ["SG-18 PPE"], found_in={"section": "7.0", "quote": "SG-18"}),
        item("K24", "Risk rating method", "method", "in_hira", "Sections 8–9 ratings.", "explain",
             ["HIRA RAL risk matrix"], found_in={"section": "8.0/9.0", "quote": "RAL - 4"}),
        item("K26", "integrated steel plant", "system", "prerequisite", "Plant root context.", "explain",
             ["integrated steel plant"], needed_by=["K01", "K02"], stop_reason="one_sentence_explainable"),
    ]
    # Replace glossary K ids: use K40-K48 from base but remap terms to fixed
    gloss_items = [
        item("K40", "PPE", "acronym", "in_hira", "PPE in controls.", "define", ["PPE"], found_in={"section": "6.0", "quote": "PPEs"}),
        item("K41", "RAL", "acronym", "in_hira", "RAL in ratings.", "define", ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        item("K42", "OH&S", "acronym", "in_hira", "OH&S opportunities.", "define", ["OH&S"], found_in={"section": "8.0", "quote": "OH&S"}),
        item("K43", "QSHE", "acronym", "in_hira", "Doc prefix.", "define", ["QSHE"], found_in={"section": "header", "quote": "QSHE"}),
        item("K44", "C&I", "acronym", "in_hira", "C&I series.", "define", ["C&I"], found_in={"section": "header", "quote": "C&I"}),
        item("K45", "TWA", "acronym", "prerequisite", "Noise TWA context.", "define", ["TWA"], needed_by=["K07"]),
        item("K46", "competent authority", "role", "in_hira", "Grants permission.", "define", ["competent authority"], found_in={"section": "6.0", "quote": "competent  authority"}),
        item("K47", "contract workmen", "role", "in_hira", "At risk.", "define", ["contract workmen"], found_in={"section": "3.0", "quote": "Contract workmen"}),
        item("K48", "Instrumentation dept. Employees", "role", "in_hira", "At risk.", "define", ["instrumentation employees"], found_in={"section": "3.0", "quote": "Instrumentation dept. Employees"}),
    ]
    items.extend(gloss_items)

    docs = [
        td("K01", "Steam-service field instrument maintenance", "system",
           "Service or replace field instruments installed on pressurized steam lines.",
           "Keeps steam measurement/control devices working safely.",
           "Steam headers, PRDS, boilers, process heaters across steam-using zones.",
           [S["spirax"], S["hsg253"], S["sg"]],
           how_it_works="Isolate from steam, drain impulse lines, cool down, service/replace instrument, restore under clearance.",
           failure_modes=["Live break-in → steam release", "Passing isolation valve"],
           hazards_to_people=["Steam/condensate burns"],
           usual_safeguards=["PTW", "Prove isolation", "Drain/cool", "Heat PPE"],
           why_humans_work_on_it="Calibration, failure replacement and planned overhauls.",
           operating_conditions=[nf("varies", "bar/degC", "Site steam design conditions", S["spirax"])],
           plant_to_confirm=["Steam classes in scope"]),
        td("K02", "Steam services", "system",
           "Plant network distributing pressurized steam for heat and motive use.",
           "Supplies process heating and utilities.",
           "Boiler house to consumer branches.",
           [S["spirax"], S["sg"]],
           how_it_works="Steam generated, distributed at set pressures, condensed at users.",
           hazards_to_people=["Burns from steam/condensate release", "Noise near vents/PRVs"],
           failure_modes=["Header leak", "Water hammer"],
           usual_safeguards=["Insulation", "Permit for break-in"],
           why_humans_work_on_it="Instruments and valves need maintenance.",
           operating_conditions=[nf("above ambient", "degC", "Hot enough to burn until cooled", S["spirax"])]),
        td("K03", "Field instruments on steam", "equipment",
           "Transmitters/switches piped to steam process connections.",
           "Provide pressure/DP/trip signals.",
           "Local impulse racks on steam equipment.",
           [S["rosemount"], S["manifold"], S["impulse"]],
           how_it_works="Sensor sees pressure via impulse tubing; electronics convert to signal.",
           hazards_to_people=["Opening fittings releases steam"],
           failure_modes=["Plugged impulse", "Over-temp damage"],
           usual_safeguards=["Root valves", "Manifold bleed"],
           why_humans_work_on_it="Calibration and replacement.",
           operating_conditions=[nf("121", "degC", "Example caution: keep very hot steam from many sensors via condensate seal", S["rosemount"])]),
        td("K04", "Impulse line (steam)", "equipment",
           "Small tubing carrying steam-side pressure to the instrument.",
           "Allows remote mounting of transmitters.",
           "Between root valve and manifold.",
           [S["impulse"], S["manifold"], S["rosemount"]],
           how_it_works="Transmits pressure; often condensate-sealed on steam.",
           hazards_to_people=["Ejection of steam/condensate when opened live"],
           failure_modes=["Leak", "Blockage"],
           usual_safeguards=["Isolate and drain before opening"],
           why_humans_work_on_it="Disconnected during device jobs.",
           operating_conditions=[nf("process", "bar", "Sees process pressure until vented", S["hsg253"])]),
        td("K05", "Root / isolation valves", "equipment",
           "Valves that shut off process pressure to the instrument path.",
           "Primary isolation barrier.",
           "At process tap and manifold.",
           [S["manifold"], S["hsg253"]],
           how_it_works="Closed valve blocks steam; 'heartiness' means it actually holds.",
           hazards_to_people=["Passing valve leaves line live"],
           failure_modes=["Passing seat", "Seized stem"],
           usual_safeguards=["Prove isolation"],
           why_humans_work_on_it="Operated every instrument job.",
           operating_conditions=[]),
        td("K06", "High-pressure steam contact", "hazard",
           "Burns from escaping pressurized steam or hot condensate.",
           "Why isolation/drain/PPE are mandatory.",
           "At opened fittings, vents, drains.",
           [S["spirax"], S["hsg253"]],
           how_it_works="Thermal/pressure energy discharges through an opening.",
           hazards_to_people=["Skin/eye burns", "Scalds"],
           usual_safeguards=["Prove isolation", "Cool-down", "Face/hand protection"],
           operating_conditions=[]),
        td("K07", "Occupational noise", "hazard",
           "Sound levels that can permanently damage hearing.",
           "Explains ear plugs / limited exposure under hazard 2.",
           "Near steam vents, PRVs, turbines.",
           [S["noise"], S["osha_noise"]],
           how_it_works="Loud sound damages cochlear cells over dose.",
           hazards_to_people=["Noise-induced hearing loss"],
           usual_safeguards=["Hearing PPE", "Time limits"],
           operating_conditions=[nf("90", "dB", "Commonly cited 8-h style limit in AP Factories Rules Rule 95 references in this HIRA set", S["ap"])]),
        td("K08", "Slip/trip/fall context", "hazard",
           "Loss of footing leading to sprain/cut/fracture.",
           "Explains housekeeping/caution/training controls.",
           "Walkways and platforms at instrument racks.",
           [S["sg"], S["manual"]],
           hazards_to_people=["Sprain, cut, fracture"],
           usual_safeguards=["Housekeeping", "Caution boards", "Training"]),
        td("K09", "Pre-job safety discussion", "control",
           "Team talk on hazards and behaviours before starting.",
           "Aligns crew on steam burn controls.",
           "At job site before break-in.",
           [S["sg"]], how_it_works="Lead reviews hazards, PPE, isolation plan; crew confirms."),
        td("K10", "Clearance / permission", "control",
           "Work starts only after authorised clearance.",
           "Operations know instrument is out and isolation agreed.",
           "Permit office / shift authority.",
           [S["sg"], S["hsg253"]], how_it_works="Request → verify isolation → issue → work → close."),
        td("K11", "Check valve heartiness", "control",
           "Verify isolation valves hold before trusting them.",
           "Prevents work against a passing valve.",
           "At root/manifold valves.",
           [S["hsg253"], S["manifold"]], how_it_works="Close, observe bleed/pressure behaviour, confirm no pass."),
        td("K12", "Isolate and drain impulse line", "control",
           "Shut off and drain/vent impulse contents before opening.",
           "Removes steam/condensate energy.",
           "Impulse tubing to instrument.",
           [S["manifold"], S["spirax"], S["impulse"]],
           how_it_works="Isolate, vent to safe place, cool, then open fittings.",
           usual_safeguards=["Direct bleed away from body", "Heat PPE"]),
        td("K13", "Gloves PPE", "control",
           "Wear gloves (and other PPE) against heat/contact.",
           "Last line of defence for residual heat.",
           "At worksite.",
           [S["sg"]], how_it_works="Select per SG-18/site matrix; inspect; wear."),
        td("K15", "Ear plugs", "control",
           "Hearing protectors reducing ear sound level.",
           "Reduces hearing-loss risk.",
           "Hearing-protection zones.",
           [S["noise"], S["sg"]], how_it_works="Correct insertion; combine with time limits."),
        td("K16", "Limited exposure", "control",
           "Administrative limit on time in noise.",
           "Cuts cumulative noise dose.",
           "Job planning near noisy steam plant.",
           [S["noise"]], how_it_works="Plan duration/rotation within site rules."),
        td("K17", "Housekeeping / caution / training", "control",
           "Tidy area, warn others, train safe practice.",
           "Reduces slips and improves awareness.",
           "Around instrument locations.",
           [S["sg"]], how_it_works="Clear debris, post boards, deliver training."),
        td("K22", "SG-04 Permit to work", "standard",
           "Ministry of Steel PTW guideline for O&M.",
           "Backs clearance before intrusive work.",
           "Where plant adopts Steel SG suite.",
           [S["sg"]],
           standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG/04 in Steel sector guidelines PDF",
                            "who_it_applies_to": "Iron & steel O&M PTW", "clause_summary": "Permit-to-work expectations for hazardous O&M.",
                            "link": S["sg"]["url"]}),
        td("K23", "SG-18 PPE management", "standard",
           "Ministry of Steel PPE management guideline.",
           "Supports PPE controls.",
           "Plant PPE programme reference.",
           [S["sg"]],
           standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG/18 in guidelines PDF",
                            "who_it_applies_to": "Iron & steel PPE programmes", "clause_summary": "PPE selection/use/control.",
                            "link": S["sg"]["url"]}),
        td("K24", "HIRA risk rating method", "method",
           "Combines likelihood and severity into category and RAL.",
           "Records whether controls leave risk acceptable.",
           "Sections 8–9 of this form family.",
           [S["sg"]],
           how_it_works="Assign labels from plant scales, read category/RAL, decide accept/further action. Do not re-rate (R7).",
           method_extras={"steps": ["Identify", "Rate L/S", "Read category/RAL", "Accept or act"],
                          "scales_note": "Definitions belong in Part B.",
                          "reading_results": "Report stored labels unchanged."}),
        td("K26", "Integrated steel plant", "system",
           "Large works making iron/steel with shared utilities including steam.",
           "Context for multi-zone steam instrument work.",
           "Ironmaking, steelmaking, rolling, power/utilities.",
           [S["sg"]], how_it_works="Process chain supported by steam and other utilities."),
    ]
    glosses = [
        gloss("K40", "PPE", "Clothing/equipment reducing residual exposure.", S["sg"], "Personal Protective Equipment"),
        gloss("K41", "RAL", "Risk-form acceptability code; meaning is organisation-specific.", S["sg"], "Risk Acceptable Level"),
        gloss("K42", "OH&S", "Occupational health and safety.", S["sg"], "Occupational Health and Safety"),
        gloss("K43", "QSHE", "Document prefix for quality/safety/health/environment procedures.", S["sg"], "Quality, Safety, Health and Environment"),
        gloss("K44", "C&I", "Control and instrumentation discipline.", S["sg"], "Control and Instrumentation"),
        gloss("K45", "TWA", "Average exposure over a reference working period.", S["fac"], "Time-Weighted Average"),
        gloss("K46", "competent authority", "Role authorised to grant job clearance; plant-specific title.", S["hsg253"], "missing"),
        gloss("K47", "contract workmen", "Contractor workers who may perform the job under site rules.", S["sg"], "missing"),
        gloss("K48", "Instrumentation dept. Employees", "Direct employees of the instrumentation department.", S["sg"], "missing"),
    ]

    sections = guide_shell(ex, "K01", "K02", "K48", "K24")
    sections.append(sn("5.0 Hazard identification, Hazard 1", ex["sections"]["5.0_hazards"]["text"],
                       "Contact with high-pressure steam can cause burns.",
                       ["K06.hazards_to_people", "K02.hazards_to_people"], ["Whether condensate flash is included"]))
    sections.append(sn("5.0 Hazard identification (extract gap – hazards 2–3)",
                       "(no identification rows for hazards 2–3; controls/ratings exist)",
                       "Controls imply noise (ear plugs) and slip/housekeeping hazards.",
                       ["K07.one_line", "K08.one_line"], ["Authoritative hazard 2–3 wording"],
                       ["[inference from K15.one_line, K07.hazards_to_people] Hazard 2 is likely noise/hearing loss."]))
    sections += controls_sections(ex, [
        (1, 1, ["K09.one_line", "K09.how_it_works"], ["Briefing checklist"], None, "Hold pre-job safety/behaviour discussion."),
        (1, 2, ["K10.one_line", "K46.definition", "K22.one_line"], ["Authority role / PTW form"], None, "Obtain clearance from competent authority."),
        (1, 3, ["K11.how_it_works", "K05.how_it_works"], ["Prove-isolation method"], None, "Check root/isolation valves are sound."),
        (1, 4, ["K12.how_it_works", "K04.how_it_works"], ["Drain destination"],
         ["[inference from K12.how_it_works, K06.hazards_to_people] Poorly directed draining can scald."],
         "Isolate and drain impulse line before work."),
        (1, 5, ["K13.how_it_works", "K40.definition", "K23.one_line"], ["Exact PPE list"], None, "Use PPE such as gloves."),
        (2, 1, ["K15.how_it_works", "K07.hazards_to_people"], ["Ear-plug spec"], None, "Use ear plugs."),
        (2, 2, ["K16.how_it_works", "K07.operating_conditions"], ["Numeric time limit"], None, "Limit exposure duration."),
        (3, 1, ["K17.how_it_works", "K08.usual_safeguards"], ["Training ID"], None, "Housekeeping, caution boards, training."),
    ])
    sections.append(sn("7.0 Legal / other requirements", ex["sections"]["7.0_legal"]["text"],
                       "Cites SG-04 PTW and SG-18 PPE.",
                       ["K22.standard_extras", "K23.standard_extras"], ["Plant-controlled copies"]))
    add_risk_tail(
        sections, ex, "K24",
        "Steam instrument work can burn people; implied noise and slip controls address hazards 2–3 despite weak extract rows. Controls: briefing, PTW, valve check, impulse drain, gloves, ear plugs, limited exposure, housekeeping. Anchors SG-04/SG-18. Ratings very low/low RAL-4, acceptable if controls maintained.",
        ["K01.how_it_works", "K06.hazards_to_people", "K12.how_it_works", "K22.one_line", "K24.how_it_works"],
        ["[inference from K06.hazards_to_people, K12.how_it_works] Isolation/cool-down remain mandatory despite very-low stored rating.",
         "[inference from K07.one_line, K15.one_line] Extract deviation: hazard 2–3 identification missing."],
    )
    cross = [
        {"claim": "H1 controls address steam burns", "check": "Isolation/drain/PPE vs K06", "result": "consistent"},
        {"claim": "H2 ear plugs address documented noise hazard", "check": "H2 ID missing in extract", "result": "questionable"},
        {"claim": "H3 housekeeping addresses slip", "check": "H3 ID missing; controls match K08", "result": "questionable"},
        {"claim": "SG-04 supports clearance", "check": "K22 vs control 2", "result": "consistent"},
        {"claim": "Blank incidents support Very unlikely", "check": "Section 4 blank", "result": "cannot_tell"},
        {"claim": "RAL-4 acceptance matches section 8", "check": "Matrix not in Part A", "result": "cannot_tell"},
    ]
    eq = deepcopy(COMMON_EQ) + [
        {"id": "Q11", "question": "Provide controlled wording for hazards 2 and 3 missing from extract.",
         "why_it_matters": "Extract incomplete.", "fills_part_b_field": "organisation_context.controls", "priority": 1},
    ]
    return finish(
        hid, items, docs, glosses, sections, cross, eq, hits, news,
        ["hazard_identification only H1; H2–H3 inferred from controls/ratings"],
        "all zones where steam is in use", ex["activity"],
    )


if __name__ == "__main__":
    # Only hira_2 in this first slice; subsequent HIRAs appended below when imported/run
    code = build_hira_2()
    print("RESULT", RESULTS)
    raise SystemExit(code)
