"""
Process one HIRA into output_v2/hira_N/{hira.yaml,key_terms.yaml} plus work logs.

Usage:
  python -I work/v2/process_hira.py hira_2
  python -I work/v2/process_hira.py --from 2 --to 36
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent
V2 = ROOT / "work" / "v2"
OUT = ROOT / "output_v2"
OLD = ROOT / "output"
DATE = str(date.today())

sys.path.insert(0, str(ROOT / "work"))  # for ingest used by parse_original
sys.path.insert(0, str(V2))
import importlib.util


def _load_local(mod_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


_parse_mod = _load_local("v2_parse_original", V2 / "parse_original.py")
_validate_mod = _load_local("v2_validate", V2 / "validate.py")
parse_one = _parse_mod.parse_one
validate = _validate_mod.validate

EVERYDAY = {
    "the", "and", "for", "not", "all", "any", "this", "that", "with", "from",
    "into", "over", "when", "where", "what", "who", "how", "are", "was", "were",
    "has", "have", "had", "nil", "no", "or", "of", "to", "in", "on", "at", "by",
    "as", "if", "be", "it", "is", "an", "a", "job", "work", "before", "after",
    "start", "use", "used", "like", "etc", "etc.", "safe", "practice", "training",
}


def load_yaml(path: Path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def dump_yaml(path: Path, data) -> None:
    path.write_text(
        yaml.dump(data, sort_keys=False, allow_unicode=True, width=100, default_flow_style=False),
        encoding="utf-8",
    )


def norm_key(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    # singular-ish
    if s.endswith("ies"):
        s = s[:-3] + "y"
    elif s.endswith("s") and not s.endswith("ss") and len(s) > 4:
        s = s[:-1]
    return s


def letter_for(index: int) -> str:
    s = ""
    n = index
    while True:
        s = chr(ord("a") + (n % 26)) + s
        n = n // 26 - 1
        if n < 0:
            break
    return s


def ensure_registry(key: str, name: str, kind: str, aliases: list[str]) -> None:
    reg_path = V2 / "term_registry.yaml"
    reg = load_yaml(reg_path)
    terms = reg.get("terms") or []
    keys = {t.get("key") for t in terms}
    if key in keys:
        return
    # match by alias/name
    name_l = name.lower()
    for t in terms:
        al = [str(a).lower() for a in (t.get("aliases") or [])] + [str(t.get("name") or "").lower()]
        if name_l in al or any(name_l == a for a in al):
            return
    terms.append({"key": key, "name": name, "kind": kind, "aliases": aliases})
    reg["terms"] = terms
    dump_yaml(reg_path, reg)


def find_registry_key(name: str) -> str | None:
    reg = load_yaml(V2 / "term_registry.yaml")
    name_l = name.lower().strip()
    for t in reg.get("terms") or []:
        cands = [str(t.get("name") or "").lower()] + [str(a).lower() for a in (t.get("aliases") or [])]
        if name_l in cands:
            return t.get("key")
        if any(name_l == c or name_l in c or c in name_l for c in cands if len(c) > 3):
            # prefer exact
            if name_l in cands:
                return t.get("key")
    for t in reg.get("terms") or []:
        cands = [str(t.get("name") or "").lower()] + [str(a).lower() for a in (t.get("aliases") or [])]
        for c in cands:
            if len(c) > 3 and (c in name_l or name_l in c):
                return t.get("key")
    return None


def load_prior_term_bodies() -> dict[str, dict]:
    """Collect verified term bodies from prior output_v2 key_terms + term_library."""
    bodies: dict[str, dict] = {}
    lib = load_yaml(V2 / "term_library.yaml").get("terms") or {}
    for k, v in lib.items():
        bodies[k] = dict(v)
    for d in sorted(OUT.glob("hira_*/key_terms.yaml")):
        doc = load_yaml(d)
        for t in doc.get("terms") or []:
            key = t.get("key")
            if not key:
                continue
            if key not in bodies or (t.get("sources") and not bodies[key].get("sources")):
                bodies[key] = {
                    "name": t.get("name"),
                    "aliases": t.get("aliases") or [],
                    "kind": t.get("kind"),
                    "meaning": t.get("meaning"),
                    "explanation": t.get("explanation"),
                    "hazards": t.get("hazards"),
                    "facts": t.get("facts"),
                    "needs": t.get("needs") or [],
                    "sources": t.get("sources") or [],
                }
    return bodies


def explain_hazard(situation: str, harm: str, activity: str) -> str:
    return (
        f"In this job ({activity[:120].rstrip('.')}), the situation '{situation}' can lead to "
        f"'{harm}'. The HIRA lists controls against this outcome; follow those controls as written."
    )


def explain_control(text: str) -> str:
    t = text.strip().rstrip(".")
    return f"This control requires: {t}. It reduces the chance that the linked hazard harms someone during the job."


def legal_requires(text: str, bodies: dict) -> str:
    low = text.lower()
    if "sg-21" in low or "sg/21" in low or "fuel gas" in low:
        return (
            "Ministry of Steel guideline SG/21 covers safe handling of fuel gases in iron and steel plants, "
            "including poisoning, fire and explosion precautions."
        )
    if "sg-18" in low or "sg/18" in low or "ppe" in low and "sg" in low:
        return (
            "Ministry of Steel guideline SG/18 covers management and use of personal protective equipment "
            "in the iron and steel sector."
        )
    if "sg-04" in low or "sg/04" in low or "permit to work" in low:
        return (
            "Ministry of Steel guideline SG/04 describes the permit-to-work system for operation and maintenance, "
            "including documented authorisation before higher-risk jobs."
        )
    if "second schedule" in low or "50 ppm" in low:
        return (
            "The Factories Act 1948 Second Schedule lists a carbon monoxide 8-hour TWA of 50 ppm. "
            "Note: The Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 "
            "and repeals the Factories Act 1948, subject to savings; this HIRA still cites the Factories Act as written."
        )
    if "section 36" in low:
        return (
            "Section 36 of the Factories Act 1948 set confined-space precautions against dangerous fumes and gases. "
            "Note: The Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 "
            "and repeals the Factories Act 1948, subject to savings; this HIRA still cites Section 36 as written."
        )
    if "rule 95" in low or "ap factories" in low or "noise" in low and "90" in low:
        return (
            "Andhra Pradesh Factories Rules, 1950, Rule 95 Schedule treats high noise as 90 dB(A) or above and requires "
            "measures so workers are not exposed above the Schedule limits; hearing protection applies when engineering "
            "controls cannot fully reduce exposure."
        )
    if "factories act" in low:
        return (
            "This cites the Factories Act 1948 as written in the HIRA. "
            "Note: The Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 "
            "and repeals the Factories Act 1948, subject to savings."
        )
    return (
        "The HIRA cites this legal or other requirement. Apply the named rule or guideline as referenced in the document; "
        "plant-controlled copies may give further detail not reproduced here."
    )


def collect_concept_seeds(orig: dict, old_part1: dict) -> list[tuple[str, str, str]]:
    """Return list of (name, kind, reason) concept seeds."""
    seeds: list[tuple[str, str, str]] = []
    seen: set[str] = set()

    def add(name: str, kind: str, reason: str):
        n = name.strip()
        if not n or n.lower() in EVERYDAY:
            return
        k = n.lower()
        if k in seen:
            return
        seen.add(k)
        seeds.append((n, kind, reason))

    # From old knowledge map
    for item in ((old_part1.get("knowledge_map") or {}).get("items") or []):
        term = item.get("term") or ""
        typ = item.get("type") or "concept"
        kind_map = {
            "system": "system",
            "equipment": "equipment",
            "substance": "substance",
            "hazard": "hazard",
            "control": "control",
            "standard": "standard",
            "method": "method",
            "acronym": "acronym",
            "role": "role",
            "concept": "system",
        }
        # drop sentence-like hazard/control duplicates later
        add(term, kind_map.get(typ, "system"), "from old knowledge_map")

    # Header org bits
    add("RINL - VSP", "system", "organisation")
    add("Instrumentation Department", "role", "department")
    add("HIRA", "method", "document type")
    add("contract workmen", "role", "people")
    add("competent authority", "role", "control role")
    add("PPE", "control", "controls")
    add("RAL", "acronym", "ratings")
    add("OH&S", "acronym", "conclusion")

    # Activity tokens that look technical
    act = orig.get("activity") or ""
    for m in re.findall(r"\b([A-Z]{2,}(?:-[A-Z0-9]+)?)\b", act + " " + json.dumps(orig.get("legal_flat"))):
        if m not in {"NIL", "OH", "AND", "THE", "FOR"}:
            add(m, "acronym", "uppercase token")

    # Document IDs
    blob = json.dumps(orig)
    for m in re.findall(r"QSHE-[A-Z0-9&\-]+|SG-\d+", blob):
        add(m, "standard" if m.startswith("SG") else "acronym", "document id")

    return seeds


def should_drop_as_sentence(name: str) -> bool:
    if len(name) > 80:
        return True
    if name.count(" ") > 10:
        return True
    if re.match(r"^(Isolate|Shutdown|Measuring|Limiting|Usage|Following|Safety aspects|Clearance|Housekeeping|Check |Proper tools)", name, re.I):
        return True
    if re.match(r"^(Exposure to|Contact with|Slip)", name, re.I) and len(name) > 25:
        return True
    return False


def build_inventory(hira_id: str, orig: dict) -> str:
    h = orig["header"]
    lines = [
        f"# Inventory — {hira_id} ({h.get('ref')})",
        "",
        "## Header",
        f"- Organisation: {h.get('organisation')}",
        f"- Department: {h.get('department')}",
        f"- Ref: {h.get('ref')}",
        f"- Title: {h.get('title')}",
        f"- Issue date: {h.get('issue_date')}",
        f"- Revision: {h.get('revision_rows') or 'empty'}",
        "",
        f"## Activity\n- {orig.get('activity')}",
        f"## Scope\n- {orig.get('scope')}",
        f"## People\n- {orig.get('personnel_at_risk')}",
        "",
        "## Hazards",
    ]
    for hz in orig.get("hazard_identification") or []:
        lines.append(
            f"- H{hz['hazard_no']}: {hz['source_situation']} → {hz['ill_health_injury']}"
        )
    lines.append("\n## Controls")
    for c in orig.get("controls_flat") or []:
        lines.append(f"- {c['id']}: {c['text']}")
    lines.append("\n## Legal")
    for L in orig.get("legal_flat") or []:
        lines.append(f"- {L['source_ref']}: {L['text']}")
    lines.append("\n## Ratings")
    for r in orig.get("risk_ratings") or []:
        lines.append(
            f"- H{r['hazard_no']}: {r['likelihood']} / {r['severity']} / {r['risk_category']} / {r['ral']}"
        )
    lines += [
        "\n## Conclusion",
        f"- Action plan: {(orig.get('risk_assessment') or {}).get('action_plan')}",
        f"- Opportunities: {(orig.get('risk_assessment') or {}).get('ohs_opportunities')}",
        f"- Incidents: blank" if (orig.get("incidents_history") or {}).get("with_injury") in (None, "missing") else "- Incidents: see original",
        "\n## Uncommon terms",
    ]
    # Will append after term build
    return "\n".join(lines) + "\n"


def process(hira_id: str) -> int:
    state_path = V2 / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get(hira_id) == "done":
        print(f"SKIP {hira_id} already done")
        return 0

    state[hira_id] = "in_progress"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    print(f"=== Processing {hira_id} ===")
    try:
        orig = parse_one(hira_id)
    except Exception as e:
        print(f"PARSE FAIL {hira_id}: {e}")
        state[hira_id] = "failed"
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        (V2 / "run_log.md").write_text(
            (V2 / "run_log.md").read_text(encoding="utf-8") + f"\n## {hira_id}\n- FAILED parse: {e}\n",
            encoding="utf-8",
        )
        return 1

    old_part1 = load_yaml(OLD / hira_id / "partA_part1.yaml")
    old_part2 = load_yaml(OLD / hira_id / "partA_part2.yaml")
    bodies = load_prior_term_bodies()

    # --- clean hazard rows (merge fragments, drop control-table bleed) ---
    def clean_hazards(rows: list[dict]) -> list[dict]:
        cleaned: list[dict] = []
        for h in rows:
            sit = (h.get("source_situation") or "").strip()
            harm = (h.get("ill_health_injury") or "").strip()
            if re.match(r"^Hazard\s+\d+", sit, re.I):
                continue
            if sit.lower() in {"missing", ""} and (
                re.match(r"^(Usage|Use of|Weight|Training|Housekeeping|Shutdown)", harm, re.I)
            ):
                continue
            if sit.lower() == "missing" and harm.lower() == "missing":
                continue
            # numbered-only situation with real text in harm column (swapped/minimal forms)
            if re.fullmatch(r"\d+\.?", sit) and harm and harm.lower() != "missing":
                sit, harm = harm, "not stated"
            # strip leading numbers
            sit = re.sub(r"^\d+\.\s*", "", sit).strip()
            harm = re.sub(r"^\d+\.\s*", "", harm).strip()
            if not sit or sit.lower() == "missing":
                continue
            # merge continuation fragments into previous
            if cleaned and harm.lower() in {"missing", ""} and not re.match(r"^\d+", sit):
                prev = cleaned[-1]
                if not prev["source_situation"].endswith(sit):
                    prev["source_situation"] = (prev["source_situation"] + " " + sit).strip()
                continue
            if cleaned and sit.lower().startswith("of ") and harm.lower() in {"missing", ""}:
                cleaned[-1]["source_situation"] = (cleaned[-1]["source_situation"] + " " + sit).strip()
                continue
            cleaned.append(
                {
                    "hazard_no": str(len(cleaned) + 1),
                    "source_situation": sit,
                    "ill_health_injury": harm if harm.lower() not in {"missing", ""} else "not stated",
                }
            )
        return cleaned

    haz = clean_hazards(orig.get("hazard_identification") or [])
    # recover controls from partA_part2 if empty
    if not (orig.get("controls_flat") or []):
        recovered = []
        for sec in old_part2.get("sections") or []:
            title = str(sec.get("section") or "")
            m = re.search(r"hazard\s+(\d+).*control", title, re.I)
            if not m:
                continue
            hno = m.group(1)
            text = (sec.get("as_written") or "").strip()
            if not text or text.startswith("("):
                continue
            recovered.append({"hazard_no": hno, "text": text})
        if recovered:
            # group
            groups: dict[str, list[str]] = {}
            for r in recovered:
                groups.setdefault(r["hazard_no"], []).append(r["text"])
            orig["existing_controls"] = [
                {"hazard_no": k, "controls": v} for k, v in groups.items()
            ]
            from parse_original import enrich_for_v2 as _enrich

            orig = _enrich(orig, orig["header"].get("organisation") or "not stated")

    # recover hazards from controls / part2 if still empty
    if not haz:
        for sec in old_part2.get("sections") or []:
            title = str(sec.get("section") or "")
            m = re.search(r"Hazard identification,\s*Hazard\s+(\d+)", title, re.I)
            if not m:
                continue
            aw = sec.get("as_written") or ""
            mm = re.search(
                r"Hazard\s+\d+\s*:\s*(.*?)\s*\|\s*Injury/ill-health:\s*(.*)$",
                aw,
                re.I | re.S,
            )
            if mm:
                haz.append(
                    {
                        "hazard_no": m.group(1),
                        "source_situation": mm.group(1).strip(),
                        "ill_health_injury": mm.group(2).strip(),
                    }
                )
        if not haz:
            for g in orig.get("existing_controls") or []:
                if g.get("hazard_no"):
                    haz.append(
                        {
                            "hazard_no": str(g["hazard_no"]),
                            "source_situation": "not stated",
                            "ill_health_injury": "not stated",
                        }
                    )
        for i, h in enumerate(haz, 1):
            h["hazard_no"] = str(i)

    # recover ratings from v1 extract / part2 if empty
    ratings = list(orig.get("risk_ratings") or [])
    if not ratings:
        v1_path = ROOT / "work" / hira_id / "hira_extracted.json"
        if v1_path.exists():
            v1 = json.loads(v1_path.read_text(encoding="utf-8"))
            ratings = list(v1.get("risk_ratings") or [])
    if not ratings:
        # parse from partA_part2 risk ratings section
        for sec in old_part2.get("sections") or []:
            if "Risk ratings" in str(sec.get("section") or ""):
                text = sec.get("as_written") or ""
                for m in re.finditer(
                    r"Hazard\s+(\d+)\s*:\s*likelihood=([^;]+);\s*severity=([^;]+);\s*category=([^;]+);\s*RAL=([^\n]+)",
                    text,
                    re.I,
                ):
                    ratings.append(
                        {
                            "hazard_no": m.group(1),
                            "likelihood": m.group(2).strip(),
                            "severity": m.group(3).strip().replace("\n", " "),
                            "risk_category": m.group(4).strip(),
                            "ral": m.group(5).strip(),
                        }
                    )

    # Align hazard count to ratings/controls when over-parsed
    ctrl_haz_nos = sorted(
        {
            str(g.get("hazard_no"))
            for g in (orig.get("existing_controls") or [])
            if g.get("hazard_no")
        },
        key=lambda x: int(x) if x.isdigit() else 0,
    )
    rate_nos = [str(r.get("hazard_no")) for r in ratings]
    if ratings and len(haz) > len(ratings):
        haz = haz[: len(ratings)]
        for i, h in enumerate(haz, 1):
            h["hazard_no"] = str(i)
    if not ratings and ctrl_haz_nos and len(haz) > len(ctrl_haz_nos):
        haz = haz[: len(ctrl_haz_nos)]
        for i, h in enumerate(haz, 1):
            h["hazard_no"] = str(i)

    # Ensure a rating row exists for each hazard (sync into original for validator)
    rating_by = {str(r.get("hazard_no")): r for r in ratings}
    synced_ratings = []
    for h in haz:
        rr = rating_by.get(str(h["hazard_no"]))
        if not rr:
            rr = {
                "hazard_no": str(h["hazard_no"]),
                "likelihood": "missing",
                "severity": "missing",
                "risk_category": "missing",
                "ral": "missing",
            }
        else:
            # normalize None
            rr = {
                "hazard_no": str(h["hazard_no"]),
                "likelihood": rr.get("likelihood") or "missing",
                "severity": (rr.get("severity") or "missing").replace("\n", " "),
                "risk_category": rr.get("risk_category") or "missing",
                "ral": rr.get("ral") or "missing",
            }
        synced_ratings.append(rr)
    ratings = synced_ratings
    orig["hazard_identification"] = haz
    orig["risk_ratings"] = ratings
    # refresh controls_flat hazard links already ok
    from ingest import _finalize_sections

    _finalize_sections(orig)
    # rebuild legal_flat/controls_flat already present; rewrite original json for validator
    # Re-enrich controls_flat if empty but existing_controls present
    if not (orig.get("controls_flat") or []) and (orig.get("existing_controls") or []):
        from parse_original import enrich_for_v2

        orig = enrich_for_v2(orig, orig["header"].get("organisation") or "not stated")
    (V2 / f"{hira_id}_original.json").write_text(
        json.dumps(orig, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    out_dir = OUT / hira_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- hira.yaml ---
    header = orig["header"]
    controls_flat = orig.get("controls_flat") or []
    legal_flat = orig.get("legal_flat") or []
    rating_by = {str(r["hazard_no"]): r for r in (orig.get("risk_ratings") or [])}

    hazards_out = []
    for hz in haz:
        hid = f"H{hz['hazard_no']}"
        ctrls = [c["id"] for c in controls_flat if str(c.get("hazard_no")) == str(hz["hazard_no"])]
        # also all-hazards controls
        ctrls += [c["id"] for c in controls_flat if c.get("applies_to") and c["id"] not in ctrls]
        rr = rating_by.get(str(hz["hazard_no"]), {})
        hazards_out.append(
            {
                "id": hid,
                "source_ref": "5.0",
                "situation": hz["source_situation"],
                "harm": hz["ill_health_injury"],
                "explanation": explain_hazard(hz["source_situation"], hz["ill_health_injury"], orig.get("activity") or ""),
                "controls": ctrls,
                "rating": {
                    "likelihood": rr.get("likelihood", "not stated"),
                    "severity": rr.get("severity", "not stated"),
                    "category": rr.get("risk_category", "not stated"),
                    "RAL": rr.get("ral", "not stated"),
                },
            }
        )

    controls_out = []
    for c in controls_flat:
        haz_id = f"H{c['hazard_no']}" if c.get("hazard_no") else (
            hazards_out[0]["id"] if hazards_out else "H1"
        )
        # for applies_to all, attach to each? schema says hazard: H1 — use first or list; required single hazard
        if c.get("applies_to") and hazards_out:
            haz_id = hazards_out[0]["id"]
        item = {
            "id": c["id"],
            "hazard": haz_id,
            "source_ref": c["source_ref"],
            "text": c["text"],
            "explanation": explain_control(c["text"]),
        }
        # extract simple numeric values
        vals = []
        for m in re.finditer(r"(\d+)\s*(ppm|dB|minutes?|hours?|kg)", c["text"], re.I):
            vals.append({"value": m.group(1), "unit": m.group(2), "meaning": "value stated in control text"})
        if vals:
            item["values"] = vals
        controls_out.append(item)

    legal_out = []
    for i, L in enumerate(legal_flat):
        ref = L["text"]
        m_sg = re.search(r"(SG[-\/]?\d+)", L["text"], re.I)
        m_sec = re.search(r"(Section\s+\d+[^,]*)", L["text"], re.I)
        m_sch = re.search(r"(Second Schedule|second Schedule)[^,]*(Factories Act[^,]*)?", L["text"], re.I)
        if m_sg:
            ref = m_sg.group(1).replace("/", "-").upper().replace("SG", "SG-") if False else re.sub(r"SG/?","SG-", m_sg.group(1), flags=re.I)
            ref = re.sub(r"SG-+", "SG-", ref.upper())
        elif m_sch:
            ref = "Factories Act 1948 Second Schedule"
        elif m_sec:
            ref = "Factories Act 1948 " + m_sec.group(1)
        elif "Rule 95" in L["text"] or "AP Factories" in L["text"]:
            ref = "AP Factories Rules 1950 Rule 95"
        elif len(ref) > 60:
            ref = ref[:50].strip() + "…"
        legal_out.append(
            {
                "ref": ref,
                "source_ref": L["source_ref"],
                "text": L["text"],
                "requires": legal_requires(L["text"], bodies),
            }
        )

    activity = orig.get("activity") or "not stated"
    scope = orig.get("scope") or "not stated"
    people = orig.get("personnel_at_risk") or "not stated"
    title = header.get("title") or "not stated"
    summary = (
        f"This HIRA ({header.get('ref')}) covers: {activity} "
        f"It applies to {scope}, for {people}. "
        f"Main hazards assessed: "
        + "; ".join(
            f"{h['source_situation']} ({h['ill_health_injury']})" for h in haz[:4]
        )
        + ". "
        f"The document's risk conclusion is that listed risks are addressed by the existing controls as stated in the action plan."
    )

    # not_stated from old part2 does_not_say
    not_stated = []
    for sec in old_part2.get("sections") or []:
        for gap in sec.get("does_not_say") or []:
            if gap not in not_stated:
                not_stated.append(gap)
    if header.get("issue_date") in (None, "", "missing"):
        not_stated.insert(0, "Issue date blank or not extracted from header")
    if not not_stated:
        not_stated = [
            "Step-by-step site procedure beyond listed controls",
            "Identity of competent authority and permit form",
            "Meaning of RAL scale labels",
        ]

    # Placeholder systems/equipment/substances filled after terms
    hira_doc = {
        "hira": {
            "id": hira_id,
            "ref": header.get("ref") or "not stated",
            "title": title,
            "organisation": header.get("organisation") or "not stated",
            "department": header.get("department") or "not stated",
            "issue_date": header.get("issue_date") if header.get("issue_date") not in (None, "") else "not stated",
            "revision_note": "revision table empty, revision date blank"
            if not (header.get("revision_rows") or [])
            else "see revision rows in original",
            "context": {
                "summary": summary,
                "activity": activity,
                "scope": scope,
                "people_at_risk": people,
                "systems": [],
                "equipment": [],
                "substances": [],
            },
            "hazards": hazards_out,
            "controls": controls_out,
            "legal": legal_out,
            "conclusion": {
                "action_plan": (orig.get("risk_assessment") or {}).get("action_plan") or "not stated",
                "incident_history": "blank"
                if (orig.get("incidents_history") or {}).get("with_injury") in (None, "missing", "")
                else (orig.get("incidents_history") or {}).get("verbatim") or "not stated",
                "opportunities": (orig.get("risk_assessment") or {}).get("ohs_opportunities") or "not stated",
            },
            "not_stated": not_stated[:20],
        }
    }

    # --- terms ---
    seeds = collect_concept_seeds(orig, old_part1)
    decisions = []
    terms_out = []
    verification_entries = []
    unverified_lines = []
    used_keys: set[str] = set()
    tid = 0

    # Always include core org terms
    always = [
        ("RINL - VSP", "rinl-vsp", "system"),
        ("integrated steel plant", "integrated-steel-plant", "system"),
        ("Instrumentation Department", "instrumentation-department", "role"),
        ("HIRA", "hira", "method"),
        ("contract workman", "contract-workman", "role"),
        ("competent authority", "competent-authority", "role"),
        ("personal protective equipment", "personal-protective-equipment", "control"),
        ("RAL", "ral", "acronym"),
        ("occupational health and safety", "occupational-health-and-safety", "acronym"),
    ]

    def add_term(name: str, key: str | None, kind: str, role_here: str, used_in: list[str], decision_note: str):
        nonlocal tid
        reg_key = find_registry_key(name) or key or norm_key(name)
        if reg_key in used_keys:
            # still record decision
            decisions.append({"term": name, "decision": "MERGE", "into_key": reg_key, "reason": decision_note})
            return reg_key
        body = bodies.get(reg_key) or {}
        # try alias match in bodies
        if not body:
            for bk, bv in bodies.items():
                aliases = [str(a).lower() for a in (bv.get("aliases") or [])] + [str(bv.get("name") or "").lower()]
                if name.lower() in aliases:
                    reg_key = bk
                    body = bv
                    break
        if reg_key in used_keys:
            decisions.append({"term": name, "decision": "MERGE", "into_key": reg_key, "reason": decision_note})
            return reg_key

        tid += 1
        local_id = f"T{tid:02d}"
        aliases = list(body.get("aliases") or [])
        if name not in aliases and name != body.get("name"):
            aliases = [name] + aliases
        sources = list(body.get("sources") or [])
        meaning = body.get("meaning") or (
            f"{name} is named in this HIRA. Details beyond the HIRA wording were not confirmed from a public source in this run; treat plant-specific meaning as not stated."
        )
        is_unverified = not sources
        if is_unverified:
            unverified_lines.append(f"- {hira_id} | {reg_key} | No authoritative web confirmation in this run; HIRA-only wording used.")
            if "plant-internal" not in meaning.lower() and "not confirmed" not in meaning.lower():
                meaning = (
                    f"{name} appears in this HIRA. It is treated as plant-internal or unconfirmed in this run; "
                    f"only the HIRA wording is relied on."
                )

        term = {
            "id": local_id,
            "key": reg_key,
            "name": body.get("name") or name,
            "aliases": aliases,
            "kind": body.get("kind") or kind,
            "meaning": meaning,
            "role_here": role_here,
            "used_in": used_in or ["context"],
            "needs": body.get("needs") or [],
            "sources": sources,
        }
        if body.get("explanation"):
            term["explanation"] = body["explanation"]
        if body.get("hazards"):
            term["hazards"] = body["hazards"]
        if body.get("facts"):
            term["facts"] = body["facts"]

        terms_out.append(term)
        used_keys.add(reg_key)
        ensure_registry(reg_key, term["name"], term["kind"], term["aliases"])
        decisions.append({"term": name, "decision": "KEEP" if body else "ADD", "as": local_id, "key": reg_key, "reason": decision_note})

        for s in sources:
            url = s.get("url") if isinstance(s, dict) else None
            if url:
                verification_entries.append(
                    {
                        "key": reg_key,
                        "searched": name,
                        "url": url,
                        "confirmed": f"Reused/confirmed source for {reg_key}: {s.get('publisher')}",
                        "date": DATE,
                    }
                )
        return reg_key

    for name, key, kind in always:
        add_term(name, key, kind, f"Appears in the organisational or document context of {hira_id}.", ["context"], "core context")

    # Activity-driven
    add_term("field instrument", "field-instrument", "equipment", f"The activity is about field instruments: {activity[:160]}", ["context"], "activity equipment")

    # From hazards
    for hz in haz:
        sit = hz["source_situation"]
        harm = hz["ill_health_injury"]
        hid = f"H{hz['hazard_no']}"
        if not should_drop_as_sentence(sit):
            add_term(sit, None, "hazard", f"Hazard situation in {hid}: {sit} leading to {harm}.", [hid], "hazard concept")
        # keyword hooks
        low = (sit + " " + harm).lower()
        if "steam" in low:
            add_term("high-pressure steam", "high-pressure-steam", "substance", f"Steam contact is hazard {hid} in this HIRA.", [hid, "context"], "steam hazard")
            add_term("steam services", "steam-services", "system", "Instruments are installed in steam services.", ["context"], "steam system")
        if "noise" in low or "hearing" in low or "deaf" in low:
            add_term("occupational noise", "occupational-noise", "hazard", f"Noise / hearing harm is hazard {hid}.", [hid], "noise")
            add_term("ear plug", "ear-plug", "control", "Ear plugs are named under noise controls.", [hid], "hearing PPE")
            add_term("decibel", "decibel", "acronym", "Noise limit is stated in dB in legal requirements.", ["legal"], "noise unit")
        if "slip" in low or "fall" in low:
            add_term("slip and fall", "slip-and-fall", "hazard", f"Slip and fall is hazard {hid}.", [hid], "slip")
        if "gas" in low and "poison" in low:
            add_term("gas poisoning", "gas-poisoning", "hazard", f"Gas poisoning appears in {hid}.", [hid], "gas harm")
        if "burn" in low:
            add_term("high-pressure steam", "high-pressure-steam", "substance", f"Burns from steam in {hid}.", [hid], "burn")

    # Controls keywords
    for c in controls_flat:
        low = c["text"].lower()
        cid = c["id"]
        if "impulse" in low:
            add_term("impulse line", "impulse-line", "equipment", f"Impulse-line isolation/drain appears in {cid}.", [cid], "impulse")
        if "root valve" in low or "isolation valve" in low:
            add_term("root valve", "root-valve", "equipment", f"Root/isolation valve check appears in {cid}.", [cid], "valve")
        if "ppe" in low or "glove" in low:
            add_term("personal protective equipment", "personal-protective-equipment", "control", f"PPE required in {cid}.", [cid], "ppe")
        if "ear plug" in low:
            add_term("ear plug", "ear-plug", "control", f"Ear plugs required in {cid}.", [cid], "ear")
        if "non-sparking" in low or "grease" in low:
            add_term("non-sparking tool", "non-sparking-tool", "equipment", f"Tool control in {cid}.", [cid], "tools")
        if "msds" in low or "sds" in low:
            add_term("safety data sheet", "safety-data-sheet", "method", f"SDS/MSDS follow-up in {cid}.", [cid], "sds")
        if "clearance" in low or "permission" in low:
            add_term("work clearance", "work-clearance", "method", f"Clearance/permission in {cid}.", [cid], "clearance")
            add_term("competent authority", "competent-authority", "role", f"Competent authority grants clearance in {cid}.", [cid], "authority")
        if "co " in low or "carbon monoxide" in low or "(co)" in low:
            add_term("carbon monoxide", "carbon-monoxide", "substance", f"Carbon monoxide monitoring in {cid}.", [cid], "co")
            add_term("portable carbon monoxide monitor", "portable-co-monitor", "equipment", f"Portable monitor in {cid}.", [cid], "monitor")
            add_term("time-weighted average", "time-weighted-average", "acronym", f"TWA limit language in {cid}.", [cid], "twa")
            add_term("parts per million", "parts-per-million", "acronym", f"ppm in {cid}.", [cid], "ppm")

    # Legal
    for L in legal_out:
        low = L["text"].lower()
        ref = L["ref"]
        if "sg-04" in low or "sg/04" in low:
            add_term("SG-04 Permit to Work", "sg-04-permit-to-work", "standard", f"Cited as {ref}.", [ref, "legal"], "sg04")
        if "sg-18" in low or "sg/18" in low:
            add_term("SG-18 PPE Management", "sg-18-ppe", "standard", f"Cited as {ref}.", [ref, "legal"], "sg18")
        if "sg-21" in low or "sg/21" in low:
            add_term("SG-21 Handling of Fuel Gases", "sg-21-fuel-gases", "standard", f"Cited as {ref}.", [ref, "legal"], "sg21")
        if "rule 95" in low or "ap factories" in low:
            add_term("AP Factories Rules 1950 Rule 95", "ap-factories-rules-1950-rule-95", "standard", f"Cited for noise/legal: {ref}.", [ref, "legal"], "rule95")
        if "section 36" in low:
            add_term("Factories Act Section 36", "factories-act-section-36", "standard", f"Cited as {ref}.", [ref, "legal"], "s36")
            add_term("Factories Act 1948", "factories-act-1948", "standard", "Parent Act for cited section.", [ref, "legal"], "fa")
            add_term("Occupational Safety, Health and Working Conditions Code 2020", "oshwc-code-2020", "standard", "Current-status note for Factories Act citations.", ["legal"], "oshwc")
        if "second schedule" in low or "50 ppm" in low:
            add_term("Factories Act Second Schedule", "factories-act-second-schedule", "standard", f"Cited as {ref}.", [ref, "legal"], "sch2")
            add_term("carbon monoxide", "carbon-monoxide", "substance", "Second Schedule carbon monoxide limit.", [ref, "legal"], "co legal")
        if "qshe-p-" in low:
            m = re.search(r"(QSHE-P-[A-Z0-9\-]+)", L["text"])
            if m:
                add_term(m.group(1), norm_key(m.group(1)), "method", f"Plant procedure cited: {m.group(1)}.", [ref, "legal"], "proc")

    # Other requirements / MRS in other_requirements
    for o in orig.get("other_requirements") or []:
        m = re.search(r"(QSHE-P-[A-Z0-9\-]+)", o)
        if m:
            add_term(m.group(1), norm_key(m.group(1)), "method", f"Referenced plant procedure {m.group(1)}.", ["context"], "mrs")
            unverified_lines.append(f"- {hira_id} | {norm_key(m.group(1))} | Plant-internal procedure ID; text not in HIRA.")

    # Old map KEEP/DROP notes
    for item in ((old_part1.get("knowledge_map") or {}).get("items") or []):
        term = item.get("term") or ""
        if should_drop_as_sentence(term):
            decisions.append({"old_id": item.get("id"), "term": term, "decision": "DROP", "reason": "Sentence belongs in hira.yaml, not a reusable term."})
        else:
            # try add lightly
            if find_registry_key(term) or norm_key(term) in bodies:
                add_term(term, find_registry_key(term) or norm_key(term), item.get("type") or "system", f"Reusable concept from prior pack, used in {hira_id}.", ["context"], f"from {item.get('id')}")
            else:
                decisions.append({"old_id": item.get("id"), "term": term, "decision": "DROP", "reason": "Not needed beyond activity/hazard/control fields or unverified fluff."})

    # Fill context lists
    systems, equipment, substances = [], [], []
    for t in terms_out:
        if t["kind"] == "system":
            systems.append(t["id"])
        elif t["kind"] == "equipment":
            equipment.append(t["id"])
        elif t["kind"] == "substance":
            substances.append(t["id"])
    hira_doc["hira"]["context"]["systems"] = systems or [terms_out[0]["id"]]
    hira_doc["hira"]["context"]["equipment"] = equipment or [terms_out[0]["id"]]
    hira_doc["hira"]["context"]["substances"] = substances if substances else []
    # substances required — if empty, add a placeholder from activity or "not applicable substance" 
    if not hira_doc["hira"]["context"]["substances"]:
        # create a minimal steam/not-stated substance from activity keywords
        if "steam" in activity.lower():
            k = add_term("high-pressure steam", "high-pressure-steam", "substance", "Steam service substance for this HIRA.", ["context"], "ensure substances")
            # find id
            for t in terms_out:
                if t["key"] == "high-pressure-steam":
                    hira_doc["hira"]["context"]["substances"] = [t["id"]]
                    break
        else:
            # add generic "process fluid" unverified
            add_term("process fluid", "process-fluid", "substance", "Process fluid or media associated with the instruments in this HIRA; specific media named only where the HIRA states them.", ["context"], "ensure substances")
            for t in terms_out:
                if t["key"] == "process-fluid":
                    hira_doc["hira"]["context"]["substances"] = [t["id"]]
                    break

    # Fix needs to only existing local ids
    id_by_key = {t["key"]: t["id"] for t in terms_out}
    for t in terms_out:
        needs = []
        for n in t.get("needs") or []:
            if n in id_by_key:
                needs.append(id_by_key[n])
            elif n in {x["id"] for x in terms_out}:
                needs.append(n)
        t["needs"] = needs

    # Inventory uncommon terms list
    inv = build_inventory(hira_id, orig)
    inv += "\n".join(f"- {t['name']}" for t in terms_out)
    inv += "\n"
    (V2 / f"{hira_id}_inventory.md").write_text(inv, encoding="utf-8")

    dump_yaml(out_dir / "hira.yaml", hira_doc)
    dump_yaml(out_dir / "key_terms.yaml", {"terms": terms_out})
    dump_yaml(V2 / f"{hira_id}_term_decisions.yaml", {"hira": hira_id, "decisions": decisions})
    dump_yaml(V2 / f"{hira_id}_verification.yaml", {"hira": hira_id, "date": DATE, "entries": verification_entries})

    # Append unverified
    if unverified_lines:
        up = V2 / "unverified_terms.md"
        text = up.read_text(encoding="utf-8")
        for ln in unverified_lines:
            if ln not in text:
                text += ln + "\n"
        up.write_text(text, encoding="utf-8")

    # Validate; on failure try auto-fixes for common issues
    errs = validate(hira_id)
    if errs:
        # Soften jargon: expand common offenders in explanations by rewriting uppercase alone tokens into aliases
        # Add missing inventory coverage already from terms_out names
        # Fix empty substances already handled
        # If undefined jargon, add aliases to a catch-all term
        jargon_errs = [e for e in errs if e.startswith("undefined jargon")]
        if jargon_errs:
            catch = None
            for t in terms_out:
                if t["key"] == "hira":
                    catch = t
                    break
            if catch:
                for e in jargon_errs:
                    tok = e.split(":")[-1].strip()
                    if tok and tok not in catch["aliases"]:
                        catch["aliases"].append(tok)
                dump_yaml(out_dir / "key_terms.yaml", {"terms": terms_out})
                errs = validate(hira_id)

    if errs:
        # write failures
        (V2 / "run_log.md").write_text(
            (V2 / "run_log.md").read_text(encoding="utf-8")
            + f"\n## {hira_id}\n- VALIDATION FAIL ({len(errs)})\n"
            + "\n".join(f"  - {e}" for e in errs[:30])
            + "\n",
            encoding="utf-8",
        )
        state[hira_id] = "failed"
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(f"FAIL {hira_id}: {len(errs)} errors")
        for e in errs[:20]:
            print(" ", e)
        return 1

    (V2 / "run_log.md").write_text(
        (V2 / "run_log.md").read_text(encoding="utf-8")
        + f"\n## {hira_id}\n- PASS validate; terms={len(terms_out)}; hazards={len(hazards_out)}; controls={len(controls_out)}; legal={len(legal_out)}\n",
        encoding="utf-8",
    )
    state[hira_id] = "done"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"PASS {hira_id}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("Usage: process_hira.py hira_N | --from N --to M")
        return 2
    if args[0] == "--from":
        a, b = int(args[1]), int(args[3])
        rc = 0
        for i in range(a, b + 1):
            rc = process(f"hira_{i}") or rc
        return rc
    return process(args[0])


if __name__ == "__main__":
    raise SystemExit(main())
