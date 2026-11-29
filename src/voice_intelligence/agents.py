from __future__ import annotations

import re
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.logging_utils import StageTimer
from voice_intelligence.qa import (
    NOT_FOUND_MESSAGE,
    GroundedAnswer,
    GroundedQAEngine,
    extract_content_tokens,
    is_part_b_missing_question,
)
from voice_intelligence.store import HIRAChromaStore, RetrievedChunk
from voice_intelligence.vision import ImageVectorContext

if TYPE_CHECKING:
    from voice_intelligence.cache import HIRACacheManager

_SAFETY_OR_REASONER_KEYWORDS = frozenset(
    {
        "accident",
        "acid",
        "act",
        "alarm",
        "alkali",
        "before",
        "bfg",
        "bleed",
        "burn",
        "burns",
        "bypass",
        "calibrate",
        "calibration",
        "carbon",
        "category",
        "clearance",
        "co",
        "cog",
        "concentration",
        "confined",
        "control",
        "controls",
        "cut",
        "danger",
        "dangerous",
        "drain",
        "draining",
        "electric",
        "electrical",
        "emergency",
        "explosion",
        "exposure",
        "factories",
        "fall",
        "fire",
        "fumes",
        "gas",
        "gases",
        "guideline",
        "guidelines",
        "harm",
        "hazard",
        "hazardous",
        "hazards",
        "high",
        "impulse",
        "injury",
        "isolate",
        "isolation",
        "jumper",
        "ldg",
        "leak",
        "leakage",
        "legal",
        "likelihood",
        "limit",
        "limits",
        "lockout",
        "loto",
        "minutes",
        "mitigation",
        "monitor",
        "monoxide",
        "msds",
        "non-sparking",
        "oxygen",
        "Lists",
        "permit",
        "permission",
        "poison",
        "poisoning",
        "poisonous",
        "ppe",
        "ppes",
        "ppm",
        "precaution",
        "precautions",
        "pressure",
        "procedure",
        "protection",
        "radiation",
        "ral",
        "rating",
        "ratings",
        "replace",
        "replacement",
        "requirement",
        "requirements",
        "risk",
        "risks",
        "safe",
        "safety",
        "schedule",
        "severity",
        "shock",
        "shutdown",
        "slip",
        "spark",
        "steam",
        "step",
        "steps",
        "stop",
        "toxic",
        "twa",
        "valve",
        "valves",
    }
)

_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_CODE_RE = re.compile(r"\b(?:SG-\d+|RAL\s*-\s*\d+|QSHE-H-C&I-G-\d{2})\b", re.IGNORECASE)
_SPECULATIVE_RE = re.compile(
    r"\[inference|\bprobably\b|\bi\s+assume\b|\btypically\s+in\s+most\s+plants\b",
    re.IGNORECASE,
)


class RoutingDecision(BaseModel):
    path: Literal["fast", "reasoner"]
    safety_critical: bool
    reason: str
    sub_queries: list[str] = Field(default_factory=list)


class VerificationResult(BaseModel):
    approved: bool
    reason: str
    unsupported_numbers_or_codes: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    rules_checked: list[str] = Field(
        default_factory=lambda: ["R1", "R3", "R4", "R5", "R6", "R7"]
    )


class RouterAgent:
    def route(self, question: str) -> RoutingDecision:
        lowered = question.lower().replace("personnel at risk", "personnel_lookup")
        words = set(re.findall(r"[a-z0-9-]+", lowered))
        matched_safety = sorted(words & _SAFETY_OR_REASONER_KEYWORDS)

        is_multi_part = (
            question.count("?") > 1
            or " and also " in lowered
            or ("hazard" in words and ("control" in words or "controls" in words))
            or ("control" in words and ("rating" in words or "ral" in words or "legal" in words))
            or ("before" in words and ("after" in words or "start" in words))
        )

        if matched_safety or is_multi_part:
            sub_queries = [question]
            if is_multi_part or len(matched_safety) >= 2:
                sub_queries.append(f"{question} existing controls hazard identification")
                sub_queries.append(f"{question} legal requirements safety guidelines risk rating RAL")
            return RoutingDecision(
                path="reasoner",
                safety_critical=True,
                reason=f"Safety-critical or multi-step query (triggers: {', '.join(matched_safety[:5]) or 'multi-part'})",
                sub_queries=sub_queries,
            )

        return RoutingDecision(
            path="fast",
            safety_critical=False,
            reason="Simple metadata, scope, activity, or personnel lookup",
            sub_queries=[question],
        )


class FastPathAgent:
    def __init__(self, qa_engine: GroundedQAEngine) -> None:
        self.qa_engine = qa_engine

    def run(
        self,
        question: str,
        timings: dict[str, float],
    ) -> tuple[GroundedAnswer, list[RetrievedChunk]]:
        with StageTimer("retrieval", timings=timings):
            chunks = self.qa_engine.retrieve_relevant_chunks(question, top_k=3)

        answer = self.qa_engine.answer_from_chunks(
            question=question,
            chunks=chunks,
            tier="fast",
            agent_path="fast",
            timings=timings,
        )
        return answer, chunks


class ReasonerPathAgent:
    def __init__(self, qa_engine: GroundedQAEngine) -> None:
        self.qa_engine = qa_engine

    def run(
        self,
        question: str,
        decision: RoutingDecision,
        timings: dict[str, float],
    ) -> tuple[GroundedAnswer, list[RetrievedChunk]]:
        queries = decision.sub_queries or [question]
        merged_chunks: list[RetrievedChunk] = []
        seen_ids: set[str] = set()

        with StageTimer("retrieval", timings=timings):
            primary_chunks = self.qa_engine.retrieve_relevant_chunks(question, top_k=5)
            for chunk in primary_chunks:
                if chunk.chunk_id not in seen_ids:
                    seen_ids.add(chunk.chunk_id)
                    merged_chunks.append(chunk)

            primary_doc_id = merged_chunks[0].doc_id if merged_chunks else None
            if primary_doc_id:
                doc_siblings = self.qa_engine.store.query(
                    query_text=question,
                    top_k=8,
                    doc_id=primary_doc_id,
                    source_tier="hira_verbatim",
                )
                for sib in doc_siblings:
                    if sib.chunk_id not in seen_ids:
                        seen_ids.add(sib.chunk_id)
                        merged_chunks.append(sib)

            for sub_q in queries[1:]:
                sub_chunks = self.qa_engine.retrieve_relevant_chunks(sub_q, top_k=3)
                for chunk in sub_chunks:
                    if chunk.chunk_id not in seen_ids:
                        seen_ids.add(chunk.chunk_id)
                        merged_chunks.append(chunk)

        selected_chunks = merged_chunks[:7]
        answer = self.qa_engine.answer_from_chunks(
            question=question,
            chunks=selected_chunks,
            tier="reasoner",
            agent_path="reasoner",
            timings=timings,
        )
        return answer, selected_chunks


class VerifierAgent:
    def verify(
        self,
        question: str,
        draft: GroundedAnswer,
        retrieved_chunks: list[RetrievedChunk],
    ) -> VerificationResult:
        if not draft.found or draft.answer_en.strip() == NOT_FOUND_MESSAGE:
            return VerificationResult(approved=True, reason="explicit_not_found")

        if is_part_b_missing_question(question):
            return VerificationResult(
                approved=False,
                reason="R6_part_b_unprovided_field_cannot_be_answered",
                unsupported_claims=[draft.answer_en],
            )

        if not retrieved_chunks:
            return VerificationResult(
                approved=False,
                reason="R1_no_retrieved_chunks_for_answer",
                unsupported_claims=[draft.answer_en],
            )

        valid_doc_ids = {c.doc_id.upper() for c in retrieved_chunks}
        if not draft.citations:
            return VerificationResult(
                approved=False,
                reason="R1_missing_citations",
                unsupported_claims=[draft.answer_en],
            )

        for citation in draft.citations:
            if citation.doc_id.upper() not in valid_doc_ids:
                return VerificationResult(
                    approved=False,
                    reason=f"R1_cited_doc_not_in_retrieved_chunks:{citation.doc_id}",
                    unsupported_claims=[citation.doc_id],
                )

        if _SPECULATIVE_RE.search(draft.answer_en):
            return VerificationResult(
                approved=False,
                reason="R3_speculative_or_inference_presented_as_fact",
                unsupported_claims=[draft.answer_en],
            )

        combined_source = "\n".join(c.text for c in retrieved_chunks)
        combined_source_lower = combined_source.lower()

        norm_source_codes = {re.sub(r"\s+", "", code.upper()) for code in _CODE_RE.findall(combined_source)}
        answer_codes = _CODE_RE.findall(draft.answer_en)
        unsupported_codes = [
            code for code in answer_codes if re.sub(r"\s+", "", code.upper()) not in norm_source_codes
        ]

        source_Without_codes = _CODE_RE.sub(" ", combined_source)
        answer_without_codes = _CODE_RE.sub(" ", draft.answer_en)
        source_numbers = set(_NUMBER_RE.findall(source_Without_codes)) | set(_NUMBER_RE.findall(combined_source))
        answer_numbers = _NUMBER_RE.findall(answer_without_codes)
        unsupported_nums = [n for n in answer_numbers if n not in source_numbers]

        if unsupported_nums or unsupported_codes:
            return VerificationResult(
                approved=False,
                reason="R5_R7_unsupported_number_or_code_in_answer",
                unsupported_numbers_or_codes=unsupported_nums + unsupported_codes,
            )

        source_tokens = extract_content_tokens(combined_source_lower)
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", draft.answer_en)
            if s.strip()
        ]

        attribution_words = {
            "allowed",
            "allowable",
            "applicable",
            "apply",
            "before",
            "carried",
            "cited",
            "controls",
            "discussed",
            "document",
            "ensure",
            "existing",
            "follow",
            "followed",
            "following",
            "guidelines",
            "hazard",
            "include",
            "includes",
            "including",
            "job",
            "limit",
            "limited",
            "limits",
            "maintenance",
            "maximum",
            "mentioned",
            "minimum",
            "per",
            "permissible",
            "precautions",
            "prior",
            "procedure",
            "reference",
            "referenced",
            "required",
            "requirements",
            "risk",
            "rule",
            "rules",
            "safe",
            "safety",
            "section",
            "specified",
            "start",
            "starting",
            "stated",
            "stored",
            "take",
            "taken",
            "taking",
            "use",
            "used",
            "using",
            "vide",
        }
        unsupported_sentences: list[str] = []
        for sentence in sentences:
            cleaned_sentence = _CODE_RE.sub("", sentence)
            s_tokens = extract_content_tokens(cleaned_sentence) - attribution_words
            if len(s_tokens) <= 1:
                continue
            matched = s_tokens & source_tokens
            support_ratio = len(matched) / len(s_tokens)
            if support_ratio < 0.25:
                unsupported_sentences.append(sentence)

        if unsupported_sentences:
            return VerificationResult(
                approved=False,
                reason="unsupported_claim_not_backed_by_retrieved_text",
                unsupported_claims=unsupported_sentences,
            )

        return VerificationResult(approved=True, reason="verified_against_retrieved_chunks")


class HIRAOrchestrator:
    def __init__(
        self,
        store: HIRAChromaStore,
        llm_client: ConfigurableLLMClient,
        cache_manager: HIRACacheManager | None = None,
    ) -> None:
        self.store = store
        self.llm_client = llm_client
        self.cache_manager = cache_manager
        self.qa_engine = GroundedQAEngine(store=store, llm_client=llm_client)
        self.router = RouterAgent()
        self.fast_agent = FastPathAgent(qa_engine=self.qa_engine)
        self.reasoner_agent = ReasonerPathAgent(qa_engine=self.qa_engine)
        self.verifier = VerifierAgent()

    def answer_question(
        self,
        question: str,
        image_context: ImageVectorContext | None = None,
    ) -> GroundedAnswer:
        timings: dict[str, float] = {}
        effective_question = question
        if image_context is not None:
            doc_hint = ", ".join(image_context.matched_doc_ids[:2])
            cue_hint = " ".join(image_context.detected_cues[:6])
            effective_question = f"{question} ({doc_hint} {cue_hint})".strip()

        img_summary_dict = (
            image_context.model_dump(exclude={"image_vector", "augmented_query_terms"})
            if image_context is not None
            else None
        )

        with StageTimer("router", timings=timings):
            decision = self.router.route(effective_question)

        cache_status = "miss"
        cache_layer = "none"
        cache_similarity = 0.0
        concept_chunks: list[RetrievedChunk] | None = None

        if self.cache_manager is not None:
            with StageTimer("cache_lookup", timings=timings):
                lookup_res = self.cache_manager.lookup(
                    effective_question,
                    safety_critical=decision.safety_critical,
                )
            cache_status = lookup_res.status
            cache_layer = lookup_res.layer
            cache_similarity = lookup_res.similarity

            if lookup_res.status == "hit" and lookup_res.answer is not None:
                hit_ans = lookup_res.answer.model_copy(deep=True)
                hit_ans.question = question
                hit_ans.image_context = img_summary_dict
                hit_ans.cache_status = "hit"
                hit_ans.cache_layer = lookup_res.layer
                hit_ans.cache_similarity = lookup_res.similarity
                hit_ans.tokens_saved = lookup_res.tokens_saved
                hit_ans.timings_ms = timings
                return hit_ans

            if lookup_res.status == "hit" and lookup_res.layer == "concept":
                concept_chunks = lookup_res.concept_chunks

        if concept_chunks is not None:
            chunks = concept_chunks
            tier_to_use = "reasoner" if decision.path == "reasoner" else "fast"
            draft = self.qa_engine.answer_from_chunks(
                question=effective_question,
                chunks=chunks,
                tier=tier_to_use,
                agent_path=decision.path,
                timings=timings,
            )
        elif decision.path == "fast":
            draft, chunks = self.fast_agent.run(effective_question, timings=timings)
        else:
            draft, chunks = self.reasoner_agent.run(effective_question, decision=decision, timings=timings)

        draft.question = question

        with StageTimer("verifier", timings=timings):
            verification = self.verifier.verify(
                question=effective_question,
                draft=draft,
                retrieved_chunks=chunks,
            )

        if not verification.approved:
            return GroundedAnswer(
                question=question,
                found=False,
                answer_en=NOT_FOUND_MESSAGE,
                image_context=img_summary_dict,
                citations=[],
                agent_path=decision.path,
                verified=False,
                verification_reason=verification.reason,
                cache_status=cache_status,
                cache_layer=cache_layer,
                cache_similarity=cache_similarity,
                tokens_saved=0,
                rules_checked=verification.rules_checked,
                timings_ms=timings,
            )

        draft.agent_path = decision.path
        draft.verified = True
        draft.verification_reason = verification.reason
        draft.rules_checked = verification.rules_checked
        draft.image_context = img_summary_dict
        draft.cache_status = cache_status
        draft.cache_layer = cache_layer
        draft.cache_similarity = cache_similarity
        draft.tokens_saved = 0
        draft.timings_ms = timings

        if self.cache_manager is not None:
            self.cache_manager.store_verified_result(
                question=effective_question,
                answer=draft,
                retrieved_chunks=chunks,
                safety_critical=decision.safety_critical,
            )

        return draft
