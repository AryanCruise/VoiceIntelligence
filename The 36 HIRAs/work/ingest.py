"""
Ingest a HIRA .doc into work/hira_N/hira_extracted.json.

Usage:
  python -I work/ingest.py hira_1
  python -I work/ingest.py --all

Converts .doc -> .docx via soffice if available, else Word COM.
Parses with python-docx preserving nested table structure.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "36 HIRAs"
WORK = ROOT / "work"
INDEX_PATH = WORK / "index.yaml"


def load_index() -> dict[str, str]:
    mapping = {}
    for line in INDEX_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        mapping[key.strip()] = val.strip()
    return mapping


def find_soffice() -> str | None:
    for candidate in (
        shutil.which("soffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def convert_doc_to_docx(doc_path: Path, out_dir: Path) -> tuple[Path, str]:
    """Return (docx_path, method). Prefer soffice; fall back to Word COM."""
    out_dir.mkdir(parents=True, exist_ok=True)
    base = doc_path.stem
    docx_path = out_dir / f"{base}.docx"
    if docx_path.exists():
        return docx_path, "cached"

    soffice = find_soffice()
    if soffice:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "docx", "--outdir", str(out_dir), str(doc_path)],
            check=True,
            capture_output=True,
        )
        if not docx_path.exists():
            raise FileNotFoundError(f"soffice did not produce {docx_path}")
        return docx_path, "soffice"

    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = False
        doc = word.Documents.Open(str(doc_path.resolve()))
        doc.SaveAs2(str(docx_path.resolve()), FileFormat=12)
        doc.Close(False)
        word.Quit()
    finally:
        pythoncom.CoUninitialize()
    return docx_path, "word_com"


def tc_full_text(tc_elem, qn) -> str:
    lines = []
    for p in tc_elem.findall(qn("w:p")):
        t = "".join(r.text for r in p.findall(".//" + qn("w:t")) if r.text).strip()
        if t:
            lines.append(t)
    return "\n".join(lines)


def parse_nested_table(ntbl_elem, qn) -> list[list[str]]:
    rows = []
    for tr in ntbl_elem.findall(qn("w:tr")):
        seen_tc = set()
        row_cells = []
        for tc in tr.findall(qn("w:tc")):
            if id(tc) in seen_tc:
                continue
            seen_tc.add(id(tc))
            row_cells.append(tc_full_text(tc, qn))
        if any(c.strip() for c in row_cells):
            rows.append(row_cells)
    return rows


def empty_result(source_file: str) -> dict:
    return {
        "source_file": source_file,
        "header": {
            "ref": "missing",
            "title": "missing",
            "department": "missing",
            "issue_date": "missing",
            "revision_rows": [],
        },
        "sections": {
            "1.0_activity": {"section": "1.0 Activity", "text": "missing"},
            "2.0_scope": {"section": "2.0 Scope / applicability", "text": "missing"},
            "3.0_personnel": {"section": "3.0 Personnel at risk", "text": "missing"},
            "4.0_incidents": {"section": "4.0 Incident history", "text": "missing"},
            "5.0_hazards": {"section": "5.0 Hazard identification", "text": "missing"},
            "6.0_controls": {"section": "6.0 Existing controls", "text": "missing"},
            "7.0_legal": {"section": "7.0 Legal / other requirements", "text": "missing"},
            "8.0_risk_assessment": {"section": "8.0 Risk assessment", "text": "missing"},
            "9.0_risk_ratings": {"section": "9.0 Risk ratings", "text": "missing"},
        },
        "activity": "missing",
        "scope": "missing",
        "personnel_at_risk": "missing",
        "incidents_history": {
            "section_no": "4.1",
            "with_injury": "missing",
            "without_injury": "missing",
            "total": "missing",
            "nature_of_injuries": "missing",
            "causes": "missing",
            "verbatim": "missing",
        },
        "hazard_identification": [],
        "existing_controls": [],
        "legal_requirements": [],
        "other_requirements": [],
        "risk_assessment": {
            "action_plan": "missing",
            "ohs_opportunities": "missing",
            "verbatim": "missing",
        },
        "risk_ratings": [],
        "deviations": [],
        "conversion_method": "missing",
        "extracted_on": str(date.today()),
    }


def parse_docx_rinl(docx_path: Path) -> dict:
    from docx import Document
    from docx.oxml.ns import qn as _qn

    doc = Document(str(docx_path))
    result = empty_result(docx_path.name)

    if not doc.tables:
        result["deviations"].append("No tables found; form may not match standard 9-section layout.")
        # fallback: dump paragraphs
        paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        result["sections"]["1.0_activity"]["text"] = "\n".join(paras) if paras else "missing"
        result["deviations"].append("Fell back to paragraph text dump.")
        return result

    # Header table
    tbl0 = doc.tables[0]
    seen: set = set()
    for row in tbl0.rows:
        for cell in row.cells:
            if cell._tc in seen:
                continue
            seen.add(cell._tc)
            txt = tc_full_text(cell._tc, _qn)
            m_ref = re.search(r"REF\s*:\s*(QSHE[-\w&]+)", txt, re.IGNORECASE)
            if m_ref and result["header"]["ref"] == "missing":
                result["header"]["ref"] = m_ref.group(1)
            # Title is usually the long uppercase line in the header block
            if result["header"]["title"] == "missing":
                lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                for ln in lines:
                    if "HAZARD" in ln.upper() and "IDENTIFICATION" in ln.upper():
                        continue
                    if len(ln) > 30 and sum(1 for c in ln if c.isupper()) > len(ln) * 0.5:
                        if not re.search(r"REF\s*:|E-ISSUE|PAGE\s*NO|REV\.?\s*DATE", ln, re.I):
                            result["header"]["title"] = ln.strip(" |")
                            break
            m_date = re.search(r"E-ISSUE\s+DATE\s*:\s*([\d\-\/]+)", txt, re.IGNORECASE)
            if m_date and result["header"]["issue_date"] == "missing":
                result["header"]["issue_date"] = m_date.group(1)
            if re.search(r"INSTRUMENTATION\s+DEPARTMENT", txt, re.IGNORECASE):
                result["header"]["department"] = "Instrumentation Department"
            if re.search(r"REV\.?\s*NO|REVISION", txt, re.IGNORECASE):
                for ln in txt.splitlines():
                    if re.search(r"\d", ln) and ("rev" in ln.lower() or "date" in ln.lower() or "|" in ln):
                        result["header"]["revision_rows"].append(ln.strip())

    # Walk ALL tables; header-only tables are skipped by content heuristics.
    # Use cell.text for detection (includes nested table text).
    # Dedup by tc element identity (not id()), so GC cannot reuse addresses.
    for tbl in doc.tables:
        seen = set()
        for row in tbl.rows:
            for cell in row.cells:
                tc = cell._tc
                if tc in seen:
                    continue
                seen.add(tc)
                detect = cell.text or ""
                if re.search(r"activity\s*:", detect, re.IGNORECASE) and len(detect) > 80:
                    _parse_main_content_cell(tc, _qn, result)
                if re.search(r"risk\s+assessment", detect, re.IGNORECASE) and re.search(
                    r"risk\s+control\s+action", detect, re.IGNORECASE
                ):
                    _parse_risk_cell(tc, _qn, result)

    _finalize_sections(result)
    _check_standard_form(result)
    return result


def _parse_main_content_cell(tc_elem, qn, result: dict) -> None:
    top_para_texts = []
    for p in tc_elem.findall(qn("w:p")):
        txt = "".join(r.text for r in p.findall(".//" + qn("w:t")) if r.text).strip()
        if txt:
            top_para_texts.append(txt)
    top_text = "\n".join(top_para_texts)

    m_act = re.search(
        r"Activity\s*:\s*(.*?)(?:\n|This is applicable)",
        top_text,
        re.IGNORECASE | re.DOTALL,
    )
    if m_act:
        result["activity"] = m_act.group(1).strip()

    m_scope = re.search(r"This is applicable to\s*(.*?)(?:\n|$)", top_text, re.IGNORECASE)
    if m_scope:
        result["scope"] = m_scope.group(1).strip().rstrip(".")

    m_per = re.search(r"Personnel at Risk.*?:\s*(.*?)(?:\n|$)", top_text, re.IGNORECASE)
    if m_per:
        result["personnel_at_risk"] = m_per.group(1).strip()

    legal_started = False
    other_started = False
    for line in top_para_texts:
        if re.match(r"applicable\s+legal", line, re.IGNORECASE):
            legal_started = True
            other_started = False
            continue
        if re.match(r"other\s+requirements?", line, re.IGNORECASE):
            other_started = True
            legal_started = False
            continue
        if re.match(r"hazard\s*(including|$)", line, re.IGNORECASE):
            legal_started = other_started = False
        if legal_started and line.strip():
            result["legal_requirements"].append(line.strip())
        if other_started and line.strip():
            result["other_requirements"].append(line.strip())

    for ntbl in tc_elem.findall(".//" + qn("w:tbl")):
        rows = parse_nested_table(ntbl, qn)
        if not rows:
            continue
        header_text = " ".join(rows[0]).lower()
        all_header = " ".join(rows[0]).lower() if rows else ""

        if "source" in header_text or "situation" in header_text:
            if len(rows) >= 2:
                data_row = rows[1]
                sources = [s.strip() for s in re.split(r"\n", data_row[0]) if s.strip()] if data_row else []
                injuries = (
                    [i.strip() for i in re.split(r"\n", data_row[1]) if i.strip()] if len(data_row) > 1 else []
                )
                # Also try numbered sources on one line
                if len(sources) == 1 and re.search(r"\d+\.", sources[0]):
                    sources = [s.strip() for s in re.split(r"(?=\d+\.)", sources[0]) if s.strip()]
                if len(injuries) == 1 and re.search(r"\d+\.", injuries[0]):
                    injuries = [s.strip() for s in re.split(r"(?=\d+\.)", injuries[0]) if s.strip()]
                max_len = max(len(sources), len(injuries), 1)
                for i in range(max_len):
                    src = sources[i] if i < len(sources) else "missing"
                    inj = injuries[i] if i < len(injuries) else "missing"
                    src = re.sub(r"^\d+\.\s*", "", src).strip() or "missing"
                    inj = re.sub(r"^\d+\.\s*", "", inj).strip() or "missing"
                    result["hazard_identification"].append(
                        {
                            "hazard_no": str(i + 1),
                            "source_situation": src,
                            "ill_health_injury": inj,
                        }
                    )

        elif "4.1" in all_header or "number of incidents" in all_header or "with injury" in all_header:
            verbatim_rows = [" | ".join(r) for r in rows]
            result["incidents_history"]["verbatim"] = "\n".join(verbatim_rows)
            blob = "\n".join(verbatim_rows)
            m_wi = re.search(r"with\s+injury\s*:?\s*([^\n|]*?)(?:without|total|$)", blob, re.IGNORECASE)
            m_wo = re.search(r"without\s+injury\s*:?\s*([^\n|]*?)(?:total|$)", blob, re.IGNORECASE)
            m_tot = re.search(r"total\s*:?\s*([^\n|]*)", blob, re.IGNORECASE)
            def _clean_count(s: str | None) -> str:
                if not s:
                    return "missing"
                s = s.strip().strip(":").strip()
                if not s or s.lower() in ("with injury", "without injury", "total", "-", "---"):
                    return "missing"
                # blank form fields often leave the next label
                if re.match(r"^(without|total)", s, re.IGNORECASE):
                    return "missing"
                return s

            if m_wi:
                result["incidents_history"]["with_injury"] = _clean_count(m_wi.group(1))
            if m_wo:
                result["incidents_history"]["without_injury"] = _clean_count(m_wo.group(1))
            if m_tot:
                result["incidents_history"]["total"] = _clean_count(m_tot.group(1))

            for row in rows:
                row_text = " ".join(row)
                if re.search(r"4\.2|nature of injur", row_text, re.IGNORECASE):
                    val = re.sub(r"4\.2|Nature of injuries?[:\s]*", "", row_text, flags=re.IGNORECASE).strip()
                    val = val.strip("-").strip()
                    result["incidents_history"]["nature_of_injuries"] = val if val else "missing"
                elif re.search(r"4\.3|causes", row_text, re.IGNORECASE):
                    val = re.sub(r"4\.3|Causes[:\s]*", "", row_text, flags=re.IGNORECASE).strip()
                    val = val.strip("-").strip()
                    result["incidents_history"]["causes"] = val if val else "missing"

        elif "hazard 1" in " ".join(rows[0]).lower() or (
            "hazard" in " ".join(rows[0]).lower() and len(rows[0]) >= 2
        ):
            for row in rows:
                if not row:
                    continue
                hazard_id_text = row[0].strip()
                controls_text = row[1].strip() if len(row) > 1 else ""
                if re.match(r"for all", hazard_id_text, re.IGNORECASE) or re.match(
                    r"for\s+the\s+above", hazard_id_text, re.IGNORECASE
                ):
                    ctrls = [c.strip() for c in controls_text.split("\n") if c.strip()]
                    # strip leading a) b) numbering variants but keep text
                    result["existing_controls"].append({"applies_to": "all hazards", "controls": ctrls})
                elif re.match(r"hazard\s+\d+", hazard_id_text, re.IGNORECASE) or hazard_id_text:
                    m = re.match(r"hazard\s+(\d+)", hazard_id_text, re.IGNORECASE)
                    if not m and "hazard" not in hazard_id_text.lower() and len(hazard_id_text) > 40:
                        continue
                    hazard_no = m.group(1) if m else hazard_id_text
                    if hazard_no.lower().startswith("hazard"):
                        continue
                    ctrls = [c.strip() for c in controls_text.split("\n") if c.strip()]
                    # Also split on lettered items a) b) if single blob
                    if len(ctrls) == 1 and re.search(r"[a-z]\)\s", ctrls[0], re.IGNORECASE):
                        ctrls = [c.strip() for c in re.split(r"(?=[a-z]\))", ctrls[0], flags=re.IGNORECASE) if c.strip()]
                    result["existing_controls"].append({"hazard_no": str(hazard_no), "controls": ctrls})


def _parse_risk_cell(tc_elem, qn, result: dict) -> None:
    top_texts = []
    for p in tc_elem.findall(qn("w:p")):
        txt = "".join(r.text for r in p.findall(".//" + qn("w:t")) if r.text).strip()
        if txt:
            top_texts.append(txt)
    top_text = "\n".join(top_texts)
    result["risk_assessment"]["verbatim"] = top_text

    m_plan = re.search(
        r"Risk Control Action Plan\s*:(.*?)(?:OH&S|$)",
        top_text,
        re.IGNORECASE | re.DOTALL,
    )
    if m_plan:
        result["risk_assessment"]["action_plan"] = m_plan.group(1).strip() or "missing"

    m_ohs = re.search(r"OH&S\s+Opportunities\s*:(.*?)$", top_text, re.IGNORECASE | re.DOTALL)
    if m_ohs:
        result["risk_assessment"]["ohs_opportunities"] = m_ohs.group(1).strip() or "missing"

    for ntbl in tc_elem.findall(".//" + qn("w:tbl")):
        rows = parse_nested_table(ntbl, qn)
        if not rows:
            continue
        full_text = " ".join(" ".join(r) for r in rows)
        if not re.search(r"likelihood|severity|\bral\b|risk\s+category", full_text, re.IGNORECASE):
            continue

        hazard_nums = []
        for row in rows:
            nums = re.findall(r"\((\d+)\)", " ".join(row))
            if nums:
                hazard_nums = nums
                break
        if not hazard_nums:
            # column headers might just be 1 2 3
            for row in rows[:3]:
                nums = re.findall(r"\b(\d+)\b", " ".join(row))
                if len(nums) >= 2:
                    hazard_nums = nums
                    break

        if hazard_nums and not result["risk_ratings"]:
            for n in hazard_nums:
                result["risk_ratings"].append(
                    {
                        "hazard_no": n,
                        "likelihood": "missing",
                        "severity": "missing",
                        "risk_category": "missing",
                        "ral": "missing",
                    }
                )

        for row in rows:
            row_text = " ".join(row)
            cells = row
            # values typically start after label columns
            def _assign(field: str):
                for i, haz in enumerate(result["risk_ratings"]):
                    # try offset 2 first (label | sub | h1 | h2...)
                    for offset in (2, 1):
                        if i + offset < len(cells) and cells[i + offset].strip():
                            haz[field] = cells[i + offset].strip()
                            break

            if re.search(r"7\.1|likelihood", row_text, re.IGNORECASE):
                _assign("likelihood")
            elif re.search(r"7\.2|severity", row_text, re.IGNORECASE):
                _assign("severity")
            elif re.search(r"7\.3|risk\s+category", row_text, re.IGNORECASE):
                _assign("risk_category")
            elif re.search(r"7\.4|\bral\b", row_text, re.IGNORECASE):
                _assign("ral")


def _finalize_sections(result: dict) -> None:
    result["sections"]["1.0_activity"]["text"] = result["activity"]
    result["sections"]["2.0_scope"]["text"] = result["scope"]
    result["sections"]["3.0_personnel"]["text"] = result["personnel_at_risk"]
    ih = result["incidents_history"]
    result["sections"]["4.0_incidents"]["text"] = (
        ih.get("verbatim")
        if ih.get("verbatim") != "missing"
        else (
            f"4.1 with injury: {ih['with_injury']}; without injury: {ih['without_injury']}; "
            f"total: {ih['total']}\n4.2 Nature of injuries: {ih['nature_of_injuries']}\n"
            f"4.3 Causes: {ih['causes']}"
        )
    )
    haz_lines = []
    for h in result["hazard_identification"]:
        haz_lines.append(
            f"Hazard {h['hazard_no']}: {h['source_situation']} | Injury/ill-health: {h['ill_health_injury']}"
        )
    result["sections"]["5.0_hazards"]["text"] = "\n".join(haz_lines) if haz_lines else "missing"

    ctrl_lines = []
    for c in result["existing_controls"]:
        key = c.get("hazard_no") or c.get("applies_to", "?")
        for i, item in enumerate(c.get("controls") or [], 1):
            ctrl_lines.append(f"Hazard {key}, control {i}: {item}")
    result["sections"]["6.0_controls"]["text"] = "\n".join(ctrl_lines) if ctrl_lines else "missing"

    legal = result["legal_requirements"] + result["other_requirements"]
    result["sections"]["7.0_legal"]["text"] = "\n".join(legal) if legal else "missing"

    ra = result["risk_assessment"]
    result["sections"]["8.0_risk_assessment"]["text"] = (
        f"Risk Control Action Plan: {ra['action_plan']}\nOH&S Opportunities: {ra['ohs_opportunities']}"
    )

    rr_lines = []
    for r in result["risk_ratings"]:
        rr_lines.append(
            f"Hazard {r['hazard_no']}: likelihood={r['likelihood']}; severity={r['severity']}; "
            f"category={r['risk_category']}; RAL={r['ral']}"
        )
    result["sections"]["9.0_risk_ratings"]["text"] = "\n".join(rr_lines) if rr_lines else "missing"


def _check_standard_form(result: dict) -> None:
    expected = [
        ("activity", result["activity"]),
        ("scope", result["scope"]),
        ("personnel_at_risk", result["personnel_at_risk"]),
        ("hazard_identification", result["hazard_identification"]),
        ("existing_controls", result["existing_controls"]),
        ("legal_or_other", result["legal_requirements"] or result["other_requirements"]),
        ("risk_assessment", result["risk_assessment"]["action_plan"]),
        ("risk_ratings", result["risk_ratings"]),
    ]
    for name, val in expected:
        missing = val == "missing" or val == [] or val is None
        if missing:
            result["deviations"].append(f"Standard form field missing or empty: {name}")

    # Align controls to hazards
    haz_nos = {h["hazard_no"] for h in result["hazard_identification"]}
    ctrl_nos = {c["hazard_no"] for c in result["existing_controls"] if "hazard_no" in c}
    for n in sorted(haz_nos - ctrl_nos, key=lambda x: int(x) if x.isdigit() else 0):
        result["deviations"].append(f"Hazard {n} has no dedicated controls row")
    for n in sorted(ctrl_nos - haz_nos, key=lambda x: int(x) if x.isdigit() else 0):
        result["deviations"].append(f"Controls row for hazard {n} has no matching hazard identification row")


def ingest_one(hira_id: str, index: dict[str, str]) -> dict:
    if hira_id not in index:
        raise KeyError(f"Unknown id {hira_id}")
    source_name = index[hira_id]
    doc_path = SOURCES / source_name
    if not doc_path.exists():
        raise FileNotFoundError(doc_path)

    out_dir = WORK / hira_id
    out_dir.mkdir(parents=True, exist_ok=True)
    docx_path, method = convert_doc_to_docx(doc_path, out_dir)
    data = parse_docx_rinl(docx_path)
    data["conversion_method"] = method
    data["source_file"] = source_name
    out_json = out_dir / "hira_extracted.json"
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def main() -> int:
    index = load_index()
    args = sys.argv[1:]
    if not args:
        print("Usage: python -I work/ingest.py hira_N | --all")
        return 2
    targets = list(index.keys()) if args[0] == "--all" else args
    for hid in targets:
        print(f"=== Ingesting {hid} ===")
        data = ingest_one(hid, index)
        print(f"  source: {data['source_file']}")
        print(f"  convert: {data['conversion_method']}")
        print(f"  ref: {data['header']['ref']}")
        print(f"  hazards: {len(data['hazard_identification'])}")
        print(f"  control groups: {len(data['existing_controls'])}")
        print(f"  ratings: {len(data['risk_ratings'])}")
        print(f"  deviations: {data['deviations']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
