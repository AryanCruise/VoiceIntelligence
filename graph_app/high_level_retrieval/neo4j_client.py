"""Neo4j access for high-level Document vector search and graph collection."""

from __future__ import annotations

from typing import Any

from neo4j import GraphDatabase

from .config import HighLevelConfig


class Neo4jDocumentStore:
    """Read-only Neo4j client for Document vector search and linked-item fetch."""

    def __init__(self, config: HighLevelConfig):
        self.config = config
        settings = config.settings
        if not settings.neo4j_uri:
            raise RuntimeError("NEO4J_URI is not set")
        self._driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
            notifications_min_severity="OFF",
        )

    def close(self) -> None:
        self._driver.close()

    def __enter__(self) -> Neo4jDocumentStore:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _session(self):
        return self._driver.session(database=self.config.database)

    def count_documents(self) -> int:
        with self._session() as session:
            row = session.run("MATCH (d:Document) RETURN count(d) AS n").single()
        return int(row["n"]) if row else 0

    def ensure_doc_index(self) -> None:
        index = self.config.index_name
        with self._session() as session:
            rows = session.run(
                "SHOW INDEXES YIELD name, type, state "
                "WHERE name = $name RETURN name, type, state",
                name=index,
            ).data()
        if not rows:
            raise RuntimeError(
                f"Missing vector index '{index}' on database "
                f"'{self.config.database}'. Run ingest init first."
            )

    def query_documents(
        self, embedding: list[float], top_k: int | None = None
    ) -> list[dict[str, Any]]:
        """Vector search over doc_embedding. Returns only Document-labelled hits."""
        k = top_k if top_k is not None else self.config.top_k
        index = self.config.index_name
        with self._session() as session:
            rows = session.run(
                f"""
                CALL db.index.vector.queryNodes('{index}', $k, $vec)
                YIELD node, score
                WHERE node:Document
                RETURN node.id AS id,
                       node.ref AS ref,
                       node.title AS title,
                       node.card AS card,
                       node.summary AS summary,
                       node.organisation AS organisation,
                       node.department AS department,
                       node.issue_date AS issue_date,
                       labels(node) AS labels,
                       score
                ORDER BY score DESC
                """,
                k=k,
                vec=embedding,
            ).data()
        return rows

    def fetch_document_by_id(self, doc_id: str) -> dict[str, Any] | None:
        with self._session() as session:
            row = session.run(
                """
                MATCH (node:Document)
                WHERE toLower(node.id) = toLower($doc_id) OR toLower(node.ref) = toLower($doc_id)
                RETURN node.id AS id,
                       node.ref AS ref,
                       node.title AS title,
                       node.card AS card,
                       node.summary AS summary,
                       node.organisation AS organisation,
                       node.department AS department,
                       node.issue_date AS issue_date,
                       labels(node) AS labels,
                       1.0 AS score
                LIMIT 1
                """,
                doc_id=doc_id,
            ).single()
        return dict(row) if row else None

    def fetch_hazards_and_controls(
        self, doc_ids: list[str]
    ) -> list[dict[str, Any]]:
        """Hazards for docs, each with nested control list (separate from legal/terms)."""
        if not doc_ids:
            return []
        with self._session() as session:
            return session.run(
                """
                MATCH (d:Document)-[:HAS_HAZARD]->(h:Hazard)
                WHERE d.id IN $doc_ids
                OPTIONAL MATCH (h)-[:CONTROLLED_BY]->(c:Control)
                WITH d, h, collect(c) AS controls
                RETURN d.id AS doc_id,
                       d.title AS doc_title,
                       h.id AS id,
                       h.local_id AS local_id,
                       h.situation AS situation,
                       h.harm AS harm,
                       h.explanation AS explanation,
                       h.rating_likelihood AS rating_likelihood,
                       h.rating_severity AS rating_severity,
                       h.rating_category AS rating_category,
                       h.rating_ral AS rating_ral,
                       h.source_ref AS source_ref,
                       [c IN controls WHERE c IS NOT NULL | {
                           id: c.id,
                           hazard_id: c.hazard_id,
                           text: c.text,
                           explanation: c.explanation,
                           source_ref: c.source_ref,
                           values_json: c.values_json
                       }] AS controls
                ORDER BY h.local_id
                """,
                doc_ids=doc_ids,
            ).data()

    def fetch_legal(self, doc_ids: list[str]) -> list[dict[str, Any]]:
        if not doc_ids:
            return []
        with self._session() as session:
            return session.run(
                """
                MATCH (d:Document)-[:CITES]->(l:Legal)
                WHERE d.id IN $doc_ids
                RETURN d.id AS doc_id,
                       d.title AS doc_title,
                       l.id AS id,
                       l.ref AS ref,
                       l.text AS text,
                       l.requires AS requires,
                       l.source_ref AS source_ref
                ORDER BY l.ref
                """,
                doc_ids=doc_ids,
            ).data()

    def fetch_terms(self, doc_ids: list[str]) -> list[dict[str, Any]]:
        """Terms linked via USES_TERM; includes this HIRA's role and group."""
        if not doc_ids:
            return []
        with self._session() as session:
            return session.run(
                """
                MATCH (d:Document)-[r:USES_TERM]->(t:Term)
                WHERE d.id IN $doc_ids
                RETURN d.id AS doc_id,
                       d.title AS doc_title,
                       t.key AS key,
                       t.name AS name,
                       t.kind AS kind,
                       t.meaning AS meaning,
                       t.explanation AS explanation,
                       t.aliases AS aliases,
                       r.role AS role,
                       r.group AS group
                ORDER BY t.key
                """,
                doc_ids=doc_ids,
            ).data()

    def get_node_fields(
        self, label: str, node_id: str, fields: list[str]
    ) -> dict[str, Any] | None:
        """Fetch selected properties for verbatim checks (read-only)."""
        if not fields:
            return None
        # Property names are fixed by callers (not user input).
        props = ", ".join(f"n.{f} AS {f}" for f in fields)
        with self._session() as session:
            if label == "Term":
                row = session.run(
                    f"MATCH (n:Term {{key: $id}}) RETURN {props}",
                    id=node_id,
                ).single()
            else:
                row = session.run(
                    f"MATCH (n:{label} {{id: $id}}) RETURN {props}",
                    id=node_id,
                ).single()
        return dict(row) if row else None
