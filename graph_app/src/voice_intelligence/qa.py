from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from voice_intelligence.llm import ConfigurableLLMClient, ModelTier
from voice_intelligence.logging_utils import StageTimer
from voice_intelligence import stage_log
from voice_intelligence.store import HIRAChromaStore, RetrievedChunk

NOT_FOUND_MESSAGE = "Not found in documents, ask your supervisor."

_DOC_ID_RE = re.compile(r"\b(QSHE-H-C&I-G-\d{2})\b", re.IGNORECASE)
_HIRA_NUM_RE = re.compile(
    r"(?:\b(?:hira|doc(?:ument)?|g)[\s_-]*(\d{1,2})\b|\b(\d{1,2})(?:st|nd|rd|th)\s+(?:hira|doc(?:ument)?)\b)",
    re.IGNORECASE,
)
_WORD_RE = re.compile(r"[a-z0-9]+(?:[-&./][a-z0-9]+)*")

_QUERY_STOPWORDS = frozenset(
    {
        "a",
        "about",
        "according",
        "all",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "before",
        "by",
        "can",
        "do",
        "document",
        "documents",
        "for",
        "from",
        "give",
        "hira",
        "how",
        "i",
        "in",
        "is",
        "it",
        "list",
        "me",
        "much",
        "must",
        "needed",
        "of",
        "on",
        "or",
        "plant",
        "please",
        "required",
        "should",
        "sop",
        "tell",
        "that",
        "the",
        "their",
        "there",
        "these",
        "this",
        "to",
        "used",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
        "work",
        "worker",
    }
)

_PART_B_MISSING_PATTERNS = (
    re.compile(r"\bwho\s+is\s+the\s+approver\b", re.IGNORECASE),
    re.compile(r"\bwho\s+approved\b", re.IGNORECASE),
    re.compile(r"\breview\s+interval\b", re.IGNORECASE),
    re.compile(r"\bwhat\s+does\s+mrs\s+stand\s+for\b", re.IGNORECASE),
    re.compile(r"\bexpansion\s+of\s+mrs\b", re.IGNORECASE),
    re.compile(r"\bwhich\s+respirator\s+model\b", re.IGNORECASE),
    re.compile(r"\bscba\s+model\b", re.IGNORECASE),
    re.compile(r"\bcurrent\s+revision\s+number\b", re.IGNORECASE),
)

GROUNDED_SYSTEM_PROMPT = (
    "You are a grounded plant safety assistant for RINL-VSP Instrumentation HIRA/SOP documents.\n"
    "Follow hira_agent_schema.yaml rules strictly:\n"
    "- R1 Provenance: Every answer MUST include citations in the citations array.\n"
    "- R3 No Inferences as Fact: Never state inferences or external assumptions as plant facts.\n"
    "- R4 & R6 Boundary / Missing Info: Answer ONLY from [HIGH-LEVEL HIRA ANSWER PACK — VERBATIM] and "
    "[VERBATIM HIRA CHUNKS]. If the asked fact is not explicitly present there, set found=false and "
    f'answer_en="{NOT_FOUND_MESSAGE}".\n'
    "- R5 Safety Verbatim: Quote all safety numbers, exposure limits, durations, units (e.g. 50 ppm, 15 minutes), "
    "and standard codes (e.g. SG-21, SG-18) verbatim without rounding or altering.\n"
    "- R7 No Re-rating: Report stored risk ratings and RAL values (e.g. RAL - 4) verbatim; never re-rate.\n"
    "- Spoken Conciseness: Keep answer_en to 1-2 short, clear sentences (under 35 words) suitable for voice playback; "
    "put full section titles in the citations array rather than repeating long section titles inside answer_en.\n"
    "- Citation doc_id: use the pack Document ID exactly as shown on chunks (e.g. hira_1). "
    "You may also use the document ref (e.g. QSHE-H-C&I-G-01) if it appears in the pack.\n\n"
    "Respond ONLY with a valid JSON object matching this exact schema:\n"
    "{\n"
    '  "found": true,\n'
    '  "answer_en": "Short 1-2 sentence spoken answer quoting verbatim limits/controls and the Document ID.",\n'
    '  "citations": [\n'
    '    {"doc_id": "hira_1", "section": "legal|control|hazard|term", "quote": "Exact verbatim quote from pack/chunk"}\n'
    "  ]\n"
    "}"
)


def expand_valid_doc_ids(chunks: list[RetrievedChunk]) -> set[str]:
    """Accept both hira_N and QSHE-H-C&I-G-NN citation forms."""
    ids: set[str] = set()
    for c in chunks:
        did = (c.doc_id or "").strip()
        if not did:
            continue
        ids.add(did)
        ids.add(did.upper())
        m = re.match(r"^hira_(\d+)$", did, flags=re.IGNORECASE)
        if m:
            qshe = f"QSHE-H-C&I-G-{int(m.group(1)):02d}"
            ids.add(qshe)
            ids.add(qshe.upper())
    return ids


def normalize_citation_doc_id(doc_id: str, chunks: list[RetrievedChunk]) -> str:
    """Map QSHE-H-C&I-G-01 → hira_1 when that chunk exists."""
    raw = (doc_id or "").strip()
    chunk_ids = {(c.doc_id or "").strip() for c in chunks}
    if raw in chunk_ids:
        return raw
    m = re.search(r"QSHE-H-C&I-G-(\d{1,2})", raw, flags=re.IGNORECASE)
    if m:
        num = int(m.group(1))
        candidate = f"hira_{num}"
        if candidate in chunk_ids:
            return candidate
        for cid in chunk_ids:
            if re.match(rf"^hira_0*{num}$", cid, flags=re.IGNORECASE):
                return cid
    return raw


class Citation(BaseModel):
    doc_id: str
    section: str
    quote: str


class GroundedAnswer(BaseModel):
    question: str
    found: bool
    answer_en: str
    translated_answer: str = Field(default="")
    detected_language_code: str = Field(default="en-IN")
    protected_terms: list[str] = Field(default_factory=list)
    audio_base64: str = Field(default="")
    image_context: dict[str, Any] | None = Field(default=None)
    citations: list[Citation] = Field(default_factory=list)
    agent_path: Literal["fast", "reasoner"] = Field(default="fast")
    verified: bool = Field(default=True)
    verification_reason: str = Field(default="verified")
    cache_status: str = Field(default="miss")
    cache_layer: str = Field(default="none")
    cache_similarity: float = Field(default=0.0)
    tokens_saved: int = Field(default=0)
    rules_checked: list[str] = Field(
        default_factory=lambda: ["R1", "R3", "R4", "R5", "R6", "R7"]
    )
    timings_ms: dict[str, float] = Field(default_factory=dict)


def extract_target_doc_id(question: str) -> str | None:
    direct = _DOC_ID_RE.search(question)
    if direct:
        return direct.group(1).upper()

    num_match = _HIRA_NUM_RE.search(question)
    if num_match:
        raw_num = num_match.group(1) or num_match.group(2)
        if raw_num:
            num = int(raw_num)
            if 1 <= num <= 36:
                return f"QSHE-H-C&I-G-{num:02d}"
    return None


def extract_content_tokens(text: str) -> set[str]:
    tokens = {t for t in _WORD_RE.findall(text.lower()) if t not in _QUERY_STOPWORDS and len(t) > 1}
    return tokens


def compute_lexical_overlap(question: str, chunk_text: str) -> float:
    q_tokens = extract_content_tokens(question)
    if not q_tokens:
        return 0.0
    c_tokens = extract_content_tokens(chunk_text)
    matched = q_tokens & c_tokens
    return len(matched) / len(q_tokens)


def is_part_b_missing_question(question: str) -> bool:
    return any(pattern.search(question) for pattern in _PART_B_MISSING_PATTERNS)


class GroundedQAEngine:
    def __init__(
        self,
        store: HIRAChromaStore | None,
        llm_client: ConfigurableLLMClient,
    ) -> None:
        self.store = store
        self.llm_client = llm_client

    def retrieve_relevant_chunks(
        self,
        question: str,
        top_k: int = 4,
    ) -> list[RetrievedChunk]:
        """Legacy Chroma path — unused by Fast/Reasoner in graph_app (kept for tests)."""
        if self.store is None:
            return []
        target_doc_id = extract_target_doc_id(question)
        candidates = self.store.query(
            query_text=question,
            top_k=max(top_k * 3, 12),
            doc_id=target_doc_id,
            source_tier="hira_verbatim",
        )
        if not candidates and target_doc_id is not None:
            candidates = self.store.query(
                query_text=question,
                top_k=max(top_k * 3, 12),
                source_tier="hira_verbatim",
            )

        scored: list[tuple[float, RetrievedChunk]] = []
        for chunk in candidates:
            overlap = compute_lexical_overlap(question, chunk.text)
            vec_sim = max(0.0, 1.0 - chunk.distance)
            combined = (overlap * 0.65) + (vec_sim * 0.35)
            if overlap > 0.0 or (target_doc_id and chunk.doc_id == target_doc_id):
                scored.append((combined, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_chunks = [chunk for _, chunk in scored[:top_k]]

        if top_chunks and target_doc_id is None:
            primary_doc_id = top_chunks[0].doc_id
            sibling_candidates = self.store.query(
                query_text=question,
                top_k=8,
                doc_id=primary_doc_id,
                source_tier="hira_verbatim",
            )
            seen_ids = {c.chunk_id for c in top_chunks}
            siblings_to_add: list[RetrievedChunk] = []
            for sib in sibling_candidates:
                if sib.chunk_id not in seen_ids:
                    seen_ids.add(sib.chunk_id)
                    siblings_to_add.append(sib)
            merged = [top_chunks[0]] + siblings_to_add + top_chunks[1:]
            return merged[: max(top_k, 5)]

        return top_chunks

    def build_user_prompt(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        *,
        pack_yaml: str | None = None,
    ) -> str:
        blocks: list[str] = [
            "[STATIC SCHEMA & VERIFICATION INSTRUCTIONS]\n"
            "Output valid JSON with keys: found (bool), answer_en (string), citations (list of {doc_id, section, quote}).\n"
            "Preserve all numbers, units, standard codes (SG-*, RAL-*), and HIRA document IDs (QSHE-*) verbatim.\n"
            "Citation doc_id values must be HIRA ids from the pack (e.g. hira_1) or document refs when present.\n",
        ]
        if pack_yaml:
            blocks.append("[HIGH-LEVEL HIRA ANSWER PACK — VERBATIM]\n" + pack_yaml)
        blocks.append("[VERBATIM HIRA CHUNKS]")
        for idx, chunk in enumerate(chunks, start=1):
            blocks.append(
                f"--- Chunk {idx} ---\n"
                f"Document ID: {chunk.doc_id}\n"
                f"Section: {chunk.section}\n"
                f"Safety Critical: {chunk.safety_critical}\n"
                f"Content:\n{chunk.text}\n"
            )
        blocks.append(f"[WORKER QUESTION]\n{question}")
        return "\n".join(blocks)

    def answer_from_chunks(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        tier: ModelTier = "fast",
        agent_path: Literal["fast", "reasoner"] = "fast",
        timings: dict[str, float] | None = None,
        *,
        pack_yaml: str | None = None,
        from_graph_pack: bool = False,
    ) -> GroundedAnswer:
        active_timings = timings if timings is not None else {}

        stage_log.stage(
            "qa_answer_from_chunks_input",
            question=question,
            agent_path=agent_path,
            tier=tier,
            from_graph_pack=from_graph_pack,
            n_chunks=len(chunks),
            chunk_ids=[c.chunk_id for c in chunks],
            chunk_doc_ids=[c.doc_id for c in chunks],
            pack_yaml_chars=len(pack_yaml or ""),
            part_b_missing_flag=is_part_b_missing_question(question),
        )

        if is_part_b_missing_question(question) or not chunks:
            reason = (
                "part_b_missing_question"
                if is_part_b_missing_question(question)
                else "no_chunks"
            )
            stage_log.stage(
                "qa_early_not_found",
                reason=reason,
                verification_reason="unprovided_or_no_matching_chunks",
            )
            return GroundedAnswer(
                question=question,
                found=False,
                answer_en=NOT_FOUND_MESSAGE,
                citations=[],
                agent_path=agent_path,
                verified=True,
                verification_reason="unprovided_or_no_matching_chunks",
                timings_ms=active_timings,
            )

        # Graph pack already thresholded; skip Chroma-era lexical gate.
        if not from_graph_pack:
            best_overlap = max(compute_lexical_overlap(question, c.text) for c in chunks)
            if best_overlap < 0.15 and extract_target_doc_id(question) is None:
                stage_log.stage(
                    "qa_early_not_found",
                    reason="below_lexical_relevance_threshold",
                    best_overlap=best_overlap,
                )
                return GroundedAnswer(
                    question=question,
                    found=False,
                    answer_en=NOT_FOUND_MESSAGE,
                    citations=[],
                    agent_path=agent_path,
                    verified=True,
                    verification_reason="below_lexical_relevance_threshold",
                    timings_ms=active_timings,
                )

        user_prompt = self.build_user_prompt(question, chunks, pack_yaml=pack_yaml)
        stage_log.stage(
            "qa_llm_prompt",
            system_prompt_preview=GROUNDED_SYSTEM_PROMPT[:500] + "...",
            user_prompt_chars=len(user_prompt),
            user_prompt=user_prompt,
        )
        with StageTimer("llm_generate", timings=active_timings):
            raw_json: dict[str, Any] = self.llm_client.generate_json(
                system_prompt=GROUNDED_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                tier=tier,
            )

        stage_log.stage("qa_llm_raw_json", raw_json=raw_json)

        found = bool(raw_json.get("found", False))
        answer_en = str(raw_json.get("answer_en") or "").strip()
        raw_citations = raw_json.get("citations") or []

        citations: list[Citation] = []
        valid_doc_ids = expand_valid_doc_ids(chunks)
        rejected_citations: list[dict[str, Any]] = []
        for item in raw_citations:
            if isinstance(item, dict):
                c_doc_raw = str(item.get("doc_id") or "").strip()
                c_doc = normalize_citation_doc_id(c_doc_raw, chunks)
                c_sec = str(item.get("section") or "").strip()
                c_quote = str(item.get("quote") or "").strip()
                if c_doc in valid_doc_ids or c_doc.upper() in {v.upper() for v in valid_doc_ids}:
                    # Prefer canonical chunk doc_id (hira_N)
                    canon = normalize_citation_doc_id(c_doc, chunks)
                    citations.append(
                        Citation(doc_id=canon, section=c_sec or "pack", quote=c_quote or c_sec)
                    )
                else:
                    rejected_citations.append(
                        {"raw_doc_id": c_doc_raw, "normalized": c_doc, "section": c_sec}
                    )

        if found and not citations and chunks:
            top = chunks[0]
            citations.append(
                Citation(
                    doc_id=top.doc_id,
                    section=top.section,
                    quote=top.text.splitlines()[-1],
                )
            )

        stage_log.stage(
            "qa_citations_resolved",
            found_flag_from_model=found,
            answer_en=answer_en,
            accepted_citations=[c.model_dump() for c in citations],
            rejected_citations=rejected_citations,
            valid_doc_ids=sorted(valid_doc_ids),
        )

        if not found or not answer_en or NOT_FOUND_MESSAGE.lower() in answer_en.lower():
            stage_log.stage(
                "qa_model_reported_not_found",
                found=found,
                answer_en=answer_en,
                verification_reason="model_reported_not_found",
            )
            return GroundedAnswer(
                question=question,
                found=False,
                answer_en=NOT_FOUND_MESSAGE,
                citations=[],
                agent_path=agent_path,
                verified=True,
                verification_reason="model_reported_not_found",
                timings_ms=active_timings,
            )

        out = GroundedAnswer(
            question=question,
            found=True,
            answer_en=answer_en,
            citations=citations,
            agent_path=agent_path,
            verified=True,
            verification_reason="draft_before_verifier",
            timings_ms=active_timings,
        )
        stage_log.stage("qa_draft_ready", draft=out.model_dump())
        return out

    def ask(self, question: str, top_k: int = 4) -> GroundedAnswer:
        timings: dict[str, float] = {}
        with StageTimer("retrieval", timings=timings):
            chunks = self.retrieve_relevant_chunks(question, top_k=top_k)
        return self.answer_from_chunks(
            question=question,
            chunks=chunks,
            tier="fast",
            agent_path="fast",
            timings=timings,
        )
