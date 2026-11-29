"""Threshold selection, nesting, caps, and YAML answer-pack serialization."""

from __future__ import annotations

from typing import Any

import yaml

from .graph_collect import DocBundle, Unit


class _LiteralStr(str):
    """Force PyYAML block scalar for multi-line / long verbatim text."""


def _literal_representer(dumper: yaml.Dumper, data: _LiteralStr):
    style = "|" if "\n" in data else ("|" if len(data) > 80 else None)
    if style:
        return dumper.represent_scalar("tag:yaml.org,2002:str", str(data), style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", str(data))


yaml.add_representer(_LiteralStr, _literal_representer)


def _maybe_block(value: str | None) -> Any:
    if value is None:
        return None
    if "\n" in value or len(value) > 80:
        return _LiteralStr(value)
    return value


def _omit_none(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


def compile_answer_pack(
    query: str,
    bundles: list[DocBundle],
    *,
    threshold: float,
    vector_top_k: int,
    reranker_label: str,
    max_units_total: int = 40,
    max_units_per_hira: int = 25,
) -> dict[str, Any]:
    """Apply threshold + caps; return pack dict ready for YAML."""
    units_scored = sum(len(b.units) for b in bundles)

    # Score must already be set on each unit.
    candidates: list[tuple[DocBundle, Unit]] = []
    for bundle in bundles:
        for unit in bundle.units:
            if unit.score is None:
                raise RuntimeError(f"unit {unit.unit_id} has no score")
            if unit.score >= threshold:
                candidates.append((bundle, unit))

    # Cap per HIRA then total: keep highest-scoring units.
    by_doc: dict[str, list[tuple[DocBundle, Unit]]] = {}
    for bundle, unit in candidates:
        by_doc.setdefault(bundle.doc_id, []).append((bundle, unit))

    kept: list[tuple[DocBundle, Unit]] = []
    truncated = 0
    for doc_id, items in by_doc.items():
        items.sort(key=lambda x: float(x[1].score or 0.0), reverse=True)
        if len(items) > max_units_per_hira:
            truncated += len(items) - max_units_per_hira
            items = items[:max_units_per_hira]
        kept.extend(items)

    kept.sort(key=lambda x: float(x[1].score or 0.0), reverse=True)
    if len(kept) > max_units_total:
        truncated += len(kept) - max_units_total
        kept = kept[:max_units_total]

    kept_ids = {(b.doc_id, u.unit_id) for b, u in kept}
    passing_by_doc: dict[str, list[Unit]] = {}
    bundle_by_id = {b.doc_id: b for b in bundles}
    for bundle, unit in kept:
        passing_by_doc.setdefault(bundle.doc_id, []).append(unit)

    # HIRA relevance ranking
    ranked_docs: list[tuple[float, int, float, str]] = []
    for doc_id, units in passing_by_doc.items():
        relevance = max(float(u.score or 0.0) for u in units)
        n_pass = len(units)
        vec = bundle_by_id[doc_id].vector_similarity
        ranked_docs.append((relevance, n_pass, vec, doc_id))
    ranked_docs.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)

    results: list[dict[str, Any]] = []
    for rank, (relevance, n_pass, _vec, doc_id) in enumerate(ranked_docs, start=1):
        bundle = bundle_by_id[doc_id]
        passed_units = passing_by_doc[doc_id]
        passed_set = {u.unit_id for u in passed_units}
        score_map = {u.unit_id: float(u.score or 0.0) for u in passed_units}

        # Hazard → controls nesting
        hazard_units = {
            u.unit_id: u for u in bundle.units if u.type == "hazard"
        }
        control_units = [u for u in bundle.units if u.type == "control"]
        passing_controls = [u for u in control_units if u.unit_id in passed_set]

        # Hazards to include: passed OR needed as context for a passing control
        needed_hazard_ids: set[str] = set()
        for u in passed_units:
            if u.type == "hazard":
                needed_hazard_ids.add(u.unit_id)
        for u in passing_controls:
            if u.parent_hazard_id:
                needed_hazard_ids.add(u.parent_hazard_id)

        hazards_out: list[dict[str, Any]] = []
        for hid in needed_hazard_ids:
            hz = hazard_units.get(hid)
            if hz is None:
                # Reconstruct from fields on control's sibling if missing
                continue
            hz_passed = hid in passed_set
            rating = _omit_none(
                {
                    "likelihood": hz.fields.get("rating_likelihood"),
                    "severity": hz.fields.get("rating_severity"),
                    "category": hz.fields.get("rating_category"),
                    "ral": hz.fields.get("rating_ral"),
                }
            )
            hz_entry: dict[str, Any] = _omit_none(
                {
                    "id": hz.fields.get("id"),
                    "situation": _maybe_block(hz.fields.get("situation")),
                    "harm": _maybe_block(hz.fields.get("harm")),
                    "explanation": _maybe_block(hz.fields.get("explanation")),
                    "rating": rating or None,
                    "source_ref": hz.fields.get("source_ref"),
                    "score": score_map.get(hid) if hz_passed else None,
                    "context_only": (not hz_passed),
                }
            )
            # Always set context_only explicitly
            hz_entry["context_only"] = not hz_passed
            if hz_passed:
                hz_entry["score"] = score_map[hid]
            else:
                hz_entry.pop("score", None)

            ctrls_out: list[dict[str, Any]] = []
            child_controls = [
                u
                for u in passing_controls
                if u.parent_hazard_id == hid
            ]
            child_controls.sort(key=lambda u: float(u.score or 0.0), reverse=True)
            for c in child_controls:
                ctrls_out.append(
                    _omit_none(
                        {
                            "id": c.fields.get("id"),
                            "text": _maybe_block(c.fields.get("text")),
                            "explanation": _maybe_block(c.fields.get("explanation")),
                            "source_ref": c.fields.get("source_ref"),
                            "score": float(c.score or 0.0),
                        }
                    )
                )
            if ctrls_out:
                hz_entry["controls"] = ctrls_out
            hazards_out.append(hz_entry)

        # Order hazards by score (context_only last / by best child)
        def _hz_sort_key(h: dict[str, Any]) -> tuple:
            if h.get("context_only"):
                child_scores = [
                    float(c.get("score") or 0.0) for c in h.get("controls") or []
                ]
                return (0.0, max(child_scores) if child_scores else 0.0)
            return (float(h.get("score") or 0.0), 0.0)

        hazards_out.sort(key=_hz_sort_key, reverse=True)

        legal_out: list[dict[str, Any]] = []
        for u in sorted(
            (x for x in passed_units if x.type == "legal"),
            key=lambda x: float(x.score or 0.0),
            reverse=True,
        ):
            legal_out.append(
                _omit_none(
                    {
                        "id": u.fields.get("id"),
                        "ref": u.fields.get("ref"),
                        "text": _maybe_block(u.fields.get("text")),
                        "requires": _maybe_block(u.fields.get("requires")),
                        "source_ref": u.fields.get("source_ref"),
                        "score": float(u.score or 0.0),
                    }
                )
            )

        terms_out: list[dict[str, Any]] = []
        for u in sorted(
            (x for x in passed_units if x.type == "term"),
            key=lambda x: float(x.score or 0.0),
            reverse=True,
        ):
            terms_out.append(
                _omit_none(
                    {
                        "key": u.fields.get("key"),
                        "name": u.fields.get("name"),
                        "kind": u.fields.get("kind"),
                        "meaning": _maybe_block(u.fields.get("meaning")),
                        "role_in_this_hira": _maybe_block(u.fields.get("role")),
                        "score": float(u.score or 0.0),
                    }
                )
            )

        entry: dict[str, Any] = _omit_none(
            {
                "rank": rank,
                "doc_id": bundle.doc_id,
                "ref": bundle.ref,
                "title": _maybe_block(bundle.title),
                "organisation": bundle.organisation,
                "department": bundle.department,
                "issue_date": bundle.issue_date,
                "summary": _maybe_block(bundle.summary),
                "vector_similarity": round(bundle.vector_similarity, 4),
                "relevance": round(relevance, 4),
                "passed_units": n_pass,
            }
        )
        if hazards_out:
            entry["hazards"] = hazards_out
        if legal_out:
            entry["legal"] = legal_out
        if terms_out:
            entry["terms"] = terms_out
        results.append(entry)

    retrieved_without = [
        b.doc_id for b in bundles if b.doc_id not in passing_by_doc
    ]
    units_passed = len(kept)
    below = max(0, units_scored - len(candidates))

    pack: dict[str, Any] = {
        "query": query,
        "matches": bool(results),
        "settings": {
            "vector_top_k": vector_top_k,
            "reranker": reranker_label,
            "threshold": threshold,
            "units_scored": units_scored,
            "units_passed": units_passed,
        },
        "results": results,
        "omitted": {
            "below_threshold_units": below,
            "truncated_units": truncated,
            "retrieved_hiras_without_matches": retrieved_without,
        },
    }
    # silence unused
    _ = kept_ids
    return pack


def pack_to_yaml(pack: dict[str, Any]) -> str:
    return yaml.dump(
        pack,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )


def pack_to_jsonable(pack: dict[str, Any]) -> dict[str, Any]:
    """Convert _LiteralStr back to plain str for JSON."""

    def walk(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [walk(v) for v in obj]
        if isinstance(obj, _LiteralStr):
            return str(obj)
        return obj

    return walk(pack)
