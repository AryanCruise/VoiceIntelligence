# VoiceIntelligence — project flow and architecture

Planning map of the repository **as it exists today**. Use this document to plan replacing the website’s Chroma retrieval with the Neo4j high-level retrieval pack. This file does not change runtime behaviour.

Related docs (do not duplicate here):

- [Agentic RAG architecture knowledge graph retrieval.md](Agentic%20RAG%20architecture%20knowledge%20graph%20retrieval.md) — target agentic graph loop
- [ai-usage.md](ai-usage.md) — hackathon voice / Chroma stack notes
- [caching.md](caching.md) — website answer / concept cache
- [plant-voice-intelligence-spec.md](plant-voice-intelligence-spec.md) — product / security intent

---

## 1. Purpose

VoiceIntelligence currently has **three layers that are not fully connected**:

| Layer | Folder | Role |
|-------|--------|------|
| Graph knowledge build | [`ingest/`](../ingest/) | Prepare HIRA YAML → compile → embed → load Neo4j |
| High-level graph RAG | [`high level retrieval/`](../high%20level%20retrieval/) | Query → Document vector search → graph expand → rerank → YAML answer pack |
| Website + voice UI | [`src/voice_intelligence/`](../src/voice_intelligence/) | FastAPI, STT/TTS, agents, **Chroma-based** grounded QA |

Today the website answers from **Chroma chunks**. High-level retrieval already produces a structured **YAML pack from Neo4j**, but FastAPI does **not** call it yet.

---

## 2. Repo map

| Path | What it is |
|------|------------|
| `The 36 HIRAs/` | Source HIRA YAML / work JSON (inputs for both Neo4j ingest and website Chroma ingest) |
| `ingest/` | Neo4j graph pipeline (`python -m ingest`) |
| `high level retrieval/` | Fixed high-level RAG over Neo4j `doc_embedding` (no CLI flags; edit variables in `main.py`) |
| `src/voice_intelligence/` | Website package: FastAPI app, Chroma store, agents, LLM, voice |
| `tests/` | Unit / integration tests (`tests/ingest`, `tests/high_level_retrieval`, website tests) |
| `docs/` | Architecture and product notes |
| `build/` | Compiled graph artifacts, cache SQLite, run manifests, calibration JSON |

---

## 3. End-to-end flows (current state)

Two parallel paths share HIRA source material but use different indexes and retrieval code.

```mermaid
flowchart TB
  yamlHira["The 36 HIRAs output_v2 YAML"]
  ingestPipe["ingest prepare compile embed load"]
  neo4j["Neo4j voiceintelligence-1"]
  hlr["high level retrieval pipeline"]
  pack["answer_pack.yaml"]
  site["src voice_intelligence FastAPI"]
  chroma["Chroma hira_knowledge"]
  llm["LLM grounded answer"]

  yamlHira --> ingestPipe --> neo4j --> hlr --> pack
  yamlHira --> site
  site --> chroma --> llm
  pack -.->|"not wired yet"| site
```

### Graph path (ingest → high-level RAG)

1. `ingest` reads `output_v2/hira_n/*.yaml`, compiles nodes/edges, embeds with OpenRouter, loads Neo4j.
2. High-level retrieval embeds the user query, searches **Document-only** index `doc_embedding`, expands hazards/controls/legal/terms, cross-encoder reranks, thresholds, writes one pack file.

### Website path (Chroma RAG)

1. On empty collection, FastAPI may call `src/.../ingest.py` to chunk `hira_extracted.json` (+ optional Part B YAML) into Chroma.
2. `/qa/ask` or `/voice/ask` → `HIRAOrchestrator` → retrieve Chroma chunks → LLM JSON answer → optional translate/TTS.

---

## 4. Ingest (`ingest/`) — Neo4j knowledge build

**Entry:** `python -m ingest` → [`ingest/run.py`](../ingest/run.py) (Typer: `init`, `compile`, `embed`, `load`, `verify`, `stats`, `run`).

**Config:** [`ingest/config.yaml`](../ingest/config.yaml) + [`ingest/config.py`](../ingest/config.py) (`load_settings()`), secrets from root `.env` (`NEO4J_*`, `OPENROUTER_API_KEY`).

### Stages

| Stage | Module | Output |
|-------|--------|--------|
| Prepare | `prepare.py` | Validated docs + merged term registry |
| Compile | `compile.py` | `CompiledGraph` (nodes, edges, cards/anchors) |
| Embed | `ai.py` + compile | Vectors into nodes; cache `build/cache.sqlite` |
| Load | `db.py` | Neo4j upsert; schema/indexes |
| Verify | `db.py` / `report.py` | Checks + checkpoints under `build/` |

### Graph shape (summary)

- **Labels:** `Document`, `Hazard`, `Control`, `Legal`, `Term` (+ `Anchor` on searchable nodes); `Meta` for embedding/schema versions.
- **Relationships:** `HAS_HAZARD`, `CONTROLLED_BY`, `CITES`, `USES_TERM`, `MENTIONS`, `NEEDS`.
- **Vector indexes:** `doc_embedding` on `Document.embedding`; `anchor_embedding` on `Anchor.embedding`.
- **Default database:** `voiceintelligence-1` (overridable via `NEO4J_DATABASE`).

High-level retrieval depends on this pipeline having loaded Documents with embeddings and a live `doc_embedding` index. It does not re-ingest.

---

## 5. High-level retrieval (`high level retrieval/`) — graph RAG

**Role:** Situational / broad HIRA search. **No LLM** in this package — only embedding + rerank API (or local/fake reranker).

**Entry (no CLI flags):** edit variables in [`high level retrieval/main.py`](../high%20level%20retrieval/main.py), then:

```text
python "high level retrieval/main.py"
```

Key variables: `QUERY`, `TOP_K`, `THRESHOLD`, `STAGE` (`vector` | `full`), `RERANK_PROVIDER`, `RUN_MODE` (`search` | `calibrate`).

**Programmatic API:** [`tools.search_hira_high`](../high%20level%20retrieval/tools.py) / `search_hira_high_dict` — intended tool surface for a thinking agent / website glue.

### Pipeline

```mermaid
flowchart LR
  Q[raw query] --> V[vector top-k Documents]
  V --> G[graph collect units]
  G --> R[cross-encoder rerank]
  R --> T[threshold and caps]
  T --> Y[YAML answer pack]
```

| Step | Module | Behaviour |
|------|--------|-----------|
| Vector | `search.py`, `neo4j_client.py` | Embed via `ingest.ai.OpenRouterClient`; query `doc_embedding` |
| Graph collect | `graph_collect.py` | Hazards+controls, legal, terms; build `rerank_text` |
| Rerank | `reranker.py` | Default OpenRouter `cohere/rerank-v3.5` |
| Compile | `compile_pack.py` | Score ≥ threshold; nest controls; report truncation |
| Orchestrate | `pipeline.py` | Timings; overwrite pack file |
| Calibrate | `calibrate.py` | Grid on `tests/high_level_questions.yaml` (does not auto-write config) |

**Output (reset each full run):**  
[`high level retrieval/retrieval results/answer_pack.yaml`](../high%20level%20retrieval/retrieval%20results/answer_pack.yaml)

**Shared with ingest:** same Neo4j settings, same embedding model/dim, `DOC_VECTOR_INDEX` from `ingest.db`.

---

## 6. Website (`src/voice_intelligence`) — UI and current RAG

**Entry:** FastAPI `create_app()` in [`main.py`](../src/voice_intelligence/main.py) (e.g. uvicorn `voice_intelligence.main:app` with `--app-dir src`).

### HTTP surface

| Route | Role |
|-------|------|
| `GET /` | Static push-to-talk UI |
| `GET /health` | Status / models / Chroma collection |
| `POST /qa/ask` | Text (+ optional image) grounded QA |
| `POST /voice/ask` | Audio → STT → QA → translate → TTS |
| `POST /voice/echo` | STT/TTS echo (no RAG) |
| `GET /metrics/cache` | Cache metrics |

### Agent loop (current)

[`agents.py`](../src/voice_intelligence/agents.py) — `HIRAOrchestrator.answer_question`:

1. Optional image cues (`vision.py`) appended to the question text  
2. `RouterAgent` → `fast` or `reasoner`  
3. `HIRACacheManager` may short-circuit  
4. Fast / Reasoner path retrieves chunks, then `GroundedQAEngine.answer_from_chunks`  
5. `VerifierAgent` checks citations / grounding rules  
6. Optional cache store  

### Current retrieval (to be replaced)

| Piece | File | Notes |
|-------|------|-------|
| Chunk discover / Chroma upsert | `chunking.py`, `ingest.py` | **Not** the root `ingest/` Neo4j pipeline |
| Vector store | `store.py` `HIRAChromaStore` | Persist dir `.chroma`, collection `hira_knowledge` |
| Embeddings | `LocalHashEmbeddingFunction` | Local hash vectors (not OpenRouter) |
| Retrieve + lexical re-rank | `qa.py` `retrieve_relevant_chunks` | Chroma top-k + overlap scoring |
| Prompt | `qa.py` `build_user_prompt` | Verbatim chunk blocks + worker question |
| LLM | `llm.py` `ConfigurableLLMClient` | Fast vs reasoner model tiers |

Voice (`voice.py`), translation (`translate.py`), validation, and resilience stay around the QA core; they do not define retrieval.

---

## 7. Config split

| Concern | Where | Typical keys |
|---------|--------|--------------|
| Website | `src/voice_intelligence/config.py` `Settings` | Chroma paths, `hira_data_dir`, LLM/Sarvam, cache |
| Neo4j ingest + HLR | `ingest/config.py` + `ingest/config.yaml` | `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`, `OPENROUTER_API_KEY`, embedding model/dim |
| HLR rerank defaults | `high level retrieval/config.py` | `RerankConfig.threshold`, provider, caps |

Root [`.env`](../.env) / [`.env.example`](../.env.example) may hold both sets of variables; the website package does not read Neo4j settings today.

---

## 8. Module cheat sheet

### Neo4j ingest

`ingest/run.py`, `prepare.py`, `compile.py`, `ai.py`, `db.py`, `report.py`, `config.py`

### High-level RAG

`config.py`, `search.py`, `neo4j_client.py`, `graph_collect.py`, `reranker.py`, `compile_pack.py`, `pipeline.py`, `tools.py`, `main.py`, `calibrate.py`

### Website

`main.py`, `agents.py`, `qa.py`, `store.py`, `chunking.py`, `ingest.py`, `llm.py`, `cache.py`, `voice.py`, `translate.py`, `vision.py`, `cli.py`, `eval_suite.py`

---

## 9. Integration seam (planning only)

Goal for a later change: **remove Chroma as the answer context source** and **feed the high-level YAML pack** into the website’s LLM path.

### What to keep

- FastAPI routes, STT/TTS, translation, vision hints (as question text)
- Router / verifier / cache policy (decide per ticket whether cache keys change)
- Neo4j `ingest/` as source of truth for HIRA graph content
- High-level pipeline as the retrieval implementation (`search_hira_high` / `HighLevelPipeline`)

### What to replace or bypass

| Current | Replacement direction |
|---------|----------------------|
| `HIRAChromaStore.query` + `retrieve_relevant_chunks` | Call `search_hira_high` / `search_hira_high_dict` (or `HighLevelPipeline.run`) |
| Chunk list in `build_user_prompt` | Serialise pack YAML (or structured sections) as the grounded context |
| `src/.../ingest.py` auto-ingest into Chroma | Stop depending on empty-Chroma bootstrap once Neo4j+HLR is required |
| Hash embeddings for retrieval | OpenRouter query embed already inside HLR; website need not embed for search |

### Likely touchpoints

1. [`agents.py`](../src/voice_intelligence/agents.py) — FastPath / ReasonerPath: swap retrieval call before `answer_from_chunks`.  
2. [`qa.py`](../src/voice_intelligence/qa.py) — adapt `build_user_prompt` / `answer_from_chunks` to pack-shaped context (and citation ids that match pack `doc_id`s such as `hira_1`).  
3. [`main.py`](../src/voice_intelligence/main.py) — `get_orchestrator`: stop requiring Chroma ingest; inject HLR config / Neo4j availability checks.  
4. [`config.py`](../src/voice_intelligence/config.py) — surface Neo4j / OpenRouter / rerank threshold for the app process (or load via `ingest.config`).  
5. Deprecate or gate Chroma paths in `store.py` / website `ingest.py` after cutover.

### Explicit non-goals of this doc

- Implementing the cutover  
- Building low-level / agentic graph tools beyond the existing high-level pack  
- Changing Neo4j schema or re-running ingest  

---

## 10. Mental model (one paragraph)

**Ingest** materialises plant HIRAs as a Neo4j graph with Document embeddings. **High-level retrieval** turns a natural-language question into a thresholded, scored YAML pack of hazards, controls, legal items, and terms — ready for an LLM or agent to read. The **website** already has voice, routing, verification, and grounded generation, but still gathers context from **Chroma**. Completing the product means pointing that generation step at the high-level pack and retiring Chroma retrieval as the context path.
