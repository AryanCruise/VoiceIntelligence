"""Unit tests for graph collect, fake reranker, threshold compile, YAML pack."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

_ROOT = Path(__file__).resolve().parents[2]
_HLR = _ROOT / "high level retrieval"
for _p in (_ROOT, _HLR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from compile_pack import compile_answer_pack, pack_to_yaml  # noqa: E402
from graph_collect import (  # noqa: E402
    DocBundle,
    Unit,
    collect_units_for_docs,
    control_rerank_text,
    hazard_rerank_text,
    legal_rerank_text,
    term_rerank_text,
)
from reranker import FakeReranker  # noqa: E402


class _FakeGraphStore:
    def fetch_hazards_and_controls(self, doc_ids):
        assert doc_ids == ["hira_1"]
        return [
            {
                "doc_id": "hira_1",
                "doc_title": "FIELD INSTRUMENTS",
                "id": "hira_1:H1",
                "local_id": "H1",
                "situation": "Exposure to leakage of gases",
                "harm": "Gas poisoning",
                "explanation": "expl",
                "rating_likelihood": "Un Likely",
                "rating_severity": "Slight harm",
                "rating_category": "Very Low risk",
                "rating_ral": "RAL - 4",
                "source_ref": "5.0",
                "controls": [
                    {
                        "id": "hira_1:C1a",
                        "hazard_id": "hira_1:H1",
                        "text": "Isolate and drain impulse lines",
                        "explanation": "before opening",
                        "source_ref": "5.0",
                        "values_json": None,
                    }
                ],
            }
        ]

    def fetch_legal(self, doc_ids):
        return [
            {
                "doc_id": "hira_1",
                "doc_title": "FIELD INSTRUMENTS",
                "id": "hira_1:L1",
                "ref": "Factories Act",
                "text": "Provide safe system of work",
                "requires": "compliance",
                "source_ref": "6.0",
            }
        ]

    def fetch_terms(self, doc_ids):
        return [
            {
                "doc_id": "hira_1",
                "doc_title": "FIELD INSTRUMENTS",
                "key": "impulse-line",
                "name": "impulse line",
                "kind": "equipment",
                "meaning": "Tubing that carries process pressure",
                "explanation": None,
                "aliases": ["impulse piping"],
                "role": "Must be isolated before maintenance",
                "group": "equipment",
            }
        ]


def test_rerank_text_templates_skip_none():
    assert "None" not in hazard_rerank_text("Title", "sit", None)
    assert hazard_rerank_text("Title", "sit", "harm") == "Title. Hazard: sit. Harm: harm"
    assert (
        control_rerank_text("Title", "sit", "ctrl")
        == "Title. Hazard: sit. Control: ctrl"
    )
    assert (
        legal_rerank_text("Title", "R1", "do X")
        == "Title. Legal requirement R1: do X"
    )
    t = term_rerank_text("Title", "name", "meaning", "role")
    assert "Role in this HIRA: role" in t
    assert "name: meaning" in t


def test_collect_units_counts():
    store = _FakeGraphStore()
    hits = [
        {
            "id": "hira_1",
            "title": "FIELD INSTRUMENTS",
            "ref": "QSHE-H-C&I-G-01",
            "organisation": "RINL",
            "department": "Inst",
            "issue_date": "2020-01-01",
            "summary": "summary text",
            "score": 0.85,
        }
    ]
    bundles = collect_units_for_docs(store, hits)
    assert len(bundles) == 1
    types = [u.type for u in bundles[0].units]
    assert types.count("hazard") == 1
    assert types.count("control") == 1
    assert types.count("legal") == 1
    assert types.count("term") == 1
    assert any(u.unit_id == "hira_1:term:impulse-line" for u in bundles[0].units)


def test_fake_reranker_deterministic():
    r = FakeReranker()
    s1 = r.score("impulse line drain", ["impulse line must be drained", "cafeteria menu"])
    s2 = r.score("impulse line drain", ["impulse line must be drained", "cafeteria menu"])
    assert s1 == s2
    assert s1[0] > s1[1]
    assert r.label.startswith("fake/")


def _scored_bundle() -> DocBundle:
    store = _FakeGraphStore()
    hits = [
        {
            "id": "hira_1",
            "title": "FIELD INSTRUMENTS",
            "ref": "QSHE-H-C&I-G-01",
            "organisation": "RINL",
            "department": "Inst",
            "issue_date": "2020-01-01",
            "summary": "summary text verbatim",
            "score": 0.85,
        }
    ]
    bundles = collect_units_for_docs(store, hits)
    # Assign scores: control high, hazard medium, legal low, term high
    for u in bundles[0].units:
        if u.type == "control":
            u.score = 0.91
        elif u.type == "hazard":
            u.score = 0.40
        elif u.type == "term":
            u.score = 0.88
        else:
            u.score = 0.20
    return bundles[0]


def test_threshold_includes_context_only_hazard():
    bundle = _scored_bundle()
    pack = compile_answer_pack(
        "blocked impulse line",
        [bundle],
        threshold=0.5,
        vector_top_k=5,
        reranker_label="fake/token-overlap",
        max_units_total=40,
        max_units_per_hira=25,
    )
    assert pack["matches"] is True
    assert len(pack["results"]) == 1
    hazards = pack["results"][0]["hazards"]
    # Hazard scored 0.40 < 0.5 but control passed → context_only
    assert any(h.get("context_only") is True for h in hazards)
    assert any(h.get("controls") for h in hazards)
    assert pack["results"][0]["terms"]
    assert "legal" not in pack["results"][0]  # legal below threshold


def test_empty_matches_false():
    bundle = _scored_bundle()
    for u in bundle.units:
        u.score = 0.1
    pack = compile_answer_pack(
        "cafeteria menu for lunch",
        [bundle],
        threshold=0.9,
        vector_top_k=5,
        reranker_label="fake/token-overlap",
    )
    assert pack["matches"] is False
    assert pack["results"] == []
    assert pack["omitted"]["retrieved_hiras_without_matches"] == ["hira_1"]


def test_caps_report_truncation():
    bundle = _scored_bundle()
    for u in bundle.units:
        u.score = 0.9
    pack = compile_answer_pack(
        "q",
        [bundle],
        threshold=0.5,
        vector_top_k=5,
        reranker_label="fake/token-overlap",
        max_units_total=2,
        max_units_per_hira=25,
    )
    assert pack["settings"]["units_passed"] == 2
    assert pack["omitted"]["truncated_units"] >= 1


def test_yaml_roundtrip_verbatim():
    bundle = _scored_bundle()
    pack = compile_answer_pack(
        "blocked impulse line",
        [bundle],
        threshold=0.5,
        vector_top_k=5,
        reranker_label="fake/token-overlap",
    )
    text = pack_to_yaml(pack)
    loaded = yaml.safe_load(text)
    assert loaded["query"] == "blocked impulse line"
    # Verbatim control text preserved
    ctrl = loaded["results"][0]["hazards"][0]["controls"][0]
    assert ctrl["text"] == "Isolate and drain impulse lines"
    term = loaded["results"][0]["terms"][0]
    assert term["meaning"] == "Tubing that carries process pressure"
    assert term["role_in_this_hira"] == "Must be isolated before maintenance"
