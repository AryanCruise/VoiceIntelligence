# -*- coding: utf-8 -*-
"""Engine: turn a HIRA pack spec into partA_part1 / partA_part2 / partB and validate."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from pack_common import (
    DATE,
    OUTPUT,
    READER,
    WORK,
    append_run_log,
    dump_yaml,
    load_extract,
    partb_with_hints,
    sn,
    update_state,
)
from topics_shared import make_gloss

ROOT = Path(__file__).resolve().parent.parent


def item(
    kid,
    term,
    typ,
    origin,
    why,
    depth,
    hints,
    *,
    found_in=None,
    needed_by=None,
    prerequisites=None,
    stop_reason=None,
):
    d = {
        "id": kid,
        "term": term,
        "type": typ,
        "origin": origin,
        "why_needed": why,
        "depth": depth,
        "search_hints": hints,
    }
    if origin == "in_hira":
        d["found_in"] = found_in or {"section": "1.0 Activity", "quote": term}
    if origin == "prerequisite":
        d["needed_by"] = needed_by or []
    if prerequisites:
        d["prerequisites"] = prerequisites
    if stop_reason:
        d["stop_reason"] = stop_reason
    return d


def build_pack(
    hira_id: str,
    *,
    knowledge_items: list[dict],
    topic_docs: list[dict],
    glossary: list[dict],
    reading_sections: list[dict],
    cross_checks: list[dict],
    employee_questions: list[dict],
    activity_hint: str,
    scope_hint: str,
    cache_hits: int,
    cache_new: int,
    deviations: list[str] | None = None,
) -> int:
    extract = load_extract(hira_id)
    ref = (extract.get("header") or {}).get("ref") or hira_id.upper().replace("_", "-")
    out = OUTPUT / hira_id
    out.mkdir(parents=True, exist_ok=True)

    part1 = {
        "knowledge_map": {
            "hira_ref": ref,
            "assumed_reader": READER,
            "max_depth": 3,
            "items": knowledge_items,
            "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
        },
        "topic_docs": topic_docs,
        "glossary": glossary,
    }
    dump_yaml(out / "partA_part1.yaml", part1)

    part2 = {
        "hira_ref": ref,
        "sections": reading_sections,
        "cross_checks": cross_checks,
        "employee_questions": employee_questions,
    }
    dump_yaml(out / "partA_part2.yaml", part2)

    (out / "partB.yaml").write_text(
        partb_with_hints(ref, activity_hint, scope_hint), encoding="utf-8"
    )

    # validate
    proc = subprocess.run(
        [sys.executable, "-I", str(WORK / "validate.py"), hira_id],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    if proc.returncode != 0:
        return proc.returncode

    update_state(hira_id)
    lines = [
        f"### {hira_id} context pack ({DATE})",
        f"- validate: exit {proc.returncode}",
        f"- knowledge_map items: {len(knowledge_items)}; topic_docs: {len(topic_docs)}; glossary: {len(glossary)}",
        f"- cache: hits={cache_hits}, new_research={cache_new}",
    ]
    if deviations:
        lines.append("- deviations:")
        for d in deviations:
            lines.append(f"  - {d}")
    append_run_log(lines)
    return 0


def default_employee_questions(extra: list[dict] | None = None) -> list[dict]:
    base = [
        {
            "id": "Q01",
            "question": "Confirm whether this HIRA revision is the live controlled version and who approved it.",
            "why_it_matters": "Without currency/approval, a reader cannot know if the controls are the ones currently enforced.",
            "fills_part_b_field": "organisation_context.identity.is_current_version",
            "priority": 1,
        },
        {
            "id": "Q02",
            "question": "Provide the plant likelihood scale, severity scale, risk matrix and meaning of RAL codes used in section 9.0.",
            "why_it_matters": "The HIRA states ratings but not the scale definitions; agents must not invent them (R7).",
            "fills_part_b_field": "organisation_context.risk_method.matrix",
            "priority": 1,
        },
        {
            "id": "Q03",
            "question": "What does a blank incident-history section mean (zero incidents vs not recorded)?",
            "why_it_matters": "Needed to interpret section 4.0 without guessing.",
            "fills_part_b_field": "organisation_context.incidents.blank_means",
            "priority": 2,
        },
        {
            "id": "Q04",
            "question": "List the exact zones/units and equipment tags where this activity applies.",
            "why_it_matters": "Scope text is often coarse; Part B needs concrete locations.",
            "fills_part_b_field": "organisation_context.site.zones",
            "priority": 2,
        },
        {
            "id": "Q05",
            "question": "Describe the permit/clearance process and who is the competent authority for this job.",
            "why_it_matters": "Controls mention permission but not the workflow or role holder.",
            "fills_part_b_field": "organisation_context.job.permit_process",
            "priority": 1,
        },
        {
            "id": "Q06",
            "question": "What emergency arrangements and contacts apply if someone is injured or exposed during this job?",
            "why_it_matters": "HIRA does not describe rescue/first-aid/evacuation steps.",
            "fills_part_b_field": "organisation_context.emergency.arrangements",
            "priority": 2,
        },
        {
            "id": "Q07",
            "question": "Provide controlled copies / version identifiers for every legal or guideline instrument cited.",
            "why_it_matters": "Part A can summarise public texts; the plant must confirm the controlled copy in force.",
            "fills_part_b_field": "organisation_context.legal_copies",
            "priority": 2,
        },
        {
            "id": "Q08",
            "question": "What training and contractor rules are mandatory before this work starts?",
            "why_it_matters": "Personnel at risk include contract workmen; competency rules are organisation-specific.",
            "fills_part_b_field": "organisation_context.people.training_required",
            "priority": 2,
        },
    ]
    if extra:
        base.extend(extra)
    return base


def common_glossary_ids(start: int, keys: list[str]) -> tuple[list[dict], list[dict], int]:
    """Return (items, glossary_entries, next_index)."""
    items = []
    gloss = []
    i = start
    for key in keys:
        kid = f"K{i:02d}"
        g = make_gloss(kid, key)
        term = g["term"]
        items.append(
            item(
                kid,
                term,
                "acronym" if key not in ("competent authority", "contract workmen") else "role",
                "in_hira",
                f"Appears in the HIRA as {term}.",
                "define",
                [f"{term} definition"],
                found_in={"section": "header / controls / ratings", "quote": term},
            )
        )
        gloss.append(g)
        i += 1
    return items, gloss, i
