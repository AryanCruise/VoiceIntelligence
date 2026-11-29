# Plant Voice Intelligence

Hands-free, voice-first safety and operations assistant for manufacturing plant workers, built for **India Runs on Voice (Scaler × Wispr Flow)**.

Workers speak in an Indian language (including code-mixed speech); the assistant answers strictly from the plant's 36 HIRA (Hazard Identification & Risk Assessment) and SOP documents, verifies every safety claim and limit against retrieved source text, replies by voice in the worker's language, and cites the exact document and section.

- **Repository (Fork)**: `https://github.com/AryanCruise/VoiceIntelligence`
- **Upstream**: `https://github.com/thzizsreev/VoiceIntelligence`
- **Source of Truth**: `plant-voice-intelligence-spec.md` and `hira_agent_schema.yaml` (Global Rules R1–R7)

---

## Zero-Cost / Free-Tier Stack

- **Runtime**: Python 3.11, FastAPI, Uvicorn
- **Voice In / Translation / Voice Out**: Sarvam AI Free Credits (`saaras:v3` STT translate mode, `mayura:v1` translate with glossary protection, `bulbul:v2` TTS)
- **Configurable Free LLM Providers** (`LLM_PROVIDER` in `.env`):
  - `gemini` — Google AI Studio Free Tier (`gemini-2.5-flash`)
  - `groq` — Groq Cloud Free Tier (`llama-3.1-8b-instant` / `llama-3.3-70b-versatile`)
  - `ollama` — 100% Free Local Open-Weights LLM (`qwen2.5:3b` / `qwen2.5:7b`)
  - `mock` — Deterministic offline test provider
- **Vector Store**: Local ChromaDB (`chromadb`, 100% free & in-process)

---

## Project Layout

```text
VoiceIntelligence/
├── The 36 HIRAs/               # Original 36 RINL-VSP HIRA docs + extracted JSON & YAML context packs
├── output/hira1/               # Reference Stage 1-3 HIRA context pack outputs
├── work/                       # HIRA extraction and validation scripts
├── src/voice_intelligence/     # Main application package
│   ├── __init__.py
│   ├── config.py               # Environment config (pydantic-settings)
│   ├── logging_utils.py        # Structured logging & StageTimer latency tracker
│   └── main.py                 # FastAPI entry point (/health and voice endpoints)
├── tests/                      # Automated pytest suite
├── .env.example                # Template for environment variables (copy to .env)
├── pyproject.toml              # Package metadata & pytest configuration
└── requirements.txt            # Pinned minimum dependencies
```

---

## Quickstart

### 1. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your free-tier SARVAM_API_KEY and GEMINI_API_KEY (or GROQ_API_KEY / local Ollama)
```

### 3. Run Tests

```bash
python -m pytest
```

### 4. Start the FastAPI Server

```bash
python -m uvicorn voice_intelligence.main:app --app-dir src --reload
```

Check service health at `http://127.0.0.1:8000/health`.
