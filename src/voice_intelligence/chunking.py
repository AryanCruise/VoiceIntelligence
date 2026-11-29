"""Parser and section-aware chunker for RINL-VSP HIRA/SOP documents and context packs.

Enforces hira_agent_schema.yaml rules during chunk creation:
- Preserves verbatim numbers, units, legal limits, and risk ratings (R5, R7).
- Tags chunks with `doc_id`, `section`, `source_tier` (`hira_verbatim` vs `part_b_gaps`),
  and `safety_critical` so downstream retrieval and verification never confuse
  inferences or missing Part B fields with plant facts (R3, R4, R6).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field

SourceTier = Literal["hira_verbatim", "part_b_gaps"]


class HIRAChunk(BaseModel):
    """A single section-scoped knowledge chunk ready for ChromaDB indexing."""

    chunk_id: str = Field(description="Deterministic unique ID: <doc_id>::<section_slug>")
    doc_id: str = Field(description="Controlled HIRA reference, e.g. QSHE-H-C&I-G-01")
    title: str = Field(description="Document title from header")
    department: str = Field(default="Instrumentation Department", description="Owning department")
    section: str = Field(description="Human-readable section number and title")
    source_tier: SourceTier = Field(
        default="hira_verbatim",
        description="Whether chunk holds verbatim HIRA facts or documented Part B missing gaps",
    )
    safety_critical: bool = Field(
        default=False,
        description="True if chunk contains hazards, safety controls, exposure limits, or legal requirements",
    )
    text: str = Field(description="Self-contained English text of the chunk")

    def to_chroma_metadata(self) -> dict[str, str | bool]:
        """Serialize metadata into flat ChromaDB-compatible primitive types."""
        return {
            "doc_id": self.doc_id,
            "title": self.title,
            "department": self.department,
            "section": self.section,
            "source_tier": self.source_tier,
            "safety_critical": self.safety_critical,
        }


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return slug or "section"


def chunk_hira_extracted_dict(
    data: dict[str, Any],
    reading_guide: dict[str, Any] | None = None,
) -> list[HIRAChunk]:
    """Convert a parsed `hira_extracted.json` payload (and optional `partA_part2.yaml`) into chunks."""
    header = data.get("header") or {}
    doc_id = str(header.get("ref") or data.get("source_file") or "UNKNOWN-HIRA").strip()
    title = str(header.get("title") or "Untitled HIRA").strip()
    department = str(header.get("department") or "Instrumentation Department").strip()
    issue_date = str(header.get("issue_date") or "missing").strip()

    chunks: list[HIRAChunk] = []

    # 1. Overview, Activity, Scope & Personnel at Risk (Sections 1.0 - 3.0)
    activity = str(data.get("activity") or "missing").strip()
    scope = str(data.get("scope") or "missing").strip()
    personnel = str(data.get("personnel_at_risk") or "missing").strip()

    overview_lines = [
        f"Document ID: {doc_id}",
        f"Title: {title}",
        f"Department: {department} | Issue Date: {issue_date}",
        f"1.0 Activity: {activity}",
        f"2.0 Scope / Applicability: {scope}",
        f"3.0 Personnel at Risk: {personnel}",
    ]
    chunks.append(
        HIRAChunk(
            chunk_id=f"{doc_id}::1.0_activity_scope_personnel",
            doc_id=doc_id,
            title=title,
            department=department,
            section="1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk",
            source_tier="hira_verbatim",
            safety_critical=False,
            text="\n".join(overview_lines),
        )
    )

    # 2. Hazards, Existing Controls & Risk Ratings grouped by hazard_no (Sections 5.0 & 8.0/9.0)
    hazards_by_no: dict[str, dict[str, Any]] = {}
    for h in data.get("hazard_identification") or []:
        h_no = str(h.get("hazard_no") or "").strip()
        if h_no:
            hazards_by_no[h_no] = h

    controls_by_no: dict[str, list[str]] = {}
    general_controls: list[str] = []
    for c_group in data.get("existing_controls") or []:
        c_list = [str(item).strip() for item in (c_group.get("controls") or []) if str(item).strip()]
        if not c_list:
            continue
        h_no = str(c_group.get("hazard_no") or "").strip()
        if h_no:
            controls_by_no.setdefault(h_no, []).extend(c_list)
        else:
            general_controls.extend(c_list)

    ratings_by_no: dict[str, dict[str, Any]] = {}
    for r in data.get("risk_ratings") or []:
        h_no = str(r.get("hazard_no") or "").strip()
        if h_no:
            ratings_by_no[h_no] = r

    all_hazard_nos = sorted(
        set(hazards_by_no.keys()) | set(controls_by_no.keys()) | set(ratings_by_no.keys()),
        key=lambda x: (int(x) if x.isdigit() else 999, x),
    )

    for h_no in all_hazard_nos:
        h_info = hazards_by_no.get(h_no, {})
        source_sit = str(h_info.get("source_situation") or "Not specified in hazard row").strip()
        injury = str(h_info.get("ill_health_injury") or "Not specified in hazard row").strip()
        h_controls = controls_by_no.get(h_no, [])
        r_info = ratings_by_no.get(h_no, {})

        lines = [
            f"Document ID: {doc_id} ({title})",
            f"Section: 5.0 Hazard {h_no} Identification, Existing Controls & Risk Rating",
            f"Hazard {h_no} Source / Situation: {source_sit}",
            f"Potential Ill Health / Injury: {injury}",
        ]
        if h_controls:
            lines.append("Existing Controls (Verbatim):")
            for idx, ctrl in enumerate(h_controls, start=1):
                lines.append(f"  {h_no}.{idx}. {ctrl}")
        if general_controls:
            lines.append("General Controls Applying to All Hazards:")
            for ctrl in general_controls:
                lines.append(f"  - {ctrl}")
        if r_info:
            likelihood = r_info.get("likelihood", "missing")
            severity = r_info.get("severity", "missing")
            category = r_info.get("risk_category", "missing")
            ral = r_info.get("ral", "missing")
            lines.append(
                f"Stored Risk Rating (R7 - Do not re-rate): Likelihood={likelihood}, "
                f"Severity={severity}, Risk Category={category}, RAL={ral}"
            )

        section_label = f"5.0 Hazard {h_no} ({source_sit}) & Existing Controls"
        chunks.append(
            HIRAChunk(
                chunk_id=f"{doc_id}::5.0_hazard_{_slugify(h_no)}_controls",
                doc_id=doc_id,
                title=title,
                department=department,
                section=section_label,
                source_tier="hira_verbatim",
                safety_critical=True,
                text="\n".join(lines),
            )
        )

    # 3. Legal Requirements, Other Safety Guidelines & Risk Action Plan (Sections 6.0 - 8.0)
    legal_reqs = [str(x).strip() for x in (data.get("legal_requirements") or []) if str(x).strip()]
    other_reqs = [str(x).strip() for x in (data.get("other_requirements") or []) if str(x).strip()]
    risk_assessment = data.get("risk_assessment") or {}
    action_plan = str(risk_assessment.get("action_plan") or "missing").strip()
    ohs_opp = str(risk_assessment.get("ohs_opportunities") or "missing").strip()

    if legal_reqs or other_reqs or action_plan != "missing":
        reg_lines = [
            f"Document ID: {doc_id} ({title})",
            "Section: 6.0 Legal Requirements, 7.0 Safety Guidelines & 8.0 Risk Action Plan",
        ]
        if legal_reqs:
            reg_lines.append("Legal Requirements:")
            for req in legal_reqs:
                reg_lines.append(f"  - {req}")
        if other_reqs:
            reg_lines.append("Other Requirements / Safety Guidelines:")
            for req in other_reqs:
                reg_lines.append(f"  - {req}")
        reg_lines.append(f"Risk Control Action Plan: {action_plan}")
        reg_lines.append(f"OH&S Opportunities: {ohs_opp}")

        chunks.append(
            HIRAChunk(
                chunk_id=f"{doc_id}::6.0_legal_guidelines_and_action_plan",
                doc_id=doc_id,
                title=title,
                department=department,
                section="6.0 Legal Requirements, 7.0 Safety Guidelines & 8.0 Risk Assessment",
                source_tier="hira_verbatim",
                safety_critical=True,
                text="\n".join(reg_lines),
            )
        )

    # 4. Documented Part B Gaps / What the HIRA Does Not Say (Rule R6 compliance)
    if reading_guide and isinstance(reading_guide.get("sections"), list):
        missing_items: list[str] = []
        for sec in reading_guide["sections"]:
            if not isinstance(sec, dict):
                continue
            sec_name = str(sec.get("section") or "").strip()
            for gap in sec.get("does_not_say") or []:
                gap_str = str(gap).strip()
                if gap_str:
                    missing_items.append(f"[{sec_name}] {gap_str}")

        if missing_items:
            gap_lines = [
                f"Document ID: {doc_id} ({title})",
                "Section: Part B Unfilled Plant Context / What This HIRA Does Not Specify (Rule R6)",
                "The plant has NOT provided the following details in this HIRA (ask your supervisor):",
            ]
            for item in missing_items[:20]:
                gap_lines.append(f"  - {item}")

            chunks.append(
                HIRAChunk(
                    chunk_id=f"{doc_id}::part_b_unprovided_gaps",
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="Part B Unprovided Plant Context (Rule R6 Gaps)",
                    source_tier="part_b_gaps",
                    safety_critical=True,
                    text="\n".join(gap_lines),
                )
            )

    return chunks


def discover_and_chunk_hiras(
    data_root: Path,
    limit: int | None = None,
) -> list[HIRAChunk]:
    """Discover all HIRA extracted JSONs and optional reading guides under `data_root` and chunk them."""
    work_dir = data_root / "work"
    output_dir = data_root / "output"

    if not work_dir.exists():
        raise FileNotFoundError(f"HIRA work directory not found under: {data_root}")

    json_paths = sorted(
        work_dir.glob("hira*/hira_extracted.json"),
        key=lambda p: (
            int(re.sub(r"\D+", "", p.parent.name) or "0"),
            p.parent.name,
        ),
    )

    if limit is not None:
        json_paths = json_paths[:limit]

    all_chunks: list[HIRAChunk] = []
    for json_path in json_paths:
        folder_name = json_path.parent.name  # e.g., hira_1 or hira1
        raw_data = json.loads(json_path.read_text(encoding="utf-8"))

        reading_guide: dict[str, Any] | None = None
        candidate_yaml = output_dir / folder_name / "partA_part2.yaml"
        if candidate_yaml.exists():
            reading_guide = yaml.safe_load(candidate_yaml.read_text(encoding="utf-8"))

        doc_chunks = chunk_hira_extracted_dict(raw_data, reading_guide=reading_guide)
        all_chunks.extend(doc_chunks)

    return all_chunks
