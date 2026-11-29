from ingest.compile import embed_hash, sha256_text


def test_embed_hash_stable():
    a = embed_hash("hello", "openai/text-embedding-3-small", "tmpl_v1")
    b = embed_hash("hello", "openai/text-embedding-3-small", "tmpl_v1")
    assert a == b
    assert len(a) == 64


def test_embed_hash_changes_with_model_or_tmpl():
    base = embed_hash("hello", "openai/text-embedding-3-small", "tmpl_v1")
    assert base != embed_hash("hello", "other-model", "tmpl_v1")
    assert base != embed_hash("hello", "openai/text-embedding-3-small", "tmpl_v2")
    assert base != embed_hash("hello!", "openai/text-embedding-3-small", "tmpl_v1")


def test_sha256_text():
    assert sha256_text("x") == sha256_text("x")
    assert sha256_text("x") != sha256_text("y")
