"""
HIRA ingestion script.
Usage: python -I extract_hira.py <doc_path> <output_json_path>

Converts .doc -> .docx via Word COM, then parses with python-docx.
Saves hira_extracted.json with header + sections.
"""
import sys
import os
import json
import re
import tempfile
import shutil

def convert_doc_to_docx(doc_path: str, out_dir: str) -> str:
    """Convert .doc to .docx using Word COM. Returns path to .docx."""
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
        # wdFormatXMLDocument = 12
        doc.SaveAs2(docx_path, FileFormat=12)
        doc.Close(False)
        word.Quit()
        return docx_path
    finally:
        pythoncom.CoUninitialize()


def cell_text(cell) -> str:
    return " | ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())


def table_to_rows(table) -> list:
    rows = []
    for row in table.rows:
        rows.append([cell_text(c) for c in row.cells])
    return rows


def parse_docx(docx_path: str) -> dict:
    """Parse .docx and return structured HIRA dict."""
    from docx import Document
    doc = Document(docx_path)

    result = {
        "source_file": os.path.basename(docx_path),
        "header": {},
        "sections": [],
        "deviations": [],
        "raw_tables": []
    }

    # Collect all content blocks (paragraphs and tables) in order
    from docx.oxml.ns import qn
    body = doc.element.body
    blocks = []
    for child in body:
        tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        if tag == 'p':
            # find matching paragraph object
            for p in doc.paragraphs:
                if p._element is child:
                    blocks.append(('para', p))
                    break
        elif tag == 'tbl':
            for t in doc.tables:
                if t._element is child:
                    blocks.append(('table', t))
                    break

    # First pass: gather all text to identify document sections
    all_text = []
    for kind, obj in blocks:
        if kind == 'para':
            all_text.append(('para', obj.text.strip(), obj.style.name if obj.style else ''))
        else:
            rows = table_to_rows(obj)
            all_text.append(('table', rows, ''))

    # Extract header info from first table(s) or top paragraphs
    header_found = False
    for i, (kind, content, style) in enumerate(all_text):
        if kind == 'table' and not header_found:
            rows = content
            # Flatten header table: look for key-value pairs
            for row in rows:
                for cell in row:
                    cell_lower = cell.lower()
                    if 'doc' in cell_lower and ('ref' in cell_lower or 'no' in cell_lower):
                        # next cell is likely the value
                        idx = row.index(cell)
                        if idx + 1 < len(row):
                            result["header"]["ref"] = row[idx + 1]
                    if 'title' in cell_lower or 'activity' in cell_lower:
                        idx = row.index(cell)
                        if idx + 1 < len(row):
                            result["header"]["title"] = row[idx + 1]
                    if 'dept' in cell_lower or 'department' in cell_lower:
                        idx = row.index(cell)
                        if idx + 1 < len(row):
                            result["header"]["department"] = row[idx + 1]
                    if 'issue' in cell_lower and 'date' in cell_lower:
                        idx = row.index(cell)
                        if idx + 1 < len(row):
                            result["header"]["issue_date"] = row[idx + 1]
                    if 'rev' in cell_lower and ('no' in cell_lower or 'num' in cell_lower):
                        idx = row.index(cell)
                        if idx + 1 < len(row):
                            result["header"]["revision"] = row[idx + 1]
            header_found = True

    # Section detection: standard HIRA sections 1.0 to 9.0+
    SECTION_RE = re.compile(r'^(\d+\.\d+)\s+(.*)', re.IGNORECASE)
    NUMBERED_RE = re.compile(r'^\s*(\d+)\s*\.\s+')

    current_section = None
    current_content = []
    hazard_tables = []

    def flush_section():
        if current_section is not None:
            result["sections"].append({
                "id": current_section["id"],
                "title": current_section["title"],
                "paragraphs": [t for t in current_content if isinstance(t, str)],
                "tables": [t for t in current_content if isinstance(t, list)]
            })

    # Known section headings for steel plant HIRAs
    KNOWN_SECTIONS = {
        "1": "1.0 Activity Description",
        "2": "2.0 Department / Location",
        "3": "3.0 Legislation and Standards",
        "4": "4.0 Hazard Identification",
        "5": "5.0 Existing Controls",
        "6": "6.0 Risk Assessment",
        "7": "7.0 Additional Controls",
        "8": "8.0 Incident History",
        "9": "9.0 Approval"
    }

    for kind, content, style in all_text:
        if kind == 'para':
            text = content
            m = SECTION_RE.match(text)
            if m:
                flush_section()
                current_content = []
                sec_num = m.group(1).split('.')[0]
                current_section = {"id": m.group(1), "title": text}
            elif text:
                current_content.append(text)
        else:
            # table
            current_content.append(content)

    flush_section()

    # If no sections found, log deviation and dump all tables
    if not result["sections"]:
        result["deviations"].append("No standard 9-section form detected; content dumped as raw_tables")
        for kind, content, style in all_text:
            if kind == 'table':
                result["raw_tables"].append(content)
            else:
                result["sections"].append({"id": "?", "title": content, "paragraphs": [content], "tables": []})

    # Store all tables for detailed parsing
    result["all_tables"] = []
    for kind, content, style in all_text:
        if kind == 'table':
            result["all_tables"].append(content)

    return result


def extract_hazard_table(hira_data: dict) -> list:
    """Extract hazard rows from the main risk table, aligning columns."""
    hazards = []
    # Look for tables with hazard-like headers
    for tbl in hira_data.get("all_tables", []):
        if not tbl:
            continue
        header_row = tbl[0] if tbl else []
        header_text = " ".join(str(c).lower() for c in header_row)
        if any(kw in header_text for kw in ["hazard", "risk", "control", "severity", "likelihood"]):
            for row in tbl[1:]:
                if any(c.strip() for c in row):
                    hazards.append(dict(zip(header_row, row)))
    return hazards


def main():
    if len(sys.argv) < 3:
        print("Usage: python -I extract_hira.py <doc_path> <output_json>")
        sys.exit(1)

    doc_path = sys.argv[1]
    out_json = sys.argv[2]
    out_dir = os.path.dirname(out_json)
    os.makedirs(out_dir, exist_ok=True)

    print(f"Converting {doc_path} to .docx ...")
    docx_path = convert_doc_to_docx(doc_path, out_dir)
    print(f"Saved .docx: {docx_path}")

    print("Parsing .docx ...")
    hira_data = parse_docx(docx_path)
    hira_data["docx_path"] = docx_path

    # Extract hazard table
    hira_data["hazard_rows"] = extract_hazard_table(hira_data)

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(hira_data, f, ensure_ascii=False, indent=2)

    print(f"Extracted JSON saved: {out_json}")
    print(f"  Sections: {len(hira_data['sections'])}")
    print(f"  Hazard rows: {len(hira_data['hazard_rows'])}")
    print(f"  Deviations: {hira_data['deviations']}")


if __name__ == "__main__":
    main()
