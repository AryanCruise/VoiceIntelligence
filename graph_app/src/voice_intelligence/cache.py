from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from voice_intelligence.logging_utils import get_logger
from voice_intelligence.qa import NOT_FOUND_MESSAGE, Citation, GroundedAnswer, extract_target_doc_id
from voice_intelligence.store import RetrievedChunk

logger = get_logger("cache")

CacheStatusType = Literal["hit", "miss", "guard_rejected", "disabled"]
CacheLayerType = Literal["exact", "semantic", "concept", "none"]

_DOC_ID_INLINE_RE = re.compile(r"\bQSHE-H-C&I-G-(\d{2})\b", re.IGNORECASE)
_HIRA_INLINE_RE = re.compile(r"\bhira[\s_-]*(\d{1,2})\b", re.IGNORECASE)
_MACHINE_OR_CODE_ID_RE = re.compile(
    r"\b(?:QSHE-[A-Z0-9&-]+|SG-\d+|RAL\s*-\s*\d+|CC\d+|[A-Z]{1,3}-\d{2,4}|COG|BFG|LDG|ASP|TPP)\b",
    re.IGNORECASE,
)
_NUMBER_TOKEN_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_WORD_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-&./][a-z0-9]+)*")

_NEGATION_TOKENS = frozenset(
    {
        "not",
        "never",
        "without",
        "no",
        "dont",
        "don't",
        "cannot",
        "can't",
        "wont",
        "won't",
        "shouldnt",
        "shouldn't",
        "prohibited",
        "forbidden",
        "bypass",
        "skip",
        "ignore",
        "instead",
        "uncalibrated",
        "unlocked",
        "nahi",
        "na",
        "bina",
        "mat",
        "nako",
        "shiway",
    }
)

_CANONICAL_SYNONYMS: dict[str, str] = {
    "carbon": "co",
    "monoxide": "co",
    "limits": "limit",
    "maximum": "limit",
    "max": "limit",
    "permissible": "limit",
    "allowable": "limit",
    "allowed": "limit",
    "safe": "limit",
    "concentration": "limit",
    "level": "limit",
    "threshold": "limit",
    "controls": "control",
    "precautions": "control",
    "precaution": "control",
    "measures": "control",
    "measure": "control",
    "safeguards": "control",
    "safeguard": "control",
    "steps": "control",
    "hazards": "hazard",
    "risks": "risk",
    "ratings": "rating",
    "guidelines": "guideline",
    "rules": "rule",
    "requirements": "requirement",
    "transmitters": "transmitter",
    "valves": "valve",
    "lines": "line",
    "instruments": "instrument",
    "ppes": "ppe",
    "equipments": "equipment",
    "gases": "gas",
    "liquids": "liquid",
    "minutes": "minute",
    "mins": "minute",
    "min": "minute",
    "hours": "hour",
    "hrs": "hour",
    "hr": "hour",
    "duration": "time",
    "period": "time",
    "kitna": "limit",
    "kiti": "limit",
    "kya": "",
    "kay": "",
    "hai": "",
    "aahe": "",
    "ahe": "",
    "mein": "",
    "madhe": "",
    "sathi": "",
    "ke": "",
    "ka": "",
    "ki": "",
    "aur": "",
    "ani": "",
    "hona": "",
    "services": "service",
    "actuators": "actuator",
    "Leakage": "leak",
    "leakages": "leak",
    "leakage": "leak",
    "liye": "",
    "chahiye": "",
    "konte": "",
    "aahet": "",
}

_SEMANTIC_STOPWORDS = frozenset(
    {
        "a",
        "about",
        "according",
        "all",
        "an",
        "and",
        "any",
        "applicable",
        "applies",
        "apply",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "document",
        "documents",
        "existing",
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
        "safety",
        "service",
        "should",
        "sop",
        "specified",
        "state",
        "stated",
        "stored",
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


def compute_corpus_hash(data_dir: Path) -> str:
    work_dir = data_dir / "work"
    hasher = hashlib.sha256()
    if not work_dir.exists():
        hasher.update(b"empty_corpus")
        return hasher.hexdigest()[:16]

    files = sorted(work_dir.glob("hira*/hira_extracted.json"), key=lambda p: str(p.parent.name))
    for path in files:
        hasher.update(path.parent.name.encode("utf-8"))
        hasher.update(path.read_bytes())
    return hasher.hexdigest()[:16]


def normalize_doc_references(text: str) -> str:
    def _replace_hira_num(match: re.Match[str]) -> str:
        num = int(match.group(1))
        if 1 <= num <= 36:
            return f"QSHE-H-C&I-G-{num:02d}"
        return match.group(0)

    normalized = _HIRA_INLINE_RE.sub(_replace_hira_num, text)
    normalized = _DOC_ID_INLINE_RE.sub(lambda m: f"QSHE-H-C&I-G-{int(m.group(1)):02d}", normalized)
    return normalized


def extract_query_ids(text: str) -> set[str]:
    norm_text = normalize_doc_references(text)
    ids: set[str] = set()
    for match in _MACHINE_OR_CODE_ID_RE.findall(norm_text):
        cleaned = re.sub(r"\s+", "", match.upper())
        ids.add(cleaned)
    return ids


def extract_query_numbers(text: str) -> set[str]:
    norm_text = normalize_doc_references(text)
    stripped_ids = _MACHINE_OR_CODE_ID_RE.sub(" ", norm_text)
    return set(_NUMBER_TOKEN_RE.findall(stripped_ids))


def extract_negations(text: str) -> set[str]:
    lowered = text.lower()
    words = set(re.findall(r"[a-z']+", lowered))
    return words & _NEGATION_TOKENS


def has_negation(text: str) -> bool:
    return len(extract_negations(text)) > 0


def canonicalize_query_tokens(text: str) -> list[str]:
    norm_text = normalize_doc_references(text)
    norm_text = _MACHINE_OR_CODE_ID_RE.sub(" ", norm_text)
    norm_text = _NUMBER_TOKEN_RE.sub(" ", norm_text)
    lowered = norm_text.lower()
    raw_tokens = _WORD_TOKEN_RE.findall(lowered)
    canonical: list[str] = []
    for tok in raw_tokens:
        if tok in _NEGATION_TOKENS:
            continue
        mapped = _CANONICAL_SYNONYMS.get(tok, tok)
        if not mapped or mapped in _SEMANTIC_STOPWORDS or mapped in _NEGATION_TOKENS:
            continue
        canonical.append(mapped)
    if not canonical:
        return [t for t in raw_tokens if t and t not in _NEGATION_TOKENS]
    return canonical


def normalize_query_for_exact_hash(text: str) -> str:
    norm_text = normalize_doc_references(text).lower()
    norm_text = re.sub(r"\s+", " ", norm_text).strip()
    norm_text = re.sub(r"[?!.,;:]+$", "", norm_text).strip()
    return norm_text


def extract_hira_concept_key(
    question: str,
    fallback_doc_id: str | None = None,
) -> tuple[str, str] | None:
    doc_id = extract_target_doc_id(question) or fallback_doc_id
    if not doc_id:
        return None
    doc_upper = doc_id.upper()
    tokens = canonicalize_query_tokens(question)
    filtered = sorted({t for t in tokens if t.upper() != doc_upper and not t.startswith("qshe-")})
    if not filtered:
        filtered = ["general_overview"]
    concept_slug = "_".join(filtered[:8])
    return doc_upper, concept_slug


class DiskEmbeddingCache:
    def __init__(
        self,
        cache_dir: Path = Path(".cache"),
        model_name: str = "semantic_hira_embed_v1",
        dim: int = 256,
        persist: bool = True,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.model_name = model_name
        self.dim = dim
        self.persist = persist
        self.file_path = self.cache_dir / "embeddings_cache.json"
        self.hits: int = 0
        self.misses: int = 0
        self._store: dict[str, list[float]] = {}
        if self.persist and self.file_path.exists():
            try:
                loaded = json.loads(self.file_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._store = {str(k): list(v) for k, v in loaded.items() if isinstance(v, list)}
            except Exception:
                self._store = {}

    def _make_key(self, text: str) -> str:
        payload = f"{self.model_name}::{text.strip().lower()}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _compute_vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = canonicalize_query_tokens(text)
        unique_sorted = sorted(set(tokens))

        if not unique_sorted:
            vec[0] = 1.0
            return vec

        for idx, tok in enumerate(unique_sorted):
            has_digit = any(ch.isdigit() for ch in tok)
            weight = 2.5 if has_digit else 1.2
            digest = hashlib.blake2b(f"tok:{tok}".encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            bucket = val % self.dim
            sign = 1.0 if ((val >> 31) & 1) == 0 else -1.0
            vec[bucket] += sign * weight

            for c_idx in range(len(tok) - 2):
                trigram = tok[c_idx : c_idx + 3]
                td = hashlib.blake2b(f"tri:{trigram}".encode("utf-8"), digest_size=8).digest()
                t_val = int.from_bytes(td, "little")
                t_bucket = t_val % self.dim
                t_sign = 1.0 if ((t_val >> 31) & 1) == 0 else -1.0
                vec[t_bucket] += t_sign * 0.35

            if idx + 1 < len(unique_sorted):
                pair = f"pair:{tok}_{unique_sorted[idx + 1]}"
                pd = hashlib.blake2b(pair.encode("utf-8"), digest_size=8).digest()
                p_val = int.from_bytes(pd, "little")
                p_bucket = p_val % self.dim
                p_sign = 1.0 if ((p_val >> 31) & 1) == 0 else -1.0
                vec[p_bucket] += p_sign * 0.9

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            vec = [round(v / norm, 6) for v in vec]
        return vec

    def get_or_create(self, text: str) -> list[float]:
        key = self._make_key(text)
        cached = self._store.get(key)
        if cached is not None and len(cached) == self.dim:
            self.hits += 1
            return cached

        self.misses += 1
        vec = self._compute_vector(text)
        self._store[key] = vec
        if self.persist:
            self._save()
        return vec

    def _save(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.file_path.write_text(json.dumps(self._store), encoding="utf-8")

    def size(self) -> int:
        return len(self._store)


def compute_semantic_similarity(
    query_a: str,
    query_b: str,
    embedding_cache: DiskEmbeddingCache,
) -> float:
    vec_a = embedding_cache.get_or_create(query_a)
    vec_b = embedding_cache.get_or_create(query_b)
    cosine = sum(a * b for a, b in zip(vec_a, vec_b))

    toks_a = set(canonicalize_query_tokens(query_a))
    toks_b = set(canonicalize_query_tokens(query_b))
    if not toks_a or not toks_b:
        return round(max(0.0, min(1.0, cosine)), 4)

    intersection = len(toks_a & toks_b)
    union = len(toks_a | toks_b)
    jaccard = intersection / max(1, union)
    dice = (2.0 * intersection) / max(1, len(toks_a) + len(toks_b))

    blended = (0.50 * cosine) + (0.25 * jaccard) + (0.25 * dice)
    return round(max(0.0, min(1.0, blended)), 4)


class ConceptCacheEntry(BaseModel):
    concept_key: str
    hira_id: str
    normalized_concept: str
    chunk_ids: list[str]
    chunks: list[dict[str, Any]]
    reasoning_summary: str
    citations: list[dict[str, str]]
    source_doc_hash: str
    created_at_epoch: float


class AnswerCacheEntry(BaseModel):
    exact_hash: str
    question_raw: str
    question_normalized: str
    safety_critical: bool
    answer: dict[str, Any]
    source_doc_hash: str
    created_at_epoch: float
    estimated_tokens: int = Field(default=350)


class SafetyGuardResult(BaseModel):
    passed: bool
    reason: str = Field(default="ok")


def check_cache_safety_guards(
    incoming_question: str,
    entry_question: str,
    entry_source_hash: str,
    entry_created_at: float,
    current_corpus_hash: str,
    ttl_hours: float,
) -> SafetyGuardResult:
    if entry_source_hash != current_corpus_hash:
        return SafetyGuardResult(passed=False, reason="corpus_hash_mismatch")

    ttl_seconds = ttl_hours * 3600.0
    if (time.time() - entry_created_at) > ttl_seconds:
        return SafetyGuardResult(passed=False, reason="ttl_expired")

    if has_negation(incoming_question) != has_negation(entry_question):
        return SafetyGuardResult(passed=False, reason="negation_mismatch")

    incoming_ids = extract_query_ids(incoming_question)
    cached_ids = extract_query_ids(entry_question)
    if incoming_ids != cached_ids:
        return SafetyGuardResult(passed=False, reason="id_mismatch")

    incoming_nums = extract_query_numbers(incoming_question)
    cached_nums = extract_query_numbers(entry_question)
    if incoming_nums != cached_nums:
        return SafetyGuardResult(passed=False, reason="number_mismatch")

    return SafetyGuardResult(passed=True, reason="ok")


class CacheLookupResult(BaseModel):
    status: CacheStatusType
    layer: CacheLayerType
    similarity: float = Field(default=0.0)
    guard_reason: str = Field(default="ok")
    answer: GroundedAnswer | None = Field(default=None)
    concept_chunks: list[RetrievedChunk] | None = Field(default=None)
    tokens_saved: int = Field(default=0)


class CacheMetrics(BaseModel):
    enabled: bool
    corpus_hash: str
    hit_threshold: float
    safety_threshold: str
    ttl_hours: float
    total_requests: int
    hits_exact: int
    hits_semantic: int
    hits_concept: int
    misses: int
    guard_rejections: int
    guard_rejection_reasons: dict[str, int] = Field(default_factory=dict)
    embedding_cache_hits: int
    embedding_cache_misses: int
    embedding_entries_count: int
    answer_entries_count: int
    concept_entries_count: int
    total_tokens_saved: int
    hit_rate: float


class HIRACacheManager:
    def __init__(
        self,
        cache_dir: Path = Path(".cache"),
        data_dir: Path = Path("The 36 HIRAs"),
        enabled: bool = True,
        hit_threshold: float = 0.92,
        safety_threshold: str = "0.95",
        ttl_hours: float = 24.0,
        persist: bool = True,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.data_dir = Path(data_dir)
        self.enabled = enabled
        self.hit_threshold = hit_threshold
        self.safety_threshold = str(safety_threshold).strip()
        self.ttl_hours = ttl_hours
        self.persist = persist
        self.corpus_hash = compute_corpus_hash(self.data_dir)

        self.embedding_cache = DiskEmbeddingCache(
            cache_dir=self.cache_dir,
            persist=self.persist,
        )
        self._answer_file = self.cache_dir / "answer_cache.json"
        self._concept_file = self.cache_dir / "concept_cache.json"

        self._answers: dict[str, AnswerCacheEntry] = {}
        self._concepts: dict[str, ConceptCacheEntry] = {}

        self.total_requests: int = 0
        self.hits_exact: int = 0
        self.hits_semantic: int = 0
        self.hits_concept: int = 0
        self.misses: int = 0
        self.guard_rejections: int = 0
        self.guard_rejection_reasons: dict[str, int] = {}
        self.total_tokens_saved: int = 0

        if self.persist:
            self._load_disk_caches()

    def _load_disk_caches(self) -> None:
        if self._answer_file.exists():
            try:
                raw_a = json.loads(self._answer_file.read_text(encoding="utf-8"))
                if isinstance(raw_a, dict):
                    self._answers = {
                        k: AnswerCacheEntry.model_validate(v) for k, v in raw_a.items()
                    }
            except Exception:
                self._answers = {}
        if self._concept_file.exists():
            try:
                raw_c = json.loads(self._concept_file.read_text(encoding="utf-8"))
                if isinstance(raw_c, dict):
                    self._concepts = {
                        k: ConceptCacheEntry.model_validate(v) for k, v in raw_c.items()
                    }
            except Exception:
                self._concepts = {}

    def _save_answers(self) -> None:
        if not self.persist:
            return
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {k: v.model_dump() for k, v in self._answers.items()}
        self._answer_file.write_text(json.dumps(payload), encoding="utf-8")

    def _save_concepts(self) -> None:
        if not self.persist:
            return
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {k: v.model_dump() for k, v in self._concepts.items()}
        self._concept_file.write_text(json.dumps(payload), encoding="utf-8")

    def _record_guard_rejection(self, reason: str, similarity: float) -> None:
        self.guard_rejections += 1
        self.guard_rejection_reasons[reason] = self.guard_rejection_reasons.get(reason, 0) + 1
        logger.info(
            "cache_status=guard_rejected reason=%s similarity=%.4f",
            reason,
            similarity,
        )

    def _resolve_required_threshold(self, safety_critical: bool) -> float | None:
        if not safety_critical:
            return self.hit_threshold
        lowered = self.safety_threshold.lower()
        if lowered in {"never", "never_cache", "off", "false", "none"}:
            return None
        try:
            return max(self.hit_threshold, float(lowered))
        except ValueError:
            return self.hit_threshold

    def lookup(
        self,
        question: str,
        safety_critical: bool = False,
    ) -> CacheLookupResult:
        self.total_requests += 1
        if not self.enabled:
            return CacheLookupResult(status="disabled", layer="none")

        norm_q = normalize_query_for_exact_hash(question)
        exact_hash = hashlib.sha256(norm_q.encode("utf-8")).hexdigest()
        required_threshold = self._resolve_required_threshold(safety_critical)

        exact_entry = self._answers.get(exact_hash)
        if exact_entry is not None:
            if required_threshold is None:
                self._record_guard_rejection("safety_critical_never_cache", 1.0)
                self.misses += 1
                return CacheLookupResult(
                    status="guard_rejected",
                    layer="exact",
                    similarity=1.0,
                    guard_reason="safety_critical_never_cache",
                )
            guard = check_cache_safety_guards(
                incoming_question=question,
                entry_question=exact_entry.question_raw,
                entry_source_hash=exact_entry.source_doc_hash,
                entry_created_at=exact_entry.created_at_epoch,
                current_corpus_hash=self.corpus_hash,
                ttl_hours=self.ttl_hours,
            )
            if guard.passed:
                self.hits_exact += 1
                self.total_tokens_saved += exact_entry.estimated_tokens
                ans = GroundedAnswer.model_validate(exact_entry.answer)
                ans.question = question
                logger.info(
                    "cache_status=hit layer=exact similarity=1.0000 tokens_saved=%d",
                    exact_entry.estimated_tokens,
                )
                return CacheLookupResult(
                    status="hit",
                    layer="exact",
                    similarity=1.0,
                    answer=ans,
                    tokens_saved=exact_entry.estimated_tokens,
                )
            self._record_guard_rejection(guard.reason, 1.0)

        best_entry: AnswerCacheEntry | None = None
        best_sim: float = 0.0
        best_guard_failure: tuple[str, float] | None = None

        for entry in self._answers.values():
            sim = compute_semantic_similarity(question, entry.question_raw, self.embedding_cache)
            entry_threshold = self._resolve_required_threshold(safety_critical or entry.safety_critical)
            if entry_threshold is None:
                if sim >= self.hit_threshold:
                    best_guard_failure = ("safety_critical_never_cache", sim)
                continue

            if sim >= entry_threshold:
                guard = check_cache_safety_guards(
                    incoming_question=question,
                    entry_question=entry.question_raw,
                    entry_source_hash=entry.source_doc_hash,
                    entry_created_at=entry.created_at_epoch,
                    current_corpus_hash=self.corpus_hash,
                    ttl_hours=self.ttl_hours,
                )
                if guard.passed:
                    if sim > best_sim:
                        best_sim = sim
                        best_entry = entry
                else:
                    if best_guard_failure is None or sim > best_guard_failure[1]:
                        best_guard_failure = (guard.reason, sim)

        if best_entry is not None:
            self.hits_semantic += 1
            self.total_tokens_saved += best_entry.estimated_tokens
            ans = GroundedAnswer.model_validate(best_entry.answer)
            ans.question = question
            logger.info(
                "cache_status=hit layer=semantic similarity=%.4f tokens_saved=%d",
                best_sim,
                best_entry.estimated_tokens,
            )
            return CacheLookupResult(
                status="hit",
                layer="semantic",
                similarity=best_sim,
                answer=ans,
                tokens_saved=best_entry.estimated_tokens,
            )

        if best_guard_failure is not None:
            reason, sim = best_guard_failure
            self._record_guard_rejection(reason, sim)
            self.misses += 1
            return CacheLookupResult(
                status="guard_rejected",
                layer="semantic",
                similarity=sim,
                guard_reason=reason,
            )

        concept_pair = extract_hira_concept_key(question)
        if concept_pair is not None:
            hira_id, norm_concept = concept_pair
            c_key = f"{hira_id}::{norm_concept}"
            c_entry = self._concepts.get(c_key)
            if c_entry is not None:
                ttl_ok = (time.time() - c_entry.created_at_epoch) <= (self.ttl_hours * 3600.0)
                hash_ok = c_entry.source_doc_hash == self.corpus_hash
                if ttl_ok and hash_ok:
                    self.hits_concept += 1
                    restored_chunks = [RetrievedChunk.model_validate(ch) for ch in c_entry.chunks]
                    logger.info(
                        "cache_status=hit layer=concept concept_key=%s chunks=%d",
                        c_key,
                        len(restored_chunks),
                    )
                    return CacheLookupResult(
                        status="hit",
                        layer="concept",
                        similarity=1.0,
                        concept_chunks=restored_chunks,
                    )

        self.misses += 1
        logger.info("cache_status=miss layer=none similarity=0.0000")
        return CacheLookupResult(status="miss", layer="none")

    def store_verified_result(
        self,
        question: str,
        answer: GroundedAnswer,
        retrieved_chunks: list[RetrievedChunk],
        safety_critical: bool = False,
    ) -> bool:
        if not self.enabled:
            return False

        if not answer.verified or not answer.found:
            return False
        if not answer.answer_en.strip() or answer.answer_en.strip() == NOT_FOUND_MESSAGE:
            return False
        if not answer.citations:
            return False

        if safety_critical and self._resolve_required_threshold(True) is None:
            return False

        now = time.time()
        norm_q = normalize_query_for_exact_hash(question)
        exact_hash = hashlib.sha256(norm_q.encode("utf-8")).hexdigest()
        _ = self.embedding_cache.get_or_create(question)

        estimated_tokens = max(
            150,
            int((len(question) + len(answer.answer_en) + sum(len(c.text) for c in retrieved_chunks)) / 4),
        )

        self._answers[exact_hash] = AnswerCacheEntry(
            exact_hash=exact_hash,
            question_raw=question,
            question_normalized=norm_q,
            safety_critical=safety_critical,
            answer=answer.model_dump(),
            source_doc_hash=self.corpus_hash,
            created_at_epoch=now,
            estimated_tokens=estimated_tokens,
        )
        self._save_answers()

        primary_doc_id = answer.citations[0].doc_id if answer.citations else None
        concept_pair = extract_hira_concept_key(question, fallback_doc_id=primary_doc_id)
        if concept_pair is not None and retrieved_chunks:
            hira_id, norm_concept = concept_pair
            c_key = f"{hira_id}::{norm_concept}"
            self._concepts[c_key] = ConceptCacheEntry(
                concept_key=c_key,
                hira_id=hira_id,
                normalized_concept=norm_concept,
                chunk_ids=[c.chunk_id for c in retrieved_chunks],
                chunks=[c.model_dump() for c in retrieved_chunks],
                reasoning_summary=answer.answer_en,
                citations=[c.model_dump() for c in answer.citations],
                source_doc_hash=self.corpus_hash,
                created_at_epoch=now,
            )
            self._save_concepts()

        return True

    def get_metrics(self) -> CacheMetrics:
        total_answer_hits = self.hits_exact + self.hits_semantic
        hit_rate = round(total_answer_hits / max(1, self.total_requests), 4)
        return CacheMetrics(
            enabled=self.enabled,
            corpus_hash=self.corpus_hash,
            hit_threshold=self.hit_threshold,
            safety_threshold=self.safety_threshold,
            ttl_hours=self.ttl_hours,
            total_requests=self.total_requests,
            hits_exact=self.hits_exact,
            hits_semantic=self.hits_semantic,
            hits_concept=self.hits_concept,
            misses=self.misses,
            guard_rejections=self.guard_rejections,
            guard_rejection_reasons=dict(self.guard_rejection_reasons),
            embedding_cache_hits=self.embedding_cache.hits,
            embedding_cache_misses=self.embedding_cache.misses,
            embedding_entries_count=self.embedding_cache.size(),
            answer_entries_count=len(self._answers),
            concept_entries_count=len(self._concepts),
            total_tokens_saved=self.total_tokens_saved,
            hit_rate=hit_rate,
        )
