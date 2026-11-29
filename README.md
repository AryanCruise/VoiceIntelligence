# Plant Voice Intelligence

Hands-free, voice-first safety and operations assistant for manufacturing plant workers, built for **India Runs on Voice (Scaler × Wispr Flow)**.

Workers speak in an Indian language (including code-mixed speech); the assistant answers strictly from the plant's 36 HIRA (Hazard Identification & Risk Assessment) and SOP documents, verifies every safety claim and limit against retrieved source text, replies by voice in the worker's language, and cites the exact document and section.

- **Repository (Fork)**: `https://github.com/AryanCruise/VoiceIntelligence`
- **Upstream**: `https://github.com/thzizsreev/VoiceIntelligence`
- **Source of Truth**: `plant-voice-intelligence-spec.md` and `hira_agent_schema.yaml` (Global Rules R1–R7)

---

## Stack

- **Runtime**: Python 3.11 (`.venv`), FastAPI, Uvicorn
- **Voice In / Translation / Voice Out**: Sarvam AI (`saaras:v3` STT translate mode, `mayura:v1` translate with glossary protection, `bulbul:v3` TTS)
- **Configurable LLM Providers** (`LLM_PROVIDER` in `.env`):
  - `sarvam` — Sarvam AI Chat (`sarvam-105b` using `SARVAM_API_KEY`)
  - `openai` — OpenAI (`gpt-4o-mini` via `OPENAI_API_KEY`)
  - `gemini` — Google AI Studio Free Tier (`gemini-2.5-flash` via `GEMINI_API_KEY`)
  - `groq` — Groq Cloud Free Tier (`llama-3.1-8b-instant` / `llama-3.3-70b-versatile` via `GROQ_API_KEY`)
  - `ollama` — Local Open-Weights LLM (`qwen2.5:3b` / `qwen2.5:7b`)
  - `mock` — Deterministic offline test provider
- **Vector Store**: Local ChromaDB (`chromadb`) with deterministic local feature-hashing embeddings (`LocalHashEmbeddingFunction`)

---

## Project Layout

```text
VoiceIntelligence/
├── .venv/                      Local isolated Python 3.11 virtual environment
├── .env                        Local secrets file (ignored by git)
├── .env.example                Environment template
├── The 36 HIRAs/               Original 36 RINL-VSP HIRA docs + extracted JSON & YAML context packs
├── output/hira1/               Reference Stage 1-3 HIRA context pack outputs
├── work/                       HIRA extraction and validation scripts
├── src/voice_intelligence/     Main application package
│   ├── __init__.py
│   ├── config.py
│   ├── logging_utils.py
│   ├── voice.py
│   ├── llm.py
│   ├── qa.py
│   ├── agents.py
│   ├── cli.py
│   ├── chunking.py
│   ├── store.py
│   ├── ingest.py
│   └── main.py
├── tests/                      Automated pytest suite
├── pyproject.toml
└── requirements.txt
```

---

## Quickstart (Using Isolated `.venv`)

### 1. Create and Activate `.venv`

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure API Keys in `.env`

```env
SARVAM_API_KEY=your_sarvam_api_key_here
LLM_PROVIDER=sarvam
```

### 3. Ingest the 36 HIRA Documents into ChromaDB

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m voice_intelligence.ingest
```

### 4. Run Grounded Q&A & Multi-Agent Pipeline via CLI (Phases 3 & 4)

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m voice_intelligence.cli --question "What is the safe Carbon Monoxide (CO) limit in ppm and exposure duration in QSHE-H-C&I-G-01?"
```

### 5. Run the Voice Loop via CLI (Phase 1)

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m voice_intelligence.cli --mock
.\.venv\Scripts\python.exe -m voice_intelligence.cli --input query.wav --output reply.wav
```

### 6. Run Tests inside `.venv`

```powershell
.\.venv\Scripts\python.exe -m pytest
```

### 7. Start the FastAPI Server inside `.venv`

```powershell
.\.venv\Scripts\python.exe -m uvicorn voice_intelligence.main:app --app-dir src --reload
```

Endpoints:
- `GET /health`
- `POST /voice/echo`
- `POST /qa/ask`
- `POST /voice/ask`
