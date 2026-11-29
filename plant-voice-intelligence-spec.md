# Plant voice intelligence: finalized concept (working title)

## One-liner
A hands-free voice assistant for manufacturing plant workers. It answers organisation questions in real time and turns what workers say into one permissioned, ever-improving knowledge base. Every level (worker, supervisor, manager, director) works from the same repository through role-scoped agents.

## Users
- Workers, operators, contractors: speak to it, hands busy.
- Supervisors and managers: issue orders by voice, receive briefs and risk views.
- Directors and executives: role agents over the same repository (risk analysis, monitoring).

## Capabilities (priority order)
1. Hands-free Q&A on organisational knowledge: SOPs, manager orders, machine quirks.
2. Hands-free logging: work-relevant speech becomes typed events in an append-only ledger.
3. Scoped briefings: shift change, new machine and new joiner are one query over (person, scope, time window, clearance).
4. Management view: higher-quality logs for risk analysis and monitoring.
5. Live assistance and war-room under new circumstances: built last, on the same ledger.

## Architecture
- Input: normal mic into a speech-to-text adapter. Primary: Wispr Flow. Fallback: faster-whisper small. No noise filtering at first.
- Talker (small LLM): answers fast from a compact, role-scoped state, delegates heavy work, and can cancel or revise tasks when the user changes direction.
- Reasoner (larger model plus tools, background): event extraction, state reconciliation, brief composition, memory consolidation, risk analytics.
- Shared organisational store:
  - Ledger: append-only events with a pointer to the source utterance.
  - Orders: lifecycle of issued, acknowledged, applied, superseded, expired, with scope and expiry.
  - Knowledge graph: machine quirks in two tiers, "heard" and "verified" (a senior person confirms).
- RBAC: relationship-based permissions (OpenFGA or SpiceDB). Filter inside the retrieval query, never after. Identity comes from the auth layer, never from prompts. Every query is audit-logged.
- Output: spoken reply (browser speech synthesis), briefs with citations, management dashboards.

## Self-evolving without retraining
Repeated observations are promoted to candidate quirks. Temporary orders expire with a flag. Conflicts between orders, manuals and practice are surfaced, not silently resolved. Stale items are superseded. Retrieval and memory organisation do the evolving; model weights stay fixed.

## Cheap open-source stack
Wispr API or faster-whisper; Ollama or a hosted open-weights LLM (Qwen, Gemma, Sarvam); SQLite or Postgres with full-text search; pgvector or Qdrant; OpenFGA or SpiceDB; browser TTS. Skipped for now: Pipecat, Graphiti, NATS, Indic ASR models.

## Judge pillars
- Problem and user: knowledge and instructions lost at shift change, onboarding and retirement; handover is a documented incident factor (HSE).
- Frequency and scale: every shift change, every new joiner, every manager order.
- Why now and why voice: hands are busy, information is spoken in the moment and never reaches the log; Wispr-class dictation makes it cheap.
- Alternatives: handover tools, maintenance copilots, frontline knowledge-capture platforms and a voice hackathon entry (FieldMate AI) exist. Differentiator: manager-order lifecycle, hierarchy-scoped briefings, verified-knowledge tiers.
- Hidden pillar, Wispr compatibility: Wispr supplies words; this layer supplies durable, permissioned knowledge. ASR sits behind an adapter.

## Demo
One site, three roles, four or five tagged machines. A manager issues two voice orders (one expiring). An operator logs observations. Shift change, then the incoming brief with sources. A new joiner asks about a machine at their clearance. A contractor asking for a manager-only order is refused.

## Evaluation (numbers, not claims)
- Seed about 20 critical items in a scripted shift. Compare critical-item recall against a naive "summarise the transcript" baseline.
- RBAC leak test: zero restricted items returned to lower roles.
- Expiry test: expired temporary orders are flagged.

## Risks and unverified items
- "Record everything" can read as surveillance: use wake word or push-to-talk, a visible indicator, and worker access to delete their own entries. Check India's data-protection obligations for workplace audio.
- Misheard safety orders: read back and confirm before an order becomes active.
- Heard knowledge must never be presented as verified.
- Unverified: Wispr behaviour on equipment tags, whether the hackathon mandates the Wispr API, competitor Indic support, India retirement-wave claims.

## Build order
1. Ledger and event extraction. 2. Orders lifecycle and RBAC. 3. Handover brief with citations. 4. Gap-detection questions. 5. Q&A and new-joiner mode. 6. Management view. 7. War-room, if time remains.
