from ingest.config import load_settings
from ingest.prepare import merge_terms, prepare


def test_hira1_resolves_39_terms():
    settings = load_settings()
    result = prepare(settings, [1])
    assert len(result.docs) == 1
    doc = result.docs[0]
    assert doc.doc_id == "hira_1"
    assert len(doc.terms_local) == 39
    assert len(doc.term_id_to_key) == 39
    assert len(result.merged_terms) == 39

    # every local id maps to a registry key present in merged table
    for tid, key in doc.term_id_to_key.items():
        assert key in result.merged_terms

    # used_in entries are either ok/close/ignored — unresolved go to conflicts
    for tid, entries in doc.used_in_resolved.items():
        for e in entries:
            assert e["status"] in ("ok", "close", "ignored", "unresolved")


def test_merge_canonical_prefers_sources():
    # Tiny synthetic merge via prepare merge_terms API using PreparedDoc-like objects
    from copy import deepcopy

    from ingest.prepare import ConflictNote, PreparedDoc

    conflicts: list[ConflictNote] = []
    base_terms_a = [
        {
            "id": "T01",
            "key": "demo-term",
            "name": "demo",
            "aliases": ["A"],
            "kind": "substance",
            "meaning": "canonical meaning",
            "sources": [{"url": "https://example.com/a"}],
            "facts": [],
        }
    ]
    base_terms_b = [
        {
            "id": "T01",
            "key": "demo-term",
            "name": "demo",
            "aliases": ["B", "A"],
            "kind": "substance",
            "meaning": "different meaning",
            "sources": [],
            "facts": [],
        }
    ]

    def _doc(n, doc_id, terms):
        return PreparedDoc(
            n=n,
            doc_id=doc_id,
            hira={"id": doc_id},
            terms_local=deepcopy(terms),
            original={},
            source_file="x",
            source_hash="h",
            term_id_to_key={"T01": "demo-term"},
            used_in_resolved={},
            term_groups={"T01": "substance"},
        )

    merged = merge_terms(
        [_doc(1, "hira_1", base_terms_a), _doc(2, "hira_2", base_terms_b)],
        conflicts,
    )
    m = merged["demo-term"]
    assert m["meaning"] == "canonical meaning"
    assert set(m["aliases"]) >= {"A", "B"}
    assert m["contributing_docs"] == ["hira_1", "hira_2"]
    assert any(c.kind == "meaning_conflict" for c in conflicts)
