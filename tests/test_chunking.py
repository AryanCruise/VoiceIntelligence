"""Unit tests for HIRA parsing and section-aware chunking."""

from pathlib import Path

from voice_intelligence.chunking import (
    chunk_hira_extracted_dict,
    discover_and_chunk_hiras,
)


def _sample_hira_dict() -> dict[str, object]:
    return {
        "source_file": "QSHE-H-C&I-G-01.docx",
        "header": {
            "ref": "QSHE-H-C&I-G-01",
            "title": "MAINTENANCE OF FIELD INSTRUMENTS IN POISONOUS / HAZARDOUS GAS SYSTEMS AND SERVICES",
            "department": "Instrumentation Department",
            "issue_date": "20-01-2024",
        },
        "activity": "Maintenance / Replacement of pressure transmitters in COG, BFG, LDG, Mixed gas.",
        "scope": "all zones of the plant",
        "personnel_at_risk": "Instrumentation department employees & contract workmen.",
        "hazard_identification": [
            {
                "hazard_no": "1",
                "source_situation": "Exposure to leakage of gases",
                "ill_health_injury": "Gas poisoning, Irritation of eyes, nose, throat",
            },
            {
                "hazard_no": "2",
                "source_situation": "Equipment Handling.",
                "ill_health_injury": "Cuts. Fracture, sprain",
            },
        ],
        "existing_controls": [
            {
                "hazard_no": "1",
                "controls": [
                    "Clearance /Permission to be taken from competent authority.",
                    "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
                    "Limiting the time of exposure to 15 minutes",
                ],
            },
            {
                "hazard_no": "2",
                "controls": [
                    "Proper tools are to be used (Non-sparking tools or grease applied tools.)",
                ],
            },
        ],
        "legal_requirements": [
            "The second Schedule of the Factories Act 1948, Carbon Mono Oxide gas 50 ppm TWA.",
        ],
        "other_requirements": [
            "a). Safety Guidelines for Iron & Steel Industry (Handling of Fuel Gases : SG-21)",
        ],
        "risk_assessment": {
            "action_plan": "These risks are considered acceptable",
            "ohs_opportunities": "Nil.",
        },
        "risk_ratings": [
            {
                "hazard_no": "1",
                "likelihood": "Un Likely",
                "severity": "Slight harm",
                "risk_category": "Very Low risk",
                "ral": "RAL - 4",
            }
        ],
    }


def test_chunk_hira_extracted_dict_creates_deterministic_tagged_chunks() -> None:
    """Chunking a HIRA dictionary should produce deterministic IDs, metadata, and verbatim safety numbers."""
    reading_guide = {
        "hira_ref": "QSHE-H-C&I-G-01",
        "sections": [
            {
                "section": "5.0 Hazard 1",
                "does_not_say": ["Specific BA / respirator model required when CO >= 50 ppm"],
            }
        ],
    }
    chunks = chunk_hira_extracted_dict(_sample_hira_dict(), reading_guide=reading_guide)

    # Expect: 1 overview + 2 hazards + 1 legal/action plan + 1 Part B gap chunk = 5 chunks
    assert len(chunks) == 5
    chunk_ids = [c.chunk_id for c in chunks]
    assert len(chunk_ids) == len(set(chunk_ids))

    # Verify doc_id and section metadata
    for c in chunks:
        meta = c.to_chroma_metadata()
        assert meta["doc_id"] == "QSHE-H-C&I-G-01"
        assert isinstance(meta["section"], str) and len(str(meta["section"])) > 0

    # Verify Hazard 1 verbatim numbers and units (Rule R5 & R7)
    hazard_1_chunk = next(c for c in chunks if "5.0_hazard_1" in c.chunk_id)
    assert hazard_1_chunk.safety_critical is True
    assert "50 ppm" in hazard_1_chunk.text
    assert "15 minutes" in hazard_1_chunk.text
    assert "RAL - 4" in hazard_1_chunk.text

    # Verify Part B gaps chunk (Rule R6)
    gap_chunk = next(c for c in chunks if c.source_tier == "part_b_gaps")
    assert "Specific BA / respirator model" in gap_chunk.text


def test_discover_and_chunk_real_hira_repository_files() -> None:
    """discover_and_chunk_hiras should parse the real HIRA documents in 'The 36 HIRAs'."""
    repo_data_dir = Path("The 36 HIRAs")
    chunks = discover_and_chunk_hiras(repo_data_dir, limit=3)

    assert len(chunks) >= 12
    doc_ids = {c.doc_id for c in chunks}
    assert "QSHE-H-C&I-G-01" in doc_ids
    assert "QSHE-H-C&I-G-02" in doc_ids
    assert "QSHE-H-C&I-G-03" in doc_ids
