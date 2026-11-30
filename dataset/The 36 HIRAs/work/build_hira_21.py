# -*- coding: utf-8 -*-
"""Build output/hira_21 – panel instruments / PLC/DCS secondary instruments."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generic_pack import build_pack, mind, rows_basic, sn, standard_eqs
from pack_common import S, gloss, km_item, load_extract, topic

HIRA = "hira_21"
REF = "QSHE-H-C&I-G-21"


def spec():
    ex = load_extract(HIRA)
    act = ex["activity"]
    pers = ex["personnel_at_risk"]
    scope = ex.get("scope") or "all the zones of Plant"
    incidents = ex["incidents_history"]["verbatim"]
    # recovered hazards from docx
    h = [
        ("1", "Contact with live wires / equipment", "Shock, burns"),
        ("2", "Material handling", "Cuts, Crush injury, Sprains"),
        ("3", "Slip & Fall", "Sprain, Cut injury, Fracture"),
    ]
    c = {
        "1": [
            "Safety aspects including behavior aspects are discussed before the start of the work.",
            "Usage of properly insulated tools.",
        ],
        "2": [
            "Use of proper tools/ tackles for the required job.",
            "Use of proper PPEs.",
            "Safety training on material handling",
        ],
        "3": ["Housekeeping, Caution boards , Training on safe practice"],
    }
    legal = (
        "Handling of electric supply lines and apparatus (CEA Regulations clause 3, 19(1,2,3,5,6) ,28,37,41of chapter III)\n"
        "Safety Guidelines for Iron & Steel Industry (Electrical Safety SG-15)"
    )
    ratings = (
        "Hazard 1: likelihood=Unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4\n"
        "Hazard 2: likelihood=Very unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4\n"
        "Hazard 3: likelihood=Very unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4"
    )
    action = ex["risk_assessment"]["action_plan"]

    items = [
        km_item("K01", "Maintenance / Replacement of panel secondary instruments / PLC/DCS cards", "system", "in_hira",
                "Whole activity assessed.", "detail",
                ["PLC DCS card replacement panel instruments", "secondary instrument maintenance control panel"],
                found_in={"section": "1.0 Activity", "quote": act}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "PLC / DCS panels and modules", "equipment", "in_hira",
                "Named equipment containing cards/modules that may be live.", "detail",
                ["PLC DCS I/O module replacement hazards", "control panel live terminals"],
                found_in={"section": "1.0 Activity", "quote": "cards and modules of PLC/DCS"}, prereqs=["K05"]),
        km_item("K03", "secondary instruments in panels", "equipment", "in_hira",
                "Panel-mounted indicators/recorders/controllers being maintained.", "explain",
                ["panel mounted secondary instruments", "control room instrument maintenance"],
                found_in={"section": "1.0 Activity", "quote": "secondary instruments which are installed in panels"}),
        km_item("K04", "Contact with live wires / equipment", "hazard", "in_hira",
                "Hazard 1 – electrical shock and burns.", "detail",
                ["electrical shock live panel work", "insulated tools electrical maintenance"],
                found_in={"section": "5.0 Hazard 1", "quote": f"{h[0][1]} | {h[0][2]}"}, prereqs=["K05", "K10"]),
        km_item("K05", "electrical energy / live conductors", "concept", "prerequisite",
                "Needed to understand shock/burn mechanism.", "explain",
                ["live electrical conductor shock mechanism"], needed_by=["K04", "K02"]),
        km_item("K06", "Material handling", "hazard", "in_hira",
                "Hazard 2 recovered from source table (extract listed only hazard 1).", "detail",
                ["manual material handling cuts crush sprain"],
                found_in={"section": "5.0 Hazard 2 (from source nested table)", "quote": f"{h[1][1]} | {h[1][2]}"},
                prereqs=["K11"]),
        km_item("K07", "Slip & Fall", "hazard", "in_hira",
                "Hazard 3 recovered from source table.", "detail",
                ["slip trip fall panel room"],
                found_in={"section": "5.0 Hazard 3 (from source nested table)", "quote": f"{h[2][1]} | {h[2][2]}"}),
        km_item("K08", "properly insulated tools", "control", "in_hira",
                "Engineering/PPE-tool control for live work risk.", "explain",
                ["insulated hand tools electrical IEC"],
                found_in={"section": "6.0 hazard 1 control 2", "quote": c["1"][1]}),
        km_item("K09", "proper tools/tackles / PPE / material handling training", "control", "in_hira",
                "Controls for hazard 2 material handling.", "explain",
                ["material handling tools tackles training"],
                found_in={"section": "6.0 hazard 2", "quote": "; ".join(c["2"])}),
        km_item("K10", "CEA Regulations / SG-15 Electrical Safety", "standard", "in_hira",
                "Cited electrical legal/other requirements.", "detail",
                ["CEA safety electric supply regulations", "SG-15 electrical safety steel"],
                found_in={"section": "7.0 Legal (from risk verbatim)", "quote": legal[:120]}),
        km_item("K11", "material handling tools and tackles", "equipment", "prerequisite",
                "Needed for hazard 2 controls.", "explain",
                ["lifting tackle hand tools instrument modules"], needed_by=["K06", "K09"], stop="one_sentence_explainable"),
        km_item("K12", "Housekeeping, Caution boards, Training on safe practice", "control", "in_hira",
                "Controls for slip/fall hazard 3.", "explain",
                ["housekeeping caution board slip prevention"],
                found_in={"section": "6.0 hazard 3", "quote": c["3"][0]}),
        km_item("K13", "Pre-job safety discussion", "control", "in_hira",
                "Administrative control before work.", "explain",
                ["toolbox talk electrical panel work"],
                found_in={"section": "6.0 hazard 1 control 1", "quote": c["1"][0]}),
        km_item("K14", "PPE", "concept", "prerequisite",
                "Referenced in hazard 2 controls.", "define",
                ["personal protective equipment"], needed_by=["K09"]),
        km_item("K15", "HIRA risk rating labels", "method", "in_hira",
                "Stored ratings must be reported not changed.", "explain",
                ["HIRA RAL likelihood severity"],
                found_in={"section": "9.0 Risk ratings", "quote": ratings.split(chr(10))[0]}),
        km_item("K16", "Instrumentation Department", "concept", "in_hira",
                "Owning department.", "explain",
                ["C&I instrumentation department"],
                found_in={"section": "header", "quote": "Instrumentation Department"}),
        km_item("K17", "Officers, Chargemen, Technicians, Khalasis", "role", "in_hira",
                "Roles at risk.", "define",
                ["chargeman technician khalasi"],
                found_in={"section": "3.0", "quote": pers}),
        km_item("K18", "Contract workmen", "role", "in_hira",
                "Contract workers at risk.", "define",
                ["contract workmen"],
                found_in={"section": "3.0", "quote": pers}),
        km_item("K19", "HIRA", "acronym", "prerequisite",
                "Document type.", "define",
                ["hazard identification risk assessment"], needed_by=["K01"], stop="one_sentence_explainable"),
        km_item("K20", "integrated steel plant zones", "system", "in_hira",
                "Scope says all zones of plant.", "explain",
                ["integrated steel plant zones"],
                found_in={"section": "2.0 Scope", "quote": scope}),
    ]

    topic_docs = [
        topic("K01", "Maintenance/replacement of panel instruments and PLC/DCS modules", "system",
              "Work inside control/instrument panels to maintain or replace secondary instruments and PLC/DCS cards.",
              "Keeps control and indication systems functioning.",
              "Control rooms, MCC/instrument panels across plant zones.",
              [S["osha_electrical"], S["steel_process"]], "high",
              how="Modules and panel instruments are diagnosed, isolated where required, removed/replaced, and recommissioned.",
              failure=["Wrong card insertion", "energised terminal contact", "dropped module"],
              hazards=["Shock/burns from live parts", "cuts/crush from handling", "slips in panel areas"],
              safeguards=["Pre-job briefing", "insulated tools", "proper tackles/PPE", "housekeeping (typical)"],
              why_humans="Cards and instruments fail, need firmware/hardware swaps and terminal checks.",
              plant_to_confirm=["Isolation/LOTO procedure", "panel lists"]),
        topic("K02", "PLC/DCS panels and modules", "equipment",
              "Programmable logic controller or distributed control system cabinets holding I/O and CPU modules.",
              "Run automated control and interlocking for plant equipment.",
              "Control rooms and local equipment rooms.",
              [S["osha_electrical"], S["steel_process"]], "high",
              how="Field signals terminate on I/O cards; processors execute control logic; modules are hot-swappable only if design allows—assume de-energise unless plant proves otherwise.",
              failure=["card fault", "backplane power issues"],
              hazards=["Live backplane/terminals cause shock/arc burns"],
              safeguards=["De-energise/isolate when required", "insulated tools", "trained persons"],
              why_humans="Faulty modules must be replaced and terminals tightened."),
        topic("K03", "secondary instruments in panels", "equipment",
              "Panel-mounted indicators, recorders, controllers and similar secondary instruments.",
              "Display or control process variables for operators.",
              "Instrument panels and control desks.",
              [S["steel_process"]], "medium",
              how="Receive transmitted signals and display/control setpoints.",
              hazards=["Contact with energised wiring behind panels"]),
        topic("K04", "Contact with live wires / equipment", "hazard",
              "Touching energised conductors or equipment parts leading to electric shock or burns.",
              "Primary electrical hazard for panel instrument work.",
              "Inside panels and at terminals.",
              [S["osha_electrical"], S["cea_regs"]], "high",
              hazards=["Shock, electrocution pathway, thermal burns from arcing"],
              safeguards=["Isolation", "insulated tools", "test-before-touch (typical)"]),
        topic("K05", "electrical energy / live conductors", "concept",
              "Electric potential that can drive current through the body if contacted.",
              "Explains why panel work needs isolation and insulated tools.",
              "Any energised circuit in panels.",
              [S["osha_electrical"]], "high"),
        topic("K06", "Material handling", "hazard",
              "Moving instruments, cards, tools or panels by hand or with tackles leading to cuts, crush or sprains.",
              "Second hazard in source table.",
              "During remove/install of modules and instruments.",
              [S["material_handling"]], "high",
              hazards=["Cuts, crush injury, sprains from dropped or awkward loads"],
              safeguards=["Proper tools/tackles", "PPE", "training"]),
        topic("K07", "Slip & Fall", "hazard",
              "Loss of footing causing sprain, cut or fracture.",
              "Third hazard in source table for panel areas.",
              "Floors around panels and cable trenches.",
              [S["sec32"], S["osha_fall"]], "high",
              hazards=["Sprain, cut injury, fracture"],
              safeguards=["Housekeeping", "caution boards", "training"]),
        topic("K08", "properly insulated tools", "control",
              "Hand tools with insulation rated for electrical work to reduce shock if accidental contact occurs.",
              "Reduces shock severity during terminal work.",
              "Used by the technician at the panel.",
              [S["osha_electrical"], S["cea_regs"]], "high"),
        topic("K09", "tools/tackles, PPE and material-handling training", "control",
              "Correct handling equipment, PPE and training to prevent handling injuries.",
              "Addresses hazard 2.",
              "At the job site.",
              [S["material_handling"], S["steel_sg"]], "medium"),
        topic("K10", "CEA Regulations and SG-15 Electrical Safety", "standard",
              "Indian CEA safety-of-electric-supply style duties and Ministry of Steel SG-15 electrical safety guideline.",
              "Legal/other requirements cited for this HIRA.",
              "Electrical work in factories/steel plants.",
              [S["cea_regs"], S["steel_sg"]], "high",
              standard_extras={
                  "issuer": "CEA / Ministry of Steel",
                  "version_or_date": "as cited in HIRA (clause list 3,19,28,37,41 chapter III) / SG-15",
                  "applies_to": "Handling of electric supply lines and apparatus; steel plant electrical work",
                  "clause_summary": "HIRA cites CEA regulation clauses for handling electric supply lines/apparatus and SG-15 for electrical safety practice.",
                  "link": S["cea_regs"]["url"],
              }),
        topic("K11", "material handling tools and tackles", "equipment",
              "Hand tools, carriers or light lifting tackles used to move instruments and modules.",
              "Reduce strain and drop injuries.",
              "Brought to the panel job.",
              [S["material_handling"]], "medium"),
        topic("K12", "Housekeeping, caution boards, safe-practice training", "control",
              "Keep floors clear, warn of hazards, and train people on safe behaviour.",
              "Addresses slip/fall hazard 3.",
              "Panel rooms and approaches.",
              [S["sec32"]], "medium"),
        topic("K13", "Pre-job safety discussion", "control",
              "Briefing on hazards and behaviours before starting.",
              "Administrative control for hazard 1.",
              "Before opening panels.",
              [S["steel_process"]], "medium"),
        topic("K15", "HIRA risk rating labels", "method",
              "Stored likelihood/severity/category/RAL labels for each hazard.",
              "Communicate acceptance without agent re-rating (R7).",
              "Risk ratings section.",
              [S["steel_sg"]], "medium",
              method_extras={
                  "steps": ["Read labels as written", "Do not recompute"],
                  "scales": "Plant definitions belong in Part B",
                  "how_results_read": "All three hazards recorded as very low risk / RAL-4 and accepted if controls maintained.",
              }),
        topic("K16", "Instrumentation Department", "concept",
              "C&I function owning panel/PLC instrument maintenance.",
              "Identifies who the HIRA applies to organisationally.",
              "Across plant control facilities.",
              [S["steel_process"]], "medium"),
        topic("K20", "integrated steel plant zones", "system",
              "All production and utility zones of an integrated steelworks.",
              "Scope claims applicability across the plant.",
              "Entire plant.",
              [S["steel_process"]], "medium"),
    ]
    glossary = [
        gloss("K14", "PPE", "Personal protective equipment worn to reduce injury severity.", S["steel_sg"], expansion="Personal Protective Equipment"),
        gloss("K17", "Officers, Chargemen, Technicians, Khalasis", "Supervisory and trade roles named as at risk.", S["steel_process"]),
        gloss("K18", "Contract workmen", "Contractor-engaged workers on site.", S["steel_process"]),
        gloss("K19", "HIRA", "Hazard Identification and Risk Assessment.", S["steel_sg"], expansion="Hazard Identification and Risk Assessment"),
    ]

    hazard_sections = [
        sn(f"5.0 Hazard identification, Hazard {n}", f"Hazard {n}: {src} | Injury/ill-health: {inj}",
           plain, topics, ["Further site-specific injury scenarios"])
        for (n, src, inj), plain, topics in [
            (h[0], "Touching live wires/equipment can cause electric shock and burns.", ["K04.one_line", "K05.one_line", "K02.hazards_to_people"]),
            (h[1], "Handling modules/instruments/tools can cause cuts, crush injuries or sprains.", ["K06.one_line", "K06.hazards_to_people"]),
            (h[2], "Slips or falls in the work area can cause sprain, cut or fracture.", ["K07.one_line", "K07.hazards_to_people"]),
        ]
    ]
    control_sections = []
    for hn, texts in c.items():
        for i, t in enumerate(texts, 1):
            kid = {"1": ["K13.one_line", "K08.one_line"], "2": ["K09.one_line", "K14.definition"], "3": ["K12.one_line"]}[hn]
            control_sections.append(
                sn(f"6.0 Existing controls, hazard {hn}, item {i}", t, t, kid[:2] if i == 1 else kid[-1:], ["Verification method / owner"])
            )

    return {
        "hira_id": HIRA,
        "ref": REF,
        "deviation": "Extract hazard_identification listed only hazard 1; hazards 2–3 recovered from source docx nested table. Legal text recovered from risk verbatim (extract legal list empty).",
        "items": items,
        "topic_docs": topic_docs,
        "glossary": glossary,
        "overview_section": sn(
            "Overview",
            f"{REF} | panel/PLC/DCS secondary instrument maintenance | {act}",
            "HIRA for maintaining/replacing panel secondary instruments and PLC/DCS cards/modules across plant zones, with electrical, material-handling and slip/fall hazards.",
            ["K01.one_line", "K02.one_line", "K04.one_line", "K19.definition"],
            ["Approver/revision status", "Panel tag list"],
            ["[inference from K02.how_it_works, K04.hazards_to_people] Opening panels can expose live terminals unless isolated."],
        ),
        "activity_section": sn("1.0 Activity", act, "People maintain or replace panel instruments and PLC/DCS cards/modules.",
                               ["K01.how_it_works", "K02.one_line", "K03.one_line"], ["Restore-to-service steps"]),
        "scope_section": sn("2.0 Scope / applicability", scope, "Applies in all plant zones.",
                            ["K20.one_line"], ["Zone exclusions if any"]),
        "personnel_section": sn("3.0 Personnel at risk", pers, "Officers, chargemen, technicians, khalasis and contract workmen are at risk.",
                                ["K17.definition", "K18.definition"], ["Headcounts"]),
        "incidents_section": sn("4.0 Incident history", incidents, "Incident fields blank in extract (Total '4.2' is parse noise).",
                                ["K15.one_line"], ["Blank means zero or not recorded"],
                                ["[inference from K15.method_extras] Blank history cannot validate Unlikely/Very unlikely labels."]),
        "hazard_sections": hazard_sections,
        "control_sections": control_sections,
        "legal_section": sn("7.0 Legal / other requirements", legal,
                            "Cites CEA regulation clauses for electric supply lines/apparatus and MoS SG-15 electrical safety.",
                            ["K10.one_line", "K10.standard_extras"], ["Controlled copy locations"]),
        "risk_section": sn("8.0 Risk assessment", action,
                           "Hazards 1–3 are considered acceptable if existing controls are maintained; OH&S opportunities listed per hazard.",
                           ["K15.method_extras"], ["Who accepted and when"]),
        "ratings_section": sn("9.0 Risk ratings", ratings,
                              "Stored ratings show all hazards very low risk / RAL-4 with Unlikely or Very unlikely likelihood and Slight harm. Do not re-rate (R7).",
                              ["K15.one_line", "K15.method_extras"], ["Scale definitions"]),
        "overall_section": sn(
            "Overall analysis",
            "Synthesis of panel/PLC/DCS maintenance HIRA.",
            "Electrical contact is the lead hazard with insulated tools and briefing; handling and slip/fall have matching controls; residual risk recorded as very low/RAL-4 and accepted.",
            ["K01.one_line", "K04.one_line", "K06.one_line", "K07.one_line", "K15.method_extras"],
            ["LOTO detail", "PPE matrix"],
            ["[inference from K04.hazards_to_people, K08.one_line] Insulated tools reduce but do not replace isolation where required."],
        ),
        "cross_checks": [
            {"claim": "Hazard 1 controls address shock/burns", "check": "K04 vs K08/K13", "result": "consistent"},
            {"claim": "Hazard 2 controls address material handling injuries", "check": "K06 vs K09", "result": "consistent"},
            {"claim": "Hazard 3 controls address slip/fall", "check": "K07 vs K12", "result": "consistent"},
            {"claim": "Extract missed hazards 2–3 text", "check": "JSON vs docx nested table", "result": "questionable"},
        ],
        "employee_questions": standard_eqs("panel/PLC/DCS instrument maintenance"),
        "mindmap": mind(REF),
        "partb_rows": rows_basic(),
        "partb_hints": {
            "identity.doc_ref": "HIRA header.ref",
            "controls": "HIRA 6.0",
            "legal_copies": "CEA regs / SG-15",
            "site.zones": "all zones of plant",
            "job.steps_in_order": "1.0 + electrical isolation practice",
            "people.roles_at_risk": "3.0",
        },
    }


if __name__ == "__main__":
    raise SystemExit(build_pack(spec()))
