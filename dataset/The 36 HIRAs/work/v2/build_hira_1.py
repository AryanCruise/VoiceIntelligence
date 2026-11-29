"""Emit output_v2/hira_1 artifacts and supporting work/v2 logs for hira_1."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent
V2 = ROOT / "work" / "v2"
OUT = ROOT / "output_v2" / "hira_1"
OUT.mkdir(parents=True, exist_ok=True)

DATE = "2026-11-29"

# URLs opened this run
U = {
    "steel_rinl": "https://steel.gov.in/sites/default/files/RINL%2C%20EIL%2C%20BSLC%20and%20OMDC.pdf",
    "steel_sg_page": "https://steel.gov.in/safety-guidelines-iron-steel-sector",
    "steel_sg_book": "https://www.steel.gov.in/sites/default/files/2025-02/Safety%20Guidelines%20For%20Iron%20%26%20Steel%20Sector.pdf",
    "fac_sch2": "https://mynation.net/laws/bare-acts/factoriesact/fac-sch2.htm",
    "dgfasli_fa": "https://dgfasli.gov.in/public/Admin/Cms/AllPdf/factories-act-1948.pdf",
    "egazette": "https://egazette.gov.in/WriteReadData/2025/267884.pdf",
    "pib": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2200433",
    "indiacode_osh": "https://www.indiacode.nic.in/handle/123456789/22041?locale=en",
    "niosh_co": "https://www.cdc.gov/niosh/npg/npgd0105.html",
    "niosh_idlh": "https://www.cdc.gov/niosh/idlh/630080.html",
    "ifrf_bfg": "https://ifrf.net/research/handbook/what-is-the-composition-of-blast-furnace-gas-bfg/",
    "stelco_bfg": "https://stelco.com/wp-content/uploads/2025/09/Stelco-SDS-Blast-Furnace-Gas.pdf",
    "mdpi_cog": "https://www.mdpi.com/1996-1073/17/19/4804",
    "pmc_conv": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9317860/",
    "control_dp": "https://control.com/textbook/continuous-pressure-measurement/differential-pressure-transmitters/",
    "yoko_impulse": "https://www.yokogawa.com/pdf/provide/E/GW/IM/0000023634/0/IM01C25A01-01EN.pdf",
    "ccohs_ns": "https://www.ccohs.ca/oshanswers/safety_haz/hand_tools/nonsparking.html",
    "osha_tools": "https://www.osha.gov/sites/default/files/publications/OSHA3080.pdf",
    "osha_hazcom": "https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200",
    "osha_twa": "https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1000",
    "osha_otm": "https://www.osha.gov/otm/section-2-health-hazards/chapter-1",
    "uk_meg": "https://assets.publishing.service.gov.uk/media/5a81774ce5274a2e87dbdc78/Reg_60_response_dated_02-09-13.pdf",
}


def dump(path: Path, data) -> None:
    path.write_text(
        yaml.dump(data, sort_keys=False, allow_unicode=True, width=100, default_flow_style=False),
        encoding="utf-8",
    )


def src(url: str, publisher: str) -> dict:
    return {"url": url, "publisher": publisher}


# --- term decisions ---
decisions = {
    "hira": "hira_1",
    "decisions": [
        {"old_id": "K01", "term": "Maintenance / Replacement of field instruments in poisonous / hazardous gas systems", "decision": "DROP", "reason": "Whole-activity sentence lives in hira.yaml context; not a reusable concept term."},
        {"old_id": "K02", "term": "Steel plant fuel gas systems", "decision": "KEEP", "as": "T02", "key": "fuel-gas-system", "reason": "Reusable system concept linking the four gases."},
        {"old_id": "K03", "term": "pressure transmitters", "decision": "KEEP", "as": "T03", "key": "pressure-transmitter", "reason": "Named equipment."},
        {"old_id": "K04", "term": "differential pressure transmitters", "decision": "KEEP", "as": "T04", "key": "differential-pressure-transmitter", "reason": "Named equipment."},
        {"old_id": "K05", "term": "switches", "decision": "KEEP", "as": "T05", "key": "process-switch", "reason": "Named equipment class in activity."},
        {"old_id": "K06", "term": "Analyzer", "decision": "KEEP", "as": "T06", "key": "process-analyzer", "reason": "Named equipment; plant type not stated."},
        {"old_id": "K07", "term": "impulse lines", "decision": "KEEP", "as": "T07", "key": "impulse-line", "reason": "Central to isolation/drain controls."},
        {"old_id": "K08", "term": "portable monitor", "decision": "KEEP", "as": "T08", "key": "portable-co-monitor", "reason": "Named control equipment for CO."},
        {"old_id": "K09", "term": "Coke oven gas", "decision": "KEEP", "as": "T09", "key": "coke-oven-gas", "reason": "Named substance."},
        {"old_id": "K10", "term": "Blast furnace gas", "decision": "KEEP", "as": "T10", "key": "blast-furnace-gas", "reason": "Named substance."},
        {"old_id": "K11", "term": "Converter gas", "decision": "KEEP", "as": "T11", "key": "converter-gas", "reason": "Named substance."},
        {"old_id": "K12", "term": "Mixed gas", "decision": "KEEP", "as": "T12", "key": "mixed-gas", "reason": "Named substance."},
        {"old_id": "K13", "term": "Carbon Monoxide (CO)", "decision": "KEEP", "as": "T13", "key": "carbon-monoxide", "reason": "Core toxic component."},
        {"old_id": "K14", "term": "Exposure to leakage of gases", "decision": "DROP", "reason": "Hazard sentence lives in hira.yaml H1."},
        {"old_id": "K15", "term": "Equipment Handling", "decision": "DROP", "reason": "Hazard sentence lives in hira.yaml H2."},
        {"old_id": "K16", "term": "Slip & Fall", "decision": "KEEP", "as": "T14", "key": "slip-and-fall", "reason": "Reusable hazard concept beyond one HIRA sentence."},
        {"old_id": "K17", "term": "Isolate the transmitter from process line", "decision": "KEEP", "as": "T15", "key": "instrument-isolation", "reason": "Reusable control method."},
        {"old_id": "K18", "term": "Shutdown / isolation of the impulse lines and draining", "decision": "MERGE", "into": "T07/T15", "reason": "Covered by impulse-line + instrument-isolation concepts."},
        {"old_id": "K19", "term": "Measuring CO with portable monitor", "decision": "MERGE", "into": "T08", "reason": "Method of using portable CO monitor."},
        {"old_id": "K20", "term": "CO concentration less than 50 ppm TWA", "decision": "MERGE", "into": "T13/T16", "reason": "Numeric limit belongs on CO and TWA terms."},
        {"old_id": "K21", "term": "Limiting exposure to 15 minutes", "decision": "DROP", "reason": "HIRA-specific control text in C1g; not a standalone concept beyond STEL note."},
        {"old_id": "K22", "term": "Non-sparking tools or grease applied tools", "decision": "KEEP", "as": "T17", "key": "non-sparking-tool", "reason": "Reusable control concept."},
        {"old_id": "K23", "term": "Second Schedule Factories Act CO 50 ppm TWA", "decision": "KEEP", "as": "T18", "key": "factories-act-second-schedule", "reason": "Legal standard."},
        {"old_id": "K24", "term": "Section 36 Factories Act", "decision": "KEEP", "as": "T19", "key": "factories-act-section-36", "reason": "Legal standard."},
        {"old_id": "K25", "term": "SG-21", "decision": "KEEP", "as": "T20", "key": "sg-21-fuel-gases", "reason": "Cited guideline."},
        {"old_id": "K26", "term": "integrated steel plant", "decision": "KEEP", "as": "T01", "key": "integrated-steel-plant", "reason": "Plant context for RINL/VSP."},
        {"old_id": "K27", "term": "Instrumentation Department / C&I", "decision": "KEEP", "as": "T21", "key": "instrumentation-department", "reason": "Department named; C&I plant-internal."},
        {"old_id": "K28", "term": "Safety aspects including behavior aspects discussed", "decision": "DROP", "reason": "Control sentence in C1a."},
        {"old_id": "K29", "term": "Clearance / Permission from competent authority", "decision": "KEEP", "as": "T22", "key": "work-clearance", "reason": "Reusable permission concept; competent authority plant-internal."},
        {"old_id": "K30", "term": "Usage of all applicable PPEs", "decision": "MERGE", "into": "T23", "reason": "PPE term covers this."},
        {"old_id": "K31", "term": "Following guidelines of MSDS", "decision": "MERGE", "into": "T24", "reason": "MSDS/SDS term covers this."},
        {"old_id": "K32", "term": "Housekeeping, Caution boards, Training, hand rails", "decision": "DROP", "reason": "Control sentence in C3a; keep caution-board/handrail as needed via slip term."},
        {"old_id": "K33", "term": "SG-18", "decision": "KEEP", "as": "T25", "key": "sg-18-ppe", "reason": "Cited guideline."},
        {"old_id": "K34", "term": "MSDS", "decision": "KEEP", "as": "T24", "key": "safety-data-sheet", "reason": "Method/document type."},
        {"old_id": "K35", "term": "Risk assessment ratings / RAL", "decision": "KEEP", "as": "T26", "key": "ral", "reason": "Acronym in ratings; plant-internal meaning."},
        {"old_id": "K36", "term": "process line", "decision": "KEEP", "as": "T27", "key": "process-line", "reason": "Needed for isolation wording."},
        {"old_id": "K37", "term": "TWA", "decision": "KEEP", "as": "T16", "key": "time-weighted-average", "reason": "Acronym in control/legal."},
        {"old_id": "K38", "term": "PPE", "decision": "KEEP", "as": "T23", "key": "personal-protective-equipment", "reason": "Acronym/control."},
        {"old_id": "K39", "term": "CO", "decision": "MERGE", "into": "T13", "reason": "Alias of carbon monoxide."},
        {"old_id": "K40", "term": "MSDS acronym", "decision": "MERGE", "into": "T24", "reason": "Same as SDS/MSDS term."},
        {"old_id": "K41", "term": "RAL", "decision": "MERGE", "into": "T26", "reason": "Same as RAL term."},
        {"old_id": "K42", "term": "OH&S", "decision": "KEEP", "as": "T28", "key": "occupational-health-and-safety", "reason": "Acronym in conclusion."},
        {"old_id": "K43", "term": "QSHE", "decision": "KEEP", "as": "T29", "key": "qshe", "reason": "Document prefix; plant-internal expansion."},
        {"old_id": "K44", "term": "C&I", "decision": "KEEP", "as": "T30", "key": "c-and-i", "reason": "In document ID; plant-internal."},
        {"old_id": "K45", "term": "competent authority", "decision": "KEEP", "as": "T31", "key": "competent-authority", "reason": "Role named; identity not stated."},
        {"old_id": "K46", "term": "contract workmen", "decision": "KEEP", "as": "T32", "key": "contract-workman", "reason": "People at risk."},
        {"old_id": "K47", "term": "Instrumentation department employees", "decision": "MERGE", "into": "T21", "reason": "Covered by department term."},
        # Added
        {"old_id": "NEW", "term": "RINL / VSP", "decision": "ADD", "as": "T33", "key": "rinl-vsp", "reason": "Organisation header."},
        {"old_id": "NEW", "term": "HIRA", "decision": "ADD", "as": "T34", "key": "hira", "reason": "Document type jargon."},
        {"old_id": "NEW", "term": "ppm", "decision": "ADD", "as": "T35", "key": "parts-per-million", "reason": "Unit in controls/legal."},
        {"old_id": "NEW", "term": "STEL", "decision": "ADD", "as": "T36", "key": "short-term-exposure-limit", "reason": "Needed to explain Second Schedule 15-min limit vs HIRA 15-min cap."},
        {"old_id": "NEW", "term": "Factories Act 1948", "decision": "ADD", "as": "T37", "key": "factories-act-1948", "reason": "Cited Act; status note vs OSHWC Code."},
        {"old_id": "NEW", "term": "OSHWC Code 2020", "decision": "ADD", "as": "T38", "key": "oshwc-code-2020", "reason": "Current-status note for Factories Act citations."},
        {"old_id": "NEW", "term": "gas poisoning", "decision": "ADD", "as": "T39", "key": "gas-poisoning", "reason": "Harm wording / user vocabulary."},
    ]
}
dump(V2 / "hira_1_term_decisions.yaml", decisions)

# --- verification log ---
verification = {
    "hira": "hira_1",
    "date": DATE,
    "entries": [
        {"key": "rinl-vsp", "searched": "RINL Visakhapatnam Steel Plant", "url": U["steel_rinl"], "confirmed": "Ministry of Steel brief: RINL is corporate entity of Visakhapatnam Steel Plant, shore-based integrated steel plant.", "date": DATE},
        {"key": "integrated-steel-plant", "searched": "integrated steel plant RINL", "url": U["steel_rinl"], "confirmed": "RINL/VSP described as integrated steel plant with iron and steelmaking activities.", "date": DATE},
        {"key": "sg-21-fuel-gases", "searched": "SG-21 Handling of Fuel Gases Ministry of Steel", "url": U["steel_sg_book"], "confirmed": "Doc SG/21 Handling Fuel Gas, effective 14.10.2019; covers BFG, COG, LDG, MG, LPG; CO toxicity and non-sparking tools; CO check <=50 ppm for hot work.", "date": DATE},
        {"key": "sg-21-fuel-gases", "searched": "Ministry of Steel safety guidelines page", "url": U["steel_sg_page"], "confirmed": "25 safety guidelines for Iron & Steel Sector published; book downloadable from Ministry site.", "date": DATE},
        {"key": "sg-18-ppe", "searched": "SG-18 PPE Management", "url": U["steel_sg_book"], "confirmed": "Doc SG/18 Personal Protective Equipment (PPEs) Management, effective 14.10.2019; outlines PPE usage/handling/maintenance.", "date": DATE},
        {"key": "factories-act-second-schedule", "searched": "Factories Act Second Schedule carbon monoxide", "url": U["fac_sch2"], "confirmed": "Schedule II entry 27 Carbon monoxide: TWA 50 ppm / 55 mg/m3; STEL 400 ppm / 440 mg/m3.", "date": DATE},
        {"key": "factories-act-1948", "searched": "Factories Act 1948 PDF DGFASLI", "url": U["dgfasli_fa"], "confirmed": "Official Act text includes Section 41F pointing to Second Schedule for exposure limits; Section 36 on dangerous fumes/gases.", "date": DATE},
        {"key": "factories-act-section-36", "searched": "Factories Act Section 36", "url": U["dgfasli_fa"], "confirmed": "Section 36 requires confined-space egress and, before entry, atmosphere within permissible limits plus competent-person certificate or breathing apparatus with lifeline.", "date": DATE},
        {"key": "oshwc-code-2020", "searched": "OSHWC Code 2020 commencement Factories Act repeal", "url": U["egazette"], "confirmed": "S.O. 5321(E) appoints 21 November 2025 as date OSHWC Code 2020 comes into force.", "date": DATE},
        {"key": "oshwc-code-2020", "searched": "Labour Codes in force PIB", "url": U["pib"], "confirmed": "PIB: four Labour Codes including OSHWC Code 2020 came into force on 21.11.2025.", "date": DATE},
        {"key": "oshwc-code-2020", "searched": "OSHWC Code India Code", "url": U["indiacode_osh"], "confirmed": "India Code lists Act 37 of 2020 with enforcement date 21-11-2025; includes Section 143 Repeal and Savings.", "date": DATE},
        {"key": "carbon-monoxide", "searched": "NIOSH carbon monoxide", "url": U["niosh_co"], "confirmed": "CO colorless odorless gas; OSHA PEL TWA 50 ppm; IDLH 1200 ppm; LEL 12.5% UEL 74%; relative density 0.97; symptoms headache nausea dizziness.", "date": DATE},
        {"key": "carbon-monoxide", "searched": "NIOSH IDLH carbon monoxide", "url": U["niosh_idlh"], "confirmed": "Revised IDLH 1200 ppm; substance colorless odorless.", "date": DATE},
        {"key": "blast-furnace-gas", "searched": "blast furnace gas composition IFRF", "url": U["ifrf_bfg"], "confirmed": "BFG by-product of blast furnaces; main combustibles CO and H2; example plants ~20-26% CO, large N2/CO2 fraction.", "date": DATE},
        {"key": "blast-furnace-gas", "searched": "blast furnace gas SDS flammable limits", "url": U["stelco_bfg"], "confirmed": "SDS: CO about 19-25%; flammable; explosive limits 27%-75%; vapor density air=1 about 1.02; odor not reliable warning.", "date": DATE},
        {"key": "coke-oven-gas", "searched": "coke oven gas composition", "url": U["mdpi_cog"], "confirmed": "Purified COG typically high H2 (~54-59%) and CH4 (~24-28%) with CO ~5-8%; flammable and toxic.", "date": DATE},
        {"key": "coke-oven-gas", "searched": "SG-21 COG properties", "url": U["steel_sg_book"], "confirmed": "SG/21 table: COG toxic, inflammable; CO 6-10%; LEL 6% HEL 31%; smell burning tar/rotten egg/fish.", "date": DATE},
        {"key": "converter-gas", "searched": "converter gas BOFG composition", "url": U["pmc_conv"], "confirmed": "Crude BOFG/converter gas about 56-70% CO, plus N2/CO2/H2; low-medium calorific fuel by-product of oxygen converter.", "date": DATE},
        {"key": "converter-gas", "searched": "SG-21 LDG properties", "url": U["steel_sg_book"], "confirmed": "SG/21 LDG (converter/LD gas): extremely toxic, inflammable; CO 60-70%; LEL 15% HEL 72%; odourless.", "date": DATE},
        {"key": "mixed-gas", "searched": "mixed gas steel plant MEG", "url": U["uk_meg"], "confirmed": "Integrated works blend BFG/BOS/COG in mixing station to controlled calorific mixed gas for plant consumers.", "date": DATE},
        {"key": "mixed-gas", "searched": "SG-21 MG properties", "url": U["steel_sg_book"], "confirmed": "SG/21 MG (mixtures): highly toxic, inflammable; CO 10-60% depending on composition; odourless.", "date": DATE},
        {"key": "differential-pressure-transmitter", "searched": "differential pressure transmitter principle", "url": U["control_dp"], "confirmed": "DP transmitter senses pressure difference between high and low ports and outputs a signal for the calibrated range.", "date": DATE},
        {"key": "impulse-line", "searched": "impulse piping pressure transmitter", "url": U["yoko_impulse"], "confirmed": "Impulse piping conveys process pressure to transmitter; gas collection or drain plugging causes measurement error; H/L sides for DP.", "date": DATE},
        {"key": "pressure-transmitter", "searched": "pressure transmitter impulse piping Rosemount/Yokogawa manuals", "url": U["yoko_impulse"], "confirmed": "Pressure/DP transmitters connect to process via impulse piping; installation must keep pressure path clear.", "date": DATE},
        {"key": "non-sparking-tool", "searched": "non-sparking tools CCOHS", "url": U["ccohs_ns"], "confirmed": "Non-sparking tools made of brass/bronze/copper alloys; reduce but do not eliminate spark risk; used where flammable vapours/gases present.", "date": DATE},
        {"key": "non-sparking-tool", "searched": "OSHA hand tools spark-resistant", "url": U["osha_tools"], "confirmed": "OSHA booklet: where flammable gases present, spark-resistant non-ferrous tools should be used.", "date": DATE},
        {"key": "safety-data-sheet", "searched": "OSHA SDS MSDS Hazard Communication", "url": U["osha_hazcom"], "confirmed": "Employers must have SDS for each hazardous chemical; SDS is the current document formerly often called MSDS.", "date": DATE},
        {"key": "time-weighted-average", "searched": "OSHA 8-hour TWA", "url": U["osha_twa"], "confirmed": "8-hour TWA is average airborne exposure over any 8-hour work shift; formula weights concentration by duration.", "date": DATE},
        {"key": "short-term-exposure-limit", "searched": "OSHA STEL definition", "url": U["osha_otm"], "confirmed": "STEL is a 15-minute TWA exposure that must not be exceeded during the workday.", "date": DATE},
        {"key": "personal-protective-equipment", "searched": "SG-18 PPE and OSHA tools booklet context", "url": U["steel_sg_book"], "confirmed": "SG/18 defines PPE as equipment/clothing protecting the wearer; last line of defence after other controls.", "date": DATE},
        {"key": "parts-per-million", "searched": "Factories Act Schedule II ppm definition", "url": U["fac_sch2"], "confirmed": "ppm defined as parts of vapour or gas per million parts of contaminated air by volume.", "date": DATE},
        {"key": "fuel-gas-system", "searched": "SG-21 fuel gases scope", "url": U["steel_sg_book"], "confirmed": "SG/21 covers handling BFG, COG, LDG and mixtures (MG) and LPG/propane in iron and steel industry.", "date": DATE},
    ],
}
dump(V2 / "hira_1_verification.yaml", verification)

# --- unverified ---
unverified = """# Unverified terms

Plant-internal or web-unconfirmable terms. Format per entry:

- hira_id | key | reason

- hira_1 | qshe | Prefix in document reference QSHE-H-C&I-G-01; expansion not stated in HIRA and not confirmed from an authoritative public expansion in this run.
- hira_1 | c-and-i | Segment in document ID; HIRA does not expand C&I; treated as plant-internal instrumentation labelling.
- hira_1 | ral | Rating label "RAL - 4" appears in risk table; HIRA does not define RAL scale or required actions.
- hira_1 | competent-authority | Named in clearance control; role title/person and permit form not stated in HIRA.
- hira_1 | instrumentation-department | Department named on form; internal structure and competencies not published in HIRA.
- hira_1 | process-analyzer | HIRA says "Analyzer" without type; specific analyser technology not stated.
- hira_1 | process-switch | HIRA says "switches" without type; trip/alarm function not detailed.
"""
(V2 / "unverified_terms.md").write_text(unverified, encoding="utf-8")

# --- registry ---
registry_terms = [
    {"key": "integrated-steel-plant", "name": "integrated steel plant", "kind": "system", "aliases": ["ISP", "shore-based integrated steel plant"]},
    {"key": "fuel-gas-system", "name": "fuel gas system", "kind": "system", "aliases": ["poisonous / hazardous gas systems", "fuel gas services"]},
    {"key": "pressure-transmitter", "name": "pressure transmitter", "kind": "equipment", "aliases": ["PT", "pressure transmitters"]},
    {"key": "differential-pressure-transmitter", "name": "differential pressure transmitter", "kind": "equipment", "aliases": ["DP transmitter", "DPT", "differential pressure transmitters", "d/p transmitter"]},
    {"key": "process-switch", "name": "process switch", "kind": "equipment", "aliases": ["switches", "instrument switch"]},
    {"key": "process-analyzer", "name": "process analyzer", "kind": "equipment", "aliases": ["Analyzer", "analyser", "gas analyzer"]},
    {"key": "impulse-line", "name": "impulse line", "kind": "equipment", "aliases": ["impulse lines", "impulse piping", "impulse tubing"]},
    {"key": "portable-co-monitor", "name": "portable carbon monoxide monitor", "kind": "equipment", "aliases": ["portable monitor", "portablemonitor", "portable CO monitor", "CO detector"]},
    {"key": "coke-oven-gas", "name": "coke oven gas", "kind": "substance", "aliases": ["COG", "CO gas", "coke-oven gas"]},
    {"key": "blast-furnace-gas", "name": "blast furnace gas", "kind": "substance", "aliases": ["BFG", "BF gas", "blast-furnace gas"]},
    {"key": "converter-gas", "name": "converter gas", "kind": "substance", "aliases": ["LDG", "LD gas", "BOF gas", "BOFG", "basic oxygen furnace gas"]},
    {"key": "mixed-gas", "name": "mixed gas", "kind": "substance", "aliases": ["MG", "mixed enhanced gas", "MEG", "fuel gas mixture"]},
    {"key": "carbon-monoxide", "name": "carbon monoxide", "kind": "substance", "aliases": ["CO", "Carbon Monoxide", "Carbon Mono Oxide", "monoxide"]},
    {"key": "slip-and-fall", "name": "slip and fall", "kind": "hazard", "aliases": ["Slip & Fall", "slip", "fall"]},
    {"key": "instrument-isolation", "name": "instrument isolation", "kind": "method", "aliases": ["isolate the transmitter", "isolation from process line"]},
    {"key": "time-weighted-average", "name": "time-weighted average", "kind": "acronym", "aliases": ["TWA", "Time Weighted Average", "Time WeightedAverage", "8-hour TWA"]},
    {"key": "non-sparking-tool", "name": "non-sparking tool", "kind": "equipment", "aliases": ["Non-sparking tools", "spark-resistant tools", "grease applied tools"]},
    {"key": "factories-act-second-schedule", "name": "Factories Act Second Schedule", "kind": "standard", "aliases": ["second Schedule", "Schedule II", "Second Schedule of the Factories Act 1948"]},
    {"key": "factories-act-section-36", "name": "Factories Act Section 36", "kind": "standard", "aliases": ["Section 36 of factories act 1948"]},
    {"key": "sg-21-fuel-gases", "name": "SG-21 Handling of Fuel Gases", "kind": "standard", "aliases": ["SG-21", "SG/21", "Handling of Fuel Gases"]},
    {"key": "instrumentation-department", "name": "Instrumentation Department", "kind": "role", "aliases": ["Instrumentation department", "Instrumentation department employees"]},
    {"key": "work-clearance", "name": "work clearance", "kind": "method", "aliases": ["Clearance", "Permission", "clearance / permission"]},
    {"key": "personal-protective-equipment", "name": "personal protective equipment", "kind": "control", "aliases": ["PPE", "PPEs"]},
    {"key": "safety-data-sheet", "name": "safety data sheet", "kind": "method", "aliases": ["MSDS", "SDS", "material safety data sheet"]},
    {"key": "sg-18-ppe", "name": "SG-18 PPE Management", "kind": "standard", "aliases": ["SG-18", "SG/18", "Management & use of PPEs"]},
    {"key": "ral", "name": "RAL", "kind": "acronym", "aliases": ["RAL - 4", "risk assessment level"]},
    {"key": "process-line", "name": "process line", "kind": "equipment", "aliases": ["process pipe", "process piping"]},
    {"key": "occupational-health-and-safety", "name": "occupational health and safety", "kind": "acronym", "aliases": ["OH&S", "OHS"]},
    {"key": "qshe", "name": "QSHE", "kind": "acronym", "aliases": ["QSHE document prefix"]},
    {"key": "c-and-i", "name": "C&I", "kind": "acronym", "aliases": ["C and I", "control and instrumentation"]},
    {"key": "competent-authority", "name": "competent authority", "kind": "role", "aliases": ["competent  authority"]},
    {"key": "contract-workman", "name": "contract workman", "kind": "role", "aliases": ["contract workmen", "contractor worker"]},
    {"key": "rinl-vsp", "name": "RINL - VSP", "kind": "system", "aliases": ["RINL", "VSP", "Rashtriya Ispat Nigam Limited", "Visakhapatnam Steel Plant", "Vizag Steel"]},
    {"key": "hira", "name": "HIRA", "kind": "method", "aliases": ["Hazard Identification and Risk Assessment", "hazard identification and assessment of risks and opportunities"]},
    {"key": "parts-per-million", "name": "parts per million", "kind": "acronym", "aliases": ["ppm"]},
    {"key": "short-term-exposure-limit", "name": "short-term exposure limit", "kind": "acronym", "aliases": ["STEL", "15-minute STEL"]},
    {"key": "factories-act-1948", "name": "Factories Act 1948", "kind": "standard", "aliases": ["factories act 1948", "The Factories Act, 1948"]},
    {"key": "oshwc-code-2020", "name": "Occupational Safety, Health and Working Conditions Code 2020", "kind": "standard", "aliases": ["OSHWC Code 2020", "OSH Code 2020"]},
    {"key": "gas-poisoning", "name": "gas poisoning", "kind": "hazard", "aliases": ["Carbon monoxide poisoning", "CO poisoning"]},
]
dump(V2 / "term_registry.yaml", {"terms": registry_terms})

# --- hira.yaml ---
hira = {
    "hira": {
        "id": "hira_1",
        "ref": "QSHE-H-C&I-G-01",
        "title": "MAINTENANCE OF FIELD INSTRUMENTS IN POISONOUS / HAZARDOUS GAS SYSTEMS AND SERVICES",
        "organisation": "RINL - VSP",
        "department": "Instrumentation Department",
        "issue_date": "20-01-2024",
        "revision_note": "revision table empty, revision date blank",
        "context": {
            "summary": (
                "This HIRA covers maintenance or replacement of field instruments "
                "(pressure transmitters, differential pressure transmitters, switches and analyzers) "
                "on coke oven gas, blast furnace gas, converter gas and mixed gas services at RINL - VSP. "
                "The main risk is poisoning or eye/nose/throat irritation if fuel gas containing carbon monoxide leaks during the job; "
                "equipment handling and slip-and-fall are also assessed. "
                "With the listed controls kept in place, the document rates all three hazards very low (RAL - 4) and states the risks are acceptable."
            ),
            "activity": (
                "Workers maintain or replace instruments such as pressure transmitters, differential pressure transmitters, "
                "switches and analyzers that are connected to systems and services carrying coke oven gas, blast furnace gas, "
                "converter gas and mixed gas. The HIRA does not list step-by-step job steps beyond the controls (clearance, "
                "isolation from the process line, impulse-line shutdown/drain, carbon monoxide checks, exposure-time limit, "
                "personal protective equipment and safety data sheet use)."
            ),
            "scope": (
                "Applies in all zones of the plant, for Instrumentation Department employees and contract workmen, "
                "on poisonous/hazardous fuel-gas instrument services named in the activity."
            ),
            "people_at_risk": "Instrumentation department employees & contract workmen.",
            "systems": ["T01", "T02", "T33"],
            "equipment": ["T03", "T04", "T05", "T06", "T07", "T08", "T27"],
            "substances": ["T09", "T10", "T11", "T12", "T13"],
        },
        "hazards": [
            {
                "id": "H1",
                "source_ref": "5.0",
                "situation": "Exposure to leakage of gases",
                "harm": "Gas poisoning, Irritation of eyes, nose, throat",
                "explanation": (
                    "During maintenance or replacement, opening or disturbing transmitters, impulse lines or fittings on "
                    "coke oven gas, blast furnace gas, converter gas or mixed gas can release process gas into the breathing zone. "
                    "Those fuel gases contain carbon monoxide, which can poison a person, and other constituents that can irritate "
                    "eyes, nose and throat."
                ),
                "controls": ["C1a", "C1b", "C1c", "C1d", "C1e", "C1f", "C1g", "C1h", "C1i"],
                "rating": {
                    "likelihood": "Un Likely",
                    "severity": "Slight harm",
                    "category": "Very Low risk",
                    "RAL": "RAL - 4",
                },
            },
            {
                "id": "H2",
                "source_ref": "5.0",
                "situation": "Equipment Handling.",
                "harm": "Cuts. Fracture, sprain",
                "explanation": (
                    "Moving, supporting or working on instruments and related hardware can cut skin or cause fractures and sprains "
                    "if tools, edges or awkward handling injure the worker. The listed control requires proper tools, including "
                    "non-sparking or grease-applied tools."
                ),
                "controls": ["C2a"],
                "rating": {
                    "likelihood": "Very unlikely",
                    "severity": "Moderate harm",
                    "category": "Very low risk",
                    "RAL": "RAL - 4",
                },
            },
            {
                "id": "H3",
                "source_ref": "5.0",
                "situation": "Slip & Fall",
                "harm": "Sprain, cut injury, fracture",
                "explanation": (
                    "Losing footing at the worksite can lead to a slip or fall that causes sprain, cut injury or fracture. "
                    "Controls named are housekeeping, caution boards, training on safe practice and hand rails."
                ),
                "controls": ["C3a"],
                "rating": {
                    "likelihood": "Very unlikely",
                    "severity": "Slight harm",
                    "category": "Very low risk",
                    "RAL": "RAL - 4",
                },
            },
        ],
        "controls": [
            {
                "id": "C1a",
                "hazard": "H1",
                "source_ref": "6.0 a",
                "text": "Safety aspects including behavior aspects are discussed before start of the job.",
                "explanation": "Before work starts, the team talks through safety and expected safe behaviour for this gas-instrument job so people know the hazards and controls.",
            },
            {
                "id": "C1b",
                "hazard": "H1",
                "source_ref": "6.0 b",
                "text": "Clearance /Permission to be taken from competent  authority.",
                "explanation": "Work must not begin until the competent authority gives clearance or permission for the job.",
            },
            {
                "id": "C1c",
                "hazard": "H1",
                "source_ref": "6.0 c",
                "text": "Isolate the transmitter from process line before start of the job.",
                "explanation": "Disconnect or shut off the instrument from the live process line so process gas cannot feed into the device while it is opened or removed.",
            },
            {
                "id": "C1d",
                "hazard": "H1",
                "source_ref": "6.0 d",
                "text": "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job.",
                "explanation": "Take the impulse lines out of service and drain them so trapped gas or fluid is removed before the system is opened.",
            },
            {
                "id": "C1e",
                "hazard": "H1",
                "source_ref": "6.0 e",
                "text": "Measuring the concentration of Carbon Monoxide (CO) gas with properly calibrated portablemonitor before and after isolating impulse lines.",
                "explanation": "Use a calibrated portable carbon monoxide monitor to check the air before and after impulse-line isolation so workers know whether carbon monoxide is present around the job.",
            },
            {
                "id": "C1f",
                "hazard": "H1",
                "source_ref": "6.0 f",
                "text": "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
                "explanation": "The accepted carbon monoxide level for this control is below 50 parts per million on an eight-hour time-weighted-average basis, matching the Factories Act Second Schedule figure cited in the legal section.",
                "values": [
                    {"value": "50", "unit": "ppm", "meaning": "Upper carbon monoxide concentration stated for 8-hour TWA working"},
                    {"value": "8", "unit": "hours", "meaning": "TWA averaging period stated in the control"},
                ],
            },
            {
                "id": "C1g",
                "hazard": "H1",
                "source_ref": "6.0 g",
                "text": "Limiting the time of exposure to 15 minutes",
                "explanation": "Time spent in the exposure situation is capped at 15 minutes. The HIRA does not say how this duration limit combines with the 50 ppm eight-hour TWA rule or with the Second Schedule 400 ppm fifteen-minute STEL.",
                "values": [
                    {"value": "15", "unit": "minutes", "meaning": "Maximum exposure duration stated in this control"},
                ],
            },
            {
                "id": "C1h",
                "hazard": "H1",
                "source_ref": "6.0 h",
                "text": "Usage of all applicable PPEs.",
                "explanation": "Workers must use all personal protective equipment that applies to this job and the gases present. The HIRA does not list the items.",
            },
            {
                "id": "C1i",
                "hazard": "H1",
                "source_ref": "6.0 i",
                "text": "Following guidelines of MSDS for related gas.",
                "explanation": "Follow the material safety data sheet (safety data sheet) for the fuel gas in the line being worked.",
            },
            {
                "id": "C2a",
                "hazard": "H2",
                "source_ref": "6.0 a",
                "text": "Proper tools are to be used (Non-sparking tools or grease applied tools.)",
                "explanation": "Use suitable tools for the handling task, specifically non-sparking tools or tools with grease applied, which reduces hot friction sparks near flammable fuel gas as well as supporting safer mechanical handling.",
            },
            {
                "id": "C3a",
                "hazard": "H3",
                "source_ref": "6.0 a",
                "text": "Housekeeping, Caution boards , Training on safe practice, hand rails",
                "explanation": "Keep the area tidy, post caution boards, train people in safe practice, and provide hand rails so people are less likely to slip or fall.",
            },
        ],
        "legal": [
            {
                "ref": "Factories Act 1948 Second Schedule",
                "source_ref": "7.0 legal 1",
                "text": "The second Schedule of the Factories Act 1948, Carbon Mono Oxide gas 50 ppm TWA.",
                "requires": (
                    "The Second Schedule (under Section 41F) lists workplace exposure limits. For carbon monoxide it sets "
                    "an 8-hour time-weighted average of 50 ppm (55 mg/m3) and a 15-minute short-term exposure limit of 400 ppm (440 mg/m3). "
                    "Note: The Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 and repeals the Factories Act 1948, subject to savings; this HIRA still cites the Factories Act text as written."
                ),
            },
            {
                "ref": "Factories Act 1948 Section 36",
                "source_ref": "7.0 legal 2",
                "text": "Section 36 of factories act 1948 for dangerous fumes and gases.",
                "requires": (
                    "Section 36 deals with precautions against dangerous fumes, gases and similar atmospheres in confined spaces: "
                    "safe means of egress, practicable measures to bring the atmosphere within permissible limits, and either a competent-person written certificate after testing or suitable breathing apparatus with a lifeline held outside. "
                    "Note: The Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 and repeals the Factories Act 1948, subject to savings; this HIRA still cites Section 36 as written."
                ),
            },
            {
                "ref": "SG-21",
                "source_ref": "7.0 a)",
                "text": "a). Safety Guidelines for Iron & Steel Industry  (Handling of Fuel Gases : SG-21)",
                "requires": (
                    "Ministry of Steel guideline SG/21 (Handling Fuel Gas, effective 14.10.2019) sets basic safety requirements for "
                    "blast furnace gas, coke oven gas, LD/converter gas, mixed gas and LPG/propane, covering fire, explosion and gas poisoning controls, "
                    "including carbon monoxide awareness, non-sparking tools and monitoring practices."
                ),
            },
            {
                "ref": "SG-18",
                "source_ref": "7.0 b)",
                "text": "b). Management & use of PPEs. (SG-18)",
                "requires": (
                    "Ministry of Steel guideline SG/18 (Personal Protective Equipment Management, effective 14.10.2019) outlines "
                    "selection, use, handling and maintenance of personal protective equipment for iron and steel workplaces."
                ),
            },
        ],
        "conclusion": {
            "action_plan": (
                "For hazards 1 and 2 and 3 :\n"
                "These risks are considered acceptable\n"
                "No further action is necessary other than to ensure that the controls are maintained."
            ),
            "incident_history": "blank",
            "opportunities": "Nil.",
        },
        "not_stated": [
            "Whether this issue (20-01-2024) is the live current revision; approver and review interval",
            "Step-by-step site procedure for isolate, drain, restore and stop-work triggers",
            "Identity of the competent authority and the clearance/permit form ID",
            "Exact personal protective equipment list including any respirator or gas mask",
            "Controlled safety data sheet references and plant-specific compositions for each gas",
            "How portable monitor readings are judged against the 8-hour 50 ppm TWA wording together with the 15-minute exposure cap",
            "Whether blank incident history means zero incidents or not recorded, and for what period",
            "Definitions of likelihood/severity labels and the meaning of RAL - 4",
            "Named zone list under 'all zones of the plant' and which gas systems run in each",
            "Analyzer and switch types in scope",
            "Emergency response specific to carbon monoxide incidents on this job",
            "Expansion of QSHE and C&I beyond the document ID characters",
        ],
    }
}
dump(OUT / "hira.yaml", hira)


def term(**kwargs):
    return kwargs


terms = {"terms": [
    term(id="T01", key="integrated-steel-plant", name="integrated steel plant", aliases=["ISP", "shore-based integrated steel plant"], kind="system",
         meaning="An integrated steel plant makes iron and steel on one site through linked process units from raw materials to finished steel products.",
         role_here="RINL - VSP is described by the Ministry of Steel as an integrated steel plant; this HIRA applies across plant zones on fuel-gas instrument services.",
         explanation="Integrated works typically share by-product fuel gases between units. This HIRA sits in that plant-wide gas and instrumentation setting.",
         used_in=["context"], needs=["T33"], sources=[src(U["steel_rinl"], "Ministry of Steel (RINL brief)")]),
    term(id="T02", key="fuel-gas-system", name="fuel gas system", aliases=["poisonous / hazardous gas systems", "fuel gas services", "gas systems and services"], kind="system",
         meaning="A fuel gas system carries by-product or other fuel gases used for heating and energy in an iron and steel works.",
         role_here="The instruments in this HIRA sit on systems and services of coke oven gas, blast furnace gas, converter gas and mixed gas.",
         explanation="Ministry of Steel SG/21 covers handling blast furnace gas, coke oven gas, LD/converter gas, their mixtures and liquefied petroleum gas (LPG) or propane because of fire, explosion and poisoning hazards.",
         used_in=["context", "H1"], needs=["T09", "T10", "T11", "T12", "T13"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG book")]),
    term(id="T03", key="pressure-transmitter", name="pressure transmitter", aliases=["PT", "pressure transmitters"], kind="equipment",
         meaning="A pressure transmitter is an instrument that senses process pressure and sends an electrical signal representing that pressure.",
         role_here="Pressure transmitters on the four named fuel-gas services are among the devices maintained or replaced under this HIRA.",
         explanation="Process pressure reaches the transmitter through impulse piping. Opening that path on a fuel-gas service can release gas unless the transmitter is isolated first.",
         used_in=["context", "H1", "C1c"], needs=["T07", "T27"], sources=[src(U["yoko_impulse"], "Yokogawa installation manual")]),
    term(id="T04", key="differential-pressure-transmitter", name="differential pressure transmitter", aliases=["DP transmitter", "DPT", "differential pressure transmitters", "d/p transmitter"], kind="equipment",
         meaning="A differential pressure transmitter measures the difference between two process pressures at its high and low ports and outputs a signal for that difference.",
         role_here="Differential pressure transmitters on the named fuel-gas services are in scope for maintenance or replacement.",
         explanation="Two impulse lines usually feed the high and low ports. Both legs must be isolated and drained before opening on a toxic fuel-gas service.",
         used_in=["context", "H1", "C1c", "C1d"], needs=["T07", "T03"], sources=[src(U["control_dp"], "Control.com textbook"), src(U["yoko_impulse"], "Yokogawa installation manual")]),
    term(id="T05", key="process-switch", name="process switch", aliases=["switches", "instrument switch"], kind="equipment",
         meaning="In instrumentation, a process switch is a field device that changes state at a set process condition such as pressure or level.",
         role_here="The activity lists switches among instruments maintained or replaced on the named fuel-gas services. The HIRA does not state the switch types.",
         used_in=["context"], needs=[], sources=[]),
]}

terms["terms"].extend([
    term(id="T06", key="process-analyzer", name="process analyzer", aliases=["Analyzer", "analyser", "gas analyzer"], kind="equipment",
         meaning="A process analyzer is an instrument that measures composition or another property of a process stream. The HIRA only names Analyzer without stating the type.",
         role_here="Analyzers on the named fuel-gas services are included in the maintenance or replacement activity. Specific analyzer technology is not stated in the HIRA.",
         used_in=["context"], needs=[], sources=[]),
    term(id="T07", key="impulse-line", name="impulse line", aliases=["impulse lines", "impulse piping", "impulse tubing"], kind="equipment",
         meaning="An impulse line is the tubing or piping that carries process pressure from a tap on the process to a pressure or differential pressure instrument.",
         role_here="Controls require shutdown or isolation and draining of impulse lines before the job, and carbon monoxide checks before and after that isolation.",
         explanation="If gas collects or drains plug in impulse piping, pressure is not conveyed correctly and opening the line can release process fluid or gas.",
         used_in=["C1d", "C1e", "H1", "context"], needs=["T03", "T04"], sources=[src(U["yoko_impulse"], "Yokogawa installation manual")]),
    term(id="T08", key="portable-co-monitor", name="portable carbon monoxide monitor", aliases=["portable monitor", "portablemonitor", "portable CO monitor", "CO detector"], kind="equipment",
         meaning="A portable carbon monoxide monitor is a hand-carried instrument that measures carbon monoxide concentration in air, used for spot checks at a worksite.",
         role_here="The HIRA requires measuring carbon monoxide with a properly calibrated portable monitor before and after isolating impulse lines.",
         used_in=["C1e", "C1f", "H1"], needs=["T13", "T35"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21"), src(U["niosh_co"], "NIOSH Pocket Guide")]),
    term(id="T09", key="coke-oven-gas", name="coke oven gas", aliases=["COG", "CO gas", "coke-oven gas"], kind="substance",
         meaning="Coke oven gas is a by-product fuel gas from coke making. After cleaning it is rich in hydrogen and methane and also contains carbon monoxide.",
         role_here="Instruments on coke oven gas systems and services are in the activity scope of this HIRA.",
         explanation="SG/21 lists coke oven gas as toxic and flammable with roughly 6-10% carbon monoxide by volume and a noticeable odour described as burning tar, rotten egg or rotten fish.",
         hazards="Leakage can cause carbon monoxide poisoning and fire or explosion if ignited. Follow the related safety data sheet named in the controls.",
         facts=[
             {"fact": "Typical purified CO volume fraction (SG/21)", "value": "6-10", "unit": "percent by volume", "basis": "SG/21 Table 1 COG", "source_url": U["steel_sg_book"]},
             {"fact": "Lower explosive limit in air (SG/21)", "value": "6", "unit": "percent in air", "basis": "SG/21 Table 1 COG LEL", "source_url": U["steel_sg_book"]},
             {"fact": "Higher explosive limit in air (SG/21)", "value": "31", "unit": "percent in air", "basis": "SG/21 Table 1 COG HEL", "source_url": U["steel_sg_book"]},
         ],
         used_in=["context", "H1", "C1i"], needs=["T13"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21"), src(U["mdpi_cog"], "MDPI Energies 2024")]),
    term(id="T10", key="blast-furnace-gas", name="blast furnace gas", aliases=["BFG", "BF gas", "blast-furnace gas"], kind="substance",
         meaning="Blast furnace gas is a low-calorific by-product gas from the blast furnace. Its main combustible part is carbon monoxide, diluted with nitrogen and carbon dioxide.",
         role_here="Instruments on blast furnace gas systems and services are in the activity scope of this HIRA.",
         explanation="Composition varies by furnace. International Flame Research Foundation handbook examples show about 20-26% carbon monoxide. SG/21 lists blast furnace gas as highly toxic, flammable and odourless.",
         hazards="Because it contains substantial carbon monoxide and is often odourless, leakage can poison workers without smell warning and can form explosive mixtures with air.",
         facts=[
             {"fact": "CO volume fraction range (SG/21)", "value": "23-27", "unit": "percent by volume", "basis": "SG/21 Table 1 BFG", "source_url": U["steel_sg_book"]},
             {"fact": "Lower explosive limit in air (SG/21)", "value": "35", "unit": "percent in air", "basis": "SG/21 Table 1 BFG LEL", "source_url": U["steel_sg_book"]},
             {"fact": "Higher explosive limit in air (SG/21)", "value": "73.5", "unit": "percent in air", "basis": "SG/21 Table 1 BFG HEL", "source_url": U["steel_sg_book"]},
             {"fact": "Vapor density relative to air (example SDS)", "value": "1.02", "unit": "air = 1", "basis": "Stelco Blast Furnace Gas SDS", "source_url": U["stelco_bfg"]},
         ],
         used_in=["context", "H1", "C1i"], needs=["T13"], sources=[src(U["ifrf_bfg"], "IFRF Combustion File"), src(U["steel_sg_book"], "Ministry of Steel SG/21"), src(U["stelco_bfg"], "Stelco SDS")]),
    term(id="T11", key="converter-gas", name="converter gas", aliases=["LDG", "LD gas", "BOF gas", "BOFG", "basic oxygen furnace gas"], kind="substance",
         meaning="Converter gas (also called LD gas or basic oxygen furnace gas) is the carbon-monoxide-rich off-gas recovered from oxygen steelmaking in a converter.",
         role_here="Instruments on converter gas systems and services are in the activity scope of this HIRA.",
         explanation="SG/21 labels LDG extremely toxic and odourless with about 60-70% carbon monoxide. Published process descriptions give similar high carbon monoxide fractions in recovered converter gas.",
         hazards="High carbon monoxide content makes leaks especially dangerous for poisoning; the gas is also flammable.",
         facts=[
             {"fact": "CO volume fraction range (SG/21 LDG)", "value": "60-70", "unit": "percent by volume", "basis": "SG/21 Table 1 LDG", "source_url": U["steel_sg_book"]},
             {"fact": "Lower explosive limit in air (SG/21)", "value": "15", "unit": "percent in air", "basis": "SG/21 Table 1 LDG LEL", "source_url": U["steel_sg_book"]},
             {"fact": "Higher explosive limit in air (SG/21)", "value": "72", "unit": "percent in air", "basis": "SG/21 Table 1 LDG HEL", "source_url": U["steel_sg_book"]},
         ],
         used_in=["context", "H1", "C1i"], needs=["T13"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21"), src(U["pmc_conv"], "PMC / Materials 2022")]),
    term(id="T12", key="mixed-gas", name="mixed gas", aliases=["MG", "mixed enhanced gas", "MEG", "fuel gas mixture"], kind="substance",
         meaning="Mixed gas is a blended fuel gas made from steelworks by-product gases such as blast furnace gas, coke oven gas and converter gas to a required heating value.",
         role_here="Instruments on mixed gas systems and services are in the activity scope of this HIRA.",
         explanation="SG/21 treats mixtures (MG) as highly toxic and flammable, with carbon monoxide between about 10% and 60% depending on the blend, and usually odourless.",
         hazards="Toxicity and flammability follow the blend; carbon monoxide poisoning remains the main health hazard called out for these fuel gases.",
         facts=[
             {"fact": "CO volume fraction range (SG/21 MG)", "value": "10-60", "unit": "percent by volume", "basis": "SG/21 Table 1 MG", "source_url": U["steel_sg_book"]},
         ],
         used_in=["context", "H1", "C1i"], needs=["T09", "T10", "T11", "T13"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21"), src(U["uk_meg"], "UK Environment Agency BAT response")]),
    term(id="T13", key="carbon-monoxide", name="carbon monoxide", aliases=["CO", "Carbon Monoxide", "Carbon Mono Oxide", "monoxide"], kind="substance",
         meaning="Carbon monoxide is a colorless, odorless toxic gas that binds to haemoglobin and reduces oxygen delivery in the body.",
         role_here="This HIRA focuses carbon monoxide measurement and a 50 ppm eight-hour TWA limit because the fuel gases on the instrument lines contain carbon monoxide.",
         explanation="The United States National Institute for Occupational Safety and Health (NIOSH) describes carbon monoxide as colorless and odorless with headache, nausea, dizziness and worse effects at higher exposure. It is also flammable (lower explosive limit 12.5 percent, upper explosive limit 74 percent). The Immediately Dangerous to Life or Health (IDLH) value is 1200 ppm.",
         hazards="Inhalation can cause gas poisoning without smell warning. High concentrations can lead to confusion, collapse or death.",
         facts=[
             {"fact": "Factories Act Second Schedule 8-hour TWA", "value": "50", "unit": "ppm", "basis": "Schedule II carbon monoxide TWA", "source_url": U["fac_sch2"]},
             {"fact": "Factories Act Second Schedule 15-minute STEL", "value": "400", "unit": "ppm", "basis": "Schedule II carbon monoxide STEL", "source_url": U["fac_sch2"]},
             {"fact": "Immediately Dangerous to Life or Health value", "value": "1200", "unit": "ppm", "basis": "NIOSH IDLH documentation", "source_url": U["niosh_idlh"]},
             {"fact": "Relative gas density (air = 1)", "value": "0.97", "unit": "air = 1", "basis": "NIOSH Pocket Guide", "source_url": U["niosh_co"]},
             {"fact": "Lower explosive limit", "value": "12.5", "unit": "percent", "basis": "NIOSH Pocket Guide", "source_url": U["niosh_co"]},
             {"fact": "Upper explosive limit", "value": "74", "unit": "percent", "basis": "NIOSH Pocket Guide", "source_url": U["niosh_co"]},
         ],
         used_in=["H1", "C1e", "C1f", "C1g", "Factories Act 1948 Second Schedule", "context"], needs=["T16", "T35", "T36"], sources=[src(U["niosh_co"], "NIOSH Pocket Guide"), src(U["niosh_idlh"], "NIOSH IDLH"), src(U["fac_sch2"], "Factories Act Schedule II text")]),
    term(id="T14", key="slip-and-fall", name="slip and fall", aliases=["Slip & Fall", "slip", "fall"], kind="hazard",
         meaning="A slip and fall is an incident where a person loses footing or balance and falls, often causing sprain, cut or fracture.",
         role_here="Hazard 3 of this HIRA is Slip & Fall, with harm listed as sprain, cut injury or fracture.",
         used_in=["H3", "C3a"], needs=[], sources=[src(U["steel_sg_book"], "Ministry of Steel SG book (workplace safety context)")]),
    term(id="T15", key="instrument-isolation", name="instrument isolation", aliases=["isolate the transmitter", "isolation from process line"], kind="method",
         meaning="Instrument isolation means shutting the instrument off from the live process so process fluid or gas cannot enter the device during maintenance.",
         role_here="Control C1c requires isolating the transmitter from the process line before the job starts, together with impulse-line shutdown and drain.",
         used_in=["C1c", "C1d", "H1"], needs=["T03", "T07", "T27"], sources=[src(U["yoko_impulse"], "Yokogawa installation manual"), src(U["steel_sg_book"], "Ministry of Steel SG/21")]),
    term(id="T16", key="time-weighted-average", name="time-weighted average", aliases=["TWA", "Time Weighted Average", "Time WeightedAverage", "8-hour TWA"], kind="acronym",
         meaning="A time-weighted average is an exposure concentration averaged over a set period, weighting each level by how long it lasted. An eight-hour TWA covers a normal work shift.",
         role_here="Control C1f and the Second Schedule citation use a 50 ppm carbon monoxide limit as an eight-hour TWA.",
         used_in=["C1f", "Factories Act 1948 Second Schedule"], needs=["T35"], sources=[src(U["osha_twa"], "OSHA 1910.1000"), src(U["fac_sch2"], "Factories Act Schedule II")]),
    term(id="T17", key="non-sparking-tool", name="non-sparking tool", aliases=["Non-sparking tools", "spark-resistant tools", "grease applied tools"], kind="equipment",
         meaning="Non-sparking tools are hand tools made from metals such as brass or bronze alloys that produce less incendive friction sparks than ordinary steel tools.",
         role_here="Hazard 2 control requires proper tools, specifically non-sparking tools or grease-applied tools, when handling equipment on these gas services.",
         explanation="They reduce ignition risk near flammable gases but are not spark-proof. SG/21 also calls for non-sparking, non-ferrous tools for gas-line maintenance.",
         used_in=["C2a", "H2"], needs=[], sources=[src(U["ccohs_ns"], "CCOHS"), src(U["osha_tools"], "OSHA 3080"), src(U["steel_sg_book"], "Ministry of Steel SG/21")]),
    term(id="T18", key="factories-act-second-schedule", name="Factories Act Second Schedule", aliases=["second Schedule", "Schedule II", "Second Schedule of the Factories Act 1948"], kind="standard",
         meaning="The Second Schedule to the Factories Act 1948 lists permissible workplace air concentrations for chemical substances, including carbon monoxide.",
         role_here="The HIRA cites the Second Schedule for carbon monoxide 50 ppm TWA as a legal requirement tied to the job controls.",
         used_in=["Factories Act 1948 Second Schedule", "C1f", "legal"], needs=["T13", "T16", "T37"], sources=[src(U["fac_sch2"], "Schedule II text"), src(U["dgfasli_fa"], "DGFASLI Factories Act PDF")]),
    term(id="T19", key="factories-act-section-36", name="Factories Act Section 36", aliases=["Section 36 of factories act 1948"], kind="standard",
         meaning="Section 36 of the Factories Act 1948 set precautions against dangerous fumes and gases in confined spaces, including testing or breathing apparatus before entry.",
         role_here="The HIRA cites Section 36 for dangerous fumes and gases as a legal requirement for this fuel-gas instrument work.",
         used_in=["Factories Act 1948 Section 36", "legal"], needs=["T37", "T31"], sources=[src(U["dgfasli_fa"], "DGFASLI Factories Act PDF")]),
    term(id="T20", key="sg-21-fuel-gases", name="SG-21 Handling of Fuel Gases", aliases=["SG-21", "SG/21", "Handling of Fuel Gases"], kind="standard",
         meaning="SG/21 is the Ministry of Steel safety guideline on handling fuel gases in the iron and steel sector, effective 14 October 2019. It also covers liquefied petroleum gas (LPG) and propane.",
         role_here="Listed under other requirements as Safety Guidelines for Iron and Steel Industry (Handling of Fuel Gases : SG-21).",
         used_in=["SG-21", "legal", "context"], needs=["T09", "T10", "T11", "T12"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG book"), src(U["steel_sg_page"], "Ministry of Steel guidelines page")]),
    term(id="T21", key="instrumentation-department", name="Instrumentation Department", aliases=["Instrumentation department", "Instrumentation department employees"], kind="role",
         meaning="The Instrumentation Department is the plant department named on this HIRA as owning the activity and as personnel at risk. Internal structure is not given in the HIRA.",
         role_here="The document header and personnel-at-risk line name Instrumentation Department employees among people who can be harmed.",
         used_in=["context"], needs=[], sources=[]),
    term(id="T22", key="work-clearance", name="work clearance", aliases=["Clearance", "Permission", "clearance / permission"], kind="method",
         meaning="Work clearance or permission is formal authorisation to start a job from the person or role allowed to grant it.",
         role_here="Control C1b requires clearance or permission from the competent authority before start of the job.",
         used_in=["C1b"], needs=["T31"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21 work permits clause")]),
    term(id="T23", key="personal-protective-equipment", name="personal protective equipment", aliases=["PPE", "PPEs"], kind="control",
         meaning="Personal protective equipment is clothing or equipment worn to protect a worker from a hazard when other controls are not enough on their own.",
         role_here="Control C1h requires use of all applicable personal protective equipment; SG-18 is cited for management and use of personal protective equipment.",
         used_in=["C1h", "SG-18", "legal"], needs=["T25"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/18")]),
    term(id="T24", key="safety-data-sheet", name="safety data sheet", aliases=["MSDS", "SDS", "material safety data sheet"], kind="method",
         meaning="A safety data sheet (older name: material safety data sheet) is the supplier document that states hazards and safe-handling information for a chemical or gas.",
         role_here="Control C1i requires following the MSDS guidelines for the related gas on the line being worked.",
         used_in=["C1i"], needs=[], sources=[src(U["osha_hazcom"], "OSHA 1910.1200"), src(U["steel_sg_book"], "Ministry of Steel glossary MSDS")]),
    term(id="T25", key="sg-18-ppe", name="SG-18 PPE Management", aliases=["SG-18", "SG/18", "Management & use of PPEs"], kind="standard",
         meaning="SG/18 is the Ministry of Steel safety guideline on personal protective equipment management for the iron and steel sector, effective 14 October 2019.",
         role_here="Cited as other requirement b) Management & use of PPEs (SG-18).",
         used_in=["SG-18", "legal", "C1h"], needs=["T23"], sources=[src(U["steel_sg_book"], "Ministry of Steel SG book"), src(U["steel_sg_page"], "Ministry of Steel guidelines page")]),
    term(id="T26", key="ral", name="RAL", aliases=["RAL - 4", "risk assessment level"], kind="acronym",
         meaning="RAL appears in this HIRA risk table as the label RAL - 4. The HIRA does not define what RAL means or what actions RAL - 4 requires; treat it as a plant risk-method code.",
         role_here="All three hazards are scored RAL - 4 together with very low risk categories.",
         used_in=["H1", "H2", "H3"], needs=[], sources=[]),
    term(id="T27", key="process-line", name="process line", aliases=["process pipe", "process piping"], kind="equipment",
         meaning="A process line is the pipe carrying the live process fluid or gas to which an instrument is connected.",
         role_here="Control C1c requires isolating the transmitter from the process line before starting the job.",
         used_in=["C1c", "H1"], needs=[], sources=[src(U["yoko_impulse"], "Yokogawa installation manual")]),
    term(id="T28", key="occupational-health-and-safety", name="occupational health and safety", aliases=["OH&S", "OHS"], kind="acronym",
         meaning="Occupational health and safety (OH&S) means protecting workers from work-related injury and ill-health.",
         role_here="The conclusion records OH&S Opportunities as Nil.",
         used_in=["context"], needs=[], sources=[src(U["steel_sg_page"], "Ministry of Steel safety guidelines page")]),
    term(id="T29", key="qshe", name="QSHE", aliases=["QSHE document prefix"], kind="acronym",
         meaning="QSHE is the leading segment of this document reference (the full ref is given in the HIRA header). The HIRA does not expand the letters; treat it as a plant document-coding prefix.",
         role_here="Identifies this HIRA document in the plant filing system.",
         used_in=["context"], needs=[], sources=[]),
    term(id="T30", key="c-and-i", name="C&I", aliases=["C and I", "control and instrumentation"], kind="acronym",
         meaning="C&I appears in the middle of this document reference string. The HIRA does not expand it; it is treated here as plant-internal labelling linked to instrumentation documents.",
         role_here="Part of the document reference for this instrumentation HIRA.",
         used_in=["context"], needs=["T21"], sources=[]),
    term(id="T31", key="competent-authority", name="competent authority", aliases=["competent  authority"], kind="role",
         meaning="Competent authority in this HIRA means the person or role allowed to give clearance or permission for the job. The HIRA does not name who that is.",
         role_here="Control C1b requires clearance or permission from the competent authority before start.",
         used_in=["C1b"], needs=[], sources=[]),
    term(id="T32", key="contract-workman", name="contract workman", aliases=["contract workmen", "contractor worker"], kind="role",
         meaning="A contract workman is a worker engaged through a contractor rather than as a direct employee of the plant.",
         role_here="Listed with Instrumentation Department employees as personnel at risk.",
         used_in=["context"], needs=[], sources=[src(U["steel_rinl"], "Ministry of Steel RINL brief (workforce context)")]),
    term(id="T33", key="rinl-vsp", name="RINL - VSP", aliases=["RINL", "VSP", "Rashtriya Ispat Nigam Limited", "Visakhapatnam Steel Plant", "Vizag Steel"], kind="system",
         meaning="RINL (Rashtriya Ispat Nigam Limited) is the company that owns Visakhapatnam Steel Plant (VSP), a shore-based integrated steel plant in Andhra Pradesh.",
         role_here="The HIRA header organisation cell reads RINL - VSP.",
         used_in=["context"], needs=["T01"], sources=[src(U["steel_rinl"], "Ministry of Steel (RINL brief)")]),
    term(id="T34", key="hira", name="HIRA", aliases=["Hazard Identification and Risk Assessment", "hazard identification and assessment of risks and opportunities"], kind="method",
         meaning="HIRA means hazard identification and risk assessment: a structured record of hazards, controls and risk ratings for an activity.",
         role_here="This file is the HIRA document whose reference is given in the header, covering field-instrument work on poisonous or hazardous gas services.",
         used_in=["context"], needs=[], sources=[src(U["steel_sg_book"], "Ministry of Steel SG/21 HIRA reference")]),
    term(id="T35", key="parts-per-million", name="parts per million", aliases=["ppm"], kind="acronym",
         meaning="Parts per million (ppm) for gases means parts of vapour or gas per million parts of air by volume.",
         role_here="Carbon monoxide limits in the controls and Second Schedule citation are stated in ppm.",
         used_in=["C1f", "Factories Act 1948 Second Schedule"], needs=[], sources=[src(U["fac_sch2"], "Factories Act Schedule II notes")]),
    term(id="T36", key="short-term-exposure-limit", name="short-term exposure limit", aliases=["STEL", "15-minute STEL"], kind="acronym",
         meaning="A short-term exposure limit is a 15-minute time-weighted average concentration that should not be exceeded during the workday.",
         role_here="The Second Schedule lists a 400 ppm fifteen-minute STEL for carbon monoxide. This HIRA separately caps exposure time at 15 minutes without stating the 400 ppm STEL value.",
         used_in=["C1g", "Factories Act 1948 Second Schedule"], needs=["T16", "T13"], sources=[src(U["osha_otm"], "OSHA Technical Manual"), src(U["fac_sch2"], "Factories Act Schedule II")]),
    term(id="T37", key="factories-act-1948", name="Factories Act 1948", aliases=["factories act 1948", "The Factories Act, 1948"], kind="standard",
         meaning="The Factories Act 1948 was the central Indian law on factory safety and health, including exposure schedules and confined-space gas precautions.",
         role_here="This HIRA cites the Factories Act Second Schedule and Section 36. Note: the Occupational Safety, Health and Working Conditions Code 2020 came into force on 21 November 2025 and repeals the Factories Act, subject to savings.",
         used_in=["Factories Act 1948 Second Schedule", "Factories Act 1948 Section 36", "legal"], needs=["T38"], sources=[src(U["dgfasli_fa"], "DGFASLI Factories Act PDF"), src(U["egazette"], "Gazette of India S.O. 5321(E)"), src(U["pib"], "PIB release")]),
    term(id="T38", key="oshwc-code-2020", name="Occupational Safety, Health and Working Conditions Code 2020", aliases=["OSHWC Code 2020", "OSH Code 2020"], kind="standard",
         meaning="The Occupational Safety, Health and Working Conditions Code 2020 is the central Indian code that consolidates workplace safety laws and, once in force, repeals the Factories Act 1948 subject to savings.",
         role_here="Needed to state the verified current status of the Factories Act citations retained verbatim in this HIRA.",
         used_in=["legal", "Factories Act 1948 Second Schedule", "Factories Act 1948 Section 36"], needs=[], sources=[src(U["egazette"], "Gazette of India S.O. 5321(E)"), src(U["pib"], "PIB"), src(U["indiacode_osh"], "India Code")]),
    term(id="T39", key="gas-poisoning", name="gas poisoning", aliases=["Carbon monoxide poisoning", "CO poisoning"], kind="hazard",
         meaning="Gas poisoning here means illness from breathing toxic gas, especially carbon monoxide, which reduces the blood's oxygen-carrying capacity.",
         role_here="Listed as injury or ill-health for Hazard 1 (Exposure to leakage of gases).",
         used_in=["H1"], needs=["T13"], sources=[src(U["niosh_co"], "NIOSH Pocket Guide"), src(U["steel_sg_book"], "Ministry of Steel SG/21 CO effects")]),
])

dump(OUT / "key_terms.yaml", terms)

# run log append
log = V2 / "run_log.md"
log.write_text(
    log.read_text(encoding="utf-8")
    + f"""
## hira_1
- Parsed via Word COM; organisation set to RINL - VSP from header cell.
- Hazards 3, controls 11, legal 4; ratings preserved verbatim.
- Terms: kept/merged/dropped per hira_1_term_decisions.yaml; added RINL/VSP, HIRA, ppm, STEL, Factories Act, OSHWC Code, gas poisoning.
- Verified from web vs unverified: see hira_1_verification.yaml and unverified_terms.md.
- New registry keys: all hira_1 keys (first HIRA).
- Pages opened: listed in verification log ({len(verification['entries'])} entries).
- Unsure: how plant applies 15-minute cap vs Schedule STEL; RAL scale; QSHE/C&I expansions.
""",
    encoding="utf-8",
)

print("Wrote hira_1 outputs")
print("terms:", len(terms["terms"]))
