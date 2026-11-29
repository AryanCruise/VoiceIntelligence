"""Idempotent CLI ingestion script to parse, chunk, and index HIRA documents into ChromaDB."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

from voice_intelligence.chunking import discover_and_chunk_hiras
from voice_intelligence.config import get_settings
from voice_intelligence.logging_utils import StageTimer, configure_logging
from voice_intelligence.store import HIRAChromaStore


def ingest_hiras(
    data_dir: Path | None = None,
    persist_dir: Path | None = None,
    collection_name: str | None = None,
    limit: int | None = None,
    in_memory: bool = False,
    store: HIRAChromaStore | None = None,
) -> dict[str, Any]:
    """Parse HIRA documents, chunk with metadata, and idempotently upsert into ChromaDB."""
    settings = get_settings()
    resolved_data_dir = data_dir or settings.hira_data_dir
    resolved_persist_dir = persist_dir or settings.chroma_persist_dir
    resolved_collection = collection_name or settings.chroma_collection_name

    timings: dict[str, float] = {}
    with StageTimer("parse_and_chunk", timings=timings):
        chunks = discover_and_chunk_hiras(resolved_data_dir, limit=limit)

    chroma_store = store or HIRAChromaStore(
        persist_dir=resolved_persist_dir,
        collection_name=resolved_collection,
        in_memory=in_memory,
    )

    with StageTimer("chroma_upsert", timings=timings):
        upserted = chroma_store.upsert_chunks(chunks)

    doc_ids = sorted({c.doc_id for c in chunks})
    return {
        "documents_processed": len(doc_ids),
        "doc_ids": doc_ids,
        "chunks_upserted": upserted,
        "collection_count": chroma_store.count(),
        "collection_name": chroma_store.collection_name,
        "persist_dir": ":memory:" if chroma_store.in_memory else str(resolved_persist_dir),
        "timings_ms": timings,
    }


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for HIRA ingestion."""
    parser = argparse.ArgumentParser(
        prog="voice-intelligence-ingest",
        description="Idempotently ingest HIRA/SOP documents into the local ChromaDB knowledge store.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Path to HIRA data folder (defaults to HIRA_DATA_DIR from config).",
    )
    parser.add_argument(
        "--persist-dir",
        type=Path,
        default=None,
        help="Path to ChromaDB persistence directory (defaults to CHROMA_PERSIST_DIR).",
    )
    parser.add_argument(
        "--collection",
        type=str,
        default=None,
        help="ChromaDB collection name (defaults to CHROMA_COLLECTION_NAME).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of HIRA documents to ingest.",
    )
    return parser


def main(args_list: Sequence[str] | None = None) -> int:
    """CLI entry point for HIRA ingestion."""
    settings = get_settings()
    configure_logging(settings.log_level)

    parser = build_parser()
    args = parser.parse_args(args_list)

    summary = ingest_hiras(
        data_dir=args.data_dir,
        persist_dir=args.persist_dir,
        collection_name=args.collection,
        limit=args.limit,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
