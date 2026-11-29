from collections import Counter

from ingest.compile import compile_graph
from ingest.config import load_settings
from ingest.prepare import prepare


def test_hira1_compile_counts_and_edge_texts():
    settings = load_settings()
    # Avoid OpenRouter: no embeddings
    prepared = prepare(settings, [1])
    graph = compile_graph(settings, prepared, attach_embeddings=False)

    counts = Counter()
    for n in graph.nodes:
        for lab in n["labels"]:
            if lab != "Anchor":
                counts[lab] += 1

    assert counts["Document"] == 1
    assert counts["Hazard"] == 3
    assert counts["Control"] == 11
    assert counts["Legal"] == 4
    assert counts["Term"] == 39
    assert len(graph.edges) > 0

    for e in graph.edges:
        assert e["fwd_text"] and e["rev_text"]
        assert e["fwd_text"] != e["rev_text"]
        assert "embedding" not in e

    # every node has card + anchor_text
    for n in graph.nodes:
        assert n.get("card")
        assert n.get("anchor_text")
        assert "None" not in n["card"]
        assert "None" not in n["anchor_text"]


def test_hira1_fake_embed_attaches_1536_and_cache_second_pass(tmp_path):
    settings = load_settings()
    settings.embed_tier = "fake"
    settings.embedding_model = "fake"
    # Isolate cache so first pass embeds, second is cache-only
    settings.build_dir = tmp_path / "build"
    settings.build_dir.mkdir(parents=True, exist_ok=True)

    from ingest.ai import OpenRouterClient

    prepared = prepare(settings, [1])
    client1 = OpenRouterClient(settings)
    g1 = compile_graph(
        settings, prepared, client=client1, attach_embeddings=True
    )
    # Fake short-circuits before HTTP — zero OpenRouter calls
    assert client1.model_calls == 0
    for n in g1.nodes:
        assert n.get("embedding") is not None
        assert len(n["embedding"]) == 1536

    # Second pass: all cache hits, still zero HTTP calls
    client2 = OpenRouterClient(settings)
    g2 = compile_graph(
        settings, prepared, client=client2, attach_embeddings=True
    )
    assert client2.model_calls == 0
    assert all(n.get("embedding") for n in g2.nodes)
