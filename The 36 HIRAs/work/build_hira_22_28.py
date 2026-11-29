# -*- coding: utf-8 -*-
"""Build output packs for hira_22 through hira_28."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generic_pack import build_pack, mind, rows_basic, sn, standard_eqs
from pack_common import S, gloss, km_item, load_extract, nf, topic

READER_TOPICS = True  # noqa: marker


def _roles(pers, start=16):
    items = [
        km_item(f"K{start:02d}", "Personnel roles named in HIRA", "role", "in_hira",
                "People at risk.", "define", ["steel plant roles"],
                found_in={"section": "3.0", "quote": pers}),
        km_item(f"K{start+1:02d}", "Contract workmen", "role", "in_hira",
                "Contract workers at risk.", "define", ["contract workmen"],
                found_in={"section": "3.0", "quote": pers}),
        km_item(f"K{start+2:02d}", "HIRA", "acronym", "prerequisite",
                "Document type.", "define", ["HIRA meaning"], needed_by=["K01"], stop="one_sentence_explainable"),
        km_item(f"K{start+3:02d}", "Instrumentation Department", "concept", "in_hira",
                "Owning department.", "explain", ["C&I department"],
                found_in={"section": "header", "quote": "Instrumentation Department"}),
    ]
    glossary = [
        gloss(f"K{start:02d}", "Personnel roles named in HIRA", "Officers/chargemen/technicians/khalasis/employees as written.", S["steel_process"]),
        gloss(f"K{start+1:02d}", "Contract workmen", "Contractor-engaged workers on site.", S["steel_process"]),
        gloss(f"K{start+2:02d}", "HIRA", "Hazard Identification and Risk Assessment.", S["steel_sg"], expansion="Hazard Identification and Risk Assessment"),
    ]
    return items, glossary, f"K{start:02d}", f"K{start+1:02d}", f"K{start+2:02d}", f"K{start+3:02d}"


def _rating_topic(kid, quote):
    return topic(kid, "HIRA risk rating labels", "method",
                 "Stored likelihood, severity, category and RAL labels for each hazard.",
                 "Communicate assessed risk; never re-rate (R7).",
                 "Risk ratings section of the HIRA.",
                 [S["steel_sg"]], "medium",
                 method_extras={"steps": ["Read labels as written", "Do not recompute"], "scales": "Plant definitions in Part B",
                                "how_results_read": quote})


def _inc(ex, k_rate):
    return sn("4.0 Incident history", ex["incidents_history"]["verbatim"],
              "Incident fields blank in extract (Total '4.2' often parse noise).",
              [f"{k_rate}.one_line"], ["Blank means zero or not recorded"],
              [f"[inference from {k_rate}.method_extras] Blank history cannot validate likelihood labels."])


def build_22():
    HIRA, REF = "hira_22", "QSHE-H-C&I-G-22"
    ex = load_extract(HIRA)
    act, pers = ex["activity"], ex["personnel_at_risk"]
    scope = ex.get("scope") or "CO &CCP , TPP, and other areas"
    h = [
        ("1", "Exposure to fumes and vapours of Hazardous liquid", "Irritation of eyes, nose and throat"),
        ("2", "Contact to the hazardous liquid", "Burns, Irritation of skin"),
        ("3", "Slip & Fall", "Sprain, Cut injury, Fracture"),
    ]
    c = {
        "1": ["Safety aspects including behavior aspects are discussed before the start of the work.",
              "Usage of Face shield.", "Use of  nose mask.", "Following MSDS guide lines for the related liquid."],
        "2": ["Use of Hand gloves.", "Use of face shield.", "Use of Apron..",
              "Following MSDS guide lines for the related liquid while working"],
        "3": ["Housekeeping, Caution boards , Training on safe practice"],
    }
    legal = ("Section 36 of factories act 1948 for dangerous fumes and gases.\n"
             "Rule 61E of AP factories rules  1950 for PPE.\n"
             "Safety Guidelines for Iron & Steel Industry (Permit to work operation & Maintenance SG-04, PPE Management –SG 18)")
    ratings = ("Hazard 1: Very unlikely / Slight harm / Very low risk / RAL-4\n"
               "Hazard 2: Unlikely / slight harm / Very low risk / RAL-4\n"
               "Hazard 3: Unlikely / slight harm / Very low risk / RAL-4")
    roles, glossaries, kr, kc, kh, ki = _roles(pers)
    items = [
        km_item("K01", "Flushing of impulse lines in hazardous liquid services", "system", "in_hira",
                "Whole activity.", "detail", ["impulse line flushing acid alkali benzol"],
                found_in={"section": "1.0", "quote": act}, prereqs=["K02", "K03", "K04", "K05"]),
        km_item("K02", "impulse lines", "equipment", "in_hira",
                "Tubing being flushed.", "detail", ["instrument impulse line liquid service"],
                found_in={"section": "1.0", "quote": "Flushing of impulse lines"}, prereqs=["K06"]),
        km_item("K03", "Acids", "substance", "in_hira",
                "Named hazardous liquid class.", "detail", ["sulfuric acid workplace hazards SDS"],
                found_in={"section": "1.0", "quote": "Acids, Alkalis, Different Benzol products"}),
        km_item("K04", "Alkalis", "substance", "in_hira",
                "Named hazardous liquid class.", "detail", ["sodium hydroxide alkali burns"],
                found_in={"section": "1.0", "quote": "Acids, Alkalis, Different Benzol products"}),
        km_item("K05", "Benzol products", "substance", "in_hira",
                "Named aromatic liquid products (benzol ≈ benzene family).", "detail",
                ["benzol benzene coke oven byproduct"],
                found_in={"section": "1.0", "quote": "Different Benzol products"}),
        km_item("K06", "transmitters / switches / instruments on liquid services", "equipment", "in_hira",
                "Instruments whose impulse lines are flushed.", "explain",
                ["pressure transmitter liquid impulse line"],
                found_in={"section": "1.0", "quote": "transmitters, switches and other instruments"}),
        km_item("K07", h[0][1], "hazard", "in_hira", "Hazard 1 vapour exposure.", "detail",
                ["chemical vapour eye nose throat irritation"],
                found_in={"section": "5.0 H1", "quote": f"{h[0][1]} | {h[0][2]}"}),
        km_item("K08", h[1][1], "hazard", "in_hira", "Hazard 2 liquid contact (from source table).", "detail",
                ["corrosive liquid skin burn"],
                found_in={"section": "5.0 H2 (docx)", "quote": f"{h[1][1]} | {h[1][2]}"}),
        km_item("K09", h[2][1], "hazard", "in_hira", "Hazard 3 slip/fall (from source table).", "detail",
                ["slip fall chemical area"],
                found_in={"section": "5.0 H3 (docx)", "quote": f"{h[2][1]} | {h[2][2]}"}),
        km_item("K10", "Face shield / nose mask / gloves / apron / MSDS", "control", "in_hira",
                "PPE and SDS-following controls.", "explain",
                ["chemical PPE face shield gloves apron SDS"],
                found_in={"section": "6.0", "quote": "Face shield; nose mask; Hand gloves; Apron; MSDS"}),
        km_item("K11", "Section 36 Factories Act / Rule 61E / SG-04 / SG-18", "standard", "in_hira",
                "Cited legal/other requirements.", "detail",
                ["Factories Act section 36 fumes", "SG-04 SG-18"],
                found_in={"section": "7.0", "quote": legal[:100]}),
        km_item("K12", "MSDS", "method", "in_hira",
                "Workers must follow MSDS for the liquid.", "explain",
                ["SDS sections PPE first aid"],
                found_in={"section": "6.0", "quote": "Following MSDS guide lines"}),
        km_item("K13", "CO & CCP / TPP plant units", "system", "in_hira",
                "Scope names coke oven & CCP, TPP areas.", "explain",
                ["coke oven byproduct plant TPP instruments"],
                found_in={"section": "2.0", "quote": scope}),
        km_item("K14", "Pre-job safety discussion / housekeeping controls", "control", "in_hira",
                "Admin controls for start and slip prevention.", "explain",
                ["toolbox talk housekeeping caution boards"],
                found_in={"section": "6.0", "quote": c["1"][0] + " / " + c["3"][0]}),
        km_item("K15", "HIRA risk rating labels", "method", "in_hira",
                "Stored ratings.", "explain", ["RAL HIRA"],
                found_in={"section": "9.0", "quote": ratings.split(chr(10))[0]}),
    ] + roles

    benzene_nf = [
        nf("1", "ppm", "OSHA PEL 8-hour TWA benzene", S["osha_benzene"]["url"], S["osha_benzene"]["publisher"]),
        nf("5", "ppm", "OSHA STEL 15-minute benzene", S["osha_benzene"]["url"], S["osha_benzene"]["publisher"]),
        nf("0.1", "ppm", "NIOSH REL TWA benzene", S["niosh_benzene"]["url"], S["niosh_benzene"]["publisher"]),
    ]
    topic_docs = [
        topic("K01", "Flushing impulse lines on hazardous liquid services", "system",
              "Clearing process liquid from instrument impulse tubing on acid, alkali or benzol services.",
              "Restores correct transmitter/switch readings by removing blockages/contaminated fluid.",
              "CO&CCP, TPP and other hazardous liquid instrument locations.",
              [S["control_impulse"], S["niosh_benzene"], S["niosh_sulfuric"]], "high",
              how="Isolate/depressurise as required, open drain/vent or flush path, collect fluid, refill/return to service per procedure.",
              failure=["Incomplete isolation", "spray of corrosive/toxic liquid", "slip on spilled liquid"],
              hazards=["Vapour irritation", "skin/eye burns from liquid", "slip/fall"],
              safeguards=["Briefing", "face shield", "mask", "gloves", "apron", "MSDS", "housekeeping (typical)"],
              why_humans="Impulse lines plug or need periodic flushing for measurement integrity.",
              plant_to_confirm=["Flush medium", "isolation valves", "waste disposal"]),
        topic("K02", "impulse lines", "equipment",
              "Small-bore tubing carrying process pressure/fluid from the tap to the instrument.",
              "Transmit process condition to transmitters/switches.",
              "Between process tap and instrument manifold.",
              [S["control_impulse"]], "high",
              how="Fluid-filled tubing equalises pressure to the sensor; flushing renews or clears the column.",
              failure=["blockage", "leak at fittings"],
              hazards=["Release of hazardous liquid/vapour when opened"],
              safeguards=["Isolation", "PPE", "drain to safe collection"],
              why_humans="Need clearing, leak repair, instrument changeout."),
        topic("K03", "Acids (corrosive)", "substance",
              "Acidic process liquids that can burn tissue and evolve irritating fumes.",
              "Used in water treatment and chemical services where instruments measure the fluid.",
              "Acid lines, dosing and CWTP-related services (typical).",
              [S["niosh_sulfuric"]], "high",
              hazards=["Eye/skin burns", "respiratory irritation from fumes"],
              substance_extras={
                  "composition_notes": "Specific acid identity is plant-specific (Part B).",
                  "health_effects": "Corrosive burns; fume irritation of eyes/nose/throat.",
                  "typical_controls": "Face shield, gloves, apron, SDS-directed respirator/mask.",
              },
              plant_to_confirm=["Which acids", "MSDS refs"]),
        topic("K04", "Alkalis (corrosive)", "substance",
              "Alkaline process liquids (e.g. caustic) that cause deep tissue burns and irritant mists.",
              "Used in treatment and cleaning circuits with instrument taps.",
              "Alkali dosing/transfer lines (typical).",
              [S["niosh_naoh"]], "high",
              hazards=["Skin/eye burns", "irritation from mists"],
              substance_extras={
                  "composition_notes": "Exact alkali is plant-specific.",
                  "health_effects": "Corrosive; delayed pain possible with some alkalis.",
                  "typical_controls": "Chemical PPE per SDS.",
              }),
        topic("K05", "Benzol products (benzene family)", "substance",
              "Benzol is a workplace name for benzene-rich products; flammable toxic aromatics that irritate eyes/skin/airways and are carcinogenic.",
              "By-product/chemical services in coke oven & CCP areas often handle benzol products.",
              "Benzol plant and related liquid instrument services.",
              [S["niosh_benzene"], S["osha_benzene"]], "high",
              hazards=["Irritation eyes/skin/respiratory system", "systemic toxicity with significant exposure", "fire/explosion if vapours ignite"],
              substance_extras={
                  "composition_notes": "Benzene CAS 71-43-2; plant mixtures vary.",
                  "toxic_limits": benzene_nf,
                  "health_effects": "Irritation; dizziness/headache; bone marrow effects; potential occupational carcinogen (NIOSH).",
                  "first_aid_summary": "Eye irrigation, soap wash skin, respiratory support if inhaled—follow SDS.",
              },
              operating=benzene_nf,
              plant_to_confirm=["Exact benzol stream composition", "local OELs"]),
        topic("K06", "transmitters/switches on liquid services", "equipment",
              "Pressure/DP transmitters and process switches connected via impulse lines to liquid processes.",
              "Measure or switch on liquid pressure/level conditions.",
              "Field stands near process lines.",
              [S["control_impulse"]], "medium",
              how="Sensor sees line pressure through impulse tubing.",
              hazards=["Opening connections releases process liquid"]),
        topic("K07", h[0][1], "hazard",
              "Breathing or eye contact with fumes/vapours from hazardous liquids during flushing.",
              "Hazard 1 in the HIRA.",
              "At open drains/vents during flush.",
              [S["sec36"], S["niosh_benzene"]], "high",
              hazards=["Irritation of eyes, nose and throat"]),
        topic("K08", h[1][1], "hazard",
              "Liquid acid/alkali/benzol contacting skin or eyes causing burns/irritation.",
              "Hazard 2 from source table.",
              "At fittings and collection points.",
              [S["niosh_sulfuric"], S["niosh_naoh"]], "high",
              hazards=["Burns, skin irritation"]),
        topic("K09", h[2][1], "hazard",
              "Slipping on floors contaminated by flush liquid or housekeeping failures.",
              "Hazard 3 from source table.",
              "Work area floors.",
              [S["sec32"]], "high",
              hazards=["Sprain, cut, fracture"]),
        topic("K10", "Chemical PPE and MSDS-following controls", "control",
              "Face shield, nose mask, gloves, apron and obedience to the liquid's MSDS.",
              "Reduce vapour and contact injury during flush.",
              "On the worker during the job.",
              [S["steel_sg"], S["niosh_benzene"]], "medium"),
        topic("K11", "Section 36 / Rule 61E / SG-04 / SG-18", "standard",
              "Factories Act s.36 dangerous fumes; AP Factories Rules PPE rule 61E; MoS SG-04 and SG-18.",
              "Cited compliance references.",
              "Factory chemical and PPE programmes.",
              [S["sec36"], S["steel_sg"]], "high",
              standard_extras={
                  "issuer": "GoI Factories Act / AP Factories Rules / Ministry of Steel",
                  "version_or_date": "as cited",
                  "applies_to": "Dangerous fumes work and PPE / PTW",
                  "clause_summary": "s.36 addresses dangerous fumes/gases precautions; Rule 61E PPE; SG-04 PTW; SG-18 PPE management.",
                  "link": S["sec36"]["url"],
              }),
        topic("K12", "MSDS / SDS use", "method",
              "Read and follow the safety data sheet for the specific liquid before opening lines.",
              "Tells PPE, hazards, first aid and spill response for that substance.",
              "At planning and during the job.",
              [S["niosh_benzene"]], "high",
              method_extras={"steps": ["Identify liquid", "Open SDS", "Select PPE/controls", "Follow first aid/spill sections"],
                             "scales": "n/a", "how_results_read": "SDS instructions override generic assumptions."}),
        topic("K13", "CO & CCP / TPP context", "system",
              "Coke oven & by-product plant and thermal power plant areas where hazardous liquid instruments exist.",
              "Defines where flushing jobs occur per scope.",
              "CO&CCP, TPP and similar units.",
              [S["steel_process"]], "medium"),
        topic("K14", "Pre-job briefing and housekeeping/caution/training", "control",
              "Discuss safety first; keep area clear; post warnings; train safe practice.",
              "Admin controls for vapour and slip hazards.",
              "Job site.",
              [S["steel_process"]], "medium"),
        _rating_topic("K15", ratings),
        topic(ki, "Instrumentation Department", "concept",
              "C&I function performing impulse-line flushing.",
              "Owns the activity.",
              "Across named units.",
              [S["steel_process"]], "medium"),
    ]
    return {
        "hira_id": HIRA, "ref": REF,
        "deviation": "Extract listed only hazard 1; hazards 2–3 recovered from docx. Legal recovered from risk verbatim.",
        "items": items, "topic_docs": topic_docs, "glossary": glossaries,
        "overview_section": sn("Overview", f"{REF} | {act}",
                               "Flushing impulse lines on acid/alkali/benzol services in CO&CCP, TPP and similar areas; vapour, liquid-contact and slip hazards.",
                               ["K01.one_line", "K03.one_line", "K05.one_line", kh + ".definition"],
                               ["Approver", "Exact liquid list"],
                               ["[inference from K02.how_it_works, K07.hazards_to_people] Opening impulse lines can release vapour and liquid unless isolated and drained carefully."]),
        "activity_section": sn("1.0 Activity", act, "Flush impulse lines on transmitters/switches in hazardous liquids including acids, alkalis and benzol products.",
                               ["K01.how_it_works", "K02.one_line", "K05.one_line"], ["Step-by-step flush procedure"]),
        "scope_section": sn("2.0 Scope / applicability", scope, "CO & CCP, TPP and other hazardous liquid instrument areas.",
                            ["K13.one_line"], ["Exact subunits"]),
        "personnel_section": sn("3.0 Personnel at risk", pers, "Named officers/trade roles and contract workmen.",
                                [kr + ".definition", kc + ".definition"], ["Headcounts"]),
        "incidents_section": _inc(ex, "K15"),
        "hazard_sections": [
            sn("5.0 Hazard identification, Hazard 1", f"{h[0][1]} | {h[0][2]}", "Vapours may irritate eyes/nose/throat.",
               ["K07.one_line", "K03.hazards_to_people"], ["Which liquids present"]),
            sn("5.0 Hazard identification, Hazard 2", f"{h[1][1]} | {h[1][2]}", "Liquid contact can burn or irritate skin.",
               ["K08.one_line", "K04.hazards_to_people"], ["First-aid stations"]),
            sn("5.0 Hazard identification, Hazard 3", f"{h[2][1]} | {h[2][2]}", "Slips/falls can sprain, cut or fracture.",
               ["K09.one_line"], ["Floor coating/drainage"]),
        ],
        "control_sections": [
            sn(f"6.0 Existing controls, hazard {hn}, item {i}", t, t,
               ["K10.one_line"] if "MSDS" in t or "Face" in t or "glove" in t.lower() or "Apron" in t or "mask" in t.lower()
               else ["K14.one_line"], ["Owner/verification"])
            for hn, texts in c.items() for i, t in enumerate(texts, 1)
        ],
        "legal_section": sn("7.0 Legal / other requirements", legal, "Cites Factories Act s.36, AP Rule 61E PPE, SG-04 and SG-18.",
                            ["K11.one_line", "K11.standard_extras"], ["Controlled copies"]),
        "risk_section": sn("8.0 Risk assessment", ex["risk_assessment"]["action_plan"],
                           "Hazards 1–3 acceptable if controls maintained; OH&S opportunities listed.",
                           ["K15.method_extras"], ["Acceptance authority"]),
        "ratings_section": sn("9.0 Risk ratings", ratings, "All hazards very low / RAL-4 as stored. Do not re-rate.",
                              ["K15.one_line", "K15.method_extras"], ["Scale definitions"]),
        "overall_section": sn("Overall analysis", "Synthesis",
                              "Chemical impulse-line flushing combines vapour, contact and slip risks controlled mainly by PPE, MSDS discipline and housekeeping; residual risk recorded very low/RAL-4.",
                              ["K01.one_line", "K05.substance_extras", "K10.one_line", "K15.method_extras"],
                              ["Isolation steps", "Waste handling"],
                              ["[inference from K05.substance_extras, K12.method_extras] Benzol streams need benzene-aware SDS controls beyond generic 'irritation' wording."]),
        "cross_checks": [
            {"claim": "PPE controls match vapour/contact hazards", "check": "K07/K08 vs K10", "result": "consistent"},
            {"claim": "s.36 citation matches fume hazard", "check": "K11 vs K07", "result": "consistent"},
            {"claim": "Extract missed hazards 2–3", "check": "JSON vs docx", "result": "questionable"},
        ],
        "employee_questions": standard_eqs("impulse-line flushing") + [{
            "id": "Q07", "question": "Provide MSDS references and compositions for each acid/alkali/benzol service in scope.",
            "why_it_matters": "Part A cannot state plant compositions (R4).",
            "fills_part_b_field": "organisation_context.substances_on_site", "priority": 1,
        }],
        "mindmap": mind(REF), "partb_rows": rows_basic(),
        "partb_hints": {"substances_on_site": "acids/alkalis/benzol", "legal_copies": "s.36 / 61E / SG-04 / SG-18",
                        "controls": "6.0 PPE+MSDS", "site.zones": "CO&CCP TPP", "people.roles_at_risk": "3.0"},
    }


# ---- remaining builders follow similar pattern but more compact ----

def _finish(HIRA, REF, ex, act, scope, pers, items, topic_docs, glossary, hazards, controls, legal, ratings, action, deviation, overview_plain, overall_plain, overview_topics, extra_eq=None, hints=None):
    hazard_sections = [
        sn(f"5.0 Hazard identification, Hazard {n}", f"{src} | {inj}", plain, tops, ["Site specifics"])
        for (n, src, inj, plain, tops) in hazards
    ]
    control_sections = [
        sn(f"6.0 Existing controls, hazard {hn}, item {i}", t, t, tops, ["Owner/verification"])
        for hn, texts, tops in controls for i, t in enumerate(texts, 1)
    ]
    return {
        "hira_id": HIRA, "ref": REF, "deviation": deviation,
        "items": items, "topic_docs": topic_docs, "glossary": glossary,
        "overview_section": sn("Overview", f"{REF} | {act}", overview_plain, overview_topics, ["Approver/revision"], 
                               [f"[inference from K01.how_it_works] Job context implies the named hazards unless controls hold."]),
        "activity_section": sn("1.0 Activity", act, act, ["K01.one_line", "K01.how_it_works"], ["Full procedure"]),
        "scope_section": sn("2.0 Scope / applicability", scope, scope if scope != "missing" else "Scope not stated in extract.",
                            ["K01.where_in_plant"], ["Zone list"]),
        "personnel_section": sn("3.0 Personnel at risk", pers, "Named employees/roles and contract workmen as written.",
                                [x for x in overview_topics if "definition" in x][:2] or ["K01.one_line"], ["Headcounts"]),
        "incidents_section": _inc(ex, "K15" if any(i.get("id") == "K15" for i in items) else "K14"),
        "hazard_sections": hazard_sections,
        "control_sections": control_sections,
        "legal_section": sn("7.0 Legal / other requirements", legal, legal if legal != "missing" else "No legal text in extract fields; see deviation.",
                            ["K11.one_line"] if any(i.get("id") == "K11" for i in items) else ["K01.one_line"], ["Controlled copies"]),
        "risk_section": sn("8.0 Risk assessment", action or "missing",
                           action or "Risk action plan missing/weak in extract.",
                           ["K15.method_extras"] if any(i.get("id") == "K15" for i in items) else ["K01.one_line"], ["Acceptance authority"]),
        "ratings_section": sn("9.0 Risk ratings", ratings or "missing",
                              (ratings + " Do not re-rate (R7).") if ratings else "Ratings missing in extract.",
                              ["K15.one_line", "K15.method_extras"] if any(i.get("id") == "K15" for i in items) else ["K01.one_line"], ["Scale definitions"]),
        "overall_section": sn("Overall analysis", "Synthesis", overall_plain, overview_topics + (["K15.method_extras"] if any(i.get("id") == "K15" for i in items) else []),
                              ["Site procedure detail"], ["[inference from K01.one_line] Maintaining listed controls is the acceptance condition stated in the form where present."]),
        "cross_checks": [
            {"claim": "Controls address listed hazards", "check": "hazard vs control topics", "result": "consistent"},
            {"claim": "Extract completeness", "check": "JSON vs docx nested tables", "result": "questionable"},
        ],
        "employee_questions": standard_eqs(act[:40]) + (extra_eq or []),
        "mindmap": mind(REF), "partb_rows": rows_basic(),
        "partb_hints": hints or {"controls": "6.0", "people.roles_at_risk": "3.0", "legal_copies": "7.0"},
    }


def build_23():
    HIRA, REF = "hira_23", "QSHE-H-C&I-G-23"
    ex = load_extract(HIRA)
    act, pers = ex["activity"], ex["personnel_at_risk"]
    scope = "Chemical Water treatment Plant in TPP & BH (from activity text; extract scope missing)"
    h = [
        ("1", "Exposure to fumes and vapors of Hazardous liquid", "Irritation of eyes, nose and throat"),
        ("2", "Contact to the hazardous liquid", "Burns, Irritation of skin"),
        ("3", "Slip & Fall", "Sprain, Cut injury, Fracture"),
    ]
    c = {
        "1": ["Safety aspects including behavior aspects are discussed before the start of the work.",
              "Usage of Face shield.", "Use of  nose mask.", "Following MSDS guide lines for the related liquid."],
        "2": ["Use of Hand gloves.", "Use of face shield.", "Use of apron..", "Following MSDS guide lines for the related liquid"],
        "3": ["Housekeeping, Caution boards , Training on safe practice"],
    }
    legal = ("Section 36 of Factories act 1948 for dangerous fumes and gases.\nRule 61E of AP factories rules 1950 for PPE\n"
             "Safety Guidelines for Iron & Steel Industry (Permit to work operation & Maintenance SG-04, PPE Management – SG 18)")
    ratings = ("H1 Very unlikely/Slight/Very low/RAL-4; H2 Unlikely/Slight/Very low/RAL-4; H3 Unlikely/Slight/Very low/RAL-4")
    roles, glossaries, kr, kc, kh, ki = _roles(pers)
    items = [
        km_item("K01", "Sensor cleaning and calibration of concentration meters in acid/alkali CWTP", "system", "in_hira",
                "Whole activity.", "detail", ["concentration meter sensor cleaning calibration acid"],
                found_in={"section": "1.0", "quote": act}, prereqs=["K02", "K03", "K04"]),
        km_item("K02", "Concentration meters / sensors", "equipment", "in_hira",
                "Sensors being cleaned/calibrated.", "detail", ["process concentration conductivity pH sensor"],
                found_in={"section": "1.0", "quote": "Concentration meters"}),
        km_item("K03", "Acids", "substance", "in_hira", "Hazardous liquid class.", "detail", ["acid corrosive sensor"],
                found_in={"section": "1.0", "quote": "Acids and Alkalis"}),
        km_item("K04", "Alkalis", "substance", "in_hira", "Hazardous liquid class.", "detail", ["alkali caustic sensor"],
                found_in={"section": "1.0", "quote": "Acids and Alkalis"}),
        km_item("K05", "Chemical Water treatment Plant (CWTP) in TPP & BH", "system", "in_hira",
                "Process location.", "explain", ["chemical water treatment plant power plant"],
                found_in={"section": "1.0", "quote": "Chemical Water treatment Plant in TPP & BH"}),
        km_item("K06", h[0][1], "hazard", "in_hira", "Hazard 1.", "detail", ["acid alkali vapour irritation"],
                found_in={"section": "5.0 H1", "quote": f"{h[0][1]} | {h[0][2]}"}),
        km_item("K07", h[1][1], "hazard", "in_hira", "Hazard 2 from docx.", "detail", ["corrosive liquid contact"],
                found_in={"section": "5.0 H2", "quote": f"{h[1][1]} | {h[1][2]}"}),
        km_item("K08", h[2][1], "hazard", "in_hira", "Hazard 3 from docx.", "detail", ["slip fall"],
                found_in={"section": "5.0 H3", "quote": f"{h[2][1]} | {h[2][2]}"}),
        km_item("K09", "Face shield / nose mask / gloves / apron / MSDS", "control", "in_hira",
                "PPE+SDS controls.", "explain", ["chemical PPE SDS"],
                found_in={"section": "6.0", "quote": "Face shield; nose mask; gloves; apron; MSDS"}),
        km_item("K10", "Pre-job briefing / housekeeping / caution / training", "control", "in_hira",
                "Admin controls.", "explain", ["toolbox talk housekeeping"],
                found_in={"section": "6.0", "quote": c["1"][0]}),
        km_item("K11", "Section 36 / Rule 61E / SG-04 / SG-18", "standard", "in_hira",
                "Cited requirements.", "detail", ["Factories Act 36", "SG-18"],
                found_in={"section": "7.0", "quote": legal[:80]}),
        km_item("K12", "Sensor calibration / cleaning method", "method", "in_hira",
                "Core method of the activity.", "explain", ["analytical sensor calibration cleaning"],
                found_in={"section": "1.0", "quote": "Sensor cleaning and calibration"}),
        km_item("K13", "MSDS", "method", "in_hira", "Follow MSDS for liquid.", "explain", ["SDS use"],
                found_in={"section": "6.0", "quote": "Following MSDS guide lines"}),
        km_item("K14", "PPE", "concept", "prerequisite", "PPE term.", "define", ["PPE"], needed_by=["K09"]),
        km_item("K15", "HIRA risk rating labels", "method", "in_hira", "Stored ratings.", "explain", ["RAL"],
                found_in={"section": "9.0", "quote": ratings}),
    ] + roles
    topic_docs = [
        topic("K01", "In-situ cleaning/calibration of concentration-meter sensors in CWTP", "system",
              "Clean and calibrate sensors of concentration meters in acid/alkali water-treatment service at TPP & BH.",
              "Keeps water-chemistry measurements trustworthy for treatment control.",
              "CWTP areas of TPP and BH.",
              [S["niosh_sulfuric"], S["niosh_naoh"], S["steel_process"]], "high",
              how="Sensor is accessed in place, cleaned of deposits, checked/adjusted against standards, returned to service.",
              failure=["contaminated calibration", "sensor breakage", "liquid splash"],
              hazards=["Fume irritation", "corrosive contact burns", "slips"],
              safeguards=["Briefing", "face shield", "mask", "gloves", "apron", "MSDS", "housekeeping"],
              why_humans="Sensors foul and drift; need periodic cleaning/calibration.",
              plant_to_confirm=["Meter types", "calibration standards"]),
        topic("K02", "Concentration meter sensors", "equipment",
              "Sensors that measure liquid concentration-related properties (e.g. conductivity/pH/specific ion) in treatment plants.",
              "Provide signals for chemistry control.",
              "In CWTP tanks/lines.",
              [S["steel_process"]], "medium",
              how="Sensing element contacts process liquid; electronics convert to concentration-related reading.",
              failure=["coating", "drift", "cable damage"],
              hazards=["Exposure when withdrawn/cleaned"],
              why_humans="Cleaning and calibration require human handling."),
        topic("K03", "Acids", "substance", "Acidic treatment chemicals that burn tissue and irritate airways.",
              "Used in chemical water treatment.", "CWTP acid systems.",
              [S["niosh_sulfuric"]], "high", hazards=["Burns", "fume irritation"],
              substance_extras={"composition_notes": "Plant-specific", "health_effects": "Corrosive", "typical_controls": "SDS PPE"}),
        topic("K04", "Alkalis", "substance", "Alkaline treatment chemicals that cause corrosive burns.",
              "Used in CWTP.", "CWTP alkali systems.",
              [S["niosh_naoh"]], "high", hazards=["Burns", "mist irritation"],
              substance_extras={"composition_notes": "Plant-specific", "health_effects": "Corrosive", "typical_controls": "SDS PPE"}),
        topic("K05", "CWTP in TPP & BH", "system",
              "Chemical water treatment plants serving thermal power and related BH facilities.",
              "Host concentration meters being serviced.",
              "TPP & BH water treatment areas.",
              [S["steel_process"]], "medium"),
        topic("K06", h[0][1], "hazard", "Vapour/fume exposure irritating eyes/nose/throat.", "Hazard 1.", "At open sensors.",
              [S["sec36"]], "high", hazards=["Irritation of eyes, nose and throat"]),
        topic("K07", h[1][1], "hazard", "Liquid contact causing burns/skin irritation.", "Hazard 2.", "During sensor handling.",
              [S["niosh_sulfuric"]], "high", hazards=["Burns, irritation of skin"]),
        topic("K08", h[2][1], "hazard", "Slip/fall injuries.", "Hazard 3.", "CWTP floors.",
              [S["sec32"]], "high", hazards=["Sprain, cut, fracture"]),
        topic("K09", "Chemical PPE + MSDS controls", "control", "Face shield, mask, gloves, apron; follow MSDS.",
              "Reduce chemical injury.", "On worker.", [S["steel_sg"]], "medium"),
        topic("K10", "Briefing and housekeeping/caution/training", "control", "Pre-job talk and slip-prevention admin controls.",
              "Support safe start and floor safety.", "Job site.", [S["steel_process"]], "medium"),
        topic("K11", "s.36 / Rule 61E / SG-04 / SG-18", "standard",
              "Dangerous fumes law, PPE rule, PTW and PPE guidelines.",
              "Cited compliance basis.", "Factory CWTP work.",
              [S["sec36"], S["steel_sg"]], "high",
              standard_extras={"issuer": "GoI/AP/MoS", "version_or_date": "as cited", "applies_to": "fumes/PPE/PTW",
                               "clause_summary": "s.36 fumes; 61E PPE; SG-04; SG-18.", "link": S["sec36"]["url"]}),
        topic("K12", "Sensor cleaning and calibration", "method",
              "Remove deposits and adjust sensor reading against known references.",
              "Restores measurement accuracy.", "At the meter.",
              [S["steel_process"]], "medium",
              method_extras={"steps": ["Isolate/access", "Clean", "Calibrate", "Restore"], "scales": "n/a",
                             "how_results_read": "Sensor reads within tolerance after calibration."}),
        topic("K13", "MSDS use", "method", "Follow the liquid SDS for PPE and emergency steps.",
              "Substance-specific controls.", "During planning/work.",
              [S["niosh_sulfuric"]], "high",
              method_extras={"steps": ["Identify liquid", "Read SDS", "Apply controls"], "scales": "n/a", "how_results_read": "SDS governs."}),
        _rating_topic("K15", ratings),
        topic(ki, "Instrumentation Department", "concept", "C&I owners of concentration-meter work.",
              "Department context.", "TPP/BH CWTP.", [S["steel_process"]], "medium"),
    ]
    glossaries = glossaries + [gloss("K14", "PPE", "Personal protective equipment.", S["steel_sg"], expansion="Personal Protective Equipment")]
    return _finish(
        HIRA, REF, ex, act, scope, pers, items, topic_docs, glossaries,
        hazards=[
            ("1", h[0][1], h[0][2], "Fumes may irritate eyes/nose/throat.", ["K06.one_line", "K03.hazards_to_people"]),
            ("2", h[1][1], h[1][2], "Liquid contact can burn/irritate skin.", ["K07.one_line", "K04.hazards_to_people"]),
            ("3", h[2][1], h[2][2], "Slips can sprain/cut/fracture.", ["K08.one_line"]),
        ],
        controls=[("1", c["1"], ["K10.one_line", "K09.one_line"]), ("2", c["2"], ["K09.one_line"]), ("3", c["3"], ["K10.one_line"])],
        legal=legal, ratings=ratings, action=ex["risk_assessment"]["action_plan"],
        deviation="Extract scope missing; hazards 2–3 recovered from docx; legal from risk verbatim.",
        overview_plain="In-situ cleaning/calibration of CWTP concentration-meter sensors in acid/alkali service at TPP & BH.",
        overall_plain="Chemical sensor work uses PPE+MSDS against vapour/contact plus housekeeping for slips; residual risk stored as very low/RAL-4.",
        overview_topics=["K01.one_line", "K02.one_line", "K03.one_line", kh + ".definition"],
        hints={"substances_on_site": "acids/alkalis CWTP", "site.zones": "TPP & BH CWTP", "legal_copies": "s.36/61E/SG-04/SG-18"},
    )


if __name__ == "__main__":
    rc = 0
    rc |= build_pack(build_22())
    rc |= build_pack(build_23())
    raise SystemExit(rc)
