"""Smoke-test OpenRouter via ingest settings (.env + config.yaml)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `python temp/test_openrouter.py` from project root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ingest.ai import OpenRouterClient, cosine_similarity
from ingest.config import load_settings


def main() -> None:
    settings = load_settings()
    key = settings.openrouter_api_key

    print("openrouter_key_set:", bool(key))
    print("openrouter_key_prefix:", (key[:8] + "…") if len(key) >= 8 else "(empty or too short)")
    print("embedding_model:", settings.embedding_model)
    print("embedding_dim:", settings.embedding_dim)
    print("embed_tier:", settings.embed_tier)

    if not key:
        raise SystemExit(
            "OPENROUTER_API_KEY is empty. Put the key in the project-root .env "
            "(OPENROUTER_API_KEY=sk-or-...), then re-run this script."
        )

    client = OpenRouterClient(settings)
    texts = [
        "confined space entry permit",
        "working at height harness inspection",
        "confined space atmospheric testing",
    ]
    vectors, spec = client.embed(texts)

    print("model_used:", spec.model)
    print("tier:", spec.tier)
    print("vectors:", len(vectors))
    print("dims:", len(vectors[0]) if vectors else 0)
    print("api_calls:", client.model_calls)

    sim_related = cosine_similarity(vectors[0], vectors[2])
    sim_unrelated = cosine_similarity(vectors[0], vectors[1])
    print(f"cosine(related phrases):   {sim_related:.4f}")
    print(f"cosine(unrelated phrases): {sim_unrelated:.4f}")
    print("ok: OpenRouter embeddings succeeded")


if __name__ == "__main__":
    main()
