"""Neo4j init, load, verify, and stats. Never logs passwords."""

from __future__ import annotations

import json
import logging
from typing import Any, Iterable, Sequence

from neo4j import GraphDatabase
from neo4j.exceptions import ClientError

from .ai import FAKE_MODEL
from .compile import CompiledGraph
from .config import Settings

log = logging.getLogger(__name__)

META_ID = "meta"
VECTOR_INDEX = "anchor_embedding"
DOC_VECTOR_INDEX = "doc_embedding"
FULLTEXT_INDEX = "anchor_text_ft"
INDEX_NAMES = (VECTOR_INDEX, DOC_VECTOR_INDEX, FULLTEXT_INDEX)


def connect(settings: Settings):
    if not settings.neo4j_uri:
        raise RuntimeError("NEO4J_URI is not set")
    return GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password),
    )


def _db(settings: Settings) -> str:
    return settings.neo4j_database


def check_connectivity(settings: Settings) -> dict[str, Any]:
    driver = connect(settings)
    try:
        with driver.session(database="system") as session:
            row = session.run(
                "CALL dbms.components() YIELD name, versions, edition "
                "RETURN name, versions, edition"
            ).data()
        info: dict[str, Any] = {
            "components": row,
            "database": _db(settings),
            "uri_scheme_ok": True,
        }
        with driver.session(database=_db(settings)) as session:
            try:
                session.run(
                    "SHOW VECTOR INDEXES YIELD name RETURN name LIMIT 1"
                ).consume()
                info["vector_indexes_supported"] = True
            except ClientError as exc:
                info["vector_indexes_supported"] = False
                info["vector_error"] = str(exc)
        return info
    finally:
        driver.close()


def read_meta(settings: Settings) -> dict[str, Any] | None:
    driver = connect(settings)
    try:
        with driver.session(database=_db(settings)) as session:
            rec = session.run(
                "MATCH (m:Meta {id: $id}) RETURN m",
                id=META_ID,
            ).single()
            if not rec:
                return None
            return dict(rec["m"])
    finally:
        driver.close()


def _models_compatible(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    return a.split("/")[-1] == b.split("/")[-1]


def _meta_matches(settings: Settings, meta: dict[str, Any], model_name: str) -> bool:
    return (
        _models_compatible(meta.get("embedding_model"), model_name)
        and int(meta.get("dimension") or 0) == settings.embedding_dim
        and meta.get("similarity") == settings.similarity
        and meta.get("tmpl_version") == settings.tmpl_version
        and meta.get("schema_version") == settings.schema_version
        and meta.get("anchor_embedding_index") == VECTOR_INDEX
        and meta.get("doc_embedding_index") == DOC_VECTOR_INDEX
    )


def _vector_index_config(session, name: str) -> dict[str, Any] | None:
    """Return dimension/similarity/state for a vector index, or None if missing."""
    row = session.run(
        """
        SHOW VECTOR INDEXES
        YIELD name, state, populationPercent, options, labelsOrTypes, properties
        WHERE name = $name
        RETURN name, state, populationPercent, options, labelsOrTypes, properties
        """,
        name=name,
    ).single()
    if not row:
        return None
    options = row.get("options") or {}
    cfg = options.get("indexConfig") or options.get("indexProvider") or {}
    # Neo4j stores config under indexConfig keys like `vector.dimensions`
    if isinstance(options, dict) and "indexConfig" in options:
        cfg = options["indexConfig"] or {}
    dim = cfg.get("`vector.dimensions`")
    if dim is None:
        dim = cfg.get("vector.dimensions")
    sim = cfg.get("`vector.similarity_function`")
    if sim is None:
        sim = cfg.get("vector.similarity_function")
    return {
        "name": row["name"],
        "state": row.get("state"),
        "populationPercent": row.get("populationPercent"),
        "dimension": int(dim) if dim is not None else None,
        "similarity": sim,
        "labels": list(row.get("labelsOrTypes") or []),
        "properties": list(row.get("properties") or []),
    }


def _assert_vector_index_matches_config(
    session, name: str, settings: Settings
) -> None:
    info = _vector_index_config(session, name)
    if info is None:
        return
    if info.get("dimension") is not None and info["dimension"] != settings.embedding_dim:
        raise RuntimeError(
            f"Vector index '{name}' has dimension {info['dimension']} but config "
            f"has {settings.embedding_dim}. Pass --rebuild to recreate indexes."
        )
    if info.get("similarity") is not None and str(info["similarity"]).lower() != str(
        settings.similarity
    ).lower():
        raise RuntimeError(
            f"Vector index '{name}' has similarity '{info['similarity']}' but config "
            f"has '{settings.similarity}'. Pass --rebuild to recreate indexes."
        )


def init_schema(
    settings: Settings,
    *,
    model_name: str | None = None,
    rebuild: bool = False,
) -> dict[str, Any]:
    """Idempotent constraints, indexes, and Meta node."""
    info = check_connectivity(settings)
    if not info.get("vector_indexes_supported"):
        raise RuntimeError(
            "Neo4j does not support vector indexes. "
            f"Details: {info.get('vector_error')}"
        )

    model = model_name or (
        FAKE_MODEL if settings.embed_tier == "fake" else settings.embedding_model
    )
    existing = read_meta(settings)
    # Allow first upgrade from Meta that lacks the new index fields without --rebuild
    if existing and not rebuild:
        core_ok = (
            _models_compatible(existing.get("embedding_model"), model)
            and int(existing.get("dimension") or 0) == settings.embedding_dim
            and existing.get("similarity") == settings.similarity
            and existing.get("tmpl_version") == settings.tmpl_version
            and existing.get("schema_version") == settings.schema_version
        )
        if not core_ok:
            raise RuntimeError(
                "Configured embedding/schema settings differ from Meta node. "
                "Pass --rebuild to drop and recreate indexes."
            )
        # Preserve the model string already recorded on Meta (e.g. provider slug)
        model = existing.get("embedding_model") or model
        # If Meta already records both indexes, full match is required
        if existing.get("doc_embedding_index") and not _meta_matches(
            settings, existing, model
        ):
            raise RuntimeError(
                "Configured embedding/schema settings differ from Meta node. "
                "Pass --rebuild to drop and recreate indexes."
            )

    driver = connect(settings)
    report: dict[str, Any] = {"actions": [], "meta": {}}
    try:
        with driver.session(database=_db(settings)) as session:
            if rebuild:
                for name in INDEX_NAMES:
                    session.run(f"DROP INDEX {name} IF EXISTS").consume()
                    report["actions"].append(f"dropped index {name}")
                session.run(
                    "MATCH (m:Meta {id: $id}) DETACH DELETE m", id=META_ID
                ).consume()
                report["actions"].append("deleted Meta")

            # Existing indexes must match config dim/similarity
            for vname in (VECTOR_INDEX, DOC_VECTOR_INDEX):
                _assert_vector_index_matches_config(session, vname, settings)

            session.run(
                "CREATE CONSTRAINT anchor_id IF NOT EXISTS "
                "FOR (a:Anchor) REQUIRE a.id IS UNIQUE"
            ).consume()
            session.run(
                "CREATE CONSTRAINT term_key IF NOT EXISTS "
                "FOR (t:Term) REQUIRE t.key IS UNIQUE"
            ).consume()
            report["actions"].append("ensured uniqueness constraints")

            session.run(
                f"""
                CREATE VECTOR INDEX {VECTOR_INDEX} IF NOT EXISTS
                FOR (a:Anchor) ON (a.embedding)
                OPTIONS {{
                  indexConfig: {{
                    `vector.dimensions`: $dim,
                    `vector.similarity_function`: $sim
                  }}
                }}
                """,
                dim=settings.embedding_dim,
                sim=settings.similarity,
            ).consume()
            report["actions"].append(f"ensured vector index {VECTOR_INDEX}")

            session.run(
                f"""
                CREATE VECTOR INDEX {DOC_VECTOR_INDEX} IF NOT EXISTS
                FOR (d:Document) ON (d.embedding)
                OPTIONS {{
                  indexConfig: {{
                    `vector.dimensions`: $dim,
                    `vector.similarity_function`: $sim
                  }}
                }}
                """,
                dim=settings.embedding_dim,
                sim=settings.similarity,
            ).consume()
            report["actions"].append(f"ensured vector index {DOC_VECTOR_INDEX}")

            session.run(
                f"""
                CREATE FULLTEXT INDEX {FULLTEXT_INDEX} IF NOT EXISTS
                FOR (a:Anchor) ON EACH [a.card, a.name, a.aliases_text, a.id]
                OPTIONS {{
                  indexConfig: {{
                    `fulltext.analyzer`: 'standard-no-stop-words'
                  }}
                }}
                """
            ).consume()
            report["actions"].append(f"ensured fulltext index {FULLTEXT_INDEX}")

            session.run(
                """
                MERGE (m:Meta {id: $id})
                SET m.embedding_model = $model,
                    m.dimension = $dim,
                    m.similarity = $sim,
                    m.tmpl_version = $tmpl,
                    m.schema_version = $schema,
                    m.anchor_embedding_index = $anchor_idx,
                    m.doc_embedding_index = $doc_idx
                """,
                id=META_ID,
                model=model,
                dim=settings.embedding_dim,
                sim=settings.similarity,
                tmpl=settings.tmpl_version,
                schema=settings.schema_version,
                anchor_idx=VECTOR_INDEX,
                doc_idx=DOC_VECTOR_INDEX,
            ).consume()
            report["meta"] = {
                "id": META_ID,
                "embedding_model": model,
                "dimension": settings.embedding_dim,
                "similarity": settings.similarity,
                "tmpl_version": settings.tmpl_version,
                "schema_version": settings.schema_version,
                "anchor_embedding_index": VECTOR_INDEX,
                "doc_embedding_index": DOC_VECTOR_INDEX,
            }
            report["connectivity"] = {
                "components": info.get("components"),
                "database": info.get("database"),
            }
        # Wait outside the write session so population can finish
    finally:
        driver.close()

    report["indexes"] = wait_indexes(settings)
    return report


def _batches(rows: Sequence[Any], size: int) -> Iterable[Sequence[Any]]:
    for i in range(0, len(rows), size):
        yield rows[i : i + size]


def _strip_labels(node: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in node.items() if k != "labels"}


def _statement_kind(node: dict[str, Any]) -> str:
    labels = node.get("labels") or []
    if "Hazard" in labels:
        return "Hazard"
    if "Control" in labels:
        return "Control"
    if "Legal" in labels:
        return "Legal"
    lid = str(node.get("local_id") or "")
    if lid.startswith("H"):
        return "Hazard"
    if lid.startswith("C"):
        return "Control"
    return "Legal"


def load_graph(
    settings: Settings,
    graph: CompiledGraph,
    *,
    rebuild: bool = False,
    content_hashes_prev: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Load compiled graph. One transaction per document. Terms upserted globally."""
    model = graph.model_name or (
        FAKE_MODEL if settings.embed_tier == "fake" else settings.embedding_model
    )
    meta = read_meta(settings)
    if meta is None:
        raise RuntimeError("Meta node missing; run init first")
    if not _meta_matches(settings, meta, model):
        if not rebuild:
            raise RuntimeError(
                "Loader refuses to mix Meta embedding settings with this compile. "
                "Re-init with --rebuild or match embed_tier/model."
            )
        init_schema(settings, model_name=model, rebuild=True)
        meta = read_meta(settings) or {}

    if meta.get("embedding_model") == FAKE_MODEL and model != FAKE_MODEL:
        raise RuntimeError(
            "Graph Meta is fake; refusing real embeddings without rebuild"
        )
    if (
        meta.get("embedding_model") != FAKE_MODEL
        and model == FAKE_MODEL
    ):
        raise RuntimeError(
            "Graph Meta is real; refusing fake embeddings without rebuild"
        )

    prev = content_hashes_prev or {}
    docs = [n for n in graph.nodes if "Document" in n.get("labels", [])]
    terms = [n for n in graph.nodes if "Term" in n.get("labels", [])]
    statements = [
        n
        for n in graph.nodes
        if any(lbl in n.get("labels", []) for lbl in ("Hazard", "Control", "Legal"))
    ]

    skipped: list[str] = []
    loaded: list[str] = []
    driver = connect(settings)
    batch = settings.neo4j_batch_size
    try:
        with driver.session(database=_db(settings)) as session:
            for chunk in _batches(terms, batch):
                session.execute_write(
                    _upsert_terms_tx, [_strip_labels(n) for n in chunk]
                )

        for doc in docs:
            doc_id = doc["id"]
            ch = graph.content_hashes.get(doc_id)
            if ch and prev.get(doc_id) == ch:
                skipped.append(doc_id)
                continue

            doc_statements = [n for n in statements if n.get("doc_id") == doc_id]
            local_edges = [
                e
                for e in graph.edges
                if e["type"] != "NEEDS"
                and (
                    e["start_id"] == doc_id
                    or e["end_id"].startswith(f"{doc_id}:")
                    or e.get("doc_id") == doc_id
                )
            ]

            with driver.session(database=_db(settings)) as session:
                session.execute_write(
                    _replace_document_tx,
                    _strip_labels(doc),
                    doc_statements,
                    local_edges,
                )
            loaded.append(doc_id)

        needs = [e for e in graph.edges if e["type"] == "NEEDS"]
        with driver.session(database=_db(settings)) as session:
            for chunk in _batches(needs, batch):
                session.execute_write(_merge_needs_tx, list(chunk))

        with driver.session(database=_db(settings)) as session:
            session.execute_write(_cleanup_and_degrees_tx)

        return {
            "loaded": loaded,
            "skipped": skipped,
            "term_count": len(terms),
            "edge_count": len(graph.edges),
            "indexes": wait_indexes(settings),
        }
    finally:
        driver.close()


def _upsert_terms_tx(tx, rows: list[dict[str, Any]]) -> None:
    tx.run(
        """
        UNWIND $rows AS row
        MERGE (t:Term:Anchor {id: row.id})
        ON CREATE SET t += row
        ON MATCH SET
          t.name = row.name,
          t.meaning = row.meaning,
          t.kind = row.kind,
          t.explanation = row.explanation,
          t.hazard_note = row.hazard_note,
          t.facts_json = row.facts_json,
          t.sources_json = row.sources_json,
          t.card = row.card,
          t.anchor_text = row.anchor_text,
          t.embedding = row.embedding,
          t.embed_hash = row.embed_hash,
          t.tmpl_version = row.tmpl_version,
          t.ingest_run = row.ingest_run,
          t.doc_count = row.doc_count,
          t.contributing_docs = row.contributing_docs,
          t.aliases = row.aliases,
          t.aliases_text = row.aliases_text,
          t.key = row.key
        """,
        rows=rows,
    )


def _replace_document_tx(
    tx,
    doc: dict[str, Any],
    statements: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> None:
    doc_id = doc["id"]
    tx.run(
        "MATCH (d:Document {id: $doc_id})-[r:USES_TERM]->() DELETE r",
        doc_id=doc_id,
    )
    tx.run(
        """
        MATCH (n)
        WHERE n.doc_id = $doc_id AND (n:Hazard OR n:Control OR n:Legal)
        DETACH DELETE n
        """,
        doc_id=doc_id,
    )
    tx.run(
        "MERGE (d:Document:Anchor {id: $doc.id}) SET d += $doc",
        doc=doc,
    )

    hazards = [_strip_labels(s) for s in statements if _statement_kind(s) == "Hazard"]
    controls = [_strip_labels(s) for s in statements if _statement_kind(s) == "Control"]
    legal = [_strip_labels(s) for s in statements if _statement_kind(s) == "Legal"]

    if hazards:
        tx.run(
            "UNWIND $rows AS row MERGE (n:Hazard:Anchor {id: row.id}) SET n += row",
            rows=hazards,
        )
    if controls:
        tx.run(
            "UNWIND $rows AS row MERGE (n:Control:Anchor {id: row.id}) SET n += row",
            rows=controls,
        )
    if legal:
        tx.run(
            "UNWIND $rows AS row MERGE (n:Legal:Anchor {id: row.id}) SET n += row",
            rows=legal,
        )

    for e in edges:
        _write_edge(tx, e)


def _write_edge(tx, e: dict[str, Any]) -> None:
    rel = e["type"]
    props = {
        k: v for k, v in e.items() if k not in ("type", "start_id", "end_id")
    }
    q = f"""
    MATCH (a:Anchor {{id: $start_id}})
    MATCH (b:Anchor {{id: $end_id}})
    OPTIONAL MATCH (a)-[r:{rel}]->(b)
    DELETE r
    WITH a, b
    CREATE (a)-[nr:{rel}]->(b)
    SET nr += $props
    """
    tx.run(q, start_id=e["start_id"], end_id=e["end_id"], props=props)


def _merge_needs_tx(tx, edges: list[dict[str, Any]]) -> None:
    for e in edges:
        rec = tx.run(
            """
            MATCH (a:Term:Anchor {id: $start_id})
            MATCH (b:Term:Anchor {id: $end_id})
            MERGE (a)-[r:NEEDS]->(b)
            ON CREATE SET r.fwd_text = $fwd, r.rev_text = $rev,
                          r.ingest_run = $run, r.docs = $docs
            ON MATCH SET r.fwd_text = $fwd, r.rev_text = $rev,
                         r.ingest_run = $run
            RETURN coalesce(r.docs, []) AS docs
            """,
            start_id=e["start_id"],
            end_id=e["end_id"],
            fwd=e["fwd_text"],
            rev=e["rev_text"],
            run=e["ingest_run"],
            docs=list(e.get("docs") or []),
        ).single()
        existing = list(rec["docs"] or []) if rec else []
        for d in e.get("docs") or []:
            if d not in existing:
                existing.append(d)
        tx.run(
            """
            MATCH (:Term:Anchor {id: $start_id})-[r:NEEDS]->(:Term:Anchor {id: $end_id})
            SET r.docs = $docs
            """,
            start_id=e["start_id"],
            end_id=e["end_id"],
            docs=existing,
        )


def _cleanup_and_degrees_tx(tx) -> None:
    tx.run(
        """
        MATCH (t:Term)
        WHERE t.contributing_docs IS NULL OR size(t.contributing_docs) = 0
        DETACH DELETE t
        """
    )
    tx.run(
        """
        MATCH (a:Anchor)
        OPTIONAL MATCH (a)-[r]-()
        WITH a, count(r) AS deg
        SET a.degree = deg
        """
    )
    tx.run(
        """
        MATCH (t:Term)
        SET t.doc_count = size(coalesce(t.contributing_docs, []))
        """
    )


def list_index_status(
    settings: Settings, session=None
) -> list[dict[str, Any]]:
    """Index status for manifest/report: name, label, property, dim, similarity, state."""

    def _query(sess) -> list[dict[str, Any]]:
        rows = sess.run(
            """
            SHOW INDEXES
            YIELD name, type, state, populationPercent, labelsOrTypes, properties, options
            WHERE name IN $names
            RETURN name, type, state, populationPercent, labelsOrTypes, properties, options
            """,
            names=list(INDEX_NAMES),
        ).data()
        out: list[dict[str, Any]] = []
        for row in rows:
            options = row.get("options") or {}
            cfg = options.get("indexConfig") or {}
            dim = cfg.get("`vector.dimensions`")
            if dim is None:
                dim = cfg.get("vector.dimensions")
            sim = cfg.get("`vector.similarity_function`")
            if sim is None:
                sim = cfg.get("vector.similarity_function")
            labels = list(row.get("labelsOrTypes") or [])
            props = list(row.get("properties") or [])
            out.append(
                {
                    "name": row["name"],
                    "type": row.get("type"),
                    "label": labels[0] if labels else None,
                    "labels": labels,
                    "property": props[0] if props else None,
                    "properties": props,
                    "dimension": int(dim) if dim is not None else None,
                    "similarity": sim,
                    "state": row.get("state"),
                    "populationPercent": row.get("populationPercent"),
                }
            )
        return out

    if session is not None:
        return _query(session)
    driver = connect(settings)
    try:
        with driver.session(database=_db(settings)) as sess:
            return _query(sess)
    finally:
        driver.close()


def wait_indexes(settings: Settings) -> list[dict[str, Any]]:
    """Wait/report status for anchor_embedding, doc_embedding, and fulltext."""
    import time

    deadline = time.time() + 120
    last: list[dict[str, Any]] = []
    while time.time() < deadline:
        last = list_index_status(settings)
        by_name = {r["name"]: r for r in last}
        needed = {VECTOR_INDEX, DOC_VECTOR_INDEX, FULLTEXT_INDEX}
        if needed <= set(by_name):
            all_online = all(
                by_name[n].get("state") == "ONLINE"
                and float(by_name[n].get("populationPercent") or 0) >= 100.0
                for n in needed
            )
            if all_online:
                return last
        time.sleep(0.5)
    return last


def stats(settings: Settings) -> dict[str, Any]:
    driver = connect(settings)
    try:
        with driver.session(database=_db(settings)) as session:
            counts = session.run(
                """
                OPTIONAL MATCH (d:Document) WITH count(d) AS documents
                OPTIONAL MATCH (h:Hazard) WITH documents, count(h) AS hazards
                OPTIONAL MATCH (c:Control)
                WITH documents, hazards, count(c) AS controls
                OPTIONAL MATCH (l:Legal)
                WITH documents, hazards, controls, count(l) AS legal
                OPTIONAL MATCH (t:Term)
                WITH documents, hazards, controls, legal, count(t) AS terms
                OPTIONAL MATCH ()-[r]->()
                RETURN documents, hazards, controls, legal, terms, count(r) AS relationships
                """
            ).single()
            top_terms = session.run(
                """
                MATCH (t:Term)
                RETURN t.key AS key, t.name AS name,
                       t.doc_count AS doc_count, t.degree AS degree
                ORDER BY t.doc_count DESC, t.degree DESC
                LIMIT 20
                """
            ).data()
            return {
                "counts": dict(counts) if counts else {},
                "top_terms": top_terms,
                "indexes": wait_indexes(settings),
                "meta": read_meta(settings),
            }
    finally:
        driver.close()


def verify(
    settings: Settings,
    graph: CompiledGraph | None = None,
) -> dict[str, Any]:
    """Run verification checks against Neo4j (and optional compiled graph)."""
    results: list[dict[str, Any]] = []

    def ok(name: str, passed: bool, detail: str = "") -> None:
        results.append({"check": name, "passed": passed, "detail": detail})

    driver = connect(settings)
    try:
        with driver.session(database=_db(settings)) as session:
            missing = session.run(
                """
                MATCH (a:Anchor)
                WHERE a.card IS NULL OR a.anchor_text IS NULL
                   OR a.embedding IS NULL OR size(a.embedding) <> $dim
                RETURN a.id AS id LIMIT 20
                """,
                dim=settings.embedding_dim,
            ).data()
            ok(
                "anchor_fields",
                len(missing) == 0,
                f"bad={missing}" if missing else "all anchors ok",
            )

            bad_rels = session.run(
                """
                MATCH ()-[r]->()
                WHERE r.fwd_text IS NULL OR r.rev_text IS NULL
                   OR r.fwd_text = '' OR r.rev_text = ''
                   OR r.fwd_text = r.rev_text
                   OR r.embedding IS NOT NULL
                RETURN type(r) AS type, startNode(r).id AS start, endNode(r).id AS end
                LIMIT 20
                """
            ).data()
            ok(
                "relationship_texts",
                len(bad_rels) == 0,
                f"bad={bad_rels}" if bad_rels else "all relationships ok",
            )

            sample = session.run(
                """
                MATCH (a:Anchor)
                WHERE a.embedding IS NOT NULL
                RETURN a.id AS id, a.embedding AS embedding
                LIMIT 5
                """
            ).data()
            self_hits = 0
            for row in sample:
                hit = session.run(
                    f"""
                    CALL db.index.vector.queryNodes('{VECTOR_INDEX}', 1, $vec)
                    YIELD node, score
                    RETURN node.id AS id, score
                    """,
                    vec=row["embedding"],
                ).single()
                if hit and hit["id"] == row["id"]:
                    self_hits += 1
            ok(
                "vector_self_retrieval",
                self_hits == len(sample) and len(sample) > 0,
                f"{self_hits}/{len(sample)} top-1 self hits",
            )

            cog = session.run(
                f"""
                CALL db.index.fulltext.queryNodes('{FULLTEXT_INDEX}', $q)
                YIELD node, score
                RETURN node.id AS id, node.key AS key, score
                ORDER BY score DESC LIMIT 5
                """,
                q="COG",
            ).data()
            cog_ok = any(
                (r.get("key") == "coke-oven-gas")
                or (r.get("id") == "term:coke-oven-gas")
                for r in cog
            )
            ok("fulltext_COG", cog_ok, json.dumps(cog, ensure_ascii=False))

            impulse_node = session.run(
                "MATCH (t:Term {key: 'impulse-line'}) "
                "RETURN t.embedding AS e, t.id AS id"
            ).single()
            if impulse_node and impulse_node["e"]:
                top = session.run(
                    f"""
                    CALL db.index.vector.queryNodes('{VECTOR_INDEX}', 1, $vec)
                    YIELD node, score
                    RETURN node.id AS id, node.key AS key
                    """,
                    vec=impulse_node["e"],
                ).single()
                ok(
                    "impulse_line_top1",
                    bool(top and top.get("key") == "impulse-line"),
                    str(dict(top) if top else {}),
                )
                # Oversampled low-level search: Document nodes must not crowd out the Term
                oversampled = session.run(
                    f"""
                    CALL db.index.vector.queryNodes('{VECTOR_INDEX}', 60, $vec)
                    YIELD node, score
                    RETURN node.id AS id, node.key AS key,
                           labels(node) AS labels, score
                    """,
                    vec=impulse_node["e"],
                ).data()
                non_docs = [
                    r for r in oversampled if "Document" not in (r.get("labels") or [])
                ]
                found = any(r.get("key") == "impulse-line" for r in oversampled)
                found_filtered = any(r.get("key") == "impulse-line" for r in non_docs)
                ok(
                    "impulse_line_k60_filter_docs",
                    found and found_filtered,
                    f"in_k60={found} after_filter_docs={found_filtered} "
                    f"k60={len(oversampled)} non_docs={len(non_docs)}",
                )
            else:
                ok("impulse_line_top1", False, "impulse-line term missing")
                ok("impulse_line_k60_filter_docs", False, "impulse-line term missing")

            # Document-only vector index
            doc_idx = _vector_index_config(session, DOC_VECTOR_INDEX)
            ok(
                "doc_embedding_online",
                bool(
                    doc_idx
                    and doc_idx.get("state") == "ONLINE"
                    and float(doc_idx.get("populationPercent") or 0) >= 100.0
                ),
                json.dumps(doc_idx, default=str) if doc_idx else "missing",
            )

            docs = session.run(
                """
                MATCH (d:Document)
                WHERE d.embedding IS NOT NULL
                RETURN d.id AS id, d.embedding AS embedding
                """
            ).data()
            doc_self = 0
            non_doc_hits = 0
            for row in docs:
                hit = session.run(
                    f"""
                    CALL db.index.vector.queryNodes('{DOC_VECTOR_INDEX}', 1, $vec)
                    YIELD node, score
                    RETURN node.id AS id, labels(node) AS labels, score
                    """,
                    vec=row["embedding"],
                ).single()
                if hit and hit["id"] == row["id"]:
                    doc_self += 1
                if hit and "Document" not in (hit.get("labels") or []):
                    non_doc_hits += 1
            ok(
                "doc_embedding_self_retrieval",
                len(docs) > 0 and doc_self == len(docs),
                f"{doc_self}/{len(docs)} Document top-1 self hits",
            )
            ok(
                "doc_embedding_only_documents",
                non_doc_hits == 0 and len(docs) > 0,
                f"non_document_top_hits={non_doc_hits}",
            )

            co = session.run(
                """
                MATCH (t:Term {key: 'carbon-monoxide'})
                OPTIONAL MATCH (t)-[r]-()
                RETURN t.degree AS degree, count(r) AS rels
                """
            ).single()
            if co:
                ok(
                    "carbon_monoxide_degree",
                    co["degree"] == co["rels"],
                    f"degree={co['degree']} rels={co['rels']}",
                )
            else:
                ok("carbon_monoxide_degree", False, "term missing")

            if graph is not None:
                for label in ("Hazard", "Control", "Legal", "Term", "Document"):
                    db_count = session.run(
                        f"MATCH (n:{label}) RETURN count(n) AS c"
                    ).single()["c"]
                    compiled_count = sum(
                        1 for n in graph.nodes if label in n.get("labels", [])
                    )
                    ok(
                        f"count_{label}",
                        db_count == compiled_count,
                        f"db={db_count} compiled={compiled_count}",
                    )

        return {"passed": all(r["passed"] for r in results), "checks": results}
    finally:
        driver.close()
