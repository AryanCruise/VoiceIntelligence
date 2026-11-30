# graph_app — isolated Neo4j high-level retrieval + website sandbox

This folder is a **copy** of `src/voice_intelligence`, `ingest`, and high-level retrieval.
**Do not edit** the original root `src/`, `ingest/`, or `high level retrieval/` when working here.

## Layout

```text
graph_app/
  src/voice_intelligence/   # website (retrieval swapped to Neo4j pack)
  ingest/                   # copy used only by this sandbox
  high_level_retrieval/     # importable package (renamed, no spaces)
  README.md
```

## What changed vs root `src`

| Kept | Replaced |
|------|----------|
| `/qa/ask`, `/voice/ask`, STT/TTS, translate | Chroma `retrieve_relevant_chunks` in Fast/Reasoner |
| Router, verifier, LLM client | Chroma auto-ingest on empty collection |
| Voice echo | Context = high-level YAML pack → LLM |

## Run (port 8001 — leaves root app on 8000 alone)

From the **repository root**, with the same `.env` (`NEO4J_*`, `OPENROUTER_API_KEY`, Sarvam/LLM keys):

```powershell
$env:PYTHONPATH = "graph_app;graph_app\src"
.\env\Scripts\python.exe -m uvicorn voice_intelligence.main:app --app-dir graph_app/src --host 127.0.0.1 --port 8001 --reload
```

Optional HLR tuning via env / Settings: `HLR_TOP_K`, `HLR_THRESHOLD`, `HLR_PROVIDER`.

## Smoke

```powershell
curl -X POST http://127.0.0.1:8001/qa/ask -H "Content-Type: application/json" -d "{\"question\":\"blocked impulse line on differential pressure transmitter fuel gas\"}"
```

Expect citations with `hira_*` doc ids from the Neo4j pack (not Chroma chunks).

Neo4j must be running (`NEO4J_URI`, typically `bolt://127.0.0.1:7687` or your Aura URI). If the DB is down, retrieval fails loudly with `ServiceUnavailable`.
