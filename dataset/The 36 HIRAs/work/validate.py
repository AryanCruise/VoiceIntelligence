"""
Validate output/hira_N packs against pipeline rules.

Usage: python -I work/validate.py hira_1
Exit 0 = pass.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: pyyaml not installed")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
WORK = ROOT / "work"


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def err(msg: str, errors: list) -> None:
    errors.append(msg)
    print(f"  FAIL: {msg}")


def collect_paths(obj, prefix="") -> set[str]:
    paths = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            paths.add(p)
            paths |= collect_paths(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            p = f"{prefix}[{i}]"
            paths.add(p)
            paths |= collect_paths(v, p)
    return paths


def field_exists_and_not_missing(topic_doc: dict, field: str) -> bool:
    """Resolve dotted field against a topic_doc / glossary entry."""
    if field not in topic_doc:
        # allow nested via first segment
        parts = field.split(".")
        cur = topic_doc
        for part in parts:
            if not isinstance(cur, dict) or part not in cur:
                return False
            cur = cur[part]
        return cur != "missing" and cur is not None
    val = topic_doc[field]
    return val != "missing" and val is not None


def check_number_facts(obj, path: str, errors: list) -> None:
    if isinstance(obj, dict):
        # detect number_fact-shaped dict
        if {"value", "unit", "basis", "source"} <= set(obj.keys()):
            src = obj.get("source")
            if not src or src == "missing":
                err(f"number_fact at {path} missing source", errors)
            elif isinstance(src, dict):
                for k in ("url", "publisher", "date_read"):
                    if not src.get(k):
                        err(f"number_fact at {path} source missing {k}", errors)
        for k, v in obj.items():
            check_number_facts(v, f"{path}.{k}", errors)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_number_facts(v, f"{path}[{i}]", errors)


def validate_hira(hira_id: str) -> int:
    print(f"=== Validating {hira_id} ===")
    errors: list[str] = []
    out = OUTPUT / hira_id
    p1_path = out / "partA_part1.yaml"
    p2_path = out / "partA_part2.yaml"
    pb_path = out / "partB.yaml"
    for p in (p1_path, p2_path, pb_path):
        if not p.exists():
            err(f"Missing file: {p}", errors)
    if errors:
        return 1

    try:
        part1 = load_yaml(p1_path)
        part2 = load_yaml(p2_path)
        partb = load_yaml(pb_path)
    except Exception as e:
        err(f"YAML parse error: {e}", errors)
        return 1

    # ---- part1 ----
    print("--- partA_part1 ---")
    for key in ("knowledge_map", "topic_docs", "glossary"):
        if key not in part1:
            err(f"partA_part1 missing top-level key: {key}", errors)

    km = part1.get("knowledge_map") or {}
    for field in ("hira_ref", "assumed_reader", "max_depth", "items", "completeness_check"):
        if field not in km:
            err(f"knowledge_map missing {field}", errors)

    items = km.get("items") or []
    k_ids = {}
    depth_of = {}
    for item in items:
        kid = item.get("id", "")
        if not re.match(r"^K\d+$", kid):
            err(f"Invalid K-id: {kid!r}", errors)
        if kid in k_ids:
            err(f"Duplicate K-id: {kid}", errors)
        k_ids[kid] = item
        depth_of[kid] = item.get("depth")
        for field in ("term", "type", "origin", "why_needed", "depth", "search_hints"):
            if field not in item:
                err(f"{kid}: missing {field}", errors)
        if item.get("origin") == "in_hira" and "found_in" not in item:
            err(f"{kid}: origin=in_hira but found_in missing", errors)
        if item.get("origin") == "prerequisite" and not item.get("needed_by"):
            err(f"{kid}: origin=prerequisite but needed_by empty", errors)

    uncovered = (km.get("completeness_check") or {}).get("uncovered_terms")
    if uncovered is None:
        err("completeness_check.uncovered_terms missing", errors)
    elif uncovered:
        err(f"uncovered_terms not empty: {uncovered}", errors)
    else:
        print(f"  OK: uncovered_terms empty ({len(k_ids)} items)")

    topic_docs = {td.get("id"): td for td in (part1.get("topic_docs") or [])}
    glossary = {g.get("id"): g for g in (part1.get("glossary") or [])}

    for kid, item in k_ids.items():
        depth = item.get("depth")
        if depth in ("explain", "detail"):
            if kid not in topic_docs:
                err(f"{kid} depth={depth} but no topic_doc", errors)
            else:
                td = topic_docs[kid]
                for field in (
                    "term",
                    "type",
                    "one_line",
                    "purpose_in_plant",
                    "where_in_plant",
                    "sources",
                    "confidence",
                    "plant_to_confirm",
                ):
                    if field not in td:
                        err(f"topic_doc {kid}: missing {field}", errors)
                if not td.get("sources"):
                    err(f"topic_doc {kid}: sources empty", errors)
                check_number_facts(td, f"topic_doc.{kid}", errors)
        elif depth == "define":
            if kid not in glossary:
                err(f"{kid} depth=define but no glossary_entry", errors)
            else:
                g = glossary[kid]
                for field in ("term", "definition", "source"):
                    if field not in g:
                        err(f"glossary {kid}: missing {field}", errors)

    # ---- part2 ----
    print("--- partA_part2 ---")
    # Allow either bare hira_reading_guide fields at top level OR wrapped
    guide = part2.get("hira_reading_guide") if isinstance(part2.get("hira_reading_guide"), dict) else part2
    if "hira_ref" not in guide:
        err("partA_part2 missing hira_ref", errors)
    sections = guide.get("sections") or []
    if not sections:
        err("partA_part2 sections empty", errors)

    section_names = [s.get("section", "") for s in sections]
    if not any(re.search(r"overview", n, re.I) for n in section_names):
        err("Missing Overview section_note", errors)
    if not any(re.search(r"overall\s+analysis", n, re.I) for n in section_names):
        err("Missing Overall analysis section_note", errors)

    extracted = WORK / hira_id / "hira_extracted.json"
    expected_sections = []
    hazard_controls = []
    if extracted.exists():
        import json

        data = json.loads(extracted.read_text(encoding="utf-8"))
        for key, sec in (data.get("sections") or {}).items():
            expected_sections.append(sec.get("section", key))
        for h in data.get("hazard_identification") or []:
            hazard_controls.append(("hazard", h["hazard_no"]))
        for c in data.get("existing_controls") or []:
            hno = c.get("hazard_no") or c.get("applies_to")
            for i, _ in enumerate(c.get("controls") or [], 1):
                hazard_controls.append(("control", f"{hno}.{i}"))

    for s in sections:
        for field in ("section", "as_written", "plain_meaning", "topics_used", "does_not_say"):
            if field not in s:
                err(f"section_note missing {field}: {s.get('section')}", errors)
        for ref in s.get("topics_used") or []:
            m = re.match(r"^(K\d+)(?:\.(.+))?$", str(ref))
            if not m:
                err(f"Bad topics_used ref: {ref}", errors)
                continue
            kid, field = m.group(1), m.group(2)
            if kid not in k_ids:
                err(f"topics_used unknown K-id: {ref}", errors)
                continue
            if field:
                td = topic_docs.get(kid) or glossary.get(kid)
                if not td:
                    err(f"topics_used {ref}: no topic_doc/glossary for {kid}", errors)
                elif not field_exists_and_not_missing(td, field):
                    err(f"topics_used {ref}: field missing or 'missing'", errors)
        for imp in s.get("implies") or []:
            if not str(imp).startswith("[inference from"):
                err(f"implies must start with [inference from ...]: {imp!r}", errors)
            refs = re.findall(r"(K\d+)(?:\.(\w+))?", str(imp))
            for kid, field in refs:
                if kid not in k_ids:
                    err(f"implies unknown K-id {kid}", errors)
                elif field:
                    td = topic_docs.get(kid) or glossary.get(kid)
                    if td and not field_exists_and_not_missing(td, field):
                        err(f"implies field {kid}.{field} missing or 'missing'", errors)

    for cc in guide.get("cross_checks") or []:
        for field in ("claim", "check", "result"):
            if field not in cc:
                err(f"cross_check missing {field}", errors)
        if cc.get("result") not in ("consistent", "questionable", "cannot_tell"):
            err(f"bad cross_check result: {cc.get('result')!r}", errors)

    # ---- partB ----
    print("--- partB ---")
    if "organisation_context" not in partb:
        err("partB missing organisation_context", errors)
    if "hira_to_partB_map" not in partb:
        err("partB missing hira_to_partB_map", errors)

    def only_missing(obj, path="organisation_context"):
        if isinstance(obj, dict):
            for k, v in obj.items():
                only_missing(v, f"{path}.{k}")
        elif isinstance(obj, list):
            # lists may be empty or list of missing-scaffolds
            for i, v in enumerate(obj):
                only_missing(v, f"{path}[{i}]")
        else:
            if obj not in ("missing", None, True, False) and not (
                isinstance(obj, str) and obj == "missing"
            ):
                # booleans in schema exist but must be missing as string per task
                if obj is True or obj is False:
                    err(f"{path} is boolean {obj}; must be string 'missing'", errors)
                elif obj != "missing":
                    err(f"{path} value is not 'missing': {obj!r}", errors)

    if "organisation_context" in partb:
        only_missing(partb["organisation_context"])

    partb_paths = collect_paths(partb.get("organisation_context") or {}, "organisation_context")
    # also allow list item field templates
    for eq in guide.get("employee_questions") or []:
        for field in ("id", "question", "why_it_matters", "fills_part_b_field", "priority"):
            if field not in eq:
                err(f"employee_question missing {field}", errors)
        path = eq.get("fills_part_b_field", "")
        # path may be organisation_context.risk_method.matrix or list-ish
        base = path.split("[")[0]
        # accept if any collected path starts with or equals
        ok = path in partb_paths or any(p.startswith(base) for p in partb_paths)
        # also accept conceptual list paths like organisation_context.controls
        if not ok:
            # walk dict keys
            parts = path.split(".")
            cur = partb
            good = True
            for part in parts:
                part = part.split("[")[0]
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    good = False
                    break
            if not good:
                err(f"employee_question path not in partB: {path}", errors)
        if eq.get("priority") not in (1, 2, 3, "1", "2", "3"):
            err(f"bad priority: {eq.get('priority')!r}", errors)

    hmap = partb.get("hira_to_partB_map") or {}
    for field in ("mindmap", "rows", "fields_not_informed_by_hira"):
        if field not in hmap:
            err(f"hira_to_partB_map missing {field}", errors)

    print(f"--- Result: {len(errors)} failure(s) ---")
    return 1 if errors else 0


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python -I work/validate.py hira_N")
        return 2
    return validate_hira(sys.argv[1])


if __name__ == "__main__":
    raise SystemExit(main())
