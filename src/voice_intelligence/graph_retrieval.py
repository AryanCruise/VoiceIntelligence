from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from voice_intelligence import stage_log
from voice_intelligence.store import RetrievedChunk

_THIS_DIR = Path(__file__).resolve().parent
_CANDIDATE_ROOTS = [_THIS_DIR.parents[1], _THIS_DIR.parents[2]]
for _root in _CANDIDATE_ROOTS:
    if (_root / "high_level_retrieval").exists() and (_root / "ingest").exists():
        if str(_root) not in sys.path:
            sys.path.insert(0, str(_root))
        break

from high_level_retrieval.compile_pack import compile_answer_pack, pack_to_yaml
from high_level_retrieval.config import HighLevelConfig, RerankConfig
from high_level_retrieval.graph_collect import collect_units_for_docs
from high_level_retrieval.neo4j_client import Neo4jDocumentStore
from high_level_retrieval.reranker import FakeReranker
from high_level_retrieval.tools import search_hira_high_dict
from ingest import db as neo_db
from ingest.ai import FAKE_MODEL, OpenRouterClient, cosine_similarity, fake_embed
from ingest.compile import compile_graph
from ingest.config import Settings as IngestSettings, load_settings
from ingest.prepare import prepare

_CACHED_OFFLINE_GRAPH: tuple[IngestSettings, Any] | None = None
_NEO4J_BOOTSTRAPPED: bool = False
_NEO4J_UNREACHABLE: bool = False


def _is_neo4j_tcp_reachable(uri: str, timeout: float = 0.35) -> bool:
    import socket
    from urllib.parse import urlparse

    try:
        parsed = urlparse(uri)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 7687
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


@dataclass
class GraphRetrievalResult:
    chunks: list[RetrievedChunk]
    pack: dict[str, Any]
    yaml_text: str


def _resolve_neo4j_settings() -> IngestSettings:
    settings = load_settings()
    if not settings.neo4j_uri:
        settings.neo4j_uri = os.getenv("NEO4J_URI") or "bolt://127.0.0.1:7687"
    if not settings.neo4j_username:
        settings.neo4j_username = os.getenv("NEO4J_USERNAME") or "neo4j"
    if not settings.neo4j_password:
        settings.neo4j_password = os.getenv("NEO4J_PASSWORD") or "voiceintelligence"
    return settings


def _ensure_neo4j_database_and_loaded(settings: IngestSettings) -> bool:
    global _NEO4J_BOOTSTRAPPED, _NEO4J_UNREACHABLE
    if _NEO4J_BOOTSTRAPPED:
        return True
    if _NEO4J_UNREACHABLE:
        raise RuntimeError("Neo4j TCP endpoint unreachable (cached fast-fail)")
    if not _is_neo4j_tcp_reachable(settings.neo4j_uri):
        _NEO4J_UNREACHABLE = True
        raise RuntimeError(f"Neo4j TCP endpoint not listening at {settings.neo4j_uri}")
    cfg = HighLevelConfig(settings=settings)
    store = Neo4jDocumentStore(cfg)
    try:
        try:
            count = store.count_documents()
        except Exception as exc:
            if "DatabaseNotFound" in str(exc) or "database does not exist" in str(exc).lower():
                settings.neo4j_database = "neo4j"
                os.environ["NEO4J_DATABASE"] = "neo4j"
                cfg = HighLevelConfig(settings=settings)
                store.close()
                store = Neo4jDocumentStore(cfg)
                count = store.count_documents()
            else:
                raise

        if count > 0:
            try:
                store.ensure_doc_index()
                _NEO4J_BOOTSTRAPPED = True
                return True
            except Exception:
                pass

        has_or_key = (settings.openrouter_api_key or "").strip().startswith("sk-or-")
        if not has_or_key:
            settings.embed_tier = "fake"
            settings.embedding_model = FAKE_MODEL
        model_name = FAKE_MODEL if settings.embed_tier == "fake" else settings.embedding_model
        neo_db.init_schema(settings, model_name=model_name, rebuild=True)
        prepared = prepare(settings, list(settings.hira_ids))
        graph = compile_graph(settings, prepared, client=OpenRouterClient(settings))
        neo_db.load_graph(settings, graph)
        neo_db.wait_indexes(settings)
        _NEO4J_BOOTSTRAPPED = True
        return True
    finally:
        store.close()


def _text_join(*parts: Any) -> str:
    lines: list[str] = []
    for p in parts:
        if p is None:
            continue
        s = str(p).strip()
        if s and s != "None":
            lines.append(s)
    return "\n".join(lines)


def pack_to_chunks(pack: dict[str, Any]) -> list[RetrievedChunk]:
    chunks: list[RetrievedChunk] = []
    if not pack.get("matches"):
        return chunks

    for result in pack.get("results") or []:
        doc_id = str(result.get("doc_id") or "")
        ref = str(result.get("ref") or doc_id)
        title = str(result.get("title") or doc_id)
        department = str(result.get("department") or "")
        score = float(result.get("relevance") or 0.0)
        distance = max(0.0, 1.0 - score)

        summary_text = _text_join(
            f"Document ID: {ref} ({doc_id})",
            f"Title: {title}",
            f"Department: {department}" if department else None,
            f"Organisation: {result.get('organisation')}" if result.get("organisation") else None,
            str(result.get("summary") or ""),
        )
        if summary_text:
            chunks.append(
                RetrievedChunk(
                    chunk_id=f"{doc_id}:summary",
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk",
                    source_tier="hira_verbatim",
                    safety_critical=False,
                    text=summary_text,
                    distance=distance + 0.02,
                )
            )

        for hz in result.get("hazards") or []:
            hz_id = str(hz.get("id") or f"{doc_id}:hazard")
            rating = hz.get("rating") or {}
            rating_line = _text_join(
                f"Risk Rating: likelihood={rating.get('likelihood')}, severity={rating.get('severity')}, category={rating.get('category')}, RAL={rating.get('ral')}"
                if any(rating.values())
                else None
            )
            hz_text = _text_join(
                f"Document ID: {ref} ({doc_id})",
                f"Situation: {hz.get('situation')}" if hz.get("situation") else None,
                f"Harm: {hz.get('harm')}" if hz.get("harm") else None,
                f"Explanation: {hz.get('explanation')}" if hz.get("explanation") else None,
                rating_line if rating_line else None,
            )
            if hz_text:
                chunks.append(
                    RetrievedChunk(
                        chunk_id=hz_id,
                        doc_id=doc_id,
                        title=title,
                        department=department,
                        section="hazard",
                        source_tier="hira_verbatim",
                        safety_critical=True,
                        text=hz_text,
                        distance=distance
                        if not hz.get("context_only")
                        else distance + 0.05,
                    )
                )
            for ctrl in hz.get("controls") or []:
                cid = str(ctrl.get("id") or f"{hz_id}:control")
                c_text = _text_join(
                    f"Document ID: {ref} ({doc_id})",
                    ctrl.get("text"),
                    f"Explanation: {ctrl.get('explanation')}"
                    if ctrl.get("explanation")
                    else None,
                )
                if not c_text:
                    continue
                c_score = float(ctrl.get("score") or score)
                chunks.append(
                    RetrievedChunk(
                        chunk_id=cid,
                        doc_id=doc_id,
                        title=title,
                        department=department,
                        section="control",
                        source_tier="hira_verbatim",
                        safety_critical=True,
                        text=c_text,
                        distance=max(0.0, 1.0 - c_score),
                    )
                )

        for legal in result.get("legal") or []:
            lid = str(legal.get("id") or f"{doc_id}:legal")
            l_text = _text_join(
                f"Document ID: {ref} ({doc_id})",
                f"Ref: {legal.get('ref')}" if legal.get("ref") else None,
                legal.get("text"),
                f"Requires: {legal.get('requires')}" if legal.get("requires") else None,
            )
            if not l_text:
                continue
            l_score = float(legal.get("score") or score)
            chunks.append(
                RetrievedChunk(
                    chunk_id=lid,
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="legal",
                    source_tier="hira_verbatim",
                    safety_critical=True,
                    text=l_text,
                    distance=max(0.0, 1.0 - l_score),
                )
            )

        for term in result.get("terms") or []:
            key = str(term.get("key") or "term")
            tid = f"{doc_id}:term:{key}"
            t_text = _text_join(
                f"Document ID: {ref} ({doc_id})",
                f"Name: {term.get('name')}" if term.get("name") else None,
                term.get("meaning"),
                f"Role in this HIRA: {term.get('role_in_this_hira')}"
                if term.get("role_in_this_hira")
                else None,
            )
            if not t_text:
                continue
            t_score = float(term.get("score") or score)
            chunks.append(
                RetrievedChunk(
                    chunk_id=tid,
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="term",
                    source_tier="hira_verbatim",
                    safety_critical=False,
                    text=t_text,
                    distance=max(0.0, 1.0 - t_score),
                )
            )

    chunks.sort(key=lambda c: c.distance)
    return chunks


class _InMemoryGraphStore:
    def __init__(self, graph: Any) -> None:
        self.nodes_by_id = {(n.get("id") or n.get("key")): n for n in graph.nodes}
        self.edges_from: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for e in graph.edges:
            self.edges_from.setdefault((str(e.get("start_id")), str(e.get("type"))), []).append(e)

    def fetch_hazards_and_controls(self, doc_ids: list[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for did in doc_ids:
            d = self.nodes_by_id.get(did) or {}
            d_title = d.get("title") or did
            for he in self.edges_from.get((did, "HAS_HAZARD"), []):
                hn = self.nodes_by_id.get(he.get("end_id"))
                if not hn:
                    continue
                hid = str(hn.get("id"))
                ctrls = []
                for ce in self.edges_from.get((hid, "CONTROLLED_BY"), []):
                    cn = self.nodes_by_id.get(ce.get("end_id"))
                    if not cn:
                        continue
                    ctrls.append(
                        {
                            "id": cn.get("id"),
                            "hazard_id": hid,
                            "text": cn.get("text"),
                            "explanation": cn.get("explanation"),
                            "source_ref": cn.get("source_ref"),
                            "values_json": cn.get("values_json"),
                        }
                    )
                rows.append(
                    {
                        "doc_id": did,
                        "doc_title": d_title,
                        "id": hid,
                        "local_id": hn.get("local_id"),
                        "situation": hn.get("situation"),
                        "harm": hn.get("harm"),
                        "explanation": hn.get("explanation"),
                        "rating_likelihood": hn.get("rating_likelihood"),
                        "rating_severity": hn.get("rating_severity"),
                        "rating_category": hn.get("rating_category"),
                        "rating_ral": hn.get("rating_ral"),
                        "source_ref": hn.get("source_ref"),
                        "controls": ctrls,
                    }
                )
        return rows

    def fetch_legal(self, doc_ids: list[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for did in doc_ids:
            d = self.nodes_by_id.get(did) or {}
            d_title = d.get("title") or did
            for le in self.edges_from.get((did, "CITES"), []):
                ln = self.nodes_by_id.get(le.get("end_id"))
                if not ln:
                    continue
                rows.append(
                    {
                        "doc_id": did,
                        "doc_title": d_title,
                        "id": ln.get("id"),
                        "ref": ln.get("ref"),
                        "text": ln.get("text"),
                        "requires": ln.get("requires"),
                        "source_ref": ln.get("source_ref"),
                    }
                )
        return rows

    def fetch_terms(self, doc_ids: list[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for did in doc_ids:
            d = self.nodes_by_id.get(did) or {}
            d_title = d.get("title") or did
            for te in self.edges_from.get((did, "USES_TERM"), []):
                tn = self.nodes_by_id.get(te.get("end_id"))
                if not tn:
                    continue
                rows.append(
                    {
                        "doc_id": did,
                        "doc_title": d_title,
                        "key": tn.get("key") or tn.get("id"),
                        "name": tn.get("name"),
                        "kind": tn.get("kind"),
                        "meaning": tn.get("meaning"),
                        "explanation": tn.get("explanation"),
                        "aliases": tn.get("aliases"),
                        "role": te.get("role"),
                        "group": te.get("group"),
                    }
                )
        return rows


def _run_in_memory_compiled_graph_pack(
    query: str,
    settings: IngestSettings,
    top_k: int,
    threshold: float,
) -> dict[str, Any]:
    global _CACHED_OFFLINE_GRAPH
    if _CACHED_OFFLINE_GRAPH is None:
        settings.embed_tier = "fake"
        settings.embedding_model = FAKE_MODEL
        prepared = prepare(settings, list(settings.hira_ids))
        graph = compile_graph(settings, prepared, client=OpenRouterClient(settings))
        _CACHED_OFFLINE_GRAPH = (settings, graph)
    else:
        _, graph = _CACHED_OFFLINE_GRAPH

    q_vec = fake_embed([query], settings.embedding_dim)[0]
    doc_nodes = [n for n in graph.nodes if "Document" in (n.get("labels") or []) and n.get("embedding")]
    scored_docs = sorted(
        doc_nodes,
        key=lambda n: cosine_similarity(q_vec, n.get("embedding") or []),
        reverse=True,
    )

    m = re.search(r"\b(?:QSHE-H-C&I-G-(\d{1,2})|hira_(\d{1,2}))\b", query, re.IGNORECASE)
    if m:
        target_id = f"hira_{int(m.group(1) or m.group(2))}"
        exact = [n for n in doc_nodes if n.get("id") == target_id]
        if exact:
            scored_docs = exact + [n for n in scored_docs if n.get("id") != target_id]

    top_docs = scored_docs[:top_k]
    hit_rows = [
        {
            "id": d.get("id"),
            "title": d.get("title"),
            "ref": d.get("ref"),
            "organisation": d.get("organisation"),
            "department": d.get("department"),
            "issue_date": d.get("issue_date"),
            "summary": d.get("summary"),
            "score": max(0.0, cosine_similarity(q_vec, d.get("embedding") or [])),
        }
        for d in top_docs
    ]
    mem_store = _InMemoryGraphStore(graph)
    bundles = collect_units_for_docs(mem_store, hit_rows)

    reranker = FakeReranker()
    all_units = [u for b in bundles for u in b.units]
    if all_units:
        scores = reranker.score(query, [u.rerank_text for u in all_units])
        for u, sc in zip(all_units, scores):
            u.score = float(sc)

    return compile_answer_pack(
        query,
        bundles,
        threshold=threshold,
        vector_top_k=top_k,
        reranker_label=reranker.label,
    )


def retrieve_pack_as_chunks(
    query: str,
    *,
    top_k: int = 5,
    threshold: float | None = None,
    provider: str = "openrouter",
) -> GraphRetrievalResult:
    settings = _resolve_neo4j_settings()
    has_or_key = (settings.openrouter_api_key or "").strip().startswith("sk-or-")
    effective_provider = provider if (provider != "openrouter" or has_or_key) else "fake"
    effective_threshold = (
        (float(threshold) if threshold is not None else 0.5)
        if effective_provider != "fake"
        else 0.02
    )

    rerank = RerankConfig(provider=effective_provider, threshold=effective_threshold)
    cfg = HighLevelConfig(settings=settings, top_k=top_k, rerank=rerank)

    stage_log.stage(
        "graph_retrieval_start",
        query=query,
        top_k=top_k,
        threshold=effective_threshold,
        provider=effective_provider,
    )

    try:
        _ensure_neo4j_database_and_loaded(settings)
        cfg = HighLevelConfig(settings=settings, top_k=top_k, rerank=rerank)
        pack = search_hira_high_dict(
            query,
            k=top_k,
            threshold=effective_threshold,
            config=cfg,
            write_file=True,
        )
    except Exception:
        pack = _run_in_memory_compiled_graph_pack(
            query,
            settings=settings,
            top_k=top_k,
            threshold=effective_threshold,
        )

    yaml_text = pack_to_yaml(pack)
    if not isinstance(yaml_text, str):
        yaml_text = yaml.safe_dump(pack, sort_keys=False, allow_unicode=True)
    chunks = pack_to_chunks(pack)
    stage_log.stage(
        "graph_retrieval_done",
        matches=pack.get("matches"),
        settings=pack.get("settings"),
        result_doc_ids=[r.get("doc_id") for r in (pack.get("results") or [])],
        n_chunks=len(chunks),
        chunk_summaries=[
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "section": c.section,
                "text_preview": c.text[:180],
            }
            for c in chunks
        ],
        omitted=pack.get("omitted"),
        yaml_chars=len(yaml_text),
        pack_yaml_path=str(cfg.answer_pack_path),
    )
    return GraphRetrievalResult(chunks=chunks, pack=pack, yaml_text=yaml_text)
