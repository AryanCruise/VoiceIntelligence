from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field

from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.config import get_settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.logging_utils import StageTimer, configure_logging
from voice_intelligence.qa import NOT_FOUND_MESSAGE
from voice_intelligence.store import HIRAChromaStore
from voice_intelligence.translate import SarvamTranslator


class EvalQuestion(BaseModel):
    id: str
    language_code: str
    question_native: str
    question_en: str
    expected_doc_id: str | None
    expected_found: bool
    expected_path: Literal["fast", "reasoner"]
    expected_keywords: list[str] = Field(default_factory=list)


class EvalItemResult(BaseModel):
    id: str
    language_code: str
    expected_doc_id: str | None
    actual_doc_ids: list[str]
    expected_found: bool
    actual_found: bool
    expected_path: str
    actual_path: str
    verified: bool
    source_match: bool
    path_match: bool
    translated_answer: str
    timings_ms: dict[str, float]


class StageLatencyStats(BaseModel):
    count: int
    mean_ms: float
    p50_ms: float
    p95_ms: float
    max_ms: float


class EvalReport(BaseModel):
    total_questions: int
    languages_covered: list[str]
    source_accuracy: float
    path_accuracy: float
    stage_latency_ms: dict[str, StageLatencyStats]
    results: list[EvalItemResult]


EVAL_DATASET: tuple[EvalQuestion, ...] = (
    EvalQuestion(
        id="E01",
        language_code="en-IN",
        question_native="What is the Carbon Monoxide (CO) concentration limit in ppm and exposure time in QSHE-H-C&I-G-01?",
        question_en="What is the Carbon Monoxide (CO) concentration limit in ppm and exposure time in QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["50 ppm", "15 minutes"],
    ),
    EvalQuestion(
        id="E02",
        language_code="en-IN",
        question_native="What is the scope and department of QSHE-H-C&I-G-01?",
        question_en="What is the scope and department of QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="fast",
        expected_keywords=["all zones", "Instrumentation"],
    ),
    EvalQuestion(
        id="E03",
        language_code="en-IN",
        question_native="Which safety guidelines apply to maintenance of field instruments in steam services in QSHE-H-C&I-G-02?",
        question_en="Which safety guidelines apply to maintenance of field instruments in steam services in QSHE-H-C&I-G-02?",
        expected_doc_id="QSHE-H-C&I-G-02",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["SG-04", "SG-18"],
    ),
    EvalQuestion(
        id="E04",
        language_code="en-IN",
        question_native="What tools are required for equipment handling in Hazard 2 of QSHE-H-C&I-G-01?",
        question_en="What tools are required for equipment handling in Hazard 2 of QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["Non-sparking"],
    ),
    EvalQuestion(
        id="E05",
        language_code="en-IN",
        question_native="Who is the approver of QSHE-H-C&I-G-01 and what is the review interval?",
        question_en="Who is the approver of QSHE-H-C&I-G-01 and what is the review interval?",
        expected_doc_id=None,
        expected_found=False,
        expected_path="fast",
        expected_keywords=[],
    ),
    EvalQuestion(
        id="E06",
        language_code="en-IN",
        question_native="What is the cafeteria lunch menu on Friday?",
        question_en="What is the cafeteria lunch menu on Friday?",
        expected_doc_id=None,
        expected_found=False,
        expected_path="fast",
        expected_keywords=[],
    ),
    EvalQuestion(
        id="E07",
        language_code="hi-IN",
        question_native="QSHE-H-C&I-G-01 में कार्बन मोनोऑक्साइड (CO) की सुरक्षित सीमा कितने ppm है?",
        question_en="What is the safe Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["50 ppm"],
    ),
    EvalQuestion(
        id="E08",
        language_code="hi-IN",
        question_native="QSHE-H-C&I-G-02 में स्टीम सर्विस इंस्ट्रूमेंट्स के लिए कौन से कर्मचारी जोखिम में हैं?",
        question_en="Who are the personnel at risk in QSHE-H-C&I-G-02?",
        expected_doc_id="QSHE-H-C&I-G-02",
        expected_found=True,
        expected_path="fast",
        expected_keywords=["Instrumentation"],
    ),
    EvalQuestion(
        id="E09",
        language_code="hi-IN",
        question_native="QSHE-H-C&I-G-03 में ऑक्सीजन सर्विस के लिए मौजूदा सुरक्षा नियंत्रण क्या हैं?",
        question_en="What are the existing safety controls for oxygen service instruments in QSHE-H-C&I-G-03?",
        expected_doc_id="QSHE-H-C&I-G-03",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["QSHE-H-C&I-G-03"],
    ),
    EvalQuestion(
        id="E10",
        language_code="hi-IN",
        question_native="QSHE-H-C&I-G-04 की गतिविधि और दायरा क्या है?",
        question_en="What is the activity and scope of QSHE-H-C&I-G-04?",
        expected_doc_id="QSHE-H-C&I-G-04",
        expected_found=True,
        expected_path="fast",
        expected_keywords=["QSHE-H-C&I-G-04"],
    ),
    EvalQuestion(
        id="E11",
        language_code="hi-IN",
        question_native="QSHE-H-C&I-G-01 में कौन सा SCBA मॉडल नंबर अनिवार्य है?",
        question_en="Which respirator or SCBA model is required in QSHE-H-C&I-G-01?",
        expected_doc_id=None,
        expected_found=False,
        expected_path="fast",
        expected_keywords=[],
    ),
    EvalQuestion(
        id="E12",
        language_code="mr-IN",
        question_native="QSHE-H-C&I-G-01 मध्ये गॅस गळतीसाठी जोखीम रेटिंग आणि RAL काय आहे?",
        question_en="What is the risk rating and RAL for gas leakage Hazard 1 in QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["RAL - 4"],
    ),
    EvalQuestion(
        id="E13",
        language_code="mr-IN",
        question_native="QSHE-H-C&I-G-02 मध्ये स्टीमच्या संपर्कात आल्याने कोणती दुखापत होऊ शकते आणि नियंत्रणे काय आहेत?",
        question_en="What injury is caused by contact with high pressure steam and what are the controls in QSHE-H-C&I-G-02?",
        expected_doc_id="QSHE-H-C&I-G-02",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["Burns"],
    ),
    EvalQuestion(
        id="E14",
        language_code="mr-IN",
        question_native="QSHE-H-C&I-G-05 चा विभाग आणि व्याप्ती काय आहे?",
        question_en="What is the department and scope of QSHE-H-C&I-G-05?",
        expected_doc_id="QSHE-H-C&I-G-05",
        expected_found=True,
        expected_path="fast",
        expected_keywords=["QSHE-H-C&I-G-05"],
    ),
    EvalQuestion(
        id="E15",
        language_code="ta-IN",
        question_native="QSHE-H-C&I-G-01 இல் சட்டத் தேவைகள் மற்றும் Factories Act விதிகள் என்ன?",
        question_en="What are the legal requirements and Factories Act rules in QSHE-H-C&I-G-01?",
        expected_doc_id="QSHE-H-C&I-G-01",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["50 ppm"],
    ),
    EvalQuestion(
        id="E16",
        language_code="ta-IN",
        question_native="QSHE-H-C&I-G-03 ஆவணத்தின் தலைப்பு மற்றும் துறை என்ன?",
        question_en="What is the title and department of QSHE-H-C&I-G-03?",
        expected_doc_id="QSHE-H-C&I-G-03",
        expected_found=True,
        expected_path="fast",
        expected_keywords=["QSHE-H-C&I-G-03"],
    ),
    EvalQuestion(
        id="E17",
        language_code="ta-IN",
        question_native="QSHE-H-C&I-G-04 இல் உள்ள அபாயங்கள் மற்றும் பாதுகாப்பு கட்டுப்பாடுகள் என்ன?",
        question_en="What are the hazards and existing controls in QSHE-H-C&I-G-04?",
        expected_doc_id="QSHE-H-C&I-G-04",
        expected_found=True,
        expected_path="reasoner",
        expected_keywords=["QSHE-H-C&I-G-04"],
    ),
    EvalQuestion(
        id="E18",
        language_code="ta-IN",
        question_native="QSHE-H-C&I-G-01 இல் MRS என்பதன் விரிவாக்கம் என்ன?",
        question_en="What is the expansion of MRS in QSHE-H-C&I-G-01?",
        expected_doc_id=None,
        expected_found=False,
        expected_path="fast",
        expected_keywords=[],
    ),
)


def _compute_percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def build_eval_responder() -> Any:
    def responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        chunks_part = user_prompt.split("[WORKER QUESTION]")[0]
        doc_id = "QSHE-H-C&I-G-01"
        section = "1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk"
        quote = ""
        for line in chunks_part.splitlines():
            if line.startswith("Document ID:"):
                raw_doc = line.replace("Document ID:", "").strip().split()[0]
                if raw_doc.startswith("QSHE-"):
                    doc_id = raw_doc
            elif line.startswith("Section:"):
                section = line.replace("Section:", "").strip()
            elif line.strip() and not line.startswith("---") and not line.startswith("["):
                quote = line.strip()

        content_lines = [
            ln.strip()
            for ln in chunks_part.splitlines()
            if ln.strip()
            and not ln.startswith("---")
            and not ln.startswith("[")
            and not ln.startswith("Safety Critical:")
            and not ln.startswith("Output valid JSON")
            and not ln.startswith("Preserve all numbers")
        ]
        summary_lines = " ".join(content_lines[:6])
        return {
            "found": True,
            "answer_en": summary_lines,
            "citations": [
                {
                    "doc_id": doc_id,
                    "section": section,
                    "quote": quote or summary_lines[:120],
                }
            ],
        }

    return responder


def run_evaluation(
    questions: Sequence[EvalQuestion] = EVAL_DATASET,
    store: HIRAChromaStore | None = None,
    mock_mode: bool = True,
) -> EvalReport:
    settings = get_settings()
    configure_logging(settings.log_level)

    if store is None:
        store = HIRAChromaStore(
            persist_dir=settings.chroma_persist_dir,
            collection_name=settings.chroma_collection_name,
            in_memory=mock_mode,
        )
        if store.count() == 0:
            ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=10 if mock_mode else None, store=store)

    if mock_mode:
        mock_settings = settings.model_copy(update={"llm_provider": "mock"})
        llm_client = ConfigurableLLMClient(
            settings=mock_settings,
            custom_responder=build_eval_responder(),
        )
        translator = SarvamTranslator(settings=mock_settings, mock_mode=True)
    else:
        llm_client = ConfigurableLLMClient(settings=settings)
        translator = SarvamTranslator(settings=settings, mock_mode=False)

    orchestrator = HIRAOrchestrator(store=store, llm_client=llm_client)

    results: list[EvalItemResult] = []
    stage_samples: dict[str, list[float]] = {}

    for item in questions:
        ans = orchestrator.answer_question(item.question_en)
        with StageTimer("translate_back", timings=ans.timings_ms):
            if ans.found:
                tr = translator.translate_answer(ans.answer_en, target_language_code=item.language_code)
                translated_text = tr.translated_text
            else:
                tr = translator.translate_answer(NOT_FOUND_MESSAGE, target_language_code=item.language_code)
                translated_text = tr.translated_text

        actual_docs = sorted({c.doc_id for c in ans.citations})
        if item.expected_found:
            source_match = ans.found and (item.expected_doc_id in actual_docs)
        else:
            source_match = not ans.found and ans.answer_en == NOT_FOUND_MESSAGE

        path_match = ans.agent_path == item.expected_path

        for stage_name, ms in ans.timings_ms.items():
            stage_samples.setdefault(stage_name, []).append(ms)

        results.append(
            EvalItemResult(
                id=item.id,
                language_code=item.language_code,
                expected_doc_id=item.expected_doc_id,
                actual_doc_ids=actual_docs,
                expected_found=item.expected_found,
                actual_found=ans.found,
                expected_path=item.expected_path,
                actual_path=ans.agent_path,
                verified=ans.verified,
                source_match=source_match,
                path_match=path_match,
                translated_answer=translated_text,
                timings_ms=ans.timings_ms,
            )
        )

    total = len(results)
    source_acc = round(sum(1 for r in results if r.source_match) / max(1, total), 4)
    path_acc = round(sum(1 for r in results if r.path_match) / max(1, total), 4)

    latency_summary: dict[str, StageLatencyStats] = {}
    for stage_name, vals in stage_samples.items():
        s_vals = sorted(vals)
        latency_summary[stage_name] = StageLatencyStats(
            count=len(s_vals),
            mean_ms=round(statistics.fmean(s_vals), 2),
            p50_ms=_compute_percentile(s_vals, 50.0),
            p95_ms=_compute_percentile(s_vals, 95.0),
            max_ms=round(max(s_vals), 2),
        )

    languages = sorted({q.language_code for q in questions})
    return EvalReport(
        total_questions=total,
        languages_covered=languages,
        source_accuracy=source_acc,
        path_accuracy=path_acc,
        stage_latency_ms=latency_summary,
        results=results,
    )


def main(args_list: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="voice-intelligence-eval")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args(args_list)

    report = run_evaluation(mock_mode=not args.live)
    print(json.dumps(report.model_dump(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
