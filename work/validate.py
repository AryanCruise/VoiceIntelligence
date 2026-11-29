"""
Validate stage1.yaml, stage2.yaml and stage3.yaml for a given HIRA.

Usage: python -I validate.py <hira_id>
  e.g.: python -I validate.py hira1

Exit code 0 = all checks passed. Non-zero = failures found.
"""
import sys
import os
import re
import json

try:
    import yaml
except ImportError:
    print("ERROR: pyyaml not installed. Run: pip install pyyaml")
    sys.exit(2)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def err(msg, errors):
    errors.append(msg)
    print(f"  FAIL: {msg}")


def warn(msg):
    print(f"  WARN: {msg}")


def check_stage1(data, errors):
    print("--- Stage 1 checks ---")
    required_top = ["hira_ref", "assumed_reader", "max_depth", "items", "completeness_check"]
    for field in required_top:
        if field not in data:
            err(f"Missing top-level field: {field}", errors)

    items = data.get("items", [])
    if not items:
        err("knowledge_map.items is empty", errors)
        return

    ids_seen = set()
    for item in items:
        kid = item.get("id", "")
        if not re.match(r"^K\d+$", kid):
            err(f"Invalid id: {kid!r}", errors)
        if kid in ids_seen:
            err(f"Duplicate id: {kid}", errors)
        ids_seen.add(kid)

        for field in ["term", "type", "origin", "why_needed", "depth", "search_hints"]:
            if field not in item:
                err(f"{kid}: missing required field: {field}", errors)

        depth = item.get("depth")
        if depth not in ("define", "explain", "detail"):
            err(f"{kid}: invalid depth: {depth!r}", errors)

        origin = item.get("origin")
        if origin == "in_hira" and "found_in" not in item:
            err(f"{kid}: origin=in_hira but found_in missing", errors)
        if origin == "prerequisite" and not item.get("needed_by"):
            err(f"{kid}: origin=prerequisite but needed_by missing or empty", errors)

    completeness = data.get("completeness_check", {})
    uncovered = completeness.get("uncovered_terms", None)
    if uncovered is None:
        err("completeness_check.uncovered_terms missing", errors)
    elif uncovered:
        err(f"completeness_check.uncovered_terms is not empty: {uncovered}", errors)
    else:
        print(f"  OK: uncovered_terms is empty ({len(ids_seen)} items total)")

    print(f"  OK: {len(ids_seen)} unique K-ids")
    return ids_seen


def check_stage2(data, k_ids, errors):
    print("--- Stage 2 checks ---")
    if not data:
        err("stage2.yaml is empty or could not be loaded", errors)
        return

    topic_docs = data.get("topic_docs", [])
    glossary = data.get("glossary", [])
    reading_guide = data.get("hira_reading_guide", {})

    # Collect ids covered
    stage2_ids = set()
    for td in topic_docs:
        kid = td.get("id", "")
        stage2_ids.add(kid)
        for field in ["term", "type", "one_line", "purpose_in_plant", "where_in_plant", "sources", "confidence", "plant_to_confirm"]:
            if field not in td:
                err(f"topic_doc {kid}: missing required field: {field}", errors)
        sources = td.get("sources", [])
        if not sources:
            err(f"topic_doc {kid}: no sources", errors)
        for s in sources:
            for sf in ["url", "publisher", "date_read"]:
                if sf not in s:
                    err(f"topic_doc {kid}: source missing {sf}", errors)

    for ge in glossary:
        kid = ge.get("id", "")
        stage2_ids.add(kid)
        for field in ["term", "definition", "source"]:
            if field not in ge:
                err(f"glossary {kid}: missing required field: {field}", errors)
        src = ge.get("source", {})
        if isinstance(src, dict):
            for sf in ["url", "publisher", "date_read"]:
                if sf not in src:
                    err(f"glossary {kid}: source missing {sf}", errors)

    # Every K-id must have a topic_doc or glossary_entry
    if k_ids:
        missing_ids = k_ids - stage2_ids
        if missing_ids:
            err(f"K-ids without topic_doc or glossary: {sorted(missing_ids)}", errors)
        else:
            print(f"  OK: all {len(k_ids)} K-ids covered in stage2")

    # Reading guide checks
    if not reading_guide:
        err("hira_reading_guide missing from stage2", errors)
    else:
        sections = reading_guide.get("sections", [])
        cross_checks = reading_guide.get("cross_checks", [])
        eq = reading_guide.get("employee_questions", [])
        if not sections:
            err("hira_reading_guide.sections is empty", errors)
        if not cross_checks:
            warn("hira_reading_guide.cross_checks is empty")
        if not eq:
            err("hira_reading_guide.employee_questions is empty", errors)
        for q in eq:
            for qf in ["id", "question", "why_it_matters", "fills_part_b_field", "priority"]:
                if qf not in q:
                    err(f"employee_question {q.get('id','?')}: missing {qf}", errors)
        print(f"  OK: {len(sections)} section notes, {len(cross_checks)} cross-checks, {len(eq)} employee questions")

    # Referenced K-ids in topics_used must exist
    if k_ids:
        sections = reading_guide.get("sections", []) if reading_guide else []
        for sn in sections:
            for ref_kid in sn.get("topics_used", []):
                if ref_kid not in k_ids:
                    err(f"section_note topics_used references unknown id: {ref_kid}", errors)


def check_stage3(data, errors):
    print("--- Stage 3 checks ---")
    if not data:
        err("stage3.yaml is empty or could not be loaded", errors)
        return

    org = data.get("organisation_context", {})
    if not org:
        err("organisation_context missing", errors)
        return

    # Every scalar value must be "missing" (agents must not fill Part B)
    non_missing = []

    # Field name keys whose values are HIRA-extracted anchors, not Part B fill-ins
    scaffold_keys = {
        "control_id", "hira_ref", "as_written", "substance_ref",
        "doc_ref", "title", "department", "issue_date", "ref",
        "procedure_ref",  # may hold HIRA-extracted value when cited in document
    }

    def scan(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                scan(v, path + "." + k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                scan(v, path + f"[{i}]")
        elif isinstance(node, str):
            # Determine leaf key name
            leaf_key = path.split(".")[-1].split("[")[0]
            # Allow structural/scaffolding fields
            if leaf_key in scaffold_keys:
                return
            # Allow enum values set by agent (control_type, etc.)
            if "control_type" in path:
                return
            if node != "missing":
                non_missing.append((path, node[:60]))

    scan(org, "organisation_context")
    # Remove false positives from rows that hold verbatim HIRA quotes in hira_to_partB_map
    map_data = data.get("hira_to_partB_map", {})
    if non_missing:
        # Filter out paths under hira_to_partB_map (those may have real text)
        real_issues = [(p, v) for p, v in non_missing if not p.startswith("hira_to_partB_map")]
        if real_issues:
            for p, v in real_issues[:10]:
                err(f"Part B field NOT 'missing': {p} = {v!r}", errors)
            if len(real_issues) > 10:
                err(f"...and {len(real_issues) - 10} more non-missing Part B fields", errors)
        else:
            print("  OK: all organisation_context scalars are 'missing'")
    else:
        print("  OK: all organisation_context scalars are 'missing'")

    # Check hira_to_partB_map exists
    if not map_data:
        err("hira_to_partB_map missing from stage3", errors)
    else:
        rows = map_data.get("rows", [])
        if not rows:
            err("hira_to_partB_map.rows is empty", errors)
        else:
            for row in rows:
                for rf in ["part_b_field", "hira_section", "gap", "priority"]:
                    if rf not in row:
                        err(f"hira_to_partB_map row missing field: {rf}", errors)
            print(f"  OK: hira_to_partB_map has {len(rows)} rows")

        fields_not_informed = map_data.get("fields_not_informed", [])
        print(f"  INFO: {len(fields_not_informed)} fields_not_informed")


def main():
    if len(sys.argv) < 2:
        print("Usage: python -I validate.py <hira_id>")
        sys.exit(1)
    hira_id = sys.argv[1]

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_dir = os.path.join(base_dir, "output", hira_id)

    stage1_path = os.path.join(output_dir, "stage1.yaml")
    stage2_path = os.path.join(output_dir, "stage2.yaml")
    stage3_path = os.path.join(output_dir, "stage3.yaml")

    for p in [stage1_path, stage2_path, stage3_path]:
        if not os.path.exists(p):
            print(f"ERROR: not found: {p}")
            sys.exit(2)

    errors = []
    print(f"\n=== Validating {hira_id} ===")

    s1 = load_yaml(stage1_path)
    k_ids = check_stage1(s1, errors)

    s2 = load_yaml(stage2_path)
    check_stage2(s2, k_ids, errors)

    s3 = load_yaml(stage3_path)
    check_stage3(s3, errors)

    print(f"\n=== Result: {len(errors)} error(s) ===")
    if errors:
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("All checks passed.")
        # Update state.json
        state_path = os.path.join(base_dir, "work", "state.json")
        if os.path.exists(state_path):
            with open(state_path, encoding="utf-8") as f:
                state = json.load(f)
            if hira_id in state:
                state[hira_id]["status"] = "done"
                state[hira_id]["stages_done"] = ["stage1", "stage2", "stage3"]
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
            print(f"Updated state.json: {hira_id} -> done")
        sys.exit(0)


if __name__ == "__main__":
    main()
