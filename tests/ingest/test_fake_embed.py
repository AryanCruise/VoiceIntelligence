import numpy as np

from ingest.ai import fake_embed


def test_fake_embed_dim_and_norm():
    vecs = fake_embed(["impulse line", "coke oven gas"], 1536)
    assert len(vecs) == 2
    for v in vecs:
        assert len(v) == 1536
        norm = float(np.linalg.norm(v))
        assert abs(norm - 1.0) < 1e-6


def test_fake_embed_deterministic():
    a = fake_embed(["same text"], 1536)[0]
    b = fake_embed(["same text"], 1536)[0]
    c = fake_embed(["other text"], 1536)[0]
    assert a == b
    assert a != c
