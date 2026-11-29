"""
Validate output_v2/hira_N/{hira.yaml,key_terms.yaml} against work/v2/hira_N_original.json.

Usage:
  python -I work/v2/validate.py hira_1
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent
V2 = ROOT / "work" / "v2"
OUT = ROOT / "output_v2"

CROSS_REF_RE = re.compile(
    r"\b(see above|as mentioned|as above|see below|as previously|as noted above)\b",
    re.IGNORECASE,
)
ID_LIKE_RE = re.compile(
    r"\b(?:QSHE-[A-Z0-9&\-]+|SG-\d+|Factories Act|Fact\.?\s*Act)\b",
    re.IGNORECASE,
)
UPPER_TOKEN_RE = re.compile(r"\b([A-Z]{2,}(?:-[A-Z0-9]+)?)\b")
EVERYDAY = {
    "THE", "AND", "FOR", "NOT", "ALL", "ANY", "THIS", "THAT", "WITH", "FROM",
    "INTO", "OVER", "UNDER", "WHEN", "WHERE", "WHAT", "WHO", "HOW", "ARE",
    "WAS", "WERE", "HAS", "HAVE", "HAD", "NIL", "OH", "S", "NO", "OR", "OF",
    "TO", "IN", "ON", "AT", "BY", "AS", "IF", "BE", "IT", "IS", "AN", "A",
}


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def fail(errors: list[str], msg: str) -> None:
    errors.append(msg)


def validate(hira_id: str) -> list[str]:
    errors: list[str] = []
    orig_path = V2 / f"{hira_id}_original.json"
    hira_path = OUT / hira_id / "hira.yaml"
    terms_path = OUT / hira_id / "key_terms.yaml"
    ver_path = V2 / f"{hira_id}_verification.yaml"
    inv_path = V2 / f"{hira_id}_inventory.md"
    reg_path = V2 / "term_registry.yaml"
    unver_path = V2 / "unverified_terms.md"

    for p in (orig_path, hira_path, terms_path):
        if not p.exists():
            fail(errors, f"missing file: {p}")
            return errors

    orig = json.loads(orig_path.read_text(encoding="utf-8"))
    try:
        hira_doc = load_yaml(hira_path)
    except Exception as e:
        fail(errors, f"hira.yaml parse error: {e}")
        return errors
    try:
        terms_doc = load_yaml(terms_path)
    except Exception as e:
        fail(errors, f"key_terms.yaml parse error: {e}")
        return errors

    hira = hira_doc.get("hira") or {}
    terms = terms_doc.get("terms") or []

    # Required top-level hira fields
    for field in (
        "id", "ref", "title", "organisation", "department", "issue_date",
        "context", "hazards", "controls", "legal", "conclusion", "not_stated",
    ):
        if field not in hira:
            fail(errors, f"hira missing required field: {field}")

    ctx = hira.get("context") or {}
    for field in (
        "summary", "activity", "scope", "people_at_risk",
        "systems", "equipment", "substances",
    ):
        if field not in ctx:
            fail(errors, f"context missing required field: {field}")

    conc = hira.get("conclusion") or {}
    for field in ("action_plan", "incident_history", "opportunities"):
        if field not in conc:
            fail(errors, f"conclusion missing required field: {field}")

    # Counts
    orig_haz = orig.get("hazard_identification") or []
    orig_ctrl = orig.get("controls_flat") or []
    orig_legal = orig.get("legal_flat") or []
    out_haz = hira.get("hazards") or []
    out_ctrl = hira.get("controls") or []
    out_legal = hira.get("legal") or []

    if len(out_haz) != len(orig_haz):
        fail(errors, f"hazard count {len(out_haz)} != original {len(orig_haz)}")
    if len(out_ctrl) != len(orig_ctrl):
        fail(errors, f"control count {len(out_ctrl)} != original {len(orig_ctrl)}")
    if len(out_legal) != len(orig_legal):
        fail(errors, f"legal count {len(out_legal)} != original {len(orig_legal)}")

    # Verbatim hazards / ratings
    rating_by_haz = {str(r["hazard_no"]): r for r in (orig.get("risk_ratings") or [])}
    for i, oh in enumerate(orig_haz):
        if i >= len(out_haz):
            break
        h = out_haz[i]
        if norm_ws(h.get("situation", "")) != norm_ws(oh.get("source_situation", "")):
            fail(
                errors,
                f"H{oh['hazard_no']} situation mismatch: {h.get('situation')!r} vs {oh.get('source_situation')!r}",
            )
        if norm_ws(h.get("harm", "")) != norm_ws(oh.get("ill_health_injury", "")):
            fail(
                errors,
                f"H{oh['hazard_no']} harm mismatch: {h.get('harm')!r} vs {oh.get('ill_health_injury')!r}",
            )
        rr = rating_by_haz.get(str(oh["hazard_no"]), {})
        rating = h.get("rating") or {}
        for src_key, dst_key in (
            ("likelihood", "likelihood"),
            ("severity", "severity"),
            ("risk_category", "category"),
            ("ral", "RAL"),
        ):
            if norm_ws(str(rating.get(dst_key, ""))) != norm_ws(str(rr.get(src_key, ""))):
                fail(
                    errors,
                    f"H{oh['hazard_no']} rating.{dst_key} mismatch: "
                    f"{rating.get(dst_key)!r} vs {rr.get(src_key)!r}",
                )
        for req in ("id", "source_ref", "situation", "harm", "explanation", "controls", "rating"):
            if req not in h:
                fail(errors, f"hazard missing {req}: {h.get('id')}")

    # Verbatim controls
    for i, oc in enumerate(orig_ctrl):
        if i >= len(out_ctrl):
            break
        c = out_ctrl[i]
        if norm_ws(c.get("text", "")) != norm_ws(oc.get("text", "")):
            # also accept text_raw
            if norm_ws(c.get("text", "")) != norm_ws(oc.get("text_raw", "")):
                fail(
                    errors,
                    f"control {c.get('id')} text mismatch:\n  out={c.get('text')!r}\n  ori={oc.get('text')!r}",
                )
        for req in ("id", "hazard", "source_ref", "text", "explanation"):
            if req not in c:
                fail(errors, f"control missing {req}: {c.get('id')}")

    # Verbatim legal
    for i, ol in enumerate(orig_legal):
        if i >= len(out_legal):
            break
        L = out_legal[i]
        if norm_ws(L.get("text", "")) != norm_ws(ol.get("text", "")):
            fail(
                errors,
                f"legal[{i}] text mismatch:\n  out={L.get('text')!r}\n  ori={ol.get('text')!r}",
            )
        for req in ("ref", "source_ref", "text", "requires"):
            if req not in L:
                fail(errors, f"legal[{i}] missing {req}")

    # Organisation / department
    if not hira.get("organisation"):
        fail(errors, "organisation empty")
    if not hira.get("department"):
        fail(errors, "department empty")
    if norm_ws(hira.get("department", "")) != norm_ws(orig.get("header", {}).get("department", "")):
        # allow if original missing
        if orig.get("header", {}).get("department") not in (None, "", "missing"):
            fail(
                errors,
                f"department mismatch: {hira.get('department')!r} vs {orig['header'].get('department')!r}",
            )

    # Id graph
    haz_ids = {h.get("id") for h in out_haz}
    ctrl_ids = {c.get("id") for c in out_ctrl}
    term_ids = {t.get("id") for t in terms}
    term_by_id = {t.get("id"): t for t in terms}

    for h in out_haz:
        for cid in h.get("controls") or []:
            if cid not in ctrl_ids:
                fail(errors, f"{h.get('id')} references missing control {cid}")
    for c in out_ctrl:
        if c.get("hazard") not in haz_ids:
            fail(errors, f"{c.get('id')} references missing hazard {c.get('hazard')}")

    for list_name in ("systems", "equipment", "substances"):
        for tid in ctx.get(list_name) or []:
            if tid not in term_ids:
                fail(errors, f"context.{list_name} references missing term {tid}")

    # Terms
    keys_seen = set()
    registry = {}
    if reg_path.exists():
        reg_doc = load_yaml(reg_path) or {}
        for item in reg_doc.get("terms") or []:
            registry[item.get("key")] = item

    unverified_text = unver_path.read_text(encoding="utf-8") if unver_path.exists() else ""
    ver_entries = []
    if ver_path.exists():
        ver_doc = load_yaml(ver_path) or {}
        ver_entries = ver_doc.get("entries") or []
    ver_urls = set()
    ver_keys = set()
    for e in ver_entries:
        ver_keys.add(e.get("key"))
        if e.get("url"):
            ver_urls.add(e["url"])

    all_term_text_blobs = []
    for t in terms:
        for req in ("id", "key", "name", "aliases", "kind", "meaning", "role_here", "used_in", "sources"):
            if req not in t:
                fail(errors, f"term {t.get('id')} missing {req}")
        if not t.get("used_in"):
            fail(errors, f"term {t.get('id')} used_in empty")
        key = t.get("key")
        if key in keys_seen:
            fail(errors, f"duplicate key within HIRA: {key}")
        keys_seen.add(key)
        if key and key not in registry:
            fail(errors, f"key not in registry: {key}")

        for nid in t.get("needs") or []:
            if nid not in term_ids:
                fail(errors, f"term {t.get('id')} needs missing {nid}")

        for field in ("meaning", "role_here", "explanation", "hazards"):
            val = t.get(field)
            if isinstance(val, str) and CROSS_REF_RE.search(val):
                fail(errors, f"term {t.get('id')} {field} has cross-reference wording")

        for uid in t.get("used_in") or []:
            if uid == "context":
                continue
            if uid in haz_ids or uid in ctrl_ids:
                continue
            # legal refs may be free-form
            if any(uid == (L.get("ref") or "") or uid in (L.get("ref") or "") for L in out_legal):
                continue
            # also allow legal source_ref style
            if any(uid == (L.get("source_ref") or "") for L in out_legal):
                continue
            # permissive: legal.* or section labels
            if str(uid).startswith("legal") or str(uid).startswith("7.0"):
                continue
            fail(errors, f"term {t.get('id')} used_in unknown target {uid}")

        sources = t.get("sources") or []
        is_unverified = (t.get("key") in unverified_text) or (t.get("name") in unverified_text) or (
            f"| {t.get('key')} |" in unverified_text
        )
        if not sources and not is_unverified:
            fail(errors, f"term {t.get('id')} ({t.get('key')}) has empty sources and is not in unverified_terms.md")
        for s in sources:
            url = (s or {}).get("url") if isinstance(s, dict) else None
            if url and url not in ver_urls:
                fail(errors, f"term {t.get('id')} source URL not in verification log: {url}")

        for fact in t.get("facts") or []:
            for fk in ("fact", "value", "unit", "basis", "source_url"):
                if not fact.get(fk) and fact.get(fk) != 0:
                    fail(errors, f"term {t.get('id')} fact missing {fk}: {fact}")
            su = fact.get("source_url")
            if su:
                src_urls = {
                    (s or {}).get("url")
                    for s in sources
                    if isinstance(s, dict)
                }
                if su not in src_urls:
                    fail(errors, f"term {t.get('id')} fact source_url not in term sources: {su}")

        for blob_field in ("meaning", "role_here", "explanation", "hazards"):
            if t.get(blob_field):
                all_term_text_blobs.append(str(t[blob_field]))

    # Explanation fields on hira
    for h in out_haz:
        if CROSS_REF_RE.search(h.get("explanation") or ""):
            fail(errors, f"{h.get('id')} explanation has cross-reference wording")
        all_term_text_blobs.append(h.get("explanation") or "")
    for c in out_ctrl:
        if CROSS_REF_RE.search(c.get("explanation") or ""):
            fail(errors, f"{c.get('id')} explanation has cross-reference wording")
        all_term_text_blobs.append(c.get("explanation") or "")
    for L in out_legal:
        all_term_text_blobs.append(L.get("requires") or "")
    for field in ("summary", "activity", "scope"):
        all_term_text_blobs.append(str(ctx.get(field) or ""))

    # Alias / name set for jargon check
    known_tokens = set()
    for t in terms:
        known_tokens.add((t.get("name") or "").upper())
        for a in t.get("aliases") or []:
            known_tokens.add(str(a).upper())
            # also tokenise aliases
            for tok in re.findall(r"[A-Z0-9\-]+", str(a).upper()):
                if len(tok) >= 2:
                    known_tokens.add(tok)

    combined = "\n".join(all_term_text_blobs)
    for tok in UPPER_TOKEN_RE.findall(combined):
        if tok in EVERYDAY:
            continue
        if tok in known_tokens:
            continue
        # expanded inline like "Time Weighted Average (TWA)" counts
        if re.search(rf"[A-Za-z].*\(\s*{re.escape(tok)}\s*\)", combined):
            continue
        if re.search(rf"{re.escape(tok)}\s*\([^)]+\)", combined):
            continue
        fail(errors, f"undefined jargon token in written text: {tok}")

    # Procedure / ID-like strings from original must appear somewhere in outputs
    orig_blob = json.dumps(orig, ensure_ascii=False)
    id_likes = set(ID_LIKE_RE.findall(orig_blob))
    out_blob = yaml.dump(hira_doc, allow_unicode=True) + "\n" + yaml.dump(terms_doc, allow_unicode=True)
    for token in id_likes:
        if token.upper() not in out_blob.upper() and token not in out_blob:
            fail(errors, f"original ID-like token missing from outputs: {token}")

    # Inventory uncommon terms check (soft: require inventory exists and list markers)
    if inv_path.exists():
        inv = inv_path.read_text(encoding="utf-8")
        # Look for checklist items under "## Uncommon terms" as `- name` lines
        if "## Uncommon terms" in inv:
            section = inv.split("## Uncommon terms", 1)[1]
            if "##" in section:
                section = section.split("##", 1)[0]
            for line in section.splitlines():
                m = re.match(r"^\s*-\s+(.+?)(?:\s*[—\-–:|]|\s*$)", line)
                if not m:
                    continue
                name = m.group(1).strip()
                if not name or name.lower().startswith("none"):
                    continue
                # must exist as term name/alias/key or in unverified
                hit = False
                name_l = name.lower()
                for t in terms:
                    if name_l in (t.get("name") or "").lower():
                        hit = True
                        break
                    if name_l == (t.get("key") or "").lower():
                        hit = True
                        break
                    if any(name_l == str(a).lower() for a in (t.get("aliases") or [])):
                        hit = True
                        break
                    if any(name_l in str(a).lower() for a in (t.get("aliases") or [])):
                        hit = True
                        break
                if name in unverified_text or name_l in unverified_text.lower():
                    hit = True
                if not hit:
                    fail(errors, f"inventory uncommon term not covered: {name}")

    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python -I work/v2/validate.py hira_N")
        return 2
    hid = sys.argv[1]
    errs = validate(hid)
    if errs:
        print(f"FAIL {hid}: {len(errs)} error(s)")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"PASS {hid}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
