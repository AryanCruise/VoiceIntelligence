"""Read, validate, resolve, and merge HIRA inputs. Never modifies input files."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .config import Settings

log = logging.getLogger(__name__)

_PUNCT_RE = re.compile(r"[^\w\s]+", re.UNICODE)
_HAZARD_RE = re.compile(r"^H\d+$", re.IGNORECASE)
_CONTROL_RE = re.compile(r"^C\d+[a-z]$", re.IGNORECASE)
_TERM_RE = re.compile(r"^T\d+$", re.IGNORECASE)


def _norm_alias(s: Any) -> str:
    if s is None:
        return ""
    return re.sub(r"\s+", " ", str(s).strip().lower())


def _fold_ref(s: str) -> str:
    s = (s or "").lower().strip()
    s = _PUNCT_RE.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


@dataclass
class ConflictNote:
    kind: str
    message: str
    doc_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class PreparedDoc:
    n: int
    doc_id: str
    hira: dict[str, Any]
    terms_local: list[dict[str, Any]]
    original: dict[str, Any]
    source_file: str
    source_hash: str
    # local T01 -> registry key
    term_id_to_key: dict[str, str]
    # used_in resolution: term_local_id -> list of {kind, node_local_id|None, raw, status}
    used_in_resolved: dict[str, list[dict[str, Any]]]
    # local term id -> group for USES_TERM
    term_groups: dict[str, str]


@dataclass
class PrepareResult:
    docs: list[PreparedDoc]
    registry: dict[str, dict[str, Any]]  # key -> registry entry
    merged_terms: dict[str, dict[str, Any]]  # key -> canonical term
    conflicts: list[ConflictNote]
    warnings: list[str]
    infos: list[str]
    failed: list[dict[str, Any]] = field(default_factory=list)


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def read_registry(settings: Settings) -> dict[str, dict[str, Any]]:
    data = load_yaml(settings.term_registry)
    terms = data.get("terms") or []
    out: dict[str, dict[str, Any]] = {}
    for t in terms:
        key = t.get("key")
        if not key:
            raise ValueError(f"Registry entry missing key in {settings.term_registry}")
        out[key] = t
    return out


def read_hira(settings: Settings, n: int) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    settings.assert_hira_allowed(n)
    hy = settings.hira_yaml(n)
    kt = settings.key_terms_yaml(n)
    oj = settings.original_json(n)
    for p in (hy, kt, oj):
        if not p.exists():
            raise FileNotFoundError(f"Required input missing: {p}")

    hira_wrap = load_yaml(hy)
    if not isinstance(hira_wrap, dict) or "hira" not in hira_wrap:
        raise ValueError(f"{hy}: expected top-level 'hira' key")
    hira = hira_wrap["hira"]

    terms_wrap = load_yaml(kt)
    terms = terms_wrap.get("terms") if isinstance(terms_wrap, dict) else None
    if not isinstance(terms, list):
        raise ValueError(f"{kt}: expected 'terms' list")

    original = load_json(oj)
    return hira, terms, original


def validate_hira(hira: dict[str, Any], terms: list[dict[str, Any]], path_hint: str) -> list[str]:
    """Return list of error messages; empty means pass."""
    errors: list[str] = []
    if not hira.get("id"):
        errors.append(f"{path_hint}: hira.id is required")
    if not hira.get("title"):
        errors.append(f"{path_hint}: hira.title is required")

    hazards = hira.get("hazards") or []
    controls = hira.get("controls") or []
    legal = hira.get("legal") or []

    if not isinstance(hazards, list) or not hazards:
        errors.append(f"{path_hint}: hazards must be a non-empty list")
    if not isinstance(controls, list) or not controls:
        errors.append(f"{path_hint}: controls must be a non-empty list")

    hazard_ids = {h.get("id") for h in hazards if isinstance(h, dict)}
    control_ids = {c.get("id") for c in controls if isinstance(c, dict)}

    for h in hazards:
        if not isinstance(h, dict):
            errors.append(f"{path_hint}: hazard entry is not a mapping")
            continue
        hid = h.get("id")
        for cid in h.get("controls") or []:
            if cid not in control_ids:
                errors.append(f"{path_hint}: hazard {hid} lists unknown control {cid}")
        rating = h.get("rating") or {}
        for k in ("likelihood", "severity", "category", "RAL"):
            if k not in rating:
                errors.append(f"{path_hint}: hazard {hid} missing rating.{k}")

    for c in controls:
        if not isinstance(c, dict):
            errors.append(f"{path_hint}: control entry is not a mapping")
            continue
        cid = c.get("id")
        hz = c.get("hazard")
        if hz not in hazard_ids:
            errors.append(f"{path_hint}: control {cid} references unknown hazard {hz}")
        # Cross-check: hazard must list this control
        matching = [h for h in hazards if h.get("id") == hz]
        if matching and cid not in (matching[0].get("controls") or []):
            errors.append(
                f"{path_hint}: control {cid} claims hazard {hz} but hazard does not list it"
            )

    for i, item in enumerate(legal):
        if not isinstance(item, dict) or not item.get("ref") or not item.get("text"):
            errors.append(f"{path_hint}: legal[{i}] needs ref and text")

    term_ids = set()
    for t in terms:
        tid = t.get("id")
        if not tid:
            errors.append(f"{path_hint}: term missing id")
            continue
        if tid in term_ids:
            errors.append(f"{path_hint}: duplicate term id {tid}")
        term_ids.add(tid)
        if not t.get("key"):
            errors.append(f"{path_hint}: term {tid} missing key")
        if not t.get("name"):
            errors.append(f"{path_hint}: term {tid} missing name")

    ctx = hira.get("context") or {}
    for group in ("systems", "equipment", "substances"):
        for tid in ctx.get(group) or []:
            if tid not in term_ids:
                errors.append(f"{path_hint}: context.{group} unknown term {tid}")

    return errors


def _term_group_for(
    tid: str,
    ctx: dict[str, Any],
    warnings: list[str],
    doc_id: str,
) -> str:
    hits: list[str] = []
    if tid in (ctx.get("systems") or []):
        hits.append("system")
    if tid in (ctx.get("equipment") or []):
        hits.append("equipment")
    if tid in (ctx.get("substances") or []):
        hits.append("substance")
    if len(hits) > 1:
        warnings.append(
            f"{doc_id}: term {tid} appears in multiple context lists {hits}; "
            "using precedence system > equipment > substance"
        )
    for pref in ("system", "equipment", "substance"):
        if pref in hits:
            return pref
    return "other"


def resolve_doc(
    hira: dict[str, Any],
    terms: list[dict[str, Any]],
    registry: dict[str, dict[str, Any]],
    conflicts: list[ConflictNote],
    warnings: list[str],
    infos: list[str],
) -> tuple[dict[str, str], dict[str, list[dict[str, Any]]], dict[str, str]]:
    doc_id = hira["id"]
    hazard_ids = {h["id"] for h in (hira.get("hazards") or [])}
    control_ids = {c["id"] for c in (hira.get("controls") or [])}
    legal_items = list(hira.get("legal") or [])
    legal_by_fold = {_fold_ref(item.get("ref") or ""): item for item in legal_items}

    term_id_to_key: dict[str, str] = {}
    local_ids = {t["id"] for t in terms}

    for t in terms:
        tid = t["id"]
        key = t["key"]
        if key not in registry:
            raise ValueError(f"{doc_id}: term {tid} key '{key}' missing from registry")
        term_id_to_key[tid] = key

    # needs + context already checked partially in validate; hard-fail unknown ids
    ctx = hira.get("context") or {}
    for group in ("systems", "equipment", "substances"):
        for tid in ctx.get(group) or []:
            if tid not in local_ids:
                raise ValueError(f"{doc_id}: unknown term id {tid} in context.{group}")

    for t in terms:
        for nid in t.get("needs") or []:
            if nid not in local_ids:
                raise ValueError(
                    f"{doc_id}: term {t['id']} needs unknown id {nid}"
                )

    term_groups = {
        t["id"]: _term_group_for(t["id"], ctx, warnings, doc_id) for t in terms
    }

    used_in_resolved: dict[str, list[dict[str, Any]]] = {}
    for t in terms:
        tid = t["id"]
        resolved: list[dict[str, Any]] = []
        for raw in t.get("used_in") or []:
            entry = _resolve_used_in(
                raw,
                doc_id,
                tid,
                hazard_ids,
                control_ids,
                legal_items,
                legal_by_fold,
                conflicts,
                warnings,
                infos,
            )
            resolved.append(entry)
        used_in_resolved[tid] = resolved

    return term_id_to_key, used_in_resolved, term_groups


def _resolve_used_in(
    raw: str,
    doc_id: str,
    term_id: str,
    hazard_ids: set[str],
    control_ids: set[str],
    legal_items: list[dict[str, Any]],
    legal_by_fold: dict[str, dict[str, Any]],
    conflicts: list[ConflictNote],
    warnings: list[str],
    infos: list[str],
) -> dict[str, Any]:
    s = (raw or "").strip()
    low = s.lower()

    if low == "context":
        return {"raw": s, "kind": "context", "target": None, "status": "ok"}

    if low == "legal":
        infos.append(
            f"{doc_id}: term {term_id} used_in 'legal' ignored (covered by CITES / no MENTIONS)"
        )
        return {"raw": s, "kind": "legal_bare", "target": None, "status": "ignored"}

    if _HAZARD_RE.match(s):
        hid = s.upper() if s[0] in "hH" else s
        # normalize to H#
        hid = "H" + s[1:]
        if hid not in hazard_ids:
            conflicts.append(
                ConflictNote(
                    "unresolved_used_in",
                    f"Unknown hazard {s}",
                    doc_id,
                    {"term_id": term_id, "raw": s},
                )
            )
            return {"raw": s, "kind": "hazard", "target": None, "status": "unresolved"}
        return {"raw": s, "kind": "hazard", "target": hid, "status": "ok"}

    if _CONTROL_RE.match(s):
        cid = "C" + s[1:]
        # preserve letter case as in source ids (C1a)
        cid = s[0].upper() + s[1:].lower() if s[0].upper() == "C" else s
        # Prefer exact match from control_ids
        match = None
        for c in control_ids:
            if c.lower() == s.lower():
                match = c
                break
        if not match:
            conflicts.append(
                ConflictNote(
                    "unresolved_used_in",
                    f"Unknown control {s}",
                    doc_id,
                    {"term_id": term_id, "raw": s},
                )
            )
            return {"raw": s, "kind": "control", "target": None, "status": "unresolved"}
        return {"raw": s, "kind": "control", "target": match, "status": "ok"}

    # Legal ref match
    folded = _fold_ref(s)
    if folded in legal_by_fold:
        item = legal_by_fold[folded]
        return {
            "raw": s,
            "kind": "legal",
            "target": item.get("ref"),
            "status": "ok",
        }

    # Close match: substring / token overlap
    best = None
    best_score = 0
    for item in legal_items:
        ref = item.get("ref") or ""
        rf = _fold_ref(ref)
        if not rf:
            continue
        if folded in rf or rf in folded:
            score = min(len(folded), len(rf))
            if score > best_score:
                best_score = score
                best = item
    if best:
        warnings.append(
            f"{doc_id}: term {term_id} used_in '{s}' close-matched legal ref '{best.get('ref')}'"
        )
        return {
            "raw": s,
            "kind": "legal",
            "target": best.get("ref"),
            "status": "close",
        }

    conflicts.append(
        ConflictNote(
            "unresolved_used_in",
            f"Unmatched used_in '{s}'",
            doc_id,
            {"term_id": term_id, "raw": s},
        )
    )
    return {"raw": s, "kind": "unknown", "target": None, "status": "unresolved"}


def _hira_number(doc_id: str) -> int:
    m = re.search(r"(\d+)$", doc_id)
    return int(m.group(1)) if m else 10**9


def merge_terms(
    docs: list[PreparedDoc],
    conflicts: list[ConflictNote],
) -> dict[str, dict[str, Any]]:
    """Build canonical term table across prepared docs (HIRA 1 only today)."""
    # Gather per-key contributions ordered by hira number
    by_key: dict[str, list[tuple[PreparedDoc, dict[str, Any]]]] = {}
    for doc in sorted(docs, key=lambda d: d.n):
        for t in doc.terms_local:
            key = t["key"]
            by_key.setdefault(key, []).append((doc, t))

    merged: dict[str, dict[str, Any]] = {}
    alias_owner: dict[str, str] = {}  # norm alias -> key

    for key, contribs in by_key.items():
        # canonical = first with non-empty sources, else lowest number (already sorted)
        canonical_src = None
        for doc, t in contribs:
            if t.get("sources"):
                canonical_src = (doc, t)
                break
        if canonical_src is None:
            canonical_src = contribs[0]
        base_doc, base = canonical_src

        aliases: list[str] = []
        seen_alias: set[str] = set()
        sources: list[dict[str, Any]] = []
        seen_url: set[str] = set()
        facts: list[dict[str, Any]] = []
        seen_fact: set[tuple[Any, ...]] = set()
        contributing = sorted({d.doc_id for d, _ in contribs}, key=_hira_number)

        meaning = base.get("meaning") or ""
        kind = base.get("kind") or ""
        explanation = base.get("explanation") or ""
        hazard_note = base.get("hazards")  # renamed later
        name = base.get("name") or key

        def add_alias(a: str, from_key: str) -> None:
            na = _norm_alias(a)
            if not na:
                return
            if na in alias_owner and alias_owner[na] != from_key:
                conflicts.append(
                    ConflictNote(
                        "alias_collision",
                        f"Alias '{a}' maps to both '{alias_owner[na]}' and '{from_key}'",
                        details={"alias": a, "keys": [alias_owner[na], from_key]},
                    )
                )
                return
            alias_owner[na] = from_key
            if na not in seen_alias:
                seen_alias.add(na)
                aliases.append(a)

        for a in base.get("aliases") or []:
            add_alias(str(a) if a is not None else "", key)

        for doc, t in contribs:
            if t.get("meaning") and t.get("meaning") != meaning:
                conflicts.append(
                    ConflictNote(
                        "meaning_conflict",
                        f"Different meaning for key '{key}' in {doc.doc_id}",
                        doc.doc_id,
                        {"canonical_from": base_doc.doc_id, "other": t.get("meaning")},
                    )
                )
            if t.get("kind") and t.get("kind") != kind:
                conflicts.append(
                    ConflictNote(
                        "kind_conflict",
                        f"Different kind for key '{key}' in {doc.doc_id}",
                        doc.doc_id,
                        {"canonical": kind, "other": t.get("kind")},
                    )
                )
            for a in t.get("aliases") or []:
                add_alias(str(a) if a is not None else "", key)
            for src in t.get("sources") or []:
                url = (src or {}).get("url") or ""
                if url and url not in seen_url:
                    seen_url.add(url)
                    sources.append(src)
                elif not url and src not in sources:
                    sources.append(src)
            for fact in t.get("facts") or []:
                # fact identity: (fact, unit, basis) — value conflicts logged
                ident = (
                    (fact or {}).get("fact"),
                    (fact or {}).get("unit"),
                    (fact or {}).get("basis"),
                )
                if ident in seen_fact:
                    existing = next(
                        f
                        for f in facts
                        if (
                            f.get("fact"),
                            f.get("unit"),
                            f.get("basis"),
                        )
                        == ident
                    )
                    if existing.get("value") != (fact or {}).get("value"):
                        conflicts.append(
                            ConflictNote(
                                "fact_conflict",
                                f"Different fact value for key '{key}'",
                                doc.doc_id,
                                {"ident": list(ident), "canonical": existing, "other": fact},
                            )
                        )
                    continue
                seen_fact.add(ident)
                facts.append(fact)

            if not explanation and t.get("explanation"):
                explanation = t["explanation"]
            if hazard_note is None and t.get("hazards"):
                hazard_note = t.get("hazards")

        merged[key] = {
            "key": key,
            "name": name,
            "aliases": aliases,
            "kind": kind,
            "meaning": meaning,
            "explanation": explanation,
            "hazard_note": hazard_note,
            "facts": facts,
            "sources": sources,
            "contributing_docs": contributing,
            "doc_count": len(contributing),
            "canonical_from": base_doc.doc_id,
        }

    return merged


def original_section_map(original: dict[str, Any]) -> dict[str, str]:
    """Map source_ref-like labels to verbatim text for cache."""
    out: dict[str, str] = {}
    sections = original.get("sections") or {}
    for _slug, block in sections.items():
        if not isinstance(block, dict):
            continue
        label = block.get("section") or ""
        text = block.get("text") or ""
        # "5.0 Hazard identification" -> also key "5.0"
        m = re.match(r"^(\d+\.\d+)", label.strip())
        if m:
            out[m.group(1)] = text
        out[label] = text

    for c in original.get("controls_flat") or []:
        ref = c.get("source_ref")
        if ref:
            out[str(ref)] = c.get("text_raw") or c.get("text") or ""

    for item in original.get("legal_flat") or []:
        ref = item.get("source_ref")
        if ref:
            out[str(ref)] = item.get("text_raw") or item.get("text") or ""

    return out


def prepare(settings: Settings, hira_ids: list[int] | None = None) -> PrepareResult:
    ids = hira_ids if hira_ids is not None else list(settings.hira_ids)
    for n in ids:
        settings.assert_hira_allowed(n)

    conflicts: list[ConflictNote] = []
    warnings: list[str] = []
    infos: list[str] = []
    failed: list[dict[str, Any]] = []
    registry = read_registry(settings)
    docs: list[PreparedDoc] = []

    for n in sorted(ids):
        try:
            hira, terms, original = read_hira(settings, n)
            errs = validate_hira(hira, terms, str(settings.hira_yaml(n)))
            if errs:
                msg = "Validation failed:\n" + "\n".join(errs)
                log.error("hira_%s skipped: %s", n, msg)
                failed.append({"hira": n, "error": msg})
                continue

            term_id_to_key, used_in_resolved, term_groups = resolve_doc(
                hira, terms, registry, conflicts, warnings, infos
            )

            source_file = original.get("source_file") or settings.hira_yaml(n).name
            blob = json.dumps(
                {"hira": hira, "terms": terms}, sort_keys=True, ensure_ascii=False
            )
            source_hash = hashlib.sha256(blob.encode("utf-8")).hexdigest()

            docs.append(
                PreparedDoc(
                    n=n,
                    doc_id=hira["id"],
                    hira=hira,
                    terms_local=deepcopy(terms),
                    original=original,
                    source_file=str(source_file),
                    source_hash=source_hash,
                    term_id_to_key=term_id_to_key,
                    used_in_resolved=used_in_resolved,
                    term_groups=term_groups,
                )
            )
            log.info("prepared hira_%s (%s terms)", n, len(terms))
        except Exception as exc:
            log.error("hira_%s skipped: %s", n, exc)
            failed.append({"hira": n, "error": str(exc)})

    if not docs:
        raise RuntimeError(
            "No HIRAs prepared successfully. Failures: "
            + json.dumps(failed, ensure_ascii=False)
        )

    merged_terms = merge_terms(docs, conflicts)
    return PrepareResult(
        docs=docs,
        registry=registry,
        merged_terms=merged_terms,
        conflicts=conflicts,
        warnings=warnings,
        infos=infos,
        failed=failed,
    )
