"""
Improved HIRA extractor for RINL-VSP format.
These HIRAs pack content into merged cells in large tables.

Usage: python -I extract_hira2.py <doc_path> <output_json_path>
"""
import sys
import os
import json
import re

def convert_doc_to_docx(doc_path: str, out_dir: str) -> str:
    import win32com.client
    import pythoncom
    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = False
        abs_doc = os.path.abspath(doc_path)
        doc = word.Documents.Open(abs_doc)
        base = os.path.splitext(os.path.basename(doc_path))[0]
        docx_path = os.path.join(os.path.abspath(out_dir), base + ".docx")
        doc.SaveAs2(docx_path, FileFormat=12)
        doc.Close(False)
        word.Quit()
        return docx_path
    finally:
        pythoncom.CoUninitialize()


def get_unique_cell_texts(table) -> list:
    """Get unique cell texts by tracking which cells are merged (same _tc element)."""
    seen = set()
    unique = []
    for row in table.rows:
        for cell in row.cells:
            cell_id = id(cell._tc)
            if cell_id not in seen:
                seen.add(cell_id)
                # Get full text with paragraphs preserved
                paras = [p.text for p in cell.paragraphs]
                text = "\n".join(p for p in paras if p.strip())
                if text.strip():
                    unique.append(text.strip())
    return unique


def parse_hira_cell_content(big_text: str) -> dict:
    """
    Parse the big merged cell text into HIRA sections.
    RINL-VSP HIRAs embed all sections in a single large cell.
    Sections are separated by labels like 'Activity :', 'Hazard :', etc.
    """
    result = {
        "activity": "",
        "personnel_at_risk": "",
        "incidents_history": "",
        "existing_controls": [],
        "legal_requirements": [],
        "other_requirements": [],
        "hazards": []
    }

    # Split into lines for analysis
    lines = [l.strip() for l in big_text.split("\n") if l.strip()]

    # State machine parsing
    current_key = None
    current_hazard = None
    buffer = []

    def flush_buffer(key, buf):
        text = " ".join(buf).strip()
        if key == "activity":
            result["activity"] = text
        elif key == "personnel_at_risk":
            result["personnel_at_risk"] = text
        elif key == "incidents_history":
            result["incidents_history"] = text
        elif key == "existing_controls":
            if text:
                result["existing_controls"].append(text)
        elif key == "legal_requirements":
            if text:
                result["legal_requirements"].append(text)
        elif key == "other_requirements":
            if text:
                result["other_requirements"].append(text)

    for line in lines:
        line_lower = line.lower()

        # Detect section headers
        if re.match(r'activity\s*:', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "activity"
            buffer = [re.sub(r'^activity\s*:\s*', '', line, flags=re.IGNORECASE)]

        elif re.match(r'personnel\s+at\s+risk\s*:', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "personnel_at_risk"
            buffer = [re.sub(r'^personnel\s+at\s+risk\s*:\s*', '', line, flags=re.IGNORECASE)]

        elif re.match(r'incidents?\s+history\s*:', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "incidents_history"
            buffer = [re.sub(r'^incidents?\s+history\s*:\s*', '', line, flags=re.IGNORECASE)]

        elif re.match(r'existing\s+controls?\s*:', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "existing_controls"
            buffer = []

        elif re.match(r'applicable\s+legal', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "legal_requirements"
            buffer = []

        elif re.match(r'other\s+requirements?\s*:', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "other_requirements"
            buffer = []

        elif re.match(r'hazard\s*(including|:', line, re.IGNORECASE) or re.match(r'^hazard\s*$', line, re.IGNORECASE):
            flush_buffer(current_key, buffer)
            current_key = "hazard_header"
            buffer = []

        else:
            # Look for individual hazard entries (numbered or labeled)
            hazard_match = re.match(r'^(hazard\s+\d+|sl\.?\s*no\.?\s*\d+)\s*[:\-]?\s*(.*)', line, re.IGNORECASE)
            if hazard_match:
                # This line is a hazard entry
                if current_hazard:
                    result["hazards"].append(current_hazard)
                current_hazard = {
                    "hazard_no": hazard_match.group(1),
                    "description": hazard_match.group(2),
                    "controls": [],
                    "risk_rating": ""
                }
            elif current_key:
                buffer.append(line)

    # Flush remaining buffer
    flush_buffer(current_key, buffer)
    if current_hazard:
        result["hazards"].append(current_hazard)

    return result


def extract_hazard_table_structured(table) -> dict:
    """
    Extract hazard information from a structured hazard table.
    Looks for tables with columns: Sl.No, Hazard, Controls, Severity, Likelihood, Risk
    """
    unique = get_unique_cell_texts(table)
    rows_data = []

    # Get table as rows with unique cells
    seen = set()
    rows = []
    for row in table.rows:
        row_cells = []
        for cell in row.cells:
            cell_id = id(cell._tc)
            if cell_id not in seen:
                seen.add(cell_id)
                paras = [p.text for p in cell.paragraphs]
                text = "\n".join(p for p in paras if p.strip())
                row_cells.append(text.strip())
        if row_cells:
            rows.append(row_cells)

    return rows


def parse_docx_smart(docx_path: str) -> dict:
    """Smart parser for RINL-VSP HIRA format."""
    from docx import Document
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
        "sections": {
            "activity": "missing",
            "personnel_at_risk": "missing",
            "incidents_history": "missing",
            "existing_controls": [],
            "legal_requirements": [],
            "other_requirements": [],
            "hazards": []
        },
        "risk_assessment": "",
        "risk_control_action_plan": "",
        "deviations": [],
        "table_count": len(doc.tables)
    }

    all_tables_structured = []
    for tbl in doc.tables:
        rows = extract_hazard_table_structured(tbl)
        all_tables_structured.append(rows)

    # Table 0 is typically the header / revision table (page 1)
    if all_tables_structured:
        tbl0 = all_tables_structured[0]
        for row in tbl0:
            row_text = " ".join(row)
            m_ref = re.search(r'REF\s*:\s*(QSHE-\S+)', row_text, re.IGNORECASE)
            if m_ref:
                result["header"]["ref"] = m_ref.group(1)
            m_title = re.search(r'HAZARD.*?OPPORTUNITIES\s*\|\s*(.*?)(?=\s*E-ISSUE|\s*REV\.|$)', row_text, re.IGNORECASE | re.DOTALL)
            if m_title:
                result["header"]["title"] = m_title.group(1).strip()
            m_date = re.search(r'E-ISSUE\s+DATE\s*:\s*([\d\-\/]+)', row_text, re.IGNORECASE)
            if m_date:
                result["header"]["issue_date"] = m_date.group(1)
            # Department
            m_dept = re.search(r'INSTRUMENTATION\s+DEPARTMENT', row_text, re.IGNORECASE)
            if m_dept:
                result["header"]["department"] = "Instrumentation Department"
            # Check for revision rows
            if re.search(r'sl\.?\s*no', row_text, re.IGNORECASE) and re.search(r'revision', row_text, re.IGNORECASE):
                result["header"]["revision_rows"].append(row)

    # Main content is in the large merged cell across tables
    all_unique = []
    for tbl in doc.tables:
        texts = get_unique_cell_texts(tbl)
        all_unique.extend(texts)

    # Find the big activity/content cell
    content_cell = ""
    for text in all_unique:
        if re.search(r'activity\s*:', text, re.IGNORECASE) and len(text) > 200:
            content_cell = text
            break

    if content_cell:
        parsed = parse_hira_cell_content(content_cell)
        result["sections"].update(parsed)
    else:
        result["deviations"].append("Could not find main content cell with Activity section")

    # Find risk assessment cell
    for text in all_unique:
        if re.search(r'risk\s+assessment\s*:', text, re.IGNORECASE) and re.search(r'risk\s+control', text, re.IGNORECASE):
            result["risk_assessment"] = text
            break

    # Try to find structured hazard table (if any table has risk/severity columns)
    for tbl in doc.tables:
        rows = extract_hazard_table_structured(tbl)
        if not rows:
            continue
        # Check if header row contains hazard/risk related columns
        header_text = " ".join(rows[0]) if rows else ""
        if any(kw in header_text.lower() for kw in ["sl. no", "hazard", "severity", "likelihood", "risk"]):
            # This is likely the hazard table
            result["hazard_table_rows"] = rows
            # Extract hazard entries
            hazards_found = []
            header = rows[0] if rows else []
            for data_row in rows[1:]:
                if len(data_row) >= 2 and data_row[0].strip():
                    hazard = {}
                    for i, h in enumerate(header):
                        if i < len(data_row):
                            hazard[h] = data_row[i]
                    hazards_found.append(hazard)
            if hazards_found:
                result["sections"]["hazards"] = hazards_found

    # Store raw table data for reference
    result["raw_tables"] = all_tables_structured

    return result


def main():
    if len(sys.argv) < 3:
        print("Usage: python -I extract_hira2.py <doc_path> <output_json>")
        sys.exit(1)

    doc_path = sys.argv[1]
    out_json = sys.argv[2]
    out_dir = os.path.dirname(out_json)
    os.makedirs(out_dir, exist_ok=True)

    # Check if .docx already exists (from previous run)
    base = os.path.splitext(os.path.basename(doc_path))[0]
    docx_path = os.path.join(os.path.abspath(out_dir), base + ".docx")
    if not os.path.exists(docx_path):
        print(f"Converting {doc_path} to .docx ...")
        docx_path = convert_doc_to_docx(doc_path, out_dir)
    print(f"Using .docx: {docx_path}")

    print("Parsing .docx (smart mode) ...")
    hira_data = parse_docx_smart(docx_path)
    hira_data["docx_path"] = docx_path

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(hira_data, f, ensure_ascii=False, indent=2)

    print(f"Extracted JSON saved: {out_json}")
    print(f"  Doc ref: {hira_data['header']['ref']}")
    print(f"  Title: {hira_data['header']['title'][:80]}")
    print(f"  Department: {hira_data['header']['department']}")
    print(f"  Issue date: {hira_data['header']['issue_date']}")
    print(f"  Activity: {str(hira_data['sections']['activity'])[:120]}")
    print(f"  Legal reqs: {len(hira_data['sections']['legal_requirements'])}")
    print(f"  Existing controls: {len(hira_data['sections']['existing_controls'])}")
    print(f"  Deviations: {hira_data['deviations']}")


if __name__ == "__main__":
    main()
