"""Unit tests for ChromaDB HIRA ingestion, idempotency, and metadata-preserving retrieval."""

from pathlib import Path

from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.store import HIRAChromaStore


def test_ingest_is_idempotent_and_preserves_metadata() -> None:
    """Running ingest_hiras multiple times on the same store must not duplicate chunks."""
    store = HIRAChromaStore(collection_name="test_hira_idempotent", in_memory=True)

    first_run = ingest_hiras(
        data_dir=Path("The 36 HIRAs"),
        limit=3,
        store=store,
    )
    first_count = store.count()
    assert first_run["documents_processed"] == 3
    assert first_count > 0
    assert first_run["chunks_upserted"] == first_count

    # Second run with the exact same 3 HIRAs must leave collection_count unchanged
    second_run = ingest_hiras(
        data_dir=Path("The 36 HIRAs"),
        limit=3,
        store=store,
    )
    assert second_run["collection_count"] == first_count
    assert store.count() == first_count


def test_chroma_retrieval_returns_expected_hira_chunk_and_section() -> None:
    """Querying the ingested store for carbon monoxide 50 ppm TWA should retrieve QSHE-H-C&I-G-01."""
    store = HIRAChromaStore(collection_name="test_hira_query", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=5, store=store)

    results = store.query(
        "Carbon Monoxide CO concentration 50 ppm TWA portable monitor impulse lines",
        top_k=3,
    )
    assert len(results) > 0
    top = results[0]
    assert top.doc_id == "QSHE-H-C&I-G-01"
    assert "50 ppm" in top.text
    assert top.safety_critical is True
    assert len(top.section) > 0
