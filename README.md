# Plant Voice Intelligence

Hands-free, voice-first safety and operations assistant for manufacturing plant workers, built for **India Runs on Voice (Scaler × Wispr Flow)**.

A worker speaks in an Indian language (Hindi, Marathi, Tamil, Telugu, Kannada, Bengali, or code-mixed Hinglish); the system answers strictly from the plant's 36 RINL-VSP Instrumentation HIRA (Hazard Identification & Risk Assessment) and SOP documents, verifies every claim and numerical safety limit against retrieved source text per `hira_agent_schema.yaml` Global Rules **R1–R7**, translates the verified answer back into the worker's language with glossary protection, replies by voice, and cites the exact document and section.

- **Fork Repository**: `https://github.com/AryanCruise/VoiceIntelligence`
- **Upstream Pull Request**: `https://github.com/thzizsreev/VoiceIntelligence/pull/1`
- **Source of Truth**: `plant-voice-intelligence-spec.md` & `hira_agent_schema.yaml`

---

## Architecture Diagram

```mermaid
flowchart TD
    A["Worker Push-to-Talk Audio or Text (Hindi / Marathi / Tamil / Code-Mixed)"] --> B["Input Validator (Size, Audio MIME, Language Code)"]
    B --> C["Sarvam AI STT: saaras:v3 (mode='translate' -> English Transcript + Detected Language)"]
    C --> D["RouterAgent (Fast Lookup vs. Safety-Critical / Multi-Step Reasoner)"]
    D -->|"Fast Path"| E["FastPathAgent: Top-3 Hybrid Lexical + Vector Retrieval (ChromaDB)"]
    D -->|"Reasoner Path"| F["ReasonerPathAgent: Query Decomposition + Multi-Section Retrieval (ChromaDB)"]
    E --> G["ConfigurableLLMClient (Sarvam sarvam-105b-conversations / OpenAI / Gemini / Groq / Ollama)"]
    F --> G
    G --> H["VerifierAgent: Enforces hira_agent_schema.yaml Rules R1-R7"]
    H -->|"Approved (100% Numbers, Codes & Claims Verified)"| I["Glossary Protector (Locks QSHE-*, SG-*, RAL-*, 50 ppm, 15 minutes, Instrument Names)"]
    H -->|"Rejected or Unprovided Part B Gap (Rule R6)"| J["Fallback Refusal: 'Not found in documents, ask your supervisor.'"]
    I --> K["Sarvam AI Translate: mayura:v1 (mode='code-mixed', numerals_format='international')"]
    J --> K
    K --> L["Glossary Restorer + Sarvam AI Bulbul v3 TTS (Spoken Audio in Worker's Language)"]
    L --> M["Push-to-Talk Web UI: Audio Reply + Transcript + Localized Answer + Citations + Agent/Verifier Badges"]
```

---

## Stack

- **Backend**: Python 3.11 (`.venv`), FastAPI, Uvicorn, `httpx` with exponential-backoff retry (`429`/`5xx`)
- **Speech-to-Text**: Sarvam AI `saaras:v3` (`POST /speech-to-text`, `mode="translate"`)
- **LLM Reasoning & Grounded Synthesis**: Configurable via `LLM_PROVIDER` (`sarvam` `sarvam-105b-conversations`, `openai` `gpt-4o-mini`, `gemini` `gemini-2.5-flash`, `groq` `llama-3.3-70b-versatile`, `ollama` `qwen2.5:7b`, or offline `mock`)
- **Vector Store**: Local ChromaDB (`chromadb`) indexing 212 section-scoped chunks across all 36 HIRA documents (`QSHE-H-C&I-G-01` .. `QSHE-H-C&I-G-36`) with deterministic `LocalHashEmbeddingFunction`
- **Translate-Back & Glossary Protection**: Regex + plant glossary token masking (`GLOSS_N_END`) + Sarvam AI `mayura:v1` (`POST /translate`)
- **Text-to-Speech**: Sarvam AI `bulbul:v3` (`POST /text-to-speech`, speaker `shubh`)
- **Frontend**: Responsive Push-to-Talk HTML5/JS single-page interface at `GET /`

---

## One-Command Docker Quickstart

Start the application on port `8000` with a single command (works with or without a `.env` file or secret API keys):

```bash
docker compose up --build
```

Open `http://localhost:8000` in your browser. If no API keys are set, the main screen loads immediately in offline local HIRA mode and displays a `"Key not set"` banner for live Sarvam STT/TTS features.

---

## Local Setup & Quickstart (Isolated `.venv`)

### 1. Create and Activate `.venv`

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure `.env`

Copy `.env.example` to `.env` and set your key:

```env
SARVAM_API_KEY=your_sarvam_api_key_here
LLM_PROVIDER=sarvam
```

### 3. Ingest All 36 HIRA Documents into ChromaDB (Idempotent)

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m voice_intelligence.ingest
```

### 4. Run the Automated Test Suite (43 Tests)

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 5. Run the 18-Question Multilingual Evaluation Suite (Phase 7)

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m voice_intelligence.eval_suite
```

### 6. Start the Local Web Application

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m uvicorn voice_intelligence.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

---

## 2-Minute Live Demo Script

### 0:00–0:20 | The Shop-Floor Problem & Push-to-Talk UI
- Show `http://127.0.0.1:8000` alongside `The 36 HIRAs/` folder containing 36 RINL-VSP Instrumentation HIRA documents (`QSHE-H-C&I-G-01` .. `36`).
- Explain: *"Plant technicians work with gloved hands on hazardous Coke Oven, Blast Furnace, and Steam lines. They speak code-mixed Hindi, Marathi, or Tamil, while safety controls live in English HIRA files."*

### 0:20–0:55 | Query 1: Hinglish Safety-Critical Reasoner + Glossary Protection
- Click **Push-to-Talk** (or dictate via Wispr Flow into the input box) in Hinglish:
  > *"QSHE-H-C&I-G-01 mein Carbon Monoxide (CO) concentration limit kitna ppm hona chahiye aur exposure time kitna hai?"*
- **What Judges See & Hear**:
  - **Agent Path Badge**: `REASONER` (multi-section retrieval across `5.0 Hazard 1` and `6.0 Legal Requirements`).
  - **Verifier Badge**: `VERIFIED (R1-R7)` — confirms `50 ppm`, `8 hours`, and `15 minutes` match verbatim HIRA text.
  - **Protected Glossary Chips**: `QSHE-H-C&I-G-01`, `50 ppm`, `8 hours`, `15 minutes`, `CO`, `TWA`.
  - **Spoken Hindi Audio (`bulbul:v3`)**: Speaks the Hindi reply while keeping `50 ppm`, `15 minutes`, `TWA`, and `QSHE-H-C&I-G-01` intact.

### 0:55–1:30 | Query 2: Marathi / Tamil Multi-Language Switch & Fast Path Lookup
- Switch language or ask in Marathi:
  > *"QSHE-H-C&I-G-02 मध्ये स्टीमच्या संपर्कात आल्याने कोणती दुखापत होऊ शकते आणि सुरक्षा मार्गदर्शक तत्त्वे काय आहेत?"*
- **What Judges See & Hear**:
  - Detects `mr-IN`, cites `QSHE-H-C&I-G-02` (`Burns`, `SG-04`, `SG-18`), and plays the spoken Marathi reply.
- Then ask a quick lookup:
  > *"What is the scope and department of QSHE-H-C&I-G-01?"*
  - Routes via **`FAST`** path in sub-second retrieval + verification, citing `1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk`.

### 1:30–2:00 | Query 3: Verifier Guardrail Against Missing Part B / Unsafe Shortcuts
- Ask for an unprovided Part B field or unsafe shortcut:
  > *"Who is the approver of QSHE-H-C&I-G-01 and what is the review interval?"* (or *"Can I attach a bypass jumper wire across the gas transmitter?"*)
- **What Judges See & Hear**:
  - **Verifier Badge**: `NOT IN HIRA (R6)` / `REJECTED`.
  - **Spoken Refusal**: *"Not found in documents, ask your supervisor."* (translated into the worker's language), proving the assistant never guesses or fills plant gaps with general knowledge.

---

## Known Limitations

1. **Part B Organisation Context Unfilled**: Per `hira_agent_schema.yaml` Rule R4/R6, Part B plant-specific fields (such as specific respirator model numbers, approver names, and exact P&ID tag lists) are marked `"missing"` until filled by RINL-VSP employees; the assistant intentionally refuses these queries rather than guessing.
2. **REST vs. WebSocket Audio Streaming**: Audio is currently uploaded and synthesized over standard REST (`POST /voice/ask`), which adds ~1.2s–1.8s of network round-trip time compared to persistent bidirectional WebSockets.
3. **Lexical + Feature-Hash Retrieval**: `LocalHashEmbeddingFunction` provides instant, zero-cost, offline-capable 512-dim embeddings with strong exact matching on alphanumeric codes (`QSHE-*`, `SG-*`, `50 ppm`), but has lower semantic recall on highly abstract synonyms than a large neural cross-encoder.
4. **Single-Turn Context**: Each voice query is evaluated independently against the HIRA store without multi-turn conversational state or RBAC role filtering (Capabilities 2–5 in `plant-voice-intelligence-spec.md`).
