"""Load ingest/config.yaml and environment secrets. Never log passwords or API keys."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

_INGEST_DIR = Path(__file__).resolve().parent
_DEFAULT_CONFIG = _INGEST_DIR / "config.yaml"


def _project_root() -> Path:
    # This copy lives at graph_app/ingest — repo root (for .env + HIRA paths)
    # is the parent of graph_app. Do not point at graph_app itself.
    if _INGEST_DIR.parent.name == "graph_app":
        return _INGEST_DIR.parent.parent
    return _INGEST_DIR.parent


@dataclass
class Settings:
    raw: dict[str, Any]
    project_root: Path
    hira_root: Path
    output_v2: Path
    work_v2: Path
    build_dir: Path
    hira_ids: list[int]
    embedding_model: str
    embedding_dim: int
    similarity: str
    embed_batch_size: int
    embed_tier: str
    chat_default: str
    chat_strong: str
    neo4j_database: str
    neo4j_batch_size: int
    tmpl_version: str
    schema_version: str
    near_dup_threshold: float
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str
    openrouter_api_key: str
    openrouter_http_referer: str
    openrouter_app_title: str
    ai_models: dict[str, Any] = field(default_factory=dict)

    def hira_dir(self, n: int) -> Path:
        return self.output_v2 / f"hira_{n}"

    def hira_yaml(self, n: int) -> Path:
        return self.hira_dir(n) / "hira.yaml"

    def key_terms_yaml(self, n: int) -> Path:
        return self.hira_dir(n) / "key_terms.yaml"

    def original_json(self, n: int) -> Path:
        return self.work_v2 / f"hira_{n}_original.json"

    @property
    def term_registry(self) -> Path:
        return self.work_v2 / "term_registry.yaml"

    @property
    def compiled_dir(self) -> Path:
        return self.build_dir / "compiled"

    @property
    def cache_path(self) -> Path:
        return self.build_dir / "cache.sqlite"

    @property
    def runs_dir(self) -> Path:
        return self.build_dir / "runs"

    def assert_hira_allowed(self, n: int) -> None:
        if n not in self.hira_ids:
            raise ValueError(
                f"HIRA {n} is outside configured scope {self.hira_ids}. "
                "Expand scope.hira_ids in ingest/config.yaml to process more documents."
            )


def openrouter_key_status(key: str) -> dict[str, Any]:
    """Safe key diagnostics — never include the raw secret."""
    k = (key or "").strip()
    return {
        "set": bool(k),
        "starts_with_sk_or": k.startswith("sk-or-"),
        "length": len(k),
        "looks_valid": k.startswith("sk-or-") and len(k) >= 40,
    }


def assert_openrouter_key(settings: Settings, *, required: bool = True) -> None:
    """Fail loudly if the OpenRouter key is missing or a shell placeholder.

    Do not treat 'key is set' as 'key is valid'. A short value like sk-xxxxx
    (len 8) is a placeholder that previously shadowed .env and caused 401s.
    """
    if settings.embed_tier == "fake" and not required:
        return
    status = openrouter_key_status(settings.openrouter_api_key)
    if not status["set"]:
        raise RuntimeError(
            "OPENROUTER_API_KEY is missing. Set it in the project .env "
            "(keys start with sk-or-)."
        )
    if not status["looks_valid"]:
        raise RuntimeError(
            "OPENROUTER_API_KEY does not look like a real OpenRouter key "
            f"(starts_with_sk_or={status['starts_with_sk_or']}, "
            f"length={status['length']}). "
            "If the shell has a short placeholder (e.g. sk-xxxxx), project "
            ".env should win via load_dotenv(override=True). Fix .env and retry."
        )


def assert_neo4j_settings(settings: Settings) -> None:
    if not settings.neo4j_uri:
        raise RuntimeError("NEO4J_URI is not set in the environment or .env")
    if not settings.neo4j_password:
        raise RuntimeError("NEO4J_PASSWORD is not set in the environment or .env")



def _resolve(root: Path, value: str | Path) -> Path:
    p = Path(value)
    if p.is_absolute():
        return p
    direct = (root / p).resolve()
    if direct.exists():
        return direct
    dataset_fallback = (root / "dataset" / p).resolve()
    if dataset_fallback.exists():
        return dataset_fallback
    return direct


def load_settings(config_path: Path | None = None, env_path: Path | None = None) -> Settings:
    root = _project_root()
    # override=True so project .env wins over a stale/placeholder shell env var
    load_dotenv(env_path or (root / ".env"), override=True)

    path = Path(config_path) if config_path else _DEFAULT_CONFIG
    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    paths = raw.get("paths") or {}
    scope = raw.get("scope") or {}
    emb = raw.get("embedding") or {}
    ai = raw.get("ai") or {}
    neo = raw.get("neo4j") or {}
    near = raw.get("near_duplicate") or {}

    project_root = _resolve(root, paths.get("project_root", "."))
    # paths in yaml are relative to project root
    hira_root = _resolve(project_root, paths.get("hira_root", "The 36 HIRAs"))
    output_v2 = _resolve(project_root, paths.get("output_v2", "The 36 HIRAs/output_v2"))
    work_v2 = _resolve(project_root, paths.get("work_v2", "The 36 HIRAs/work/v2"))
    build_dir = _resolve(project_root, paths.get("build_dir", "build"))

    username = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER") or "neo4j"
    database = os.getenv("NEO4J_DATABASE") or neo.get("database") or "neo4j"

    return Settings(
        raw=raw,
        project_root=project_root,
        hira_root=hira_root,
        output_v2=output_v2,
        work_v2=work_v2,
        build_dir=build_dir,
        hira_ids=[int(x) for x in (scope.get("hira_ids") or [1])],
        embedding_model=emb.get("model") or (ai.get("embed") or {}).get("default")
        or "openai/text-embedding-3-small",
        embedding_dim=int(emb.get("dim") or 1536),
        similarity=emb.get("similarity") or "cosine",
        embed_batch_size=int(emb.get("batch_size") or 64),
        embed_tier=str(emb.get("tier") or "default"),
        chat_default=(ai.get("chat") or {}).get("default") or "qwen/qwen3.8-27b",
        chat_strong=(ai.get("chat") or {}).get("strong") or "qwen/qwen3.8-27b",
        neo4j_database=database,
        neo4j_batch_size=int(neo.get("batch_size") or 500),
        tmpl_version=raw.get("tmpl_version") or "tmpl_v1",
        schema_version=raw.get("schema_version") or "schema_v1",
        near_dup_threshold=float(near.get("similarity_threshold") or 0.92),
        neo4j_uri=os.getenv("NEO4J_URI") or "",
        neo4j_username=username,
        neo4j_password=os.getenv("NEO4J_PASSWORD") or "",
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY") or "",
        openrouter_http_referer=os.getenv("OPENROUTER_HTTP_REFERER") or "",
        openrouter_app_title=os.getenv("OPENROUTER_APP_TITLE") or "VoiceIntelligence",
        ai_models=ai,
    )
