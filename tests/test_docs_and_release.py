from pathlib import Path
from fastapi.testclient import TestClient

from voice_intelligence.config import Settings
from voice_intelligence.main import create_app


def test_readme_contains_mermaid_diagram_demo_script_and_limitations() -> None:
    readme_path = Path("README.md")
    assert readme_path.exists()
    content = readme_path.read_text(encoding="utf-8")

    assert "```mermaid" in content
    assert "flowchart TD" in content
    assert "2-Minute Live Demo Script" in content
    assert "Known Limitations" in content
    assert "voice_intelligence.ingest" in content
    assert "voice_intelligence.eval_suite" in content
    assert "docker compose up" in content


def test_ai_usage_doc_exists_and_discloses_tools_and_models() -> None:
    ai_usage_path = Path("docs/ai-usage.md")
    assert ai_usage_path.exists()
    content = ai_usage_path.read_text(encoding="utf-8")

    assert "Antigravity" in content
    assert "Wispr Flow" in content
    assert "saaras:v3" in content
    assert "sarvam-105b-conversations" in content
    assert "mayura:v1" in content
    assert "bulbul:v3" in content


def test_docker_and_env_example_files_meet_build_requirements() -> None:
    compose_path = Path("docker-compose.yml")
    dockerfile_path = Path("Dockerfile")
    dockerignore_path = Path(".dockerignore")
    env_example_path = Path(".env.example")

    assert compose_path.exists()
    assert dockerfile_path.exists()
    assert dockerignore_path.exists()
    assert env_example_path.exists()

    compose_text = compose_path.read_text(encoding="utf-8")
    assert "ports:" in compose_text
    assert "8000:8000" in compose_text
    assert "env_file:" not in compose_text

    env_example_text = env_example_path.read_text(encoding="utf-8")
    assert "SARVAM_API_KEY=" in env_example_text
    assert "LLM_PROVIDER=" in env_example_text


def test_app_starts_and_shows_main_screen_without_env_file_or_secret_keys() -> None:
    no_key_settings = Settings(
        _env_file=None,
        sarvam_api_key="",
        openai_api_key="",
        gemini_api_key="",
        groq_api_key="",
        llm_provider="sarvam",
    )
    assert not no_key_settings.has_active_llm_key()

    app = create_app(settings=no_key_settings)
    client = TestClient(app)

    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "Plant Voice Intelligence" in root_res.text
    assert "keyStatusBanner" in root_res.text

    health_res = client.get("/health")
    assert health_res.status_code == 200
    health_body = health_res.json()
    assert health_body["active_llm_key_configured"] is False
    assert "Key not set" in health_body["key_status_message"]

    qa_res = client.post(
        "/qa/ask",
        json={
            "question": "In QSHE-H-C&I-G-01, what is the permissible Carbon Monoxide concentration limit in ppm?",
            "language_code": "en-IN",
            "synthesize_audio": False,
        },
    )
    assert qa_res.status_code == 200
    qa_body = qa_res.json()
    assert "50 ppm" in qa_body["answer_en"]


def test_hackathon_custom_code_exceeds_300_lines() -> None:
    src_dir = Path("src/voice_intelligence")
    total_lines = sum(
        len(p.read_text(encoding="utf-8").splitlines())
        for p in src_dir.rglob("*.py")
    )
    assert total_lines >= 300


def test_zero_comments_and_docstrings_in_code_and_config_files() -> None:
    import ast
    import io
    import tokenize

    py_files = list(Path("src").rglob("*.py")) + list(Path("tests").rglob("*.py"))
    for p in py_files:
        source = p.read_text(encoding="utf-8")
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        comment_tokens = [tok for tok in tokens if tok.type == tokenize.COMMENT]
        assert not comment_tokens, f"Comment found in {p}"
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                assert ast.get_docstring(node) is None, f"Docstring found in {p}"

    config_files = [
        Path("Dockerfile"),
        Path("docker-compose.yml"),
        Path("render.yaml"),
        Path(".dockerignore"),
        Path(".env.example"),
        Path("requirements.txt"),
        Path("pyproject.toml"),
        Path(".gitignore"),
    ]
    for p in config_files:
        for line in p.read_text(encoding="utf-8").splitlines():
            assert not line.lstrip().startswith("#"), f"Comment line found in {p}"

    html_text = Path("src/voice_intelligence/static/index.html").read_text(encoding="utf-8")
    assert "<!--" not in html_text
    assert "/*" not in html_text


