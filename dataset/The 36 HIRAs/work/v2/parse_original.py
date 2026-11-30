"""
Fresh-parse a HIRA .doc into work/v2/hira_N_original.json.

Usage:
  python -I work/v2/parse_original.py hira_1

Tries soffice, then Word COM. Extends work/ingest.py parsing with organisation
capture and lettered control refs for v2 validation.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WORK = ROOT / "work"
V2 = WORK / "v2"
SOURCES = ROOT / "36 HIRAs"
INDEX_PATH = WORK / "index.yaml"
DOCX_CACHE = V2 / "_docx_cache"

sys.path.insert(0, str(WORK))
from ingest import (  # noqa: E402
    convert_doc_to_docx,
    load_index,
    parse_docx_rinl,
)


def extract_organisation(docx_path: Path) -> str:
    """Scan paragraphs and first tables for organisation / plant name."""
    from docx import Document
    from docx.oxml.ns import qn as _qn

    from ingest import tc_full_text

    doc = Document(str(docx_path))
    blobs: list[str] = []
    for p in doc.paragraphs[:40]:
        t = (p.text or "").strip()
        if t:
            blobs.append(t)
    for tbl in doc.tables[:3]:
        seen: set = set()
        for row in tbl.rows:
            for cell in row.cells:
                if cell._tc in seen:
                    continue
                seen.add(cell._tc)
                blobs.append(tc_full_text(cell._tc, _qn))

    text = "\n".join(blobs)

    # Prefer header cell forms such as "RINL – VSP" / "RINL - VSP"
    m_header = re.search(r"RINL\s*[–—\-/]\s*VSP", text, re.IGNORECASE)
    if m_header:
        return "RINL - VSP"

    patterns = [
        r"(Rashtriya\s+Ispat\s+Nigam\s+Limited[^\n|]*)",
        r"(RINL\s*[,/]?\s*Visakhapatnam\s+Steel\s+Plant)",
        r"(Visakhapatnam\s+Steel\s+Plant)",
        r"\b(RINL)\b",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()

    # Document core properties
    try:
        props = doc.core_properties
        for cand in (props.author, props.subject, props.keywords, props.category):
            if cand and re.search(r"RINL|Visakhapatnam|Ispat", cand, re.I):
                return cand.strip()
    except Exception:
        pass

    return "not stated"


def letter_for(index: int) -> str:
    """0 -> a, 1 -> b, ... 25 -> z, 26 -> aa"""
    s = ""
    n = index
    while True:
        s = chr(ord("a") + (n % 26)) + s
        n = n // 26 - 1
        if n < 0:
            break
    return s


def repair_from_docx(docx_path: Path, data: dict) -> dict:
    """Fix known ingest gaps: multi-row hazard tables, E ISSUE DATE, extra legal lines."""
    from docx import Document
    from docx.oxml.ns import qn as _qn

    from ingest import parse_nested_table, tc_full_text

    doc = Document(str(docx_path))

    # Issue date variants: "E-ISSUE DATE" or "E ISSUE DATE"
    if data["header"].get("issue_date") in (None, "", "missing"):
        blob = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables[:2]:
            seen: set = set()
            for row in tbl.rows:
                for cell in row.cells:
                    if cell._tc in seen:
                        continue
                    seen.add(cell._tc)
                    blob += "\n" + tc_full_text(cell._tc, _qn)
        m_date = re.search(r"E[-\s]?ISSUE\s+DATE\s*:?\s*([\d\-\/]+)", blob, re.IGNORECASE)
        if m_date:
            data["header"]["issue_date"] = m_date.group(1)

    # Re-parse hazard identification from ALL data rows of source/situation tables
    hazards: list[dict] = []
    seen_ntbl: set[int] = set()
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for ntbl in cell._tc.findall(".//" + _qn("w:tbl")):
                    nid = id(ntbl)
                    if nid in seen_ntbl:
                        continue
                    seen_ntbl.add(nid)
                    rows = parse_nested_table(ntbl, _qn)
                    if not rows:
                        continue
                    header_text = " ".join(rows[0]).lower()
                    if "source" not in header_text and "situation" not in header_text:
                        continue
                    for data_row in rows[1:]:
                        if not data_row:
                            continue
                        src = (data_row[0] if data_row else "").strip()
                        inj = (data_row[1] if len(data_row) > 1 else "").strip()
                        if not src and not inj:
                            continue
                        src_parts = [s.strip() for s in re.split(r"\n", src) if s.strip()]
                        inj_parts = [s.strip() for s in re.split(r"\n", inj) if s.strip()]
                        if len(src_parts) > 1 or len(inj_parts) > 1:
                            if len(src_parts) == 1 and re.search(r"\d+\.", src_parts[0]):
                                src_parts = [
                                    s.strip()
                                    for s in re.split(r"(?=\d+\.)", src_parts[0])
                                    if s.strip()
                                ]
                            if len(inj_parts) == 1 and re.search(r"\d+\.", inj_parts[0]):
                                inj_parts = [
                                    s.strip()
                                    for s in re.split(r"(?=\d+\.)", inj_parts[0])
                                    if s.strip()
                                ]
                            max_len = max(len(src_parts), len(inj_parts), 1)
                            for j in range(max_len):
                                s = src_parts[j] if j < len(src_parts) else "missing"
                                ii = inj_parts[j] if j < len(inj_parts) else "missing"
                                s = re.sub(r"^\d+\.\s*", "", s).strip() or "missing"
                                ii = re.sub(r"^\d+\.\s*", "", ii).strip() or "missing"
                                hazards.append(
                                    {
                                        "hazard_no": str(len(hazards) + 1),
                                        "source_situation": s,
                                        "ill_health_injury": ii,
                                    }
                                )
                        else:
                            hazards.append(
                                {
                                    "hazard_no": str(len(hazards) + 1),
                                    "source_situation": src or "missing",
                                    "ill_health_injury": inj or "missing",
                                }
                            )

    # Dedupe identical situation/harm pairs while keeping order
    if hazards:
        deduped: list[dict] = []
        seen_pair: set[tuple[str, str]] = set()
        for h in hazards:
            pair = (h["source_situation"], h["ill_health_injury"])
            if pair in seen_pair:
                continue
            seen_pair.add(pair)
            h = dict(h)
            h["hazard_no"] = str(len(deduped) + 1)
            deduped.append(h)
        hazards = deduped

    if hazards and len(hazards) >= len(data.get("hazard_identification") or []):
        data["hazard_identification"] = hazards
        data["deviations"] = [
            d
            for d in (data.get("deviations") or [])
            if "no matching hazard identification" not in d
        ]

    # Capture legal lines that ingest sometimes misses (noise Rule 95, Section 36, MRS IDs)
    legal_extra: list[str] = []
    other_extra: list[str] = []
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                txt = cell.text or ""
                if "Applicable Legal" not in txt and "applicable legal" not in txt.lower():
                    if "MRS procedure" in txt or "QSHE-P-" in txt:
                        for ln in txt.splitlines():
                            if "QSHE-P-" in ln or "MRS procedure" in ln:
                                if ln.strip() not in (data.get("other_requirements") or []):
                                    other_extra.append(ln.strip())
                    continue
                # walk lines after Applicable Legal
                lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                mode = None
                for ln in lines:
                    if re.match(r"applicable\s+legal", ln, re.I):
                        mode = "legal"
                        continue
                    if re.match(r"other\s+requirements?", ln, re.I):
                        mode = "other"
                        continue
                    if re.match(r"hazard\s*(including|$)", ln, re.I):
                        mode = None
                        continue
                    if mode == "legal":
                        legal_extra.append(ln)
                    elif mode == "other":
                        other_extra.append(ln)

    # Also pull Rule/Section lines from activity cell even if not under heading
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                txt = cell.text or ""
                for ln in txt.splitlines():
                    ln = ln.strip()
                    if not ln:
                        continue
                    if re.search(r"Rule\s+\d+|AP Factories Rules|Section\s+\d+\s+of\s+factories", ln, re.I):
                        if ln not in (data.get("legal_requirements") or []) and ln not in legal_extra:
                            legal_extra.append(ln)
                    if re.search(r"QSHE-P-[A-Z0-9\-]+", ln):
                        if ln not in (data.get("other_requirements") or []) and ln not in other_extra:
                            other_extra.append(ln)

    if legal_extra:
        existing = data.get("legal_requirements") or []
        for ln in legal_extra:
            if ln not in existing:
                existing.append(ln)
        data["legal_requirements"] = existing
    if other_extra:
        existing = data.get("other_requirements") or []
        for ln in other_extra:
            if ln not in existing:
                existing.append(ln)
        data["other_requirements"] = existing

    return data


def enrich_for_v2(data: dict, organisation: str) -> dict:
    """Add organisation, control letters, and flat control list for validators."""
    data["header"]["organisation"] = organisation

    controls_flat = []
    for group in data.get("existing_controls") or []:
        haz = group.get("hazard_no")
        applies = group.get("applies_to")
        for i, text in enumerate(group.get("controls") or []):
            letter = letter_for(i)
            # Strip leading a) / 1. style prefixes for letter assignment already done by position
            clean = re.sub(r"^[a-z]\)\s*", "", text.strip(), flags=re.IGNORECASE)
            clean = re.sub(r"^\d+[\.\)]\s*", "", clean).strip() or text.strip()
            if haz:
                cid = f"C{haz}{letter}"
                source_ref = f"6.0 {letter}" if False else f"6.0 Hazard {haz} {letter}"
                # Prefer lettered source_ref like "6.0 a" scoped under hazard in hira.yaml
                source_ref = f"6.0 {letter}"
                controls_flat.append(
                    {
                        "id": cid,
                        "hazard_no": str(haz),
                        "letter": letter,
                        "source_ref": source_ref,
                        "text": clean,
                        "text_raw": text.strip(),
                    }
                )
            else:
                controls_flat.append(
                    {
                        "id": f"Call{letter}",
                        "hazard_no": None,
                        "applies_to": applies or "all hazards",
                        "letter": letter,
                        "source_ref": f"6.0 {letter}",
                        "text": clean,
                        "text_raw": text.strip(),
                    }
                )

    data["controls_flat"] = controls_flat

    # Legal flat with source refs
    legal_flat = []
    for i, text in enumerate(data.get("legal_requirements") or [], 1):
        legal_flat.append(
            {
                "kind": "legal",
                "source_ref": f"7.0 legal {i}",
                "text": text.strip(),
            }
        )
    for i, text in enumerate(data.get("other_requirements") or [], 1):
        # Prefer a)/b) labels if present
        m = re.match(r"^([a-z]\))\s*(.*)$", text.strip(), re.IGNORECASE)
        if m:
            legal_flat.append(
                {
                    "kind": "other",
                    "source_ref": f"7.0 {m.group(1)}",
                    "text": text.strip(),
                }
            )
        else:
            legal_flat.append(
                {
                    "kind": "other",
                    "source_ref": f"7.0 other {i}",
                    "text": text.strip(),
                }
            )
    data["legal_flat"] = legal_flat

    data["parsed_for"] = "v2"
    data["extracted_on"] = str(date.today())
    return data


def parse_one(hira_id: str) -> dict:
    index = load_index()
    if hira_id not in index:
        raise KeyError(f"Unknown id {hira_id}")
    source_name = index[hira_id]
    doc_path = SOURCES / source_name
    if not doc_path.exists():
        raise FileNotFoundError(doc_path)

    DOCX_CACHE.mkdir(parents=True, exist_ok=True)
    # Force reconvert for v2 by using a dedicated cache subdir; delete if we want fresh
    out_dir = DOCX_CACHE / hira_id
    out_dir.mkdir(parents=True, exist_ok=True)
    docx_path, method = convert_doc_to_docx(doc_path, out_dir)
    data = parse_docx_rinl(docx_path)
    data = repair_from_docx(docx_path, data)
    # refresh section texts after repairs
    from ingest import _finalize_sections, _check_standard_form

    _finalize_sections(data)
    data["deviations"] = []
    _check_standard_form(data)
    org = extract_organisation(docx_path)
    data = enrich_for_v2(data, org)
    data["conversion_method"] = method
    data["source_file"] = source_name
    data["docx_path"] = str(docx_path)

    out_json = V2 / f"{hira_id}_original.json"
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python -I work/v2/parse_original.py hira_N")
        return 2
    hid = sys.argv[1]
    print(f"=== Parsing {hid} for v2 ===")
    data = parse_one(hid)
    print(f"  source: {data['source_file']}")
    print(f"  convert: {data['conversion_method']}")
    print(f"  ref: {data['header']['ref']}")
    print(f"  organisation: {data['header'].get('organisation')}")
    print(f"  department: {data['header'].get('department')}")
    print(f"  hazards: {len(data['hazard_identification'])}")
    print(f"  controls_flat: {len(data.get('controls_flat') or [])}")
    print(f"  legal_flat: {len(data.get('legal_flat') or [])}")
    print(f"  ratings: {len(data['risk_ratings'])}")
    print(f"  deviations: {data['deviations']}")
    print(f"  wrote: {V2 / (hid + '_original.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
