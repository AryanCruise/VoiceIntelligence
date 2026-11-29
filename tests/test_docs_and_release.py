from pathlib import Path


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
