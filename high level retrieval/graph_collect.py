"""Collect every linked unit for top-k HIRAs and build query-time rerank_text."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _s(value: Any) -> str | None:
    """Return stripped string or None; never the literal 'None'."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text == "None":
        return None
    return text


def _join_parts(*parts: str | None) -> str:
    return " ".join(p for p in parts if p)


def hazard_rerank_text(doc_title: str | None, situation: str | None, harm: str | None) -> str:
    title = _s(doc_title) or ""
    sit = _s(situation)
    harm_s = _s(harm)
    chunks: list[str] = []
    if title:
        chunks.append(f"{title}.")
    if sit:
        chunks.append(f"Hazard: {sit}.")
    if harm_s:
        chunks.append(f"Harm: {harm_s}")
    return _join_parts(*chunks).rstrip(".")


def control_rerank_text(
    doc_title: str | None, parent_situation: str | None, text: str | None
) -> str:
    title = _s(doc_title) or ""
    sit = _s(parent_situation)
    ctrl = _s(text)
    chunks: list[str] = []
    if title:
        chunks.append(f"{title}.")
    if sit:
        chunks.append(f"Hazard: {sit}.")
    if ctrl:
        chunks.append(f"Control: {ctrl}")
    return _join_parts(*chunks).rstrip(".")


def legal_rerank_text(doc_title: str | None, ref: str | None, text: str | None) -> str:
    title = _s(doc_title) or ""
    ref_s = _s(ref)
    text_s = _s(text)
    chunks: list[str] = []
    if title:
        chunks.append(f"{title}.")
    if ref_s and text_s:
        chunks.append(f"Legal requirement {ref_s}: {text_s}")
    elif ref_s:
        chunks.append(f"Legal requirement {ref_s}")
    elif text_s:
        chunks.append(f"Legal requirement: {text_s}")
    return _join_parts(*chunks)


def term_rerank_text(
    doc_title: str | None,
    name: str | None,
    meaning: str | None,
    role: str | None,
) -> str:
    title = _s(doc_title) or ""
    name_s = _s(name)
    meaning_s = _s(meaning)
    role_s = _s(role)
    chunks: list[str] = []
    if title:
        chunks.append(f"{title}.")
    mid = ""
    if name_s and meaning_s:
        mid = f"{name_s}: {meaning_s}."
    elif name_s:
        mid = f"{name_s}."
    elif meaning_s:
        mid = f"{meaning_s}."
    if mid:
        chunks.append(mid)
    if role_s:
        chunks.append(f"Role in this HIRA: {role_s}")
    return _join_parts(*chunks)


@dataclass
class Unit:
    """One scorable graph item linked to a HIRA Document."""

    unit_id: str
    type: str  # hazard | control | legal | term
    doc_id: str
    fields: dict[str, Any]
    rerank_text: str
    parent_hazard_id: str | None = None
    score: float | None = None


@dataclass
class DocBundle:
    """All units collected for one Document hit."""

    doc_id: str
    title: str | None
    ref: str | None
    organisation: str | None
    department: str | None
    issue_date: str | None
    summary: str | None
    vector_similarity: float
    units: list[Unit] = field(default_factory=list)
    hazards_raw: list[dict[str, Any]] = field(default_factory=list)


def collect_units_for_docs(
    store: Any,
    doc_hits: list[dict[str, Any]],
) -> list[DocBundle]:
    """Fetch hazards/controls, legal, terms in separate queries; build Units."""
    if not doc_hits:
        return []

    doc_ids = [h["id"] for h in doc_hits if h.get("id")]
    if not doc_ids:
        return []

    by_id = {h["id"]: h for h in doc_hits}
    bundles: dict[str, DocBundle] = {}
    for did in doc_ids:
        hit = by_id[did]
        bundles[did] = DocBundle(
            doc_id=did,
            title=_s(hit.get("title")),
            ref=_s(hit.get("ref")),
            organisation=_s(hit.get("organisation")),
            department=_s(hit.get("department")),
            issue_date=_s(hit.get("issue_date")),
            summary=_s(hit.get("summary")),
            vector_similarity=float(hit.get("score") or 0.0),
        )

    hazard_rows = store.fetch_hazards_and_controls(doc_ids)
    for row in hazard_rows:
        did = row["doc_id"]
        bundle = bundles[did]
        title = _s(row.get("doc_title")) or bundle.title
        hid = row["id"]
        situation = _s(row.get("situation"))
        harm = _s(row.get("harm"))
        hz_fields = {
            "id": hid,
            "local_id": _s(row.get("local_id")),
            "situation": situation,
            "harm": harm,
            "explanation": _s(row.get("explanation")),
            "rating_likelihood": _s(row.get("rating_likelihood")),
            "rating_severity": _s(row.get("rating_severity")),
            "rating_category": _s(row.get("rating_category")),
            "rating_ral": _s(row.get("rating_ral")),
            "source_ref": _s(row.get("source_ref")),
        }
        bundle.hazards_raw.append({"fields": hz_fields, "controls": row.get("controls") or []})
        bundle.units.append(
            Unit(
                unit_id=hid,
                type="hazard",
                doc_id=did,
                fields=hz_fields,
                rerank_text=hazard_rerank_text(title, situation, harm),
            )
        )
        for c in row.get("controls") or []:
            if not c or not c.get("id"):
                continue
            cid = c["id"]
            ctext = _s(c.get("text"))
            c_fields = {
                "id": cid,
                "hazard_id": hid,
                "text": ctext,
                "explanation": _s(c.get("explanation")),
                "source_ref": _s(c.get("source_ref")),
            }
            bundle.units.append(
                Unit(
                    unit_id=cid,
                    type="control",
                    doc_id=did,
                    fields=c_fields,
                    rerank_text=control_rerank_text(title, situation, ctext),
                    parent_hazard_id=hid,
                )
            )

    for row in store.fetch_legal(doc_ids):
        did = row["doc_id"]
        bundle = bundles[did]
        title = _s(row.get("doc_title")) or bundle.title
        lid = row["id"]
        ref = _s(row.get("ref"))
        text = _s(row.get("text"))
        fields = {
            "id": lid,
            "ref": ref,
            "text": text,
            "requires": _s(row.get("requires")),
            "source_ref": _s(row.get("source_ref")),
        }
        bundle.units.append(
            Unit(
                unit_id=lid,
                type="legal",
                doc_id=did,
                fields=fields,
                rerank_text=legal_rerank_text(title, ref, text),
            )
        )

    for row in store.fetch_terms(doc_ids):
        did = row["doc_id"]
        bundle = bundles[did]
        title = _s(row.get("doc_title")) or bundle.title
        key = _s(row.get("key")) or ""
        name = _s(row.get("name"))
        meaning = _s(row.get("meaning"))
        role = _s(row.get("role"))
        # unit_id unique per (term, HIRA) pair
        unit_id = f"{did}:term:{key}"
        fields = {
            "key": key,
            "name": name,
            "kind": _s(row.get("kind")),
            "meaning": meaning,
            "explanation": _s(row.get("explanation")),
            "role": role,
            "group": _s(row.get("group")),
        }
        bundle.units.append(
            Unit(
                unit_id=unit_id,
                type="term",
                doc_id=did,
                fields=fields,
                rerank_text=term_rerank_text(title, name, meaning, role),
            )
        )

    return [bundles[did] for did in doc_ids]
