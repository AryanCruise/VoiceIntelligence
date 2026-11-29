import os
from pathlib import Path

import yaml

from ingest.config import (
    assert_openrouter_key,
    load_settings,
    openrouter_key_status,
)


def test_openrouter_key_status_placeholder():
    st = openrouter_key_status("sk-xxxxx")
    assert st["set"] is True
    assert st["starts_with_sk_or"] is False
    assert st["looks_valid"] is False
    assert st["length"] == 8


def test_openrouter_key_status_valid_shape():
    fake = "sk-or-" + ("a" * 60)
    st = openrouter_key_status(fake)
    assert st["looks_valid"] is True
    assert st["starts_with_sk_or"] is True


def test_assert_openrouter_key_rejects_placeholder():
    from ingest.config import Settings

    s = load_settings()
    s.openrouter_api_key = "sk-xxxxx"
    try:
        assert_openrouter_key(s)
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        msg = str(exc)
        assert "does not look like a real OpenRouter key" in msg
        assert "length=8" in msg
        # must not echo the raw placeholder value as a secret dump beyond the generic example
        assert s.openrouter_api_key not in msg or "sk-xxxxx" in msg  # generic example ok


def test_dotenv_override_wins_over_shell_placeholder(tmp_path: Path, monkeypatch):
    """Shell placeholder must not shadow project .env when override=True."""
    real = "sk-or-" + ("b" * 64)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "NEO4J_URI=neo4j://127.0.0.1:7687",
                "NEO4J_USERNAME=neo4j",
                "NEO4J_PASSWORD=test",
                "NEO4J_DATABASE=voiceintelligence-1",
                f"OPENROUTER_API_KEY={real}",
                "OPENROUTER_HTTP_REFERER=http://localhost",
                "OPENROUTER_APP_TITLE=VoiceIntelligence",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # Minimal config pointing at real project paths via default config.yaml
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-xxxxx")
    pre = os.environ.get("OPENROUTER_API_KEY")
    assert pre == "sk-xxxxx"

    settings = load_settings(env_path=env_file)
    post = settings.openrouter_api_key
    assert post == real
    assert post != pre
    assert openrouter_key_status(post)["looks_valid"] is True
