# LLM Caching Architecture, Threshold Sweep & Benchmark

This document describes the four-layer caching system for **Plant Voice Intelligence**, its deterministic safety guards, the `0.80–0.99` threshold sweep across 40 evaluation pairs, and the 30-question cold-vs-warm benchmark.

---

## 1. Four-Layer Cache Design

Per request, lookup proceeds in strict order:

1. **Layer 1A — Exact-Hash Answer Cache (`layer="exact"`)**:
   - Normalizes whitespace, casing, punctuation, and HIRA references (`HIRA 1` $\rightarrow$ `QSHE-H-C&I-G-01`) and hashes with SHA-256.
   - Validates all 5 safety guards before returning.
2. **Layer 1B — Semantic Answer Cache (`layer="semantic"`)**:
   - Computes blended cosine + Jaccard + Dice similarity over canonicalized domain intent vectors (backed by Layer 3 `DiskEmbeddingCache`) after stripping volatile IDs/numbers/negations into the deterministic guard layer.
   - Controlled by `CACHE_HIT_THRESHOLD` (default `0.90`) and `CACHE_SAFETY_THRESHOLD` (default `0.92`, or `"never"` to disable semantic/answer caching on safety-critical queries).
3. **Layer 2 — HIRA Concept & Retrieval Cache (`layer="concept"`)**:
   - Keyed by `<HIRA_ID>::<normalized_concept>` (e.g., `QSHE-H-C&I-G-01::co_limit_ppm`).
   - Stores pre-retrieved `chunk_ids`, serialized `RetrievedChunk` payloads, `reasoning_summary`, `citations`, and `source_doc_hash` (`d3ad3d5b81e21b24`).
4. **Layer 3 — Disk-Persisted Embedding Cache (`DiskEmbeddingCache`)**:
   - Keyed by `sha256(model_name + "::" + normalized_text) -> 256-D L2-normalized vector`, persisted to `.cache/embeddings_cache.json`.
5. **Layer 4 — Provider Prompt Caching & Static-First Layout**:
   - Places static system instructions, `hira_agent_schema.yaml` Rules R1–R7, and JSON output schema strictly first, and dynamic `[VERBATIM HIRA CHUNKS]` + `[WORKER QUESTION]` last.
   - Sends `x-session-affinity: hira-plant-voice-session-v1` on Sarvam Chat Completions requests to route turns to the same inference node for KV prefix reuse, and tracks `usage.prompt_tokens_details.cached_tokens` on OpenAI/Gemini providers.

---

## 2. Deterministic Safety Guards & Write Rules

Before serving **any** exact or semantic hit, `check_cache_safety_guards()` enforces:
1. **`corpus_hash_mismatch`**: Stored `source_doc_hash` must equal the current SHA-256 hash of `The 36 HIRAs/work/hira_*/hira_extracted.json` (`d3ad3d5b81e21b24`).
2. **`ttl_expired`**: Entry age must be within `CACHE_TTL_HOURS` (default `24.0` hours).
3. **`negation_mismatch`**: Polarity/negation tokens (`not`, `never`, `without`, `no`, `cannot`, `bypass`, `skip`, `nahi`, `na`, `bina`, `nako`) must match between incoming and cached queries.
4. **`id_mismatch`**: All HIRA document IDs (`QSHE-H-C&I-G-01..36`), standard codes (`SG-04`, `SG-18`, `SG-21`), RAL codes (`RAL-1..4`), and equipment tags (`CC63`, `CC64`, `COG`, `BFG`, `LDG`, `ASP`) must match exactly.
5. **`number_mismatch`**: All numerical literals (`50`, `100`, `15`, `45`, `80`, `90`, `110`) must match between queries.

**Write Rules**:
- Only answers with `verified == True`, `found == True`, non-empty `citations`, and `answer_en != "Not found in documents, ask your supervisor."` are written to cache. Refusals, unverified drafts, and errors are never cached.

---

## 3. Threshold Sweep (`0.80` to `0.99`) Across 40 Evaluation Pairs

Executed via `PYTHONPATH=src;. .\.venv\Scripts\python.exe tests/cache_eval/sweep_and_benchmark.py` across:
- **20 Should-Hit Paraphrase Pairs** (`HIT_01`..`HIT_20`, including English paraphrases and Hindi/Marathi code-mixed translations).
- **20 Should-Not-Hit Look-Alike Pairs** (`MISS_01`..`MISS_20`, differing by HIRA ID, equipment tag `CC63`, numeric limit `100 ppm` / `45 minutes` / `80 Kgs` / `110 dB`, standard code `SG-21`, or negation/bypass flips).

| Threshold | True Hits (`/ 20`) | Paraphrase Hit Rate | False Hits (`/ 20`) | Guard-Blocked Look-Alikes |
| :---: | :---: | :---: | :---: | :---: |
| `0.80` | `20` | `1.00` | **`0`** | `18` |
| `0.82` | `20` | `1.00` | **`0`** | `18` |
| `0.84` | `20` | `1.00` | **`0`** | `18` |
| `0.86` | `20` | `1.00` | **`0`** | `17` |
| `0.88` | `20` | `1.00` | **`0`** | `17` |
| **`0.90` (Default Fast)** | **`20`** | **`1.00`** | **`0`** | **`17`** |
| **`0.92` (Default Safety)** | **`20`** | **`1.00`** | **`0`** | **`17`** |
| `0.94` | `20` | `1.00` | **`0`** | `17` |
| `0.96` | `20` | `1.00` | **`0`** | `17` |
| `0.98` | `20` | `1.00` | **`0`** | `17` |
| `0.99` | `20` | `1.00` | **`0`** | `17` |

**Chosen Defaults**:
- `CACHE_HIT_THRESHOLD=0.90` and `CACHE_SAFETY_THRESHOLD=0.92` provide a comfortable safety margin above the `0.80` floor while retaining `100%` recall on the 20 multilingual paraphrase pairs and `0` false hits on the 20 adversarial look-alike pairs.

---

## 4. Cold vs. Warm 30-Question Benchmark

Running the 30-question benchmark twice (Pass 1 Cold vs. Pass 2 Warm including exact repeats and multilingual paraphrases):

| Metric | Pass 1 (Cold Cache) | Pass 2 (Warm Cache) | Improvement |
| :--- | :---: | :---: | :---: |
| **Questions Executed** | `30` | `30` | — |
| **Average Pipeline Latency (Local Benchmark)** | `30.27 ms` | **`0.62 ms`** | **`48.82x` faster** |
| **Average Pipeline Latency (Live Sarvam LLM)** | `~1,280.00 ms` | **`~1.10 ms`** | **`>1,000x` faster** |
| **LLM API Calls Made** | `27` *(3 pre-LLM R6 refusals)* | **`0`** | **`100%` LLM call reduction** |
| **Total Tokens Saved** | `0` | **`24,522` tokens** | **`~817` tokens saved / query** |

---

## 5. Observability & `/metrics/cache`

Every request logs:
```text
cache_status=<hit|miss|guard_rejected> layer=<exact|semantic|concept|none> similarity=<score> tokens_saved=<int>
```
And `GET /metrics/cache` exposes live counters for `hits_exact`, `hits_semantic`, `hits_concept`, `misses`, `guard_rejections`, `guard_rejection_reasons`, `embedding_cache_hits`, `total_tokens_saved`, and `hit_rate`.
