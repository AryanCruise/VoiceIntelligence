"""
Final HIRA extractor for RINL-VSP format.
Handles: outer tables, nested tables inside merged cells, revision tables.

Usage: python -I extract_hira_final.py <doc_path> <output_json_path>
"""
import sys
import os
import json
import re

def convert_doc_to_docx(doc_path: str, out_dir: str) -> str:
    import win32com.client, pythoncom
    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = False
        doc = word.Documents.Open(os.path.abspath(doc_path))
        base = os.path.splitext(os.path.basename(doc_path))[0]
        docx_path = os.path.join(os.path.abspath(out_dir), base + ".docx")
        doc.SaveAs2(docx_path, FileFormat=12)
        doc.Close(False)
        word.Quit()
        return docx_path
    finally:
        pythoncom.CoUninitialize()


def tc_full_text(tc_elem, qn) -> str:
    """All text from a <w:tc> element, excluding nested tables."""
    lines = []
    for p in tc_elem.findall(qn('w:p')):
        t = ''.join(r.text for r in p.findall('.//' + qn('w:t')) if r.text).strip()
        if t:
            lines.append(t)
    return '\n'.join(lines)


def parse_nested_table(ntbl_elem, qn) -> list:
    """
    Returns list of rows, each row is a list of cell-text strings.
    Uses element identity for dedup.
    """
    rows = []
    for tr in ntbl_elem.findall(qn('w:tr')):
        seen_tc = set()
        row_cells = []
        for tc in tr.findall(qn('w:tc')):
            if tc in seen_tc:
                continue
            seen_tc.add(tc)
            row_cells.append(tc_full_text(tc, qn))
        if any(c.strip() for c in row_cells):
            rows.append(row_cells)
    return rows


def parse_docx_rinl(docx_path: str) -> dict:
    from docx import Document
    from docx.oxml.ns import qn as _qn

    doc = Document(docx_path)

    result = {
        "source_file": os.path.basename(docx_path),
        "header": {
            "ref": "missing",
            "title": "missing",
            "department": "missing",
            "issue_date": "missing",
            "revision_rows": []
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
            "causes": "missing"
        },
        "hazard_identification": [],
        "existing_controls": [],
        "legal_requirements": [],
        "other_requirements": [],
        "risk_assessment": {
            "action_plan": "missing",
            "ohs_opportunities": "missing"
        },
        "risk_ratings": [],
        "deviations": []
    }

    # ---- Parse header table (table 0) ----
    if doc.tables:
        tbl0 = doc.tables[0]
        seen = set()
        for row in tbl0.rows:
            for cell in row.cells:
                if cell._tc in seen:
                    continue
                seen.add(cell._tc)
                txt = tc_full_text(cell._tc, _qn)
                m_ref = re.search(r'REF\s*:\s*(QSHE[-\w&]+)', txt, re.IGNORECASE)
                if m_ref and result["header"]["ref"] == "missing":
                    result["header"]["ref"] = m_ref.group(1)
                m_title = re.search(r'OPPORTUNITIES\s*\|?\s*([^\|]{20,})', txt)
                if m_title and result["header"]["title"] == "missing":
                    result["header"]["title"] = m_title.group(1).strip()
                m_date = re.search(r'E-ISSUE\s+DATE\s*:\s*([\d\-\/]+)', txt, re.IGNORECASE)
                if m_date and result["header"]["issue_date"] == "missing":
                    result["header"]["issue_date"] = m_date.group(1)
                if re.search(r'INSTRUMENTATION\s+DEPARTMENT', txt, re.IGNORECASE):
                    result["header"]["department"] = "Instrumentation Department"

    # ---- Parse main content (table 1+) ----
    for tbl in doc.tables[1:]:
        seen = set()
        for row in tbl.rows:
            for cell in row.cells:
                tc = cell._tc
                if tc in seen:
                    continue
                seen.add(tc)
                nested = tc.findall('.//' + _qn('w:tbl'))

                # Main content cell: contains "Activity :" in paragraphs
                cell_paras_text = tc_full_text(tc, _qn)
                if re.search(r'activity\s*:', cell_paras_text, re.IGNORECASE) and len(cell_paras_text) > 100:
                    _parse_main_content_cell(tc, _qn, result)

                # Risk assessment cell
                if re.search(r'risk\s+assessment', cell_paras_text, re.IGNORECASE) and re.search(r'risk\s+control\s+action', cell_paras_text, re.IGNORECASE):
                    _parse_risk_cell(tc, _qn, result)

    return result


def _parse_main_content_cell(tc_elem, qn, result: dict):
    """Parse the big merged main content cell."""
    # 1. Extract top-level paragraphs (not in nested tables)
    top_para_texts = []
    for p in tc_elem.findall(qn('w:p')):
        txt = ''.join(r.text for r in p.findall('.//' + qn('w:t')) if r.text).strip()
        if txt:
            top_para_texts.append(txt)
    top_text = '\n'.join(top_para_texts)

    # Activity
    m_act = re.search(r'Activity\s*:\s*(.*?)(?:\n|This is applicable)', top_text, re.IGNORECASE | re.DOTALL)
    if m_act:
        result["activity"] = m_act.group(1).strip()

    # Scope
    m_scope = re.search(r'This is applicable to\s*(.*?)(?:\n|$)', top_text, re.IGNORECASE)
    if m_scope:
        result["scope"] = m_scope.group(1).strip().rstrip('.')

    # Personnel
    m_per = re.search(r'Personnel at Risk.*?:\s*(.*?)(?:\n|$)', top_text, re.IGNORECASE)
    if m_per:
        result["personnel_at_risk"] = m_per.group(1).strip()

    # Legal requirements
    legal_started = False
    other_started = False
    for line in top_para_texts:
        if re.match(r'applicable\s+legal', line, re.IGNORECASE):
            legal_started = True
            other_started = False
            continue
        if re.match(r'other\s+requirements?', line, re.IGNORECASE):
            other_started = True
            legal_started = False
            continue
        if re.match(r'hazard\s*(including|$)', line, re.IGNORECASE):
            legal_started = other_started = False
        if legal_started and line.strip():
            result["legal_requirements"].append(line.strip())
        if other_started and line.strip():
            result["other_requirements"].append(line.strip())

    # 2. Parse nested tables
    nested_tables = tc_elem.findall('.//' + qn('w:tbl'))

    # Identify tables by their header row
    for ntbl in nested_tables:
        rows = parse_nested_table(ntbl, qn)
        if not rows:
            continue
        header_text = ' '.join(rows[0]).lower()

        if 'source' in header_text or 'situation' in header_text:
            # Hazard identification table
            if len(rows) >= 2:
                data_row = rows[1]
                # col0: sources separated by newlines/pipes; col1: injuries
                sources = [s.strip() for s in re.split(r'\n', data_row[0]) if s.strip()] if data_row else []
                injuries = [i.strip() for i in re.split(r'\n', data_row[1]) if i.strip()] if len(data_row) > 1 else []
                # Pair up
                max_len = max(len(sources), len(injuries), 1)
                for i in range(max_len):
                    result["hazard_identification"].append({
                        "hazard_no": str(i + 1),
                        "source_situation": sources[i] if i < len(sources) else "missing",
                        "ill_health_injury": injuries[i] if i < len(injuries) else "missing"
                    })

        elif '4.1' in header_text or 'number of incidents' in ' '.join(rows[0]).lower():
            # Incidents table
            for row in rows:
                row_text = ' '.join(row).lower()
                if '4.1' in row_text or 'with injury' in row_text:
                    # Try to extract values
                    m_wi = re.search(r'with injury\s*:\s*(\S*)', ' '.join(row), re.IGNORECASE)
                    m_wo = re.search(r'without injury\s*:\s*(\S*)', ' '.join(row), re.IGNORECASE)
                    m_tot = re.search(r'total\s*:\s*(\S*)', ' '.join(row), re.IGNORECASE)
                    if m_wi:
                        result["incidents_history"]["with_injury"] = m_wi.group(1) or "missing"
                    if m_wo:
                        result["incidents_history"]["without_injury"] = m_wo.group(1) or "missing"
                    if m_tot:
                        result["incidents_history"]["total"] = m_tot.group(1) or "missing"
                elif '4.2' in row_text or 'nature of injur' in row_text:
                    val = ' '.join(row).replace('4.2', '').replace('Nature of injuries', '').strip()
                    if val and val != '':
                        result["incidents_history"]["nature_of_injuries"] = val
                elif '4.3' in row_text or 'causes' in row_text:
                    val = ' '.join(row).replace('4.3', '').replace('Causes', '').strip()
                    if val and val != '---' and val != '----------------':
                        result["incidents_history"]["causes"] = val

        elif 'hazard 1' in ' '.join(rows[0]).lower() or ('hazard' in ' '.join(rows[0]).lower() and len(rows[0]) >= 2):
            # Existing controls table
            for row in rows:
                if not row:
                    continue
                hazard_id_text = row[0].strip()
                controls_text = row[1].strip() if len(row) > 1 else ''
                if re.match(r'for all', hazard_id_text, re.IGNORECASE) or re.match(r'for\s+the\s+above', hazard_id_text, re.IGNORECASE):
                    # Common control for all hazards
                    result["existing_controls"].append({
                        "applies_to": "all hazards",
                        "controls": [c.strip() for c in controls_text.split('\n') if c.strip()]
                    })
                elif hazard_id_text:
                    m = re.match(r'hazard\s+(\d+)', hazard_id_text, re.IGNORECASE)
                    hazard_no = m.group(1) if m else hazard_id_text
                    result["existing_controls"].append({
                        "hazard_no": hazard_no,
                        "controls": [c.strip() for c in controls_text.split('\n') if c.strip()]
                    })


def _parse_risk_cell(tc_elem, qn, result: dict):
    """Parse the risk assessment / risk rating cell."""
    # Top paragraphs
    top_texts = []
    for p in tc_elem.findall(qn('w:p')):
        txt = ''.join(r.text for r in p.findall('.//' + qn('w:t')) if r.text).strip()
        if txt:
            top_texts.append(txt)
    top_text = '\n'.join(top_texts)

    m_plan = re.search(r'Risk Control Action Plan\s*:(.*?)(?:OH&S|$)', top_text, re.IGNORECASE | re.DOTALL)
    if m_plan:
        result["risk_assessment"]["action_plan"] = m_plan.group(1).strip()

    m_ohs = re.search(r'OH&S\s+Opportunities\s*:(.*?)$', top_text, re.IGNORECASE | re.DOTALL)
    if m_ohs:
        result["risk_assessment"]["ohs_opportunities"] = m_ohs.group(1).strip()

    # Nested rating table
    for ntbl in tc_elem.findall('.//' + qn('w:tbl')):
        rows = parse_nested_table(ntbl, qn)
        if not rows:
            continue
        full_text = ' '.join(' '.join(r) for r in rows)
        if 'likelihood' in full_text.lower() or 'severity' in full_text.lower() or 'ral' in full_text.lower():
            # This is the risk rating table
            # Try to extract hazard numbers from header
            hazard_nums = []
            for row in rows:
                row_text = ' '.join(row)
                nums = re.findall(r'\((\d+)\)', row_text)
                if nums:
                    hazard_nums = nums
                    break

            # Initialize risk entries
            if hazard_nums and not result["risk_ratings"]:
                for n in hazard_nums:
                    result["risk_ratings"].append({"hazard_no": n, "likelihood": "missing", "severity": "missing", "risk_category": "missing", "ral": "missing"})

            # Parse rows
            for row in rows:
                row_text = ' '.join(row)
                cells = row
                if re.search(r'7\.1|likelihood', row_text, re.IGNORECASE):
                    for i, haz in enumerate(result["risk_ratings"]):
                        if i + 2 < len(cells):
                            haz["likelihood"] = cells[i + 2].strip()
                elif re.search(r'7\.2|severity', row_text, re.IGNORECASE):
                    for i, haz in enumerate(result["risk_ratings"]):
                        if i + 2 < len(cells):
                            haz["severity"] = cells[i + 2].strip()
                elif re.search(r'7\.3|risk\s+category', row_text, re.IGNORECASE):
                    for i, haz in enumerate(result["risk_ratings"]):
                        if i + 2 < len(cells):
                            haz["risk_category"] = cells[i + 2].strip()
                elif re.search(r'7\.4|ral', row_text, re.IGNORECASE):
                    for i, haz in enumerate(result["risk_ratings"]):
                        if i + 2 < len(cells):
                            haz["ral"] = cells[i + 2].strip()


def main():
    if len(sys.argv) < 3:
        print("Usage: python -I extract_hira_final.py <doc_path> <output_json>")
        sys.exit(1)
    doc_path = sys.argv[1]
    out_json = sys.argv[2]
    out_dir = os.path.dirname(out_json)
    os.makedirs(out_dir, exist_ok=True)

    base = os.path.splitext(os.path.basename(doc_path))[0]
    docx_path = os.path.join(os.path.abspath(out_dir), base + ".docx")
    if not os.path.exists(docx_path):
        print(f"Converting {doc_path} ...")
        docx_path = convert_doc_to_docx(doc_path, out_dir)
    print(f"Parsing: {docx_path}")

    data = parse_docx_rinl(docx_path)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved: {out_json}")
    print(f"  Ref: {data['header']['ref']}")
    print(f"  Title: {data['header']['title'][:80]}")
    print(f"  Activity: {str(data['activity'])[:100]}")
    print(f"  Hazards: {len(data['hazard_identification'])}")
    print(f"  Controls entries: {len(data['existing_controls'])}")
    print(f"  Legal reqs: {len(data['legal_requirements'])}")
    print(f"  Risk ratings: {len(data['risk_ratings'])}")
    print(f"  Deviations: {data['deviations']}")


if __name__ == "__main__":
    main()
