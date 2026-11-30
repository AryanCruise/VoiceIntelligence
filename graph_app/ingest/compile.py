"""Compile prepared HIRAs into nodes/edges, hash, cache embeddings, write JSONL."""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .ai import OpenRouterClient, cosine_similarity
from .config import Settings
from .prepare import (
    ConflictNote,
    PrepareResult,
    PreparedDoc,
    original_section_map,
)

log = logging.getLogger(__name__)


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def embed_hash(anchor_text: str, model_name: str, tmpl_version: str) -> str:
    return sha256_text(f"{anchor_text}|{model_name}|{tmpl_version}")


def _join_skip(parts: Iterable[str | None], sep: str = " ") -> str:
    bits = [p.strip() for p in parts if p and str(p).strip() and str(p).strip() != "None"]
    return sep.join(bits)


def _json_sorted(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def _names_for_ids(doc: PreparedDoc, ids: list[str]) -> str:
    id_to_name = {t["id"]: t.get("name") or t["id"] for t in doc.terms_local}
    return ", ".join(id_to_name.get(i, i) for i in ids)


# ----- Templates (tmpl_v1) -----


def card_document(title: str, summary: str) -> str:
    return _join_skip([f"{title}.", summary])


def card_term(name: str, meaning: str) -> str:
    return f"{name}: {meaning}".strip()


def card_hazard(situation: str, harm: str) -> str:
    return _join_skip([f"{situation}.", f"Harm: {harm}" if harm else None])


def card_control(text: str) -> str:
    return (text or "").strip()


def card_legal(ref: str, text: str) -> str:
    return f"{ref}: {text}".strip()


def anchor_document(doc: PreparedDoc) -> str:
    h = doc.hira
    ctx = h.get("context") or {}
    hazards = h.get("hazards") or []
    hazard_bits = []
    for hz in hazards:
        hazard_bits.append(
            f"{hz.get('situation')} (harm: {hz.get('harm')})"
        )
    conclusion = (h.get("conclusion") or {}).get("action_plan") or ""
    return _join_skip(
        [
            f"{h.get('title')}.",
            _join_skip([h.get("organisation"), h.get("department")], ", ") + "."
            if h.get("organisation") or h.get("department")
            else None,
            ctx.get("summary"),
            f"Activity: {ctx.get('activity')}" if ctx.get("activity") else None,
            f"Scope: {ctx.get('scope')}" if ctx.get("scope") else None,
            f"People at risk: {ctx.get('people_at_risk')}"
            if ctx.get("people_at_risk")
            else None,
            f"Systems: {_names_for_ids(doc, ctx.get('systems') or [])}."
            if ctx.get("systems")
            else None,
            f"Equipment: {_names_for_ids(doc, ctx.get('equipment') or [])}."
            if ctx.get("equipment")
            else None,
            f"Substances: {_names_for_ids(doc, ctx.get('substances') or [])}."
            if ctx.get("substances")
            else None,
            ("Hazards: " + "; ".join(hazard_bits) + ".") if hazard_bits else None,
            f"Conclusion: {conclusion}" if conclusion else None,
        ]
    )


def anchor_term(name: str, aliases: list[str], meaning: str) -> str:
    alias_strs = [str(a) for a in (aliases or []) if a is not None and str(a).strip()]
    if alias_strs:
        alias_part = f", also called {', '.join(alias_strs)}."
    else:
        alias_part = "."
    return _join_skip([f"{name}{alias_part}", meaning])


def anchor_hazard(doc_title: str, situation: str, harm: str, explanation: str) -> str:
    return _join_skip(
        [
            f"Hazard in {doc_title}: {situation}.",
            f"Harm: {harm}." if harm else None,
            explanation,
        ]
    )


def anchor_control(
    doc_title: str, hazard_situation: str, text: str, explanation: str
) -> str:
    return _join_skip(
        [
            f"Control in {doc_title} against the hazard '{hazard_situation}': {text}.",
            explanation,
        ]
    )


def anchor_legal(doc_title: str, ref: str, text: str, requires: str) -> str:
    return _join_skip(
        [
            f"Legal requirement cited in {doc_title}: {ref}.",
            text,
            requires,
        ]
    )


def edge_has_hazard(doc_title: str, situation: str, harm: str) -> tuple[str, str]:
    fwd = f"HIRA '{doc_title}' assesses the hazard '{situation}' (harm: {harm})."
    rev = f"The hazard '{situation}' is assessed in HIRA '{doc_title}'."
    return fwd, rev


def edge_controlled_by(
    doc_title: str, situation: str, control_text: str
) -> tuple[str, str]:
    fwd = (
        f"In '{doc_title}', the hazard '{situation}' is controlled by: {control_text}"
    )
    rev = (
        f"In '{doc_title}', the control '{control_text}' is used against the hazard '{situation}'."
    )
    return fwd, rev


def edge_cites(doc_title: str, ref: str, legal_text: str) -> tuple[str, str]:
    fwd = f"HIRA '{doc_title}' cites {ref}: {legal_text}"
    rev = f"{ref} is cited in HIRA '{doc_title}'."
    return fwd, rev


def edge_uses_term(
    doc_title: str, term_name: str, role: str, meaning: str
) -> tuple[str, str]:
    fwd = f"In HIRA '{doc_title}', {term_name} appears as follows: {role}"
    rev = f"{term_name} ({meaning}) is used in HIRA '{doc_title}': {role}"
    return fwd, rev


def edge_mentions(statement_card: str, term_name: str, meaning: str) -> tuple[str, str]:
    fwd = f"{statement_card} mentions {term_name}."
    rev = f"{term_name} ({meaning}) is mentioned in: {statement_card}"
    return fwd, rev


def edge_needs(term_a: str, term_b: str, meaning_b: str) -> tuple[str, str]:
    fwd = f"To understand {term_a}, you need {term_b}: {meaning_b}"
    rev = f"{term_b} is a prerequisite for understanding {term_a}."
    return fwd, rev


# ----- SQLite cache -----


def init_cache(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embeddings (
            hash TEXT PRIMARY KEY,
            model TEXT NOT NULL,
            dim INTEGER NOT NULL,
            vector TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS original_sections (
            doc_id TEXT NOT NULL,
            source_ref TEXT NOT NULL,
            text TEXT NOT NULL,
            PRIMARY KEY (doc_id, source_ref)
        )
        """
    )
    conn.commit()
    return conn


def cache_get_embedding(conn: sqlite3.Connection, h: str) -> list[float] | None:
    row = conn.execute(
        "SELECT vector FROM embeddings WHERE hash = ?", (h,)
    ).fetchone()
    if not row:
        return None
    return json.loads(row[0])


def cache_put_embedding(
    conn: sqlite3.Connection, h: str, model: str, dim: int, vector: list[float]
) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO embeddings (hash, model, dim, vector) VALUES (?, ?, ?, ?)",
        (h, model, dim, json.dumps(vector)),
    )


def cache_put_sections(
    conn: sqlite3.Connection, doc_id: str, sections: dict[str, str]
) -> None:
    for ref, text in sections.items():
        conn.execute(
            "INSERT OR REPLACE INTO original_sections (doc_id, source_ref, text) VALUES (?, ?, ?)",
            (doc_id, ref, text),
        )


# ----- Compile graph -----


@dataclass
class CompiledGraph:
    nodes: list[dict[str, Any]] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[ConflictNote] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    infos: list[str] = field(default_factory=list)
    model_name: str = ""
    model_calls: int = 0
    content_hashes: dict[str, str] = field(default_factory=dict)  # doc_id -> hash


def _node(
    labels: list[str],
    props: dict[str, Any],
    *,
    card: str,
    anchor_text: str,
    tmpl_version: str,
    ingest_run: str,
) -> dict[str, Any]:
    out = dict(props)
    out["labels"] = labels
    out["card"] = card
    out["anchor_text"] = anchor_text
    out["tmpl_version"] = tmpl_version
    out["ingest_run"] = ingest_run
    out["degree"] = 0
    return out


def _edge(
    rel_type: str,
    start_id: str,
    end_id: str,
    fwd: str,
    rev: str,
    ingest_run: str,
    **extra: Any,
) -> dict[str, Any]:
    if not fwd or not rev or fwd == rev:
        raise ValueError(
            f"Edge {rel_type} {start_id}->{end_id} needs distinct non-empty fwd/rev texts"
        )
    e = {
        "type": rel_type,
        "start_id": start_id,
        "end_id": end_id,
        "fwd_text": fwd,
        "rev_text": rev,
        "ingest_run": ingest_run,
    }
    e.update(extra)
    return e


def compile_graph(
    settings: Settings,
    prepared: PrepareResult,
    *,
    ingest_run: str | None = None,
    client: OpenRouterClient | None = None,
    attach_embeddings: bool = True,
) -> CompiledGraph:
    run_id = ingest_run or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tmpl = settings.tmpl_version
    graph = CompiledGraph(
        conflicts=list(prepared.conflicts),
        warnings=list(prepared.warnings),
        infos=list(prepared.infos),
    )

    # Legal ref -> node id per doc
    legal_id_by_ref: dict[str, dict[str, str]] = {}
    hazard_node: dict[tuple[str, str], dict[str, Any]] = {}
    control_node: dict[tuple[str, str], dict[str, Any]] = {}
    legal_node: dict[tuple[str, str], dict[str, Any]] = {}

    # --- Term nodes from merged table ---
    term_nodes: dict[str, dict[str, Any]] = {}
    for key, mt in prepared.merged_terms.items():
        nid = f"term:{key}"
        aliases = [
            str(a) for a in (mt.get("aliases") or []) if a is not None and str(a).strip()
        ]
        card = card_term(str(mt["name"]), mt.get("meaning") or "")
        at = anchor_term(str(mt["name"]), aliases, mt.get("meaning") or "")
        props = {
            "id": nid,
            "key": key,
            "name": str(mt["name"]),
            "aliases": aliases,
            "aliases_text": " ".join(aliases),
            "kind": mt.get("kind") or "",
            "meaning": mt.get("meaning") or "",
            "explanation": mt.get("explanation") or "",
            "hazard_note": mt.get("hazard_note"),
            "facts_json": _json_sorted(mt.get("facts") or []),
            "sources_json": _json_sorted(mt.get("sources") or []),
            "contributing_docs": list(mt.get("contributing_docs") or []),
            "doc_count": int(mt.get("doc_count") or 0),
        }
        node = _node(
            ["Term", "Anchor"],
            props,
            card=card,
            anchor_text=at,
            tmpl_version=tmpl,
            ingest_run=run_id,
        )
        term_nodes[key] = node
        graph.nodes.append(node)

    # --- Per document ---
    for doc in prepared.docs:
        h = doc.hira
        doc_id = doc.doc_id
        title = h.get("title") or doc_id
        ctx = h.get("context") or {}
        conclusion = h.get("conclusion") or {}

        # Document node
        doc_props = {
            "id": doc_id,
            "ref": h.get("ref"),
            "title": title,
            "organisation": h.get("organisation"),
            "department": h.get("department"),
            "issue_date": h.get("issue_date"),
            "revision_note": h.get("revision_note"),
            "summary": ctx.get("summary"),
            "activity": ctx.get("activity"),
            "scope": ctx.get("scope"),
            "people_at_risk": ctx.get("people_at_risk"),
            "action_plan": conclusion.get("action_plan"),
            "incident_history": conclusion.get("incident_history"),
            "opportunities": conclusion.get("opportunities"),
            "not_stated": list(h.get("not_stated") or []),
            "source_file": doc.source_file,
            "source_hash": doc.source_hash,
        }
        doc_node = _node(
            ["Document", "Anchor"],
            doc_props,
            card=card_document(title, ctx.get("summary") or ""),
            anchor_text=anchor_document(doc),
            tmpl_version=tmpl,
            ingest_run=run_id,
        )
        graph.nodes.append(doc_node)

        # Hazards
        for hz in h.get("hazards") or []:
            hid = hz["id"]
            nid = f"{doc_id}:{hid}"
            rating = hz.get("rating") or {}
            props = {
                "id": nid,
                "doc_id": doc_id,
                "local_id": hid,
                "source_ref": hz.get("source_ref"),
                "situation": hz.get("situation"),
                "harm": hz.get("harm"),
                "explanation": hz.get("explanation"),
                "rating_likelihood": rating.get("likelihood"),
                "rating_severity": rating.get("severity"),
                "rating_category": rating.get("category"),
                "rating_ral": rating.get("RAL"),
            }
            node = _node(
                ["Hazard", "Anchor"],
                props,
                card=card_hazard(hz.get("situation") or "", hz.get("harm") or ""),
                anchor_text=anchor_hazard(
                    title,
                    hz.get("situation") or "",
                    hz.get("harm") or "",
                    hz.get("explanation") or "",
                ),
                tmpl_version=tmpl,
                ingest_run=run_id,
            )
            hazard_node[(doc_id, hid)] = node
            graph.nodes.append(node)
            fwd, rev = edge_has_hazard(title, hz.get("situation") or "", hz.get("harm") or "")
            graph.edges.append(_edge("HAS_HAZARD", doc_id, nid, fwd, rev, run_id))

        # Controls
        for ctrl in h.get("controls") or []:
            cid = ctrl["id"]
            hid = ctrl.get("hazard")
            # agreement already validated
            hz = next(x for x in (h.get("hazards") or []) if x["id"] == hid)
            if cid not in (hz.get("controls") or []):
                raise ValueError(
                    f"{doc_id}: CONTROLLED_BY mismatch for {cid} / {hid}"
                )
            nid = f"{doc_id}:{cid}"
            values = ctrl.get("values")
            props = {
                "id": nid,
                "doc_id": doc_id,
                "hazard_id": f"{doc_id}:{hid}",
                "local_id": cid,
                "source_ref": ctrl.get("source_ref"),
                "text": ctrl.get("text"),
                "explanation": ctrl.get("explanation"),
            }
            if values is not None:
                props["values_json"] = _json_sorted(values)
            node = _node(
                ["Control", "Anchor"],
                props,
                card=card_control(ctrl.get("text") or ""),
                anchor_text=anchor_control(
                    title,
                    hz.get("situation") or "",
                    ctrl.get("text") or "",
                    ctrl.get("explanation") or "",
                ),
                tmpl_version=tmpl,
                ingest_run=run_id,
            )
            control_node[(doc_id, cid)] = node
            graph.nodes.append(node)
            fwd, rev = edge_controlled_by(
                title, hz.get("situation") or "", ctrl.get("text") or ""
            )
            graph.edges.append(
                _edge("CONTROLLED_BY", f"{doc_id}:{hid}", nid, fwd, rev, run_id)
            )

        # Legal
        legal_id_by_ref[doc_id] = {}
        for i, item in enumerate(h.get("legal") or [], start=1):
            local = item.get("id") or f"L{i}"
            nid = f"{doc_id}:{local}"
            ref = item.get("ref") or ""
            props = {
                "id": nid,
                "doc_id": doc_id,
                "ref": ref,
                "source_ref": item.get("source_ref"),
                "text": item.get("text"),
                "requires": item.get("requires"),
            }
            node = _node(
                ["Legal", "Anchor"],
                props,
                card=card_legal(ref, item.get("text") or ""),
                anchor_text=anchor_legal(
                    title, ref, item.get("text") or "", item.get("requires") or ""
                ),
                tmpl_version=tmpl,
                ingest_run=run_id,
            )
            legal_node[(doc_id, ref)] = node
            legal_id_by_ref[doc_id][ref] = nid
            graph.nodes.append(node)
            fwd, rev = edge_cites(title, ref, item.get("text") or "")
            graph.edges.append(_edge("CITES", doc_id, nid, fwd, rev, run_id))

        # USES_TERM for every local term
        for t in doc.terms_local:
            key = t["key"]
            term_nid = f"term:{key}"
            mt = prepared.merged_terms[key]
            role = t.get("role_here") or ""
            group = doc.term_groups.get(t["id"], "other")
            fwd, rev = edge_uses_term(
                title, mt["name"], role, mt.get("meaning") or ""
            )
            graph.edges.append(
                _edge(
                    "USES_TERM",
                    doc_id,
                    term_nid,
                    fwd,
                    rev,
                    run_id,
                    role=role,
                    group=group,
                )
            )

        # MENTIONS from used_in
        for t in doc.terms_local:
            key = t["key"]
            mt = prepared.merged_terms[key]
            term_nid = f"term:{key}"
            for entry in doc.used_in_resolved.get(t["id"], []):
                if entry.get("status") not in ("ok", "close"):
                    continue
                kind = entry.get("kind")
                target = entry.get("target")
                if kind == "context" or kind == "legal_bare":
                    continue
                start_id = None
                statement_card = None
                if kind == "hazard" and target:
                    start_id = f"{doc_id}:{target}"
                    statement_card = hazard_node[(doc_id, target)]["card"]
                elif kind == "control" and target:
                    start_id = f"{doc_id}:{target}"
                    statement_card = control_node[(doc_id, target)]["card"]
                elif kind == "legal" and target:
                    start_id = legal_id_by_ref[doc_id].get(target)
                    if start_id:
                        statement_card = legal_node[(doc_id, target)]["card"]
                if not start_id or not statement_card:
                    continue
                fwd, rev = edge_mentions(
                    statement_card, mt["name"], mt.get("meaning") or ""
                )
                # one relationship per (start, end, type) — dedupe later
                graph.edges.append(
                    _edge(
                        "MENTIONS",
                        start_id,
                        term_nid,
                        fwd,
                        rev,
                        run_id,
                        doc_id=doc_id,
                    )
                )

        # NEEDS from local term needs (accumulate docs on merge below)
        for t in doc.terms_local:
            key_a = t["key"]
            for nid in t.get("needs") or []:
                key_b = doc.term_id_to_key[nid]
                mt_a = prepared.merged_terms[key_a]
                mt_b = prepared.merged_terms[key_b]
                fwd, rev = edge_needs(
                    mt_a["name"], mt_b["name"], mt_b.get("meaning") or ""
                )
                graph.edges.append(
                    _edge(
                        "NEEDS",
                        f"term:{key_a}",
                        f"term:{key_b}",
                        fwd,
                        rev,
                        run_id,
                        docs=[doc_id],
                    )
                )

    # Dedupe edges by (start, end, type); merge NEEDS.docs
    deduped: dict[tuple[str, str, str], dict[str, Any]] = {}
    for e in graph.edges:
        k = (e["start_id"], e["end_id"], e["type"])
        if k not in deduped:
            deduped[k] = e
            if e["type"] == "NEEDS":
                e["docs"] = list(dict.fromkeys(e.get("docs") or []))
        else:
            if e["type"] == "NEEDS":
                docs = list(deduped[k].get("docs") or [])
                for d in e.get("docs") or []:
                    if d not in docs:
                        docs.append(d)
                deduped[k]["docs"] = docs
    graph.edges = list(deduped.values())

    # Content hash per document (nodes+edges involving that doc)
    for doc in prepared.docs:
        related = []
        for n in graph.nodes:
            if n["id"] == doc.doc_id or n.get("doc_id") == doc.doc_id:
                related.append({"node": {k: v for k, v in n.items() if k != "embedding"}})
            if n["id"].startswith("term:"):
                key = n["id"][len("term:") :]
                if doc.doc_id in (n.get("contributing_docs") or []):
                    related.append(
                        {"term": {k: v for k, v in n.items() if k != "embedding"}}
                    )
        for e in graph.edges:
            if (
                e["start_id"] == doc.doc_id
                or e["end_id"].startswith(f"{doc.doc_id}:")
                or e.get("doc_id") == doc.doc_id
                or (e["type"] == "USES_TERM" and e["start_id"] == doc.doc_id)
                or (
                    e["type"] == "NEEDS"
                    and doc.doc_id in (e.get("docs") or [])
                )
            ):
                related.append({"edge": e})
        graph.content_hashes[doc.doc_id] = sha256_text(
            _json_sorted(related)
        )

    if attach_embeddings:
        _attach_embeddings(settings, graph, prepared, client)

    return graph


def _attach_embeddings(
    settings: Settings,
    graph: CompiledGraph,
    prepared: PrepareResult,
    client: OpenRouterClient | None,
) -> None:
    conn = init_cache(settings.cache_path)
    try:
        for doc in prepared.docs:
            cache_put_sections(conn, doc.doc_id, original_section_map(doc.original))
        conn.commit()

        ai = client or OpenRouterClient(settings)
        model_name = settings.embedding_model
        if settings.embed_tier == "fake":
            model_name = "fake"

        pending_texts: list[str] = []
        pending_hashes: list[str] = []
        pending_nodes: list[dict[str, Any]] = []

        for node in graph.nodes:
            at = node["anchor_text"]
            h = embed_hash(at, model_name, settings.tmpl_version)
            node["embed_hash"] = h
            cached = cache_get_embedding(conn, h)
            if cached is not None:
                if len(cached) != settings.embedding_dim:
                    raise RuntimeError(
                        f"Cached vector dim {len(cached)} != configured {settings.embedding_dim}"
                    )
                node["embedding"] = cached
            else:
                pending_texts.append(at)
                pending_hashes.append(h)
                pending_nodes.append(node)

        batch = settings.embed_batch_size
        calls_before = ai.model_calls
        for i in range(0, len(pending_texts), batch):
            chunk_texts = pending_texts[i : i + batch]
            chunk_hashes = pending_hashes[i : i + batch]
            chunk_nodes = pending_nodes[i : i + batch]
            vectors, spec = ai.embed(chunk_texts, tier=settings.embed_tier)
            graph.model_name = spec.model
            for node, h, vec in zip(chunk_nodes, chunk_hashes, vectors):
                if len(vec) != settings.embedding_dim:
                    raise RuntimeError(
                        f"Embedding dim {len(vec)} != configured {settings.embedding_dim}"
                    )
                node["embedding"] = vec
                cache_put_embedding(conn, h, spec.model, settings.embedding_dim, vec)
            conn.commit()

        graph.model_calls = ai.model_calls - calls_before
        if not graph.model_name:
            graph.model_name = model_name

        # Near-duplicate term pairs (review only)
        term_nodes = [n for n in graph.nodes if "Term" in n.get("labels", [])]
        thr = settings.near_dup_threshold
        for i in range(len(term_nodes)):
            for j in range(i + 1, len(term_nodes)):
                a, b = term_nodes[i], term_nodes[j]
                sim = cosine_similarity(a["embedding"], b["embedding"])
                if sim >= thr:
                    graph.conflicts.append(
                        ConflictNote(
                            "near_duplicate_terms",
                            f"Terms '{a.get('key')}' and '{b.get('key')}' similarity {sim:.4f}",
                            details={
                                "a": a.get("key"),
                                "b": b.get("key"),
                                "similarity": sim,
                            },
                        )
                    )
    finally:
        conn.close()


def write_compiled(
    settings: Settings,
    graph: CompiledGraph,
    *,
    include_vectors_in_jsonl: bool = False,
) -> dict[str, Path]:
    """Write nodes.jsonl, edges.jsonl, conflicts.md under build/compiled."""
    out_dir = settings.compiled_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    nodes_path = out_dir / "nodes.jsonl"
    edges_path = out_dir / "edges.jsonl"
    conflicts_path = out_dir / "conflicts.md"

    with nodes_path.open("w", encoding="utf-8") as f:
        for n in graph.nodes:
            row = {k: v for k, v in n.items() if include_vectors_in_jsonl or k != "embedding"}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with edges_path.open("w", encoding="utf-8") as f:
        for e in graph.edges:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    lines = ["# Conflicts and unresolved references", ""]
    if not graph.conflicts:
        lines.append("_None._")
    else:
        for c in graph.conflicts:
            loc = f" ({c.doc_id})" if c.doc_id else ""
            lines.append(f"- **{c.kind}**{loc}: {c.message}")
            if c.details:
                lines.append(f"  - details: `{json.dumps(c.details, ensure_ascii=False)}`")
    conflicts_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "nodes": nodes_path,
        "edges": edges_path,
        "conflicts": conflicts_path,
    }


def write_run_manifest(
    settings: Settings,
    *,
    run_id: str,
    graph: CompiledGraph,
    prepared: PrepareResult,
    timings: dict[str, float] | None = None,
    extra: dict[str, Any] | None = None,
) -> Path:
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.runs_dir / f"{run_id}.json"
    counts = {
        "documents": sum(1 for n in graph.nodes if "Document" in n.get("labels", [])),
        "hazards": sum(1 for n in graph.nodes if "Hazard" in n.get("labels", [])),
        "controls": sum(1 for n in graph.nodes if "Control" in n.get("labels", [])),
        "legal": sum(1 for n in graph.nodes if "Legal" in n.get("labels", [])),
        "terms": sum(1 for n in graph.nodes if "Term" in n.get("labels", [])),
        "edges": len(graph.edges),
        "conflicts": len(graph.conflicts),
    }
    payload = {
        "run_id": run_id,
        "tmpl_version": settings.tmpl_version,
        "schema_version": settings.schema_version,
        "embedding_model": graph.model_name or settings.embedding_model,
        "embedding_dim": settings.embedding_dim,
        "scope_hira_ids": list(settings.hira_ids),
        "docs": [d.doc_id for d in prepared.docs],
        "counts": counts,
        "content_hashes": graph.content_hashes,
        "warnings": graph.warnings,
        "infos": graph.infos,
        "model_calls": graph.model_calls,
        "timings": timings or {},
        "paths": {
            "output_v2": str(settings.output_v2),
            "work_v2": str(settings.work_v2),
            "build_dir": str(settings.build_dir),
        },
    }
    if extra:
        payload.update(extra)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
