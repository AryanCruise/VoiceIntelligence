# AI Usage Disclosure

This document states honestly which AI tools, coding assistants, and machine learning models were used to design, build, test, and run **Plant Voice Intelligence** for the *India Runs on Voice (Scaler × Wispr Flow)* hackathon.

---

## 1. Development & Pair-Programming Tools

- **Google DeepMind Antigravity (AI Pair-Programming Agent)**:
  - Used for iterative software engineering across Phases 0–8: scaffolding the FastAPI application, implementing the HIRA section chunker and ChromaDB store, writing the Router/Fast/Reasoner/Verifier agents per `hira_agent_schema.yaml` Rules R1–R7, building the Push-to-Talk web UI, and authoring the `pytest` unit test and evaluation suites.
- **Wispr Flow (Voice Dictation)**:
  - Used for hands-free voice dictation of prompts, test queries, and HIRA safety questions during development and local testing.

---

## 2. Runtime AI & Speech Models

- **Sarvam AI Speech-to-Text (`saaras:v3`, `mode="translate"`)**:
  - Used at runtime via `POST https://api.sarvam.ai/speech-to-text` to transcribe and translate spoken Indic and code-mixed worker queries into English text while detecting the spoken `language_code` (`hi-IN`, `mr-IN`, `ta-IN`, `en-IN`, etc.).
- **Sarvam AI Chat Completions (`sarvam-105b-conversations`)**:
  - Used as the default grounded LLM (`LLM_PROVIDER=sarvam`) to synthesize concise, section-cited English answers strictly from retrieved verbatim HIRA chunks.
  - The system also supports switching via `.env` (`LLM_PROVIDER`) to **OpenAI** (`gpt-4o-mini`), **Google Gemini** (`gemini-2.5-flash`), **Groq** (`llama-3.1-8b-instant` / `llama-3.3-70b-versatile`), **Ollama** (`qwen2.5`), or an offline deterministic **`mock`** provider.
- **Sarvam AI Text Translation (`mayura:v1`)**:
  - Used at runtime via `POST https://api.sarvam.ai/translate` (`mode="code-mixed"`, `numerals_format="international"`) together with deterministic regex glossary masking (`src/voice_intelligence/translate.py`) to translate verified English answers back into the worker's language without corrupting part codes, numbers, units, or document IDs.
- **Sarvam AI Text-to-Speech (`bulbul:v3`, speaker `shubh`)**:
  - Used at runtime via `POST https://api.sarvam.ai/text-to-speech` to synthesize spoken audio responses in the worker's language.

---

## 3. Non-Generative Verification & Retrieval Components

- **ChromaDB + Deterministic Feature-Hashing Embeddings (`LocalHashEmbeddingFunction`)**:
  - All 36 RINL-VSP HIRA documents (212 chunks) are indexed locally using deterministic 512-dimensional L2-normalized feature-hashing vectors combined with lexical keyword overlap scoring.
- **Deterministic Rule Verifier (`VerifierAgent`)**:
  - Every LLM draft answer is checked deterministically in Python against the retrieved HIRA chunks for citation provenance (Rule R1), absence of speculative inference (Rule R3), Part B unprovided gap boundaries (Rule R4/R6), 100% verbatim numeric and standard-code match (Rule R5/R7), and sentence-level lexical grounding before any answer is translated or spoken to a worker.
