# -*- coding: utf-8 -*-
"""Build hira_3 .. hira_10 packs (compact, self-contained via importlib)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
OUTPUT = ROOT / "output"
CACHE = WORK / "cache"
DATE = "2026-11-29"
READER = "engineer with general science and no steel, gas or plant-safety knowledge"

_spec = importlib.util.spec_from_file_location("pack_common", WORK / "pack_common.py")
pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pc)

# Reuse helpers from build_hira_2_to_10
_b2 = importlib.util.spec_from_file_location("b2", WORK / "build_hira_2_to_10.py")
b2 = importlib.util.module_from_spec(_b2)
# Avoid running main: load without exec of __main__ block by compiling? Just exec — main only runs if __name__
# Prevent main: temporarily rename
import runpy

# Manual import of functions by reading module without __main__
sys.path.insert(0, str(WORK))
# Use importlib with a loader that doesn't trigger main — exec module normally; guard is `if __name__`
_b2.loader.exec_module(b2)

S = b2.S
src = b2.src
nf = b2.nf
cache_put = b2.cache_put
cache_get = b2.cache_get
item = b2.item
td = b2.td
sn = b2.sn
gloss = b2.gloss
COMMON_EQ = b2.COMMON_EQ
write_partb = b2.write_partb
guide_shell = b2.guide_shell
add_risk_tail = b2.add_risk_tail
controls_sections = b2.controls_sections
finish = b2.finish
RESULTS = b2.RESULTS


def std_gloss():
    items = [
        item("K40", "PPE", "acronym", "in_hira", "PPE appears in controls.", "define", ["PPE"], found_in={"section": "6.0", "quote": "PPE"}),
        item("K41", "RAL", "acronym", "in_hira", "RAL in ratings.", "define", ["RAL"], found_in={"section": "9.0", "quote": "RAL"}),
        item("K42", "OH&S", "acronym", "in_hira", "OH&S opportunities.", "define", ["OH&S"], found_in={"section": "8.0", "quote": "OH&S"}),
        item("K43", "QSHE", "acronym", "in_hira", "Doc prefix.", "define", ["QSHE"], found_in={"section": "header", "quote": "QSHE"}),
        item("K44", "C&I", "acronym", "in_hira", "C&I series.", "define", ["C&I"], found_in={"section": "header", "quote": "C&I"}),
        item("K45", "MSDS", "acronym", "in_hira", "MSDS cited in some controls.", "define", ["MSDS"], found_in={"section": "6.0", "quote": "MSDS"}),
        item("K46", "competent authority", "role", "in_hira", "Permission grantor.", "define", ["competent authority"], found_in={"section": "6.0", "quote": "competent"}),
        item("K47", "contract workmen", "role", "in_hira", "At risk.", "define", ["contract workmen"], found_in={"section": "3.0", "quote": "Contract"}),
        item("K48", "Instrumentation employees", "role", "in_hira", "At risk.", "define", ["instrumentation employees"], found_in={"section": "3.0", "quote": "Instrumentation"}),
    ]
    glosses = [
        gloss("K40", "PPE", "Clothing/equipment reducing residual exposure.", S["sg"], "Personal Protective Equipment"),
        gloss("K41", "RAL", "Risk-form acceptability code; plant-defined.", S["sg"], "Risk Acceptable Level"),
        gloss("K42", "OH&S", "Occupational health and safety.", S["sg"], "Occupational Health and Safety"),
        gloss("K43", "QSHE", "Document prefix for integrated QSHE procedures.", S["sg"], "Quality, Safety, Health and Environment"),
        gloss("K44", "C&I", "Control and instrumentation.", S["sg"], "Control and Instrumentation"),
        gloss("K45", "MSDS", "Safety data sheet for a substance (also called SDS).", S["sg"], "Material Safety Data Sheet"),
        gloss("K46", "competent authority", "Role authorised to grant clearance; plant-specific.", S["hsg253"], "missing"),
        gloss("K47", "contract workmen", "Contractor workers under site rules.", S["sg"], "missing"),
        gloss("K48", "Instrumentation employees", "Direct instrumentation/C&I employees.", S["sg"], "missing"),
    ]
    return items, glosses


def td_risk(kid="K30"):
    return td(kid, "HIRA risk rating method", "method",
              "Combines likelihood and severity into category and RAL.",
              "Records whether existing controls leave risk acceptable.",
              "Sections 8–9 of this HIRA form family.",
              [S["sg"]],
              how_it_works="Assign plant-scale labels, read category/RAL, decide accept/further action. Do not re-rate (R7).",
              method_extras={"steps": ["Identify", "Rate", "Categorise", "Decide"], "scales_note": "Part B holds definitions.", "reading_results": "Report stored labels unchanged."})


def td_plant(kid="K26"):
    return td(kid, "Integrated steel plant", "system",
              "Large works making iron and steel with shared utilities.",
              "Root context for multi-zone instrument work.",
              "Ironmaking, steelmaking, rolling, power/utilities.",
              [S["sg"]], how_it_works="Process units share steam, gases, power and C&I services.")


def td_brief(kid):
    return td(kid, "Pre-job safety discussion", "control",
              "Short talk covering hazards and expected behaviours before work.",
              "Aligns the crew on controls to be used.",
              "At the job site before starting.",
              [S["sg"]], how_it_works="Lead reviews hazards/PPE/isolation; crew confirms understanding.")


def td_permit(kid):
    return td(kid, "Clearance / permit / competent authority", "control",
              "Work must not start until authorised clearance is granted.",
              "Ensures operations agree isolation and outage of the device.",
              "Permit office or named competent authority.",
              [S["sg"], S["hsg253"]], how_it_works="Request → verify energy isolation → issue → work → close-out.")


def td_ppe(kid):
    return td(kid, "Usage of applicable PPE", "control",
              "Wear the personal protective equipment required for the hazards present.",
              "Last line of defence after isolation/engineering controls.",
              "At the worksite for the task duration.",
              [S["sg"]], how_it_works="Select per SG-18/site matrix; inspect; wear correctly.")


def td_house(kid):
    return td(kid, "Housekeeping, caution boards, training", "control",
              "Keep the area tidy, warn others, and train safe practice.",
              "Reduces slips/trips and improves awareness.",
              "Around the work location.",
              [S["sg"]], how_it_works="Clear debris/spills, post caution boards, deliver training.")


def td_noise(kid):
    return td(kid, "Occupational noise / hearing loss", "hazard",
              "Workplace sound that can permanently damage hearing.",
              "Explains ear-plug and noise controls in actuator/cryogenic HIRAs.",
              "Near valves, vents, compressors and process noise sources.",
              [S["noise"], S["osha_noise"]],
              how_it_works="Sound energy damages cochlear hair cells with sufficient dose.",
              hazards_to_people=["Noise-induced hearing loss (deafness)"],
              usual_safeguards=["Ear plugs/muffs", "Time limits", "Engineering noise control"],
              operating_conditions=[nf("90", "dB", "Commonly cited TWA-style limit in AP Factories Rules Rule 95 references", S["ap"])])


def td_slip(kid):
    return td(kid, "Slip and fall", "hazard",
              "Loss of footing causing sprain, cut or fracture.",
              "Explains housekeeping/caution/training controls.",
              "Walkways, platforms, instrument racks.",
              [S["sg"], S["manual"]],
              hazards_to_people=["Sprain, cut, fracture"],
              usual_safeguards=["Housekeeping", "Caution boards", "Handrails", "Training"])


def td_sg18(kid):
    return td(kid, "SG-18 PPE management", "standard",
              "Ministry of Steel guideline on PPE management.",
              "Cited other requirement for PPE controls.",
              "Plant PPE programme reference.",
              [S["sg"]],
              standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG/18 in Steel guidelines PDF",
                               "who_it_applies_to": "Iron & steel PPE programmes", "clause_summary": "PPE selection/use/control.",
                               "link": S["sg"]["url"]})


def td_sg04(kid):
    return td(kid, "SG-04 Permit to work", "standard",
              "Ministry of Steel permit-to-work guideline for O&M.",
              "Backs clearance before intrusive maintenance.",
              "Where plant adopts Steel SG suite.",
              [S["sg"]],
              standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG/04 in Steel guidelines PDF",
                               "who_it_applies_to": "O&M PTW", "clause_summary": "Permit-to-work expectations.",
                               "link": S["sg"]["url"]})


def legal_section(ex, topics):
    text = ex["sections"]["7.0_legal"]["text"]
    # Enrich from risk_assessment.verbatim if legal missing
    if text == "missing":
        v = (ex.get("risk_assessment") or {}).get("verbatim") or ""
        if "Applicable" in v or "Legal" in v or "Rule" in v or "Factories" in v:
            text = v[:1200]
    return sn("7.0 Legal / other requirements", text,
              text if text != "missing" else "No legal/other requirements were parsed into the extract fields.",
              topics, ["Plant-controlled copies and versions"])


# ===================== builders =====================

def build_hira_3():
    hid = "hira_3"
    ex = json.loads((WORK / hid / "hira_extracted.json").read_text(encoding="utf-8"))
    hits = news = 0
    for slug, term, facts, sources in [
        ("pneumatic-actuator", "Pneumatic actuator",
         ["Air-powered actuator positions valves/dampers; stored air pressure can move equipment unexpectedly.",
          "Isolate pneumatic supply and depressurise before maintenance (manufacturer practice)."],
         [S["pneumatic"], S["hsg253"]]),
        ("control-valve-damper", "Control valve / damper",
         ["Final control elements that throttle flow or air; moving parts can crush/pinch."],
         [S["pneumatic"]]),
        ("occupational-noise-hearing", "Occupational noise",
         ["Hearing loss from industrial noise; ear plugs common control."], [S["noise"], S["osha_noise"]]),
    ]:
        _, hit = cache_put(slug, term, facts, sources)
        hits += int(hit); news += int(not hit)
    for slug in ["sg-18-ppe", "sg-04-permit-to-work"]:
        _, hit = cache_get(slug); hits += int(hit)

    gi, gg = std_gloss()
    items = [
        item("K01", "Maintenance of pneumatic actuators of control valves/dampers", "system", "in_hira", "Whole activity.", "detail",
             ["pneumatic actuator maintenance"], found_in={"section": "1.0", "quote": ex["activity"]}, prerequisites=["K02", "K03"]),
        item("K02", "Pneumatic actuator", "equipment", "in_hira", "Device being maintained.", "detail",
             ["pneumatic diaphragm actuator"], found_in={"section": "1.0", "quote": "pneumatic actuators"}, prerequisites=["K04"]),
        item("K03", "Control valves and dampers", "equipment", "in_hira", "Actuated final elements.", "detail",
             ["control valve damper moving parts"], found_in={"section": "1.0", "quote": "control valves and dampers"}),
        item("K04", "Pneumatic supply line", "equipment", "in_hira", "Must be isolated before work.", "detail",
             ["instrument air isolation"], found_in={"section": "6.0 h2 c2", "quote": "Isolation the Pneumatic supply line"}),
        item("K05", "Noise", "hazard", "in_hira", "Hazard 1 hearing loss.", "detail",
             ["noise hearing loss"], found_in={"section": "5.0", "quote": "Noise | Hearing loss"}),
        item("K06", "Moving parts / crush (implied H2)", "hazard", "prerequisite", "H2 controls address moving parts.", "detail",
             ["pinch crush valve actuator"], needed_by=["K12", "K13"]),
        item("K07", "Gas / MSDS related exposure (implied H3)", "hazard", "prerequisite", "H3 mentions MSDS for related gas.", "explain",
             ["MSDS gas exposure PPE"], needed_by=["K14", "K15"]),
        item("K08", "Slip/housekeeping (implied H4)", "hazard", "prerequisite", "H4 housekeeping controls.", "explain",
             ["slip fall housekeeping"], needed_by=["K16"]),
        item("K09", "Pre-job safety discussion", "control", "in_hira", "Briefing.", "explain", ["toolbox talk"],
             found_in={"section": "6.0 h1 c1", "quote": "Safety aspects including behavior"}),
        item("K10", "Ear plugs PPE", "control", "in_hira", "Hearing PPE.", "explain", ["ear plugs"],
             found_in={"section": "6.0 h1 c2", "quote": "ear plugs"}),
        item("K12", "Do not touch moving parts", "control", "in_hira", "Crush prevention.", "detail", ["moving parts valve"],
             found_in={"section": "6.0 h2 c1", "quote": "Moving parts of the valve / damper should not be touched"}),
        item("K13", "Isolate pneumatic supply", "control", "in_hira", "Remove motive energy.", "detail", ["isolate instrument air"],
             found_in={"section": "6.0 h2 c2", "quote": "Isolation the Pneumatic supply line"}),
        item("K14", "Isolate valve and depressurize", "control", "in_hira", "Depressurise valve.", "detail", ["depressurize control valve"],
             found_in={"section": "6.0 h2 c3", "quote": "Isolation of the control valve and depressurizing"}),
        item("K15", "PPE / MSDS for related gas", "control", "in_hira", "PPE and SDS follow.", "explain", ["MSDS PPE gas"],
             found_in={"section": "6.0 h3", "quote": "Following guidelines of MSDS"}),
        item("K16", "Housekeeping / caution / training", "control", "in_hira", "H4 controls.", "explain", ["housekeeping"],
             found_in={"section": "6.0 h4 c1", "quote": "Housekeeping, Caution boards"}),
        item("K20", "AP Factories noise / CO / benzene / Sec36 (from verbatim)", "standard", "in_hira", "Legal text in verbatim.", "detail",
             ["AP factories noise 90 dB", "Factories Act CO benzene"], found_in={"section": "7.0/verbatim", "quote": "Permissible noise level less than 90 dB"}),
        item("K21", "SG-04 / SG-18", "standard", "in_hira", "Other requirements in verbatim.", "explain",
             ["SG-04 SG-18"], found_in={"section": "verbatim", "quote": "SG-04"}),
        item("K30", "Risk rating method", "method", "in_hira", "Sections 8–9.", "explain", ["RAL"], found_in={"section": "9.0", "quote": "RAL - 4"}),
        item("K26", "integrated steel plant", "system", "prerequisite", "Root context.", "explain", ["steel plant"], needed_by=["K01"], stop_reason="one_sentence_explainable"),
    ] + gi

    docs = [
        td("K01", "Pneumatic actuator maintenance on valves/dampers", "system",
           "Maintain or replace air-powered actuators on control valves and dampers.",
           "Restores reliable positioning of final control elements.",
           "Throughout plant zones with pneumatic control valves/dampers.",
           [S["pneumatic"], S["sg"]],
           how_it_works="Isolate air supply, depressurise actuator/valve, avoid moving parts, service actuator, restore.",
           hazards_to_people=["Noise", "Crush from moving stem", "Possible process/gas exposure if valve opened"],
           failure_modes=["Stored air moves actuator unexpectedly"],
           usual_safeguards=["Isolate air", "Depressurise", "PPE", "PTW"],
           why_humans_work_on_it="Actuators fail, leak or need calibration/replacement.",
           operating_conditions=[nf("typical", "bar g", "Instrument air supply pressure is plant-specific", S["pneumatic"])]),
        td("K02", "Pneumatic actuator", "equipment",
           "Device using compressed air to position a valve or damper.",
           "Converts air signal/pressure into mechanical stem travel.",
           "Mounted on control valves and dampers.",
           [S["pneumatic"]],
           how_it_works="Diaphragm/piston force opposes spring; air pressure sets position.",
           hazards_to_people=["Sudden stem movement can crush fingers"],
           failure_modes=["Diaphragm leak", "Stuck stem"],
           usual_safeguards=["Isolate and vent air before work"],
           why_humans_work_on_it="Maintenance and replacement.",
           operating_conditions=[]),
        td("K03", "Control valve / damper", "equipment",
           "Final element that throttles fluid or air flow.",
           "Controls process flow/pressure/combustion air.",
           "Process lines and ducting.",
           [S["pneumatic"]],
           how_it_works="Plug/blade moves to change restriction; actuator provides force.",
           hazards_to_people=["Pinch points", "Process energy if not isolated"],
           failure_modes=["Seat leak", "Stuck"],
           usual_safeguards=["Process isolation/depressurisation when required"],
           why_humans_work_on_it="Actuator jobs often involve the valve assembly.",
           operating_conditions=[]),
        td("K04", "Pneumatic supply line", "equipment",
           "Tubing carrying instrument air to the actuator.",
           "Provides motive energy for the actuator.",
           "From air header/filter-regulator to actuator.",
           [S["pneumatic"], S["hsg253"]],
           how_it_works="Pressurized air is admitted/exhausted to move the actuator.",
           hazards_to_people=["Unexpected actuation if air not isolated"],
           failure_modes=["Leaking tubing"],
           usual_safeguards=["Isolate and depressurise before disconnect"],
           why_humans_work_on_it="Disconnected during actuator change-out.",
           operating_conditions=[]),
        td_noise("K05"),
        td("K06", "Moving parts crush/pinch", "hazard",
           "Injury from contacting a moving valve/damper stem or linkage.",
           "Explains 'do not touch moving parts' control.",
           "At actuator yokes and damper linkages.",
           [S["pneumatic"]],
           hazards_to_people=["Crush, pinch, fracture"],
           usual_safeguards=["Isolate energy", "Keep clear of travel path"]),
        td("K07", "Process gas exposure context", "hazard",
           "Possible contact with process/fuel gases when working on valves if containment is broken.",
           "Explains MSDS/PPE controls under hazard 3.",
           "At valves on gas services.",
           [S["sg"]],
           hazards_to_people=["Irritation or toxic exposure depending on gas"],
           usual_safeguards=["PPE", "Follow SDS", "Isolation"]),
        td_slip("K08"),
        td_brief("K09"),
        td("K10", "Ear plugs", "control",
           "Hearing protectors for noisy work areas.",
           "Reduces hearing-loss risk.",
           "Hearing protection zones.",
           [S["noise"], S["sg"]], how_it_works="Insert to seal ear canal."),
        td("K12", "Do not touch moving parts", "control",
           "Keep hands clear of valve/damper moving parts.",
           "Prevents crush injuries during residual movement.",
           "At actuator/valve.",
           [S["pneumatic"]], how_it_works="Isolate energy first; never place hands in travel path."),
        td("K13", "Isolate pneumatic supply", "control",
           "Shut off instrument air to the actuator before work.",
           "Removes motive energy.",
           "At air isolation valve/regulator.",
           [S["pneumatic"], S["hsg253"]], how_it_works="Close air supply and vent residual pressure."),
        td("K14", "Isolate valve and depressurize", "control",
           "Isolate the control valve from process and relieve pressure.",
           "Removes process energy that could move the valve or release fluid.",
           "At process block valves and vents.",
           [S["hsg253"]], how_it_works="Block process path; vent/drain to safe place."),
        td("K15", "PPE and MSDS follow", "control",
           "Wear PPE and follow the SDS for any related gas.",
           "Controls residual chemical exposure risk.",
           "At the job site.",
           [S["sg"]], how_it_works="Read SDS controls; don listed PPE."),
        td_house("K16"),
        td("K20", "Noise/CO/benzene/Sec36 legal anchors", "standard",
           "Legal citations in the HIRA verbatim for noise 90 dB TWA, CO 50 ppm, benzene 10 ppm, and Section 36.",
           "Provides numeric/legal anchors for controls.",
           "Cited against hazards in this form.",
           [S["fac"], S["sec36"], S["ap"]],
           standard_extras={"issuer": "AP Factories Rules / Factories Act 1948", "version_or_date": "as cited in HIRA verbatim",
                            "who_it_applies_to": "Factories covered by those instruments",
                            "clause_summary": "Noise <90 dB TWA (Rule 95 schedule); CO 50 ppm TWA; benzene 10 ppm TWA; Sec 36 dangerous fumes.",
                            "link": S["fac"]["url"]},
           operating_conditions=[
               nf("90", "dB", "Permissible noise level less than 90 dB TWA as cited", S["ap"]),
               nf("50", "ppm", "CO TWA as cited from Factories Act Second Schedule", S["fac"]),
               nf("10", "ppm", "Benzene TWA as cited from Factories Act Second Schedule", S["fac"]),
           ]),
        td("K21", "SG-04 and SG-18", "standard",
           "Steel sector PTW and PPE guidelines cited as other requirements.",
           "Backs permit and PPE practice.",
           "Plant SG programme.",
           [S["sg"]],
           standard_extras={"issuer": "Ministry of Steel", "version_or_date": "SG/04 and SG/18 in guidelines PDF",
                            "who_it_applies_to": "Iron & steel plants adopting SG suite",
                            "clause_summary": "PTW for O&M; PPE management.", "link": S["sg"]["url"]}),
        td_risk("K30"),
        td_plant("K26"),
    ]
    sections = guide_shell(ex, "K01", "K26", "K48", "K30")
    sections.append(sn("5.0 Hazard identification, Hazard 1", ex["sections"]["5.0_hazards"]["text"],
                       "Noise can cause hearing loss (deafness).",
                       ["K05.hazards_to_people"], ["Measured dB at typical jobs"]))
    sections.append(sn("5.0 Hazard identification (extract gap – hazards 2–4)",
                       "(controls exist for hazards 2–4 without identification rows)",
                       "H2 moving-parts, H3 gas/MSDS, H4 housekeeping are implied by controls/ratings.",
                       ["K06.one_line", "K07.one_line", "K08.one_line"], ["Authoritative hazard wording"],
                       ["[inference from K12.one_line, K06.hazards_to_people] Hazard 2 is crush/pinch from moving parts."]))
    sections += controls_sections(ex, [
        (1, 1, ["K09.one_line", "K09.how_it_works"], ["Checklist"], None, "Pre-job safety discussion."),
        (1, 2, ["K10.how_it_works", "K05.hazards_to_people", "K40.definition"], ["Ear plug spec"], None, "Use ear plugs."),
        (2, 1, ["K12.how_it_works", "K06.hazards_to_people"], ["Locking devices"], None, "Do not touch moving parts."),
        (2, 2, ["K13.how_it_works", "K04.how_it_works"], ["Air isolation point"], None, "Isolate pneumatic supply."),
        (2, 3, ["K14.how_it_works", "K03.how_it_works"], ["Process isolation scheme"], None, "Isolate valve and depressurise."),
        (3, 1, ["K15.how_it_works", "K40.definition"], ["PPE list"], None, "Use PPE."),
        (3, 2, ["K15.how_it_works", "K45.definition"], ["Which gas SDS"], None, "Follow MSDS for related gas."),
        (4, 1, ["K16.how_it_works", "K08.usual_safeguards"], ["Training ID"], None, "Housekeeping, caution boards, training."),
    ])
    sections.append(legal_section(ex, ["K20.standard_extras", "K20.operating_conditions", "K21.standard_extras"]))
    add_risk_tail(sections, ex, "K30",
                  "Pneumatic actuator work: noise (H1) plus implied crush, gas/SDS and slip hazards. Controls isolate air/process, keep clear of moving parts, PPE/SDS, housekeeping. Legal anchors noise/CO/benzene/Sec36 + SG-04/18. Ratings very low/low RAL-4.",
                  ["K01.how_it_works", "K05.hazards_to_people", "K13.how_it_works", "K30.how_it_works"],
                  ["[inference from K06.one_line, K12.how_it_works] Energy isolation is essential before approaching stems.",
                   "[inference from K05.one_line, K10.one_line] Extract lists only noise as H1 while ratings cover four hazards."])
    cross = [
        {"claim": "H1 ear plugs address hearing loss", "check": "K05 vs K10", "result": "consistent"},
        {"claim": "H2–H4 identification complete", "check": "Only H1 in extract", "result": "questionable"},
        {"claim": "Air isolation addresses crush hazard", "check": "K13/K12 vs K06", "result": "consistent"},
        {"claim": "Blank incidents support likelihood", "check": "Section 4 blank", "result": "cannot_tell"},
        {"claim": "Acceptance matches RAL-4", "check": "Matrix not in Part A", "result": "cannot_tell"},
    ]
    return finish(hid, items, docs, gg, sections, cross, deepcopy(COMMON_EQ), hits, news,
                  ["Only hazard 1 in identification; hazards 2–4 inferred from controls", "legal_or_other empty but verbatim has legal text"],
                  "all the zones in the plant", ex["activity"])


def build_generic(hid, theme):
    """Generic builder driven by theme dict for remaining HIRAs."""
    ex = json.loads((WORK / hid / "hira_extracted.json").read_text(encoding="utf-8"))
    hits = news = 0
    for slug, term, facts, sources in theme["cache"]:
        _, hit = cache_put(slug, term, facts, sources)
        hits += int(hit); news += int(not hit)
    for slug in theme.get("reuse", []):
        _, hit = cache_get(slug); hits += int(hit)

    gi, gg = std_gloss()
    items = theme["items"](ex) + gi
    docs = theme["docs"]()
    # Ensure risk + plant docs present
    ids = {d["id"] for d in docs}
    if "K30" not in ids:
        docs.append(td_risk("K30"))
    if "K26" not in ids:
        docs.append(td_plant("K26"))

    sections = guide_shell(ex, theme["k_activity"], theme.get("k_scope", "K26"), "K48", "K30")
    for hs in theme["hazard_sections"](ex):
        sections.append(hs)
    sections += controls_sections(ex, theme["control_map"])
    sections.append(legal_section(ex, theme["legal_topics"]))
    add_risk_tail(sections, ex, "K30", theme["overall"], theme["overall_topics"], theme["overall_implies"])
    return finish(hid, items, docs, gg, sections, theme["cross"], deepcopy(COMMON_EQ) + theme.get("extra_eq", []),
                  hits, news, theme.get("deviations", []), theme["scope_hint"], ex.get("activity") or "missing")


# ---- hira_4 electrical actuators ----
def build_hira_4():
    return build_generic("hira_4", {
        "cache": [
            ("electric-actuator", "Electric actuator",
             ["Motor-driven actuators position valves/dampers; electrical isolation and earthing are required before work.",
              "Only qualified persons should work on electrical installations (CEA/OSHA practice)."],
             [S["electric"], S["cea"]]),
            ("occupational-noise-hearing", "Occupational noise", ["Hearing PPE for industrial noise."], [S["noise"]]),
        ],
        "reuse": ["sg-18-ppe", "sg-04-permit-to-work"],
        "k_activity": "K01",
        "scope_hint": "all zones of plant",
        "items": lambda ex: [
            item("K01", "Maintenance of electrical actuators of control valves/dampers", "system", "in_hira", "Whole activity.", "detail",
                 ["electric actuator maintenance"], found_in={"section": "1.0", "quote": ex["activity"]}, prerequisites=["K02"]),
            item("K02", "Electrical actuator", "equipment", "in_hira", "Device maintained.", "detail",
                 ["electric valve actuator"], found_in={"section": "1.0", "quote": "electrical control valves"}, prerequisites=["K03"]),
            item("K03", "Electrical supply / isolation", "equipment", "in_hira", "Must isolate supply.", "detail",
                 ["electrical isolation LOTO"], found_in={"section": "6.0 h3 c1", "quote": "Electrical supply is to be isolated"}),
            item("K05", "Noise", "hazard", "in_hira", "H1 hearing loss.", "detail", ["noise"], found_in={"section": "5.0", "quote": "Noise"}),
            item("K06", "Mechanical handling (implied H2)", "hazard", "prerequisite", "H2 isolation from actuator / gloves.", "explain",
                 ["manual handling actuator"], needed_by=["K12"]),
            item("K07", "Electric shock (implied H3)", "hazard", "prerequisite", "H3 electrical controls.", "detail",
                 ["electric shock actuator"], needed_by=["K13", "K14"]),
            item("K09", "Pre-job talk", "control", "in_hira", "Briefing.", "explain", ["toolbox"], found_in={"section": "6.0 h1 c1", "quote": "Safety aspects"}),
            item("K10", "Ear plugs", "control", "in_hira", "Hearing PPE.", "explain", ["ear plugs"], found_in={"section": "6.0 h1 c2", "quote": "ear plugs"}),
            item("K12", "Isolate valve from actuator / gloves", "control", "in_hira", "H2 controls.", "explain", ["isolate actuator"], found_in={"section": "6.0 h2", "quote": "Isolation of the control valve from actuator"}),
            item("K13", "Electrical isolation / permit / qualified / earthing / insulated tools", "control", "in_hira", "H3 electrical controls.", "detail",
                 ["electrical isolation earthing insulated tools"], found_in={"section": "6.0 h3", "quote": "Electrical supply is to be isolated"}),
            item("K20", "CEA / electrical safety practice", "standard", "prerequisite", "Electrical work standards.", "explain",
                 ["CEA electrical safety"], needed_by=["K13"]),
            item("K30", "Risk rating method", "method", "in_hira", "Risk sections weak/missing.", "explain", ["RAL"], found_in={"section": "8.0/9.0", "quote": "missing"}),
            item("K26", "integrated steel plant", "system", "prerequisite", "Root.", "explain", ["steel plant"], needed_by=["K01"], stop_reason="one_sentence_explainable"),
        ],
        "docs": lambda: [
            td("K01", "Electrical actuator maintenance", "system",
               "Maintain or replace electric actuators on control valves and dampers.",
               "Restores powered valve/damper positioning.",
               "Plant-wide where electric actuators are used.",
               [S["electric"], S["cea"]],
               how_it_works="Electrically isolate, permit, use qualified people, earth, insulated tools, separate actuator as needed, restore.",
               hazards_to_people=["Noise", "Shock/burns", "Handling injuries"],
               usual_safeguards=["LOTO", "PPE", "Qualified workers"],
               why_humans_work_on_it="Actuator failures and planned replacement.",
               failure_modes=["Live work → shock"],
               operating_conditions=[]),
            td("K02", "Electrical actuator", "equipment",
               "Motor-driven device that positions a valve or damper.",
               "Provides remote powered actuation.",
               "On control valves/dampers.",
               [S["electric"]],
               how_it_works="Electric motor and gearing drive the stem; limit switches stop travel.",
               hazards_to_people=["Shock if energised", "Pinch on moving parts"],
               failure_modes=["Motor fault", "Gear jam"],
               usual_safeguards=["Isolate electrical supply before opening"],
               why_humans_work_on_it="Repair/replacement.",
               operating_conditions=[]),
            td("K03", "Electrical supply isolation", "equipment",
               "Means to disconnect electrical energy from the actuator.",
               "Creates a safe electrical work boundary.",
               "MCC/local isolator/panel.",
               [S["cea"], S["hsg253"]],
               how_it_works="Open isolator, lock/tag, prove dead.",
               hazards_to_people=["Shock if not proven dead"],
               failure_modes=["Wrong circuit isolated"],
               usual_safeguards=["Prove-dead test", "Earthing"],
               why_humans_work_on_it="Required every electrical maintenance job.",
               operating_conditions=[]),
            td_noise("K05"),
            td("K06", "Equipment handling injury", "hazard",
               "Cuts/strains when handling actuators and tools.",
               "Explains H2 gloves/isolation-from-actuator controls.",
               "At the valve/actuator assembly.",
               [S["manual"]], hazards_to_people=["Cuts", "sprain"], usual_safeguards=["Gloves", "Proper tools"]),
            td("K07", "Electric shock / burns", "hazard",
               "Contact with live conductors causing shock or burns.",
               "Explains H3 electrical controls.",
               "Inside actuators, JBs, panels.",
               [S["cea"]],
               hazards_to_people=["Shock", "burns"],
               usual_safeguards=["Isolate", "Prove dead", "Insulated tools", "Qualified persons"]),
            td_brief("K09"),
            td("K10", "Ear plugs", "control", "Hearing PPE.", "Reduces noise dose.", "Noise zones.", [S["noise"]], how_it_works="Insert correctly."),
            td("K12", "Isolate actuator / gloves", "control",
               "Separate control valve from actuator as required and use hand gloves.",
               "Reduces unexpected movement and handling injury.",
               "At valve/actuator coupling.",
               [S["electric"]], how_it_works="Mechanically disconnect after energy isolation; wear gloves."),
            td("K13", "Electrical safe work controls", "control",
               "Isolate supply, take clearance, use PPE, allow only qualified people, earth equipment, use insulated tools.",
               "Prevents shock/burns during electrical work.",
               "At electrical isolators and actuator terminals.",
               [S["cea"], S["hsg253"]], how_it_works="LOTO, permit, prove dead, earth, insulated tools, PPE."),
            td("K20", "CEA electrical safety regulations (context)", "standard",
               "Indian CEA safety-and-supply regulations underpin safe work on electrical apparatus.",
               "Legal/practice backdrop for isolation and competence.",
               "Electrical installations in factories.",
               [S["cea"]],
               standard_extras={"issuer": "Central Electricity Authority", "version_or_date": "Measures relating to Safety and Electric Supply (as published)",
                                "who_it_applies_to": "Electrical installations/apparatus", "clause_summary": "Safe handling of electric supply lines and apparatus.",
                                "link": S["cea"]["url"]}),
        ],
        "hazard_sections": lambda ex: [
            sn("5.0 Hazard identification, Hazard 1", ex["sections"]["5.0_hazards"]["text"],
               "Noise can cause hearing loss.", ["K05.hazards_to_people"], ["dB measurements"]),
            sn("5.0 Hazard identification (extract gap – hazards 2–3)",
               "(controls for H2–H3; identification rows missing)",
               "H2 handling and H3 electrical shock are implied by controls; risk ratings section missing in extract.",
               ["K06.one_line", "K07.one_line"], ["Authoritative hazard text", "Risk ratings"],
               ["[inference from K13.how_it_works, K07.hazards_to_people] Hazard 3 is electrical energy."]),
        ],
        "control_map": [
            (1, 1, ["K09.one_line"], ["Checklist"], None, "Pre-job safety discussion."),
            (1, 2, ["K10.how_it_works", "K05.hazards_to_people"], ["Spec"], None, "Use ear plugs."),
            (2, 1, ["K12.how_it_works"], ["Coupling method"], None, "Isolate control valve from actuator."),
            (2, 2, ["K12.how_it_works", "K40.definition"], ["Glove type"], None, "Use hand gloves."),
            (3, 1, ["K13.how_it_works", "K03.how_it_works"], ["Isolator ID"], None, "Isolate electrical supply."),
            (3, 2, ["K13.how_it_works", "K46.definition"], ["Permit form"], None, "Take clearance/permit."),
            (3, 3, ["K13.how_it_works", "K40.definition"], ["PPE list"], None, "Use PPEs."),
            (3, 4, ["K13.how_it_works", "K20.one_line"], ["Competency standard"], None, "Qualified people only."),
            (3, 5, ["K13.how_it_works"], ["Earthing method"], None, "Proper earthing."),
            (3, 6, ["K13.how_it_works"], ["Tool standard"], None, "Use insulated tools."),
        ],
        "legal_topics": ["K20.standard_extras"],
        "overall": "Electric actuator work: noise plus implied handling and shock hazards. Controls emphasise electrical isolation, permit, competence, earthing, insulated tools, and PPE. Risk assessment/ratings largely missing in extract — reported as missing, not invented (R7).",
        "overall_topics": ["K01.how_it_works", "K07.hazards_to_people", "K13.how_it_works", "K30.how_it_works"],
        "overall_implies": ["[inference from K07.hazards_to_people, K13.how_it_works] Prove-dead electrical isolation is central despite missing ratings.",
                           "[inference from K05.one_line, K30.one_line] Extract deviations: missing legal/risk/ratings fields."],
        "cross": [
            {"claim": "H3 controls address shock", "check": "K13 vs K07", "result": "consistent"},
            {"claim": "Risk ratings support acceptance", "check": "Ratings missing", "result": "cannot_tell"},
            {"claim": "H2/H3 hazards identified", "check": "Only H1 listed", "result": "questionable"},
        ],
        "deviations": ["legal_or_other, risk_assessment, risk_ratings missing/empty", "Only hazard 1 identified"],
    })


if __name__ == "__main__":
    codes = []
    for fn in (build_hira_3, build_hira_4):
        codes.append(fn())
    print("PARTIAL", RESULTS)
    # Continue with 5-10 in same process via second stage
    raise SystemExit(0 if all(c == 0 for c in codes) else 1)
