# -*- coding: utf-8 -*-
"""Build hira_1 context pack (Part A + Part B scaffold)."""
from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "hira_1"
CACHE = ROOT / "work" / "cache"
DATE = "2026-11-29"

OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)


def src(url, publisher):
    return {"url": url, "publisher": publisher, "date_read": DATE}


def nf(value, unit, basis, url, publisher):
    return {
        "value": value,
        "unit": unit,
        "basis": basis,
        "source": src(url, publisher),
    }


# Canonical sources opened during research
S = {
    "fac_sch2": src(
        "https://mynation.net/laws/bare-acts/factoriesact/fac-sch2.htm",
        "Factories Act 1948 Schedule II (MyNation bare-act mirror)",
    ),
    "fac_pdf": src(
        "https://dgfasli.gov.in/public/Admin/Cms/AllPdf/factories-act-1948.pdf",
        "DGFASLI / Government of India – Factories Act 1948",
    ),
    "sec36": src(
        "https://www.aaptaxlaw.com/factories-act/36-factories-act-precautions-against-dangerous-fumes-gases-etc-section-36-of-factories-act-1948.html",
        "AapTaxLaw – Factories Act 1948 Section 36 text",
    ),
    "sg_book": src(
        "https://www.steel.gov.in/sites/default/files/2025-02/Safety%20Guidelines%20For%20Iron%20%26%20Steel%20Sector.pdf",
        "Ministry of Steel, Government of India – Safety Guidelines for Iron & Steel Sector",
    ),
    "bfg_sds": src(
        "https://stelco.com/wp-content/uploads/2025/09/Stelco-SDS-Blast-Furnace-Gas.pdf",
        "Stelco – Blast Furnace Gas SDS",
    ),
    "cog_sds": src(
        "https://stelco.com/wp-content/uploads/2025/09/Stelco-SDS-Raw-Coke-Oven-Gas.pdf",
        "Stelco – Raw Coke Oven Gas SDS",
    ),
    "conv_sds": src(
        "https://europeanprocurementorg-avileshub.arcelormittal.com/asturias%20documentation/Seguridad%20y%20Salud/Emergencias/02_EMERGENCIAS%20AVIL%C3%89S/ENERGIAS_FLUIDOS%20AVILES/4_FLUIDOS%20AVILES%20PAU%20ANEXO%20VI%20FDS%20rev3/FDS%20GAS%20CONVERTIDOR%202020.pdf",
        "ArcelorMittal España – Gas de convertidor SDS",
    ),
    "niosh_co": src(
        "https://cdc.gov/niosh/idlh/630080.html",
        "NIOSH / CDC – Carbon monoxide IDLH",
    ),
    "osha_co": src(
        "https://www.osha.gov/chemicaldata/462",
        "OSHA – Carbon monoxide chemical data",
    ),
    "control_impulse": src(
        "https://control.com/textbook/continuous-pressure-measurement/pressure-sensor-accessories/",
        "Control.com (Lessons In Industrial Instrumentation) – Pressure sensor accessories",
    ),
    "niosh_echem": src(
        "https://www.cdc.gov/niosh/docs/2003-154/pdfs/chapter-h.pdf",
        "NIOSH – Portable electrochemical sensor methods (NMAM Chapter H)",
    ),
    "aist_gas": src(
        "https://www.aist.org/AIST/aist/AIST/Publications/safety%20first/17_may_safety_first.pdf",
        "AIST – Gas odorization / steel mill gas safety article",
    ),
    "ispat_conv": src(
        "https://www.ispatguru.com/converter-gas-its-characteristics-and-safety-requirements/",
        "IspatGuru – Converter gas characteristics and safety",
    ),
    "ifrf_bof": src(
        "https://ifrf.net/research/handbook/what-are-the-fuel-combustion-and-flue-gas-properties-of-basic-oxygen-furnace-gas-bofg/",
        "IFRF – BOFG fuel properties handbook",
    ),
    "liu_mixed": src(
        "https://ep.liu.se/ecp/057/vol7/008/ecp57vol7_008.pdf",
        "Linköping University ECP – Oxygen enrichment / mixed process gases in steel plant",
    ),
    "figaro_co": src(
        "https://www.figarosensor.com/product/docs/tgs5141-p00_technical%20infomation(en)_rev07.pdf",
        "Figaro Engineering – CO electrochemical sensor technical information",
    ),
    "indiankanoon_41f": src(
        "https://indiankanoon.org/doc/86061/",
        "Indian Kanoon – Factories Act Section 41F",
    ),
}


def dump(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(
            data,
            f,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
            width=100,
        )


# ---------------------------------------------------------------------------
# Cache researched topics
# ---------------------------------------------------------------------------
cache_payloads = {
    "carbon-monoxide": {
        "term": "Carbon monoxide",
        "key_facts": [
            "Colorless, odorless, flammable, toxic gas (CAS 630-08-0).",
            "India Factories Act Second Schedule: CO TWA 50 ppm / 55 mg/m3; STEL 400 ppm / 440 mg/m3.",
            "OSHA PEL 50 ppm 8-h TWA; NIOSH REL 35 ppm TWA, ceiling 200 ppm; IDLH 1200 ppm.",
            "LEL 12.5%, UEL 74% (OSHA).",
        ],
        "sources": [S["fac_sch2"], S["osha_co"], S["niosh_co"]],
        "researched_on": DATE,
    },
    "coke-oven-gas": {
        "term": "Coke oven gas",
        "key_facts": [
            "By-product of coal carbonization; typically rich in H2 and CH4 with several percent CO.",
            "Stelco raw COG SDS example composition includes H2 52-59%, CH4 26-33%, CO 4.5-7%, plus H2S and other toxics.",
            "SG/21 lists COG as toxic/inflammable/explosive; CO typically 6-10% vol in guideline table.",
        ],
        "sources": [S["cog_sds"], S["sg_book"], S["aist_gas"]],
        "researched_on": DATE,
    },
    "blast-furnace-gas": {
        "term": "Blast furnace gas",
        "key_facts": [
            "Low-calorific process gas from ironmaking; high N2/CO2 with substantial CO.",
            "Stelco BFG SDS: N2 47-60%, CO 19-25%, CO2 17-25%, H2 2-9.6%.",
            "SG/21: highly toxic, inflammable, explosive; CO typically 23-27% vol; odourless.",
        ],
        "sources": [S["bfg_sds"], S["sg_book"], S["aist_gas"]],
        "researched_on": DATE,
    },
    "converter-gas": {
        "term": "Converter gas (BOF / LD gas)",
        "key_facts": [
            "Gas recovered from basic oxygen steelmaking; often very high CO.",
            "ArcelorMittal SDS: CO 50-85%, N2 10-30%, CO2 10-25%, H2 0.4-7%.",
            "SG/21 LDG: extremely toxic; CO 60-70% vol; odourless.",
        ],
        "sources": [S["conv_sds"], S["sg_book"], S["ifrf_bof"], S["ispat_conv"]],
        "researched_on": DATE,
    },
    "mixed-gas": {
        "term": "Mixed gas (steel plant fuel blend)",
        "key_facts": [
            "Blend of BFG, COG and/or converter/BOF gas to stabilize heating value for consumers.",
            "SG/21 MG: highly toxic; CO 10-60% depending on blend; odourless.",
            "Hazards dominated by CO toxicity plus flammability/explosion of the blend.",
        ],
        "sources": [S["sg_book"], S["liu_mixed"], S["aist_gas"]],
        "researched_on": DATE,
    },
    "pressure-transmitter-impulse-lines": {
        "term": "Pressure / DP transmitters and impulse lines",
        "key_facts": [
            "Transmitters convert process pressure (or differential) to a control signal via a sensing element.",
            "Impulse lines/tubing carry process fluid/gas pressure from the tap to the instrument.",
            "Safe maintenance uses manifold isolation, equalization, then vent/drain before opening fittings.",
            "SG/21: gas impulse lines shall not be repaired under pressure; not blown with mouth; clean after isolation.",
        ],
        "sources": [S["control_impulse"], S["sg_book"]],
        "researched_on": DATE,
    },
    "portable-co-monitor": {
        "term": "Portable CO / multi-gas monitor",
        "key_facts": [
            "Typically electrochemical sensor: CO oxidised at electrode; current proportional to concentration.",
            "Must be zeroed and span-calibrated with certified gas; NIOSH guidance emphasises calibration near use conditions.",
            "SG/21 requires calibrated portable CO/multi-gas detectors for gas-hazard work (minimum two persons).",
        ],
        "sources": [S["niosh_echem"], S["figaro_co"], S["sg_book"], S["osha_co"]],
        "researched_on": DATE,
    },
    "factories-act-co-limits": {
        "term": "Factories Act 1948 Second Schedule – Carbon monoxide",
        "key_facts": [
            "Second Schedule (see section 41F) lists CO TWA 50 ppm (55 mg/m3) and STEL 15 min 400 ppm (440 mg/m3).",
            "Section 36 addresses precautions against dangerous fumes/gases in confined spaces.",
        ],
        "sources": [S["fac_sch2"], S["fac_pdf"], S["sec36"], S["indiankanoon_41f"]],
        "researched_on": DATE,
    },
    "sg-21-fuel-gases": {
        "term": "SG/21 Handling of Fuel Gases",
        "key_facts": [
            "Ministry of Steel guideline Doc. No. SG/21, Rev 00, effective 14.10.2019.",
            "Covers BFG, COG, LDG, mixed gas and LPG/propane; fire, explosion, gas poisoning.",
            "Requires non-sparking tools, CO monitoring (e.g. work area CO <= 50 ppm for hot work near charged lines), permits, isolation.",
        ],
        "sources": [S["sg_book"]],
        "researched_on": DATE,
    },
    "sg-18-ppe": {
        "term": "SG/18 PPE Management",
        "key_facts": [
            "Ministry of Steel guideline Doc. No. SG/18, Rev 00, effective 14.10.2019.",
            "Covers selection, use, handling and maintenance of PPE as last line of defence.",
        ],
        "sources": [S["sg_book"]],
        "researched_on": DATE,
    },
}

written_cache = []
for slug, payload in cache_payloads.items():
    p = CACHE / f"{slug}.yaml"
    dump(p, payload)
    written_cache.append(str(p.relative_to(ROOT)))


# ---------------------------------------------------------------------------
# knowledge_map
# ---------------------------------------------------------------------------
def item(id_, term, type_, origin, why, depth, hints, **kw):
    d = {
        "id": id_,
        "term": term,
        "type": type_,
        "origin": origin,
        "why_needed": why,
        "depth": depth,
        "search_hints": hints,
    }
    d.update(kw)
    return d


km_items = [
    item(
        "K01",
        "Maintenance / Replacement of field instruments in poisonous / hazardous gas systems",
        "system",
        "in_hira",
        "This is the whole activity the HIRA assesses; without it the document has no subject.",
        "detail",
        ["instrument maintenance fuel gas lines steel plant", "field instrument replacement CO hazard"],
        found_in={
            "section": "1.0 Activity",
            "quote": "Maintenance / Replacement of instruments like pressure transmitters, differential pressure transmitters, switches and other instruments like Analyzer ,which are used in systems and services of Coke oven gas, Blast furnace gas, Converter gas, and Mixed gas.",
        },
        prerequisites=["K02", "K03", "K04", "K06", "K09", "K10", "K11", "K12"],
    ),
    item(
        "K02",
        "Steel plant fuel gas systems (end-to-end process context)",
        "system",
        "in_hira",
        "The instruments sit on coke-oven, blast-furnace, converter and mixed-gas services; the reader must know that process chain.",
        "detail",
        ["integrated steel plant by-product fuel gas network", "BFG COG BOF mixed gas distribution"],
        found_in={
            "section": "1.0 Activity",
            "quote": "systems and services of Coke oven gas, Blast furnace gas, Converter gas, and Mixed gas",
        },
        prerequisites=["K26", "K09", "K10", "K11", "K12", "K13"],
    ),
    item(
        "K03",
        "pressure transmitters",
        "equipment",
        "in_hira",
        "Named equipment being maintained; isolation and gas exposure happen at this device.",
        "detail",
        ["pressure transmitter working principle", "pressure transmitter isolation manifold"],
        found_in={
            "section": "1.0 Activity",
            "quote": "pressure transmitters, differential pressure transmitters, switches and other instruments like Analyzer",
        },
        prerequisites=["K07", "K36"],
    ),
    item(
        "K04",
        "differential pressure transmitters",
        "equipment",
        "in_hira",
        "Named equipment; DP manifolds and dual impulse lines change how isolation is done.",
        "detail",
        ["differential pressure transmitter three valve manifold", "DP transmitter impulse lines"],
        found_in={
            "section": "1.0 Activity",
            "quote": "differential pressure transmitters",
        },
        prerequisites=["K07", "K03"],
    ),
    item(
        "K05",
        "switches",
        "equipment",
        "in_hira",
        "Named field instruments in the activity list; readers need what a process switch is.",
        "explain",
        ["pressure switch process instrumentation", "limit switch industrial gas line"],
        found_in={"section": "1.0 Activity", "quote": "switches and other instruments like Analyzer"},
        prerequisites=["K36"],
    ),
    item(
        "K06",
        "Analyzer",
        "equipment",
        "in_hira",
        "Named instrument type on gas services; sampling/analyzer interfaces can release gas.",
        "detail",
        ["process gas analyzer steel plant", "CO analyzer sample system hazards"],
        found_in={"section": "1.0 Activity", "quote": "other instruments like Analyzer"},
        prerequisites=["K13", "K07"],
    ),
    item(
        "K07",
        "impulse lines",
        "equipment",
        "in_hira",
        "Controls require shutdown, isolation and draining of impulse lines before work.",
        "detail",
        ["instrument impulse line gas service", "impulse tubing isolation drain vent"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 4",
            "quote": "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job.",
        },
        prerequisites=["K36", "K13"],
    ),
    item(
        "K08",
        "portable monitor",
        "equipment",
        "in_hira",
        "CO is measured with a calibrated portable monitor before and after isolation.",
        "detail",
        ["portable CO monitor electrochemical calibration", "multi-gas detector carbon monoxide"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 5",
            "quote": "Measuring the concentration of Carbon Monoxide (CO) gas with properly calibrated portablemonitor",
        },
        prerequisites=["K13", "K37"],
    ),
    item(
        "K09",
        "Coke oven gas",
        "substance",
        "in_hira",
        "Named hazardous gas service on which instruments are maintained.",
        "detail",
        ["coke oven gas composition CO H2S hazards SDS", "COG toxicity flammability steel plant"],
        found_in={"section": "1.0 Activity", "quote": "Coke oven gas"},
        prerequisites=["K13"],
    ),
    item(
        "K10",
        "Blast furnace gas",
        "substance",
        "in_hira",
        "Named hazardous gas service; high CO content drives poisoning risk.",
        "detail",
        ["blast furnace gas composition carbon monoxide SDS", "BFG toxicity steel plant"],
        found_in={"section": "1.0 Activity", "quote": "Blast furnace gas"},
        prerequisites=["K13"],
    ),
    item(
        "K11",
        "Converter gas",
        "substance",
        "in_hira",
        "Named hazardous gas service; often extremely high CO.",
        "detail",
        ["converter gas BOF LD gas composition CO", "converter gas SDS hazards"],
        found_in={"section": "1.0 Activity", "quote": "Converter gas"},
        prerequisites=["K13"],
    ),
    item(
        "K12",
        "Mixed gas",
        "substance",
        "in_hira",
        "Named blended fuel-gas service; CO content depends on blend.",
        "detail",
        ["mixed gas steel plant BFG COG blend", "SG-21 mixed gas properties"],
        found_in={"section": "1.0 Activity", "quote": "Mixed gas"},
        prerequisites=["K09", "K10", "K11", "K13"],
    ),
    item(
        "K13",
        "Carbon Monoxide (CO)",
        "substance",
        "in_hira",
        "Primary toxic component measured and limited in the controls and legal section.",
        "detail",
        ["carbon monoxide toxicity TWA STEL IDLH", "CO poisoning mechanism carboxyhemoglobin"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 5-6",
            "quote": "Carbon Monoxide (CO) gas ... CO concentration should be less than 50 ppm",
        },
        prerequisites=[],
    ),
    item(
        "K14",
        "Exposure to leakage of gases",
        "hazard",
        "in_hira",
        "Hazard 1 is the main health risk the HIRA rates.",
        "detail",
        ["fuel gas leak poisoning steel plant", "CO exposure irritation eyes nose throat"],
        found_in={
            "section": "5.0 Hazard identification, Hazard 1",
            "quote": "Exposure to leakage of gases | Injury/ill-health: Gas poisoning, Irritation of eyes, nose, throat",
        },
        prerequisites=["K13", "K09", "K10", "K11", "K12"],
    ),
    item(
        "K15",
        "Equipment Handling",
        "hazard",
        "in_hira",
        "Hazard 2 covers cuts, fracture and sprain during handling instruments/tools.",
        "detail",
        ["manual handling injury industrial maintenance", "instrument removal musculoskeletal hazard"],
        found_in={
            "section": "5.0 Hazard identification, Hazard 2",
            "quote": "Equipment Handling. | Injury/ill-health: Cuts. Fracture, sprain",
        },
        prerequisites=[],
    ),
    item(
        "K16",
        "Slip & Fall",
        "hazard",
        "in_hira",
        "Hazard 3 covers sprain, cut injury and fracture from slips and falls.",
        "detail",
        ["slip trip fall industrial workplace controls", "handrail housekeeping caution boards"],
        found_in={
            "section": "5.0 Hazard identification, Hazard 3",
            "quote": "Slip & Fall | Injury/ill-health: Sprain, cut injury, fracture",
        },
        prerequisites=[],
    ),
    item(
        "K17",
        "Isolate the transmitter from process line",
        "control",
        "in_hira",
        "Physical isolation control that stops live gas reaching the instrument being worked on.",
        "detail",
        ["instrument isolation process line block valve", "LOTO pressure transmitter isolation"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 3",
            "quote": "Isolate the transmitter from process line before start of the job.",
        },
        prerequisites=["K03", "K36"],
    ),
    item(
        "K18",
        "Shutdown / isolation of the impulse lines and draining of impulse lines",
        "control",
        "in_hira",
        "Removes trapped pressurized gas/fluid from tubing before opening the system.",
        "detail",
        ["drain vent impulse lines before maintenance", "SG-21 gas impulse line isolation"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 4",
            "quote": "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job.",
        },
        prerequisites=["K07", "K13"],
    ),
    item(
        "K19",
        "Measuring CO with properly calibrated portable monitor",
        "control",
        "in_hira",
        "Verifies atmosphere is within the stated limit before/after isolation.",
        "detail",
        ["CO monitoring before impulse line isolation", "calibrated portable gas detector procedure"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 5",
            "quote": "Measuring the concentration of Carbon Monoxide (CO) gas with properly calibrated portablemonitor before and after isolating impulse lines.",
        },
        prerequisites=["K08", "K13"],
    ),
    item(
        "K20",
        "CO concentration less than 50 ppm for 8 hours TWA",
        "control",
        "in_hira",
        "Numeric acceptance criterion tied to legal TWA and used as a go/no-go limit.",
        "detail",
        ["carbon monoxide 50 ppm TWA Factories Act", "occupational exposure limit CO 8 hour"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 6",
            "quote": "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
        },
        prerequisites=["K13", "K37", "K23"],
    ),
    item(
        "K21",
        "Limiting the time of exposure to 15 minutes",
        "control",
        "in_hira",
        "Time-limiting control for exposure duration during the job.",
        "detail",
        ["short term exposure limit 15 minutes CO", "time limiting exposure toxic gas work"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 7",
            "quote": "Limiting the time of exposure to 15 minutes",
        },
        prerequisites=["K13", "K23"],
    ),
    item(
        "K22",
        "Non-sparking tools or grease applied tools",
        "control",
        "in_hira",
        "Control for hazard 2 that also reduces ignition risk near flammable gas.",
        "detail",
        ["non-sparking tools fuel gas line", "grease smeared tools SG-21"],
        found_in={
            "section": "6.0 Existing controls, hazard 2, control 1",
            "quote": "Proper tools are to be used (Non-sparking tools or grease applied tools.)",
        },
        prerequisites=["K09", "K10", "K11", "K12"],
    ),
    item(
        "K23",
        "Second Schedule of the Factories Act 1948, Carbon Monoxide gas 50 ppm TWA",
        "standard",
        "in_hira",
        "Legal exposure limit cited for CO in the HIRA.",
        "detail",
        ["Factories Act 1948 Second Schedule carbon monoxide", "section 41F permissible limits"],
        found_in={
            "section": "7.0 Legal / other requirements",
            "quote": "The second Schedule of the Factories Act 1948, Carbon Mono Oxide gas 50 ppm TWA.",
        },
        prerequisites=["K13", "K37"],
    ),
    item(
        "K24",
        "Section 36 of factories act 1948 for dangerous fumes and gases",
        "standard",
        "in_hira",
        "Legal duty cited for precautions against dangerous fumes and gases.",
        "detail",
        ["Factories Act 1948 Section 36 confined space fumes", "precautions dangerous fumes gases India"],
        found_in={
            "section": "7.0 Legal / other requirements",
            "quote": "Section 36 of factories act 1948 for dangerous fumes and gases.",
        },
        prerequisites=["K14"],
    ),
    item(
        "K25",
        "Safety Guidelines for Iron & Steel Industry (Handling of Fuel Gases : SG-21)",
        "standard",
        "in_hira",
        "Industry guideline cited for fuel-gas handling practice behind many controls.",
        "detail",
        ["SG-21 Ministry of Steel handling fuel gases", "SG/21 BFG COG LDG mixed gas"],
        found_in={
            "section": "7.0 Legal / other requirements",
            "quote": "Safety Guidelines for Iron & Steel Industry  (Handling of Fuel Gases : SG-21)",
        },
        prerequisites=["K09", "K10", "K11", "K12", "K13"],
    ),
    item(
        "K26",
        "integrated steel plant",
        "system",
        "prerequisite",
        "Root plant context so a newcomer understands where fuel-gas systems exist.",
        "explain",
        ["integrated steel plant process overview", "coke oven blast furnace BOF gas recovery"],
        needed_by=["K02", "K01"],
        stop_reason="one_sentence_explainable",
    ),
    item(
        "K27",
        "Instrumentation Department / C&I instrumentation context",
        "concept",
        "in_hira",
        "Owning department and C&I context for who does the work.",
        "explain",
        ["control and instrumentation department steel plant", "field instrumentation maintenance role"],
        found_in={
            "section": "header / 3.0 Personnel at risk",
            "quote": "Instrumentation Department ... Instrumentation department employees & contract workmen.",
        },
        prerequisites=["K44"],
    ),
    item(
        "K28",
        "Safety aspects including behavior aspects are discussed before start of the job",
        "control",
        "in_hira",
        "Administrative pre-job discussion control for hazard 1.",
        "explain",
        ["toolbox talk gas line work", "pre-job safety briefing steel plant"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 1",
            "quote": "Safety aspects including behavior aspects are discussed before start of the job.",
        },
    ),
    item(
        "K29",
        "Clearance / Permission from competent authority",
        "control",
        "in_hira",
        "Permission control that gates start of work.",
        "explain",
        ["work permit clearance competent authority factory", "permit to work gas area"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 2",
            "quote": "Clearance /Permission to be taken from competent  authority.",
        },
        prerequisites=["K45"],
    ),
    item(
        "K30",
        "Usage of all applicable PPEs",
        "control",
        "in_hira",
        "PPE control listed for gas exposure hazard.",
        "explain",
        ["PPE for CO gas area steel plant", "respiratory protection fuel gas maintenance"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 8",
            "quote": "Usage of all applicable PPEs.",
        },
        prerequisites=["K38", "K33"],
    ),
    item(
        "K31",
        "Following guidelines of MSDS for related gas",
        "control",
        "in_hira",
        "Requires workers to follow the substance safety data sheet for the gas being handled.",
        "explain",
        ["MSDS SDS fuel gas workplace controls", "how to use safety data sheet maintenance"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 9",
            "quote": "Following guidelines of MSDS for related gas.",
        },
        prerequisites=["K34", "K40"],
    ),
    item(
        "K32",
        "Housekeeping, Caution boards, Training on safe practice, hand rails",
        "control",
        "in_hira",
        "Controls listed against slip and fall.",
        "explain",
        ["housekeeping handrails caution boards slip prevention", "safety training safe practice industrial"],
        found_in={
            "section": "6.0 Existing controls, hazard 3, control 1",
            "quote": "Housekeeping, Caution boards , Training on safe practice, hand rails",
        },
        prerequisites=["K16"],
    ),
    item(
        "K33",
        "Management & use of PPEs (SG-18)",
        "standard",
        "in_hira",
        "Cited industry guideline for PPE management.",
        "explain",
        ["SG-18 PPE management Ministry of Steel", "personal protective equipment iron steel guidelines"],
        found_in={
            "section": "7.0 Legal / other requirements",
            "quote": "Management & use of PPEs. (SG-18)",
        },
        prerequisites=["K38"],
    ),
    item(
        "K34",
        "MSDS",
        "method",
        "in_hira",
        "Method/document type workers must follow for the related gas.",
        "explain",
        ["material safety data sheet GHS SDS sections", "how MSDS informs workplace controls"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 9",
            "quote": "Following guidelines of MSDS for related gas.",
        },
    ),
    item(
        "K35",
        "Risk assessment ratings (likelihood, severity, category, RAL)",
        "method",
        "in_hira",
        "Reader must know what likelihood/severity/RAL mean in general to read section 9 without changing ratings.",
        "explain",
        ["occupational risk matrix likelihood severity", "risk acceptable level RAL concept"],
        found_in={
            "section": "9.0 Risk ratings",
            "quote": "likelihood=Un Likely; severity=Slight harm; category=Very Low risk; RAL=RAL - 4",
        },
        prerequisites=["K41"],
    ),
    item(
        "K36",
        "process line",
        "equipment",
        "in_hira",
        "The live piping the transmitter is isolated from.",
        "explain",
        ["process piping instrument tap root valve", "fuel gas process line instrumentation"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 3",
            "quote": "Isolate the transmitter from process line before start of the job.",
        },
    ),
    item(
        "K37",
        "TWA",
        "acronym",
        "in_hira",
        "Appears in the 50 ppm control and legal citation.",
        "define",
        ["time weighted average exposure limit definition"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 6",
            "quote": "8 hours working Time WeightedAverage (TWA)",
        },
    ),
    item(
        "K38",
        "PPE",
        "acronym",
        "in_hira",
        "Appears in controls and SG-18 citation.",
        "define",
        ["personal protective equipment definition"],
        found_in={"section": "6.0 Existing controls, hazard 1, control 8", "quote": "Usage of all applicable PPEs."},
    ),
    item(
        "K39",
        "CO",
        "acronym",
        "in_hira",
        "Chemical formula/acronym used throughout controls and legal text.",
        "define",
        ["CO carbon monoxide acronym"],
        found_in={"section": "6.0 Existing controls, hazard 1, control 5", "quote": "Carbon Monoxide (CO)"},
    ),
    item(
        "K40",
        "MSDS",
        "acronym",
        "in_hira",
        "Acronym for the safety data document named in controls.",
        "define",
        ["MSDS material safety data sheet acronym SDS"],
        found_in={"section": "6.0 Existing controls, hazard 1, control 9", "quote": "guidelines of MSDS"},
    ),
    item(
        "K41",
        "RAL",
        "acronym",
        "in_hira",
        "Risk Acceptable Level code used in ratings (RAL - 4).",
        "define",
        ["risk acceptable level RAL occupational risk assessment"],
        found_in={"section": "9.0 Risk ratings", "quote": "RAL=RAL - 4"},
    ),
    item(
        "K42",
        "OH&S",
        "acronym",
        "in_hira",
        "Appears in OH&S Opportunities section.",
        "define",
        ["OH&S occupational health and safety acronym"],
        found_in={"section": "8.0 Risk assessment", "quote": "OH&S Opportunities: Nil."},
    ),
    item(
        "K43",
        "QSHE",
        "acronym",
        "in_hira",
        "Appears in document reference QSHE-H-C&I-G-01.",
        "define",
        ["QSHE quality safety health environment acronym"],
        found_in={"section": "header", "quote": "QSHE-H-C&I-G-01"},
    ),
    item(
        "K44",
        "C&I",
        "acronym",
        "in_hira",
        "Appears in document reference and denotes instrumentation domain.",
        "define",
        ["C&I control and instrumentation acronym"],
        found_in={"section": "header", "quote": "QSHE-H-C&I-G-01"},
    ),
    item(
        "K45",
        "competent authority",
        "role",
        "in_hira",
        "Role that grants clearance/permission before the job.",
        "define",
        ["competent authority factories permit to work"],
        found_in={
            "section": "6.0 Existing controls, hazard 1, control 2",
            "quote": "Clearance /Permission to be taken from competent  authority.",
        },
    ),
    item(
        "K46",
        "contract workmen",
        "role",
        "in_hira",
        "One of the groups listed as personnel at risk.",
        "define",
        ["contract workmen industrial safety definition"],
        found_in={
            "section": "3.0 Personnel at risk",
            "quote": "Instrumentation department employees & contract workmen.",
        },
    ),
    item(
        "K47",
        "Instrumentation department employees",
        "role",
        "in_hira",
        "Employees named as at risk and owning the activity.",
        "define",
        ["instrumentation technician steel plant role"],
        found_in={
            "section": "3.0 Personnel at risk",
            "quote": "Instrumentation department employees & contract workmen.",
        },
    ),
]

knowledge_map = {
    "hira_ref": "QSHE-H-C&I-G-01",
    "assumed_reader": "engineer with general science and no steel, gas or plant-safety knowledge",
    "max_depth": 3,
    "items": km_items,
    "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
}


# ---------------------------------------------------------------------------
# Helpers for topic docs
# ---------------------------------------------------------------------------
def td(id_, term, type_, one_line, purpose, where, sources, confidence, plant_to_confirm, **extra):
    d = {
        "id": id_,
        "term": term,
        "type": type_,
        "one_line": one_line,
        "purpose_in_plant": purpose,
        "where_in_plant": where,
        "sources": sources,
        "confidence": confidence,
        "plant_to_confirm": plant_to_confirm,
    }
    d.update(extra)
    return d


topic_docs = []

topic_docs.append(
    td(
        "K01",
        "Maintenance / replacement of field instruments on poisonous/hazardous fuel-gas systems",
        "system",
        "Scheduled or breakdown work to service or swap measuring instruments mounted on toxic fuel-gas piping without leaving the gas free to escape into the work area.",
        "Keeps pressure, flow and composition measurements available so operators can run and protect furnaces and gas networks safely.",
        "Typically at instrument racks, local panels and tapping points along coke-oven gas, blast-furnace gas, converter/LD gas and mixed-gas mains and consumers across an integrated steel plant.",
        [S["sg_book"], S["control_impulse"], S["aist_gas"]],
        "high",
        [
            "Exact job steps and restore-to-service sequence at this site",
            "Which zones and gas services are in scope for this HIRA",
            "Permit and competent-authority names used locally",
        ],
        how_it_works=(
            "Sequence in general: (1) pre-job safety discussion and permission from the area authority; "
            "(2) confirm atmosphere with a calibrated CO/portable monitor; (3) isolate the instrument from the live process line using root/block valves or manifold valves; "
            "(4) shut, isolate and drain/vent impulse lines so trapped gas/pressure is relieved to a safe place; "
            "(5) re-check CO; (6) open, remove or replace the transmitter/switch/analyzer hardware using correct tools; "
            "(7) remake joints, leak-check, restore valves in the correct order, and return the loop to service. "
            "On fuel-gas service the critical physical idea is positive isolation plus verification that residual toxic gas is below the plant/legal limit before flanges are opened."
        ),
        operating_conditions=[
            nf("50", "ppm", "India Factories Act Second Schedule 8-hour TWA limit for carbon monoxide (also used as HIRA acceptance criterion)", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("<=50", "ppm", "SG/21 example criterion: check CO in working area / vicinity less than or equal to 50 ppm before hot work near charged gas lines", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        failure_modes=[
            "Working on a transmitter that is still open to the process line → sudden release of fuel gas / CO.",
            "Draining impulse lines without monitoring → unrecognized toxic atmosphere.",
            "Using sparking tools on flammable gas service → ignition at a leak.",
            "Restoring valves in the wrong order on a DP manifold → over-ranging the sensor or bypassing process fluid through the equalizer.",
        ],
        hazards_to_people=[
            "Inhalation of leaked fuel gas (especially CO) causing poisoning, eye/nose/throat irritation, unconsciousness or death.",
            "Cuts, sprains or fractures while lifting/handling instruments and tools.",
            "Slips and falls on platforms, stairs or oily floors around gas systems.",
        ],
        usual_safeguards=[
            "Typical practice (not claiming this plant): permit/clearance, toolbox talk, calibrated portable CO monitor, isolation and drain of impulse lines, PPE per SDS/SG-18, non-sparking tools, housekeeping and handrails.",
        ],
        why_humans_work_on_it=(
            "Transmitters, switches and analyzers drift, plug, leak or fail; impulse lines foul; and replacements are needed after damage. "
            "Work is typically periodic preventive maintenance plus breakdown repair. The job involves isolation, venting/draining, mechanical change-out, electrical/loop checks and controlled return to service."
        ),
        related=["K02", "K03", "K04", "K07", "K08", "K14"],
    )
)

topic_docs.append(
    td(
        "K02",
        "Steel plant fuel gas systems (BFG, COG, converter/LD gas, mixed gas)",
        "system",
        "The network that collects by-product gases from ironmaking and steelmaking, cleans and stores them, blends them as needed, and distributes them as fuel to plant consumers.",
        "Recovers chemical energy from process gases and supplies burners, stoves, boilers and furnaces while the same pipes create toxic and flammable atmospheres if they leak.",
        "Typically from coke ovens and by-product plant, blast furnace gas cleaning/holders, BOF/converter gas recovery, mixing stations, and distribution mains to reheating furnaces, power plant and other consumers.",
        [S["sg_book"], S["liu_mixed"], S["aist_gas"]],
        "high",
        ["Site-specific gas network diagram and which services feed each instrument zone"],
        how_it_works=(
            "Coal is carbonized in coke ovens → coke oven gas is cleaned and sent to the fuel-gas network. "
            "Iron ore is reduced in the blast furnace → blast furnace gas is cleaned and often stored in a gas holder. "
            "Hot metal is refined in a basic oxygen converter → converter/LD gas rich in CO may be recovered. "
            "Gases are sometimes blended (mixed gas) to a target heating value, then piped under controlled pressure to users. "
            "Field instruments on these systems measure pressure, differential pressure, and composition so the network can be operated safely."
        ),
        operating_conditions=[
            nf("23-27", "% by volume", "Typical CO content of blast furnace gas in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("6-10", "% by volume", "Typical CO content of coke oven gas in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("60-70", "% by volume", "Typical CO content of LD/converter gas in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("10-60", "% by volume", "CO content of mixed gas depending on composition (SG/21 Table 1)", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        failure_modes=[
            "Leak at flange, valve packing, instrument tap or impulse line → toxic/flammable atmosphere.",
            "Loss of positive pressure / air ingress → explosive mixture inside a gas main.",
            "Failed isolation during maintenance → worker exposure to undiluted process gas.",
        ],
        hazards_to_people=[
            "CO poisoning from invisible/odourless leaks (BFG, LDG, many mixed gases).",
            "Fire or explosion if an ignition source meets a flammable leak or air-gas mixture.",
            "Eye/nose/throat irritation from gas constituents and combustion products.",
        ],
        usual_safeguards=[
            "Typical practice: continuous/portable CO monitoring, permits, positive isolation, purging, non-sparking tools, training, emergency response arrangements (per SG/21 style guidance).",
        ],
        why_humans_work_on_it=(
            "Instruments and impulse lines on the gas network need calibration, unplugging, gasket changes and replacements. Humans must approach live or recently isolated gas equipment to keep measurement and control available."
        ),
        related=["K09", "K10", "K11", "K12", "K13", "K26"],
    )
)

# Equipment topic docs K03-K08
topic_docs.append(
    td(
        "K03",
        "Pressure transmitter (process pressure transmitter)",
        "equipment",
        "A field device that senses process pressure and converts it into a standard electrical or digital signal for indication and control.",
        "Tells operators and control systems the pressure in a pipe, vessel or gas main so the process can be regulated and protected.",
        "Typically mounted near the process tap or on an instrument rack, connected through impulse tubing and isolation/root valves; signal cables go to a junction box or control system.",
        [S["control_impulse"], S["sg_book"]],
        "high",
        ["Manufacturer models and ranges used on each gas service", "Local isolation valve / manifold arrangement"],
        how_it_works=(
            "Process pressure reaches a sensing diaphragm or similar element through an impulse line. "
            "The deflection is converted (capacitance, piezoresistive, etc.) into a 4–20 mA or digital output. "
            "A block/root valve isolates the transmitter; a vent/drain relieves trapped pressure before the instrument is opened or removed."
        ),
        operating_conditions=[
            nf("missing", "missing", "Site-specific calibrated range and design pressure are organisation-specific", "missing", "missing"),
        ],
        failure_modes=[
            "Plugged impulse line → false pressure reading.",
            "Diaphragm damage from overpressure or corrosive/dirty gas.",
            "Leak at process connection or vent → gas release to atmosphere.",
            "Electronics/power failure → loss of signal (fail direction depends on configuration).",
        ],
        hazards_to_people=[
            "Opening a still-pressurized transmitter or fitting on toxic fuel gas → inhalation of CO-bearing gas.",
            "Sharp edges and weight of the device during handling → cuts/sprains.",
        ],
        usual_safeguards=[
            "Typical: isolate, vent/drain, gas test, PPE, correct tools, leak check on return.",
        ],
        why_humans_work_on_it=(
            "Calibration, zero checks, diaphragm seal issues, wiring faults and mechanical damage require periodic attendance. Frequency varies by criticality; work usually includes isolation, venting, replacement or calibration, and controlled recommissioning."
        ),
        related=["K04", "K07", "K17", "K36"],
    )
)

topic_docs.append(
    td(
        "K04",
        "Differential pressure transmitter (DP transmitter)",
        "equipment",
        "A transmitter that measures the difference between two pressures (high and low taps), commonly for flow, level or filter differential.",
        "Provides the differential signal used for flow inference across orifices, level in pressurized vessels, or differential across equipment on gas services.",
        "Usually close-coupled to a three-valve or five-valve manifold with two impulse lines from high and low process taps.",
        [S["control_impulse"], S["sg_book"]],
        "high",
        ["Manifold type and tap locations on each DP application"],
        how_it_works=(
            "High-side and low-side pressures act on opposite sides of a sensing capsule. "
            "A three-valve manifold has two block valves and an equalizing valve. "
            "To take the transmitter out of service safely, block valves are closed and the equalizer used so the cell is not over-ranged; then vents/drains relieve trapped fluid/gas before disconnection."
        ),
        operating_conditions=[
            nf("missing", "missing", "Site DP ranges and static line pressures are organisation-specific", "missing", "missing"),
        ],
        failure_modes=[
            "Equalizer left open with both blocks open → cross-flow through impulse lines / loss of fill fluid.",
            "One side plugged → large false DP and possible control upset.",
            "Leak on either impulse line → gas escape and wrong reading.",
        ],
        hazards_to_people=[
            "Same toxic-gas release risk as pressure transmitters when impulse lines contain fuel gas.",
            "Handling heavy manifolds/transmitters → musculoskeletal injury.",
        ],
        usual_safeguards=[
            "Typical: follow manifold sequence, isolate and drain both sides, CO monitoring on gas service, tag valves.",
        ],
        why_humans_work_on_it=(
            "DP cells need zeroing, calibration, manifold gasket changes and unplugging of impulse lines. Humans perform this under isolation because wrong valve order can damage the sensor or release process gas."
        ),
        related=["K03", "K07", "K18"],
    )
)

topic_docs.append(
    td(
        "K05",
        "Process switches (pressure/flow/level switches)",
        "equipment",
        "Field devices that change an electrical contact state when a process variable crosses a set point.",
        "Provide simple on/off signals for alarms, interlocks or starting/stopping equipment based on pressure or related variables.",
        "Mounted on process piping or vessels, often via the same style of impulse connection used by transmitters.",
        [S["control_impulse"], S["sg_book"]],
        "medium",
        ["Which switch types and set points exist on the named gas services"],
        how_it_works=(
            "A sensing element moves with pressure (or another variable) and actuates a microswitch or similar contact at a calibrated trip point. "
            "Maintenance still requires isolation from the process because the sensing chamber may contain process gas."
        ),
        hazards_to_people=[
            "Opening a switch still connected to fuel gas → toxic exposure.",
            "Manual handling injuries during replacement.",
        ],
        related=["K03", "K36"],
    )
)

topic_docs.append(
    td(
        "K06",
        "Analyzer (process / gas analyzer)",
        "equipment",
        "An instrument that measures composition of a process or sample gas stream (for example CO or multi-component fuel gas analysis).",
        "Gives operators composition information needed for combustion control, gas mixing, environmental reporting or safety monitoring.",
        "Often installed in analyzer houses or local shelters with sample takeoff, conditioning (filters, coolers), and return/vent of sample gas.",
        [S["sg_book"], S["aist_gas"], S["osha_co"]],
        "medium",
        ["Analyzer technologies and sample-system tags used on these gas services"],
        how_it_works=(
            "A sample is drawn from the process, conditioned, and presented to a sensing method (infrared, electrochemical, chromatography, etc.). "
            "Sample lines and vents can contain the same toxic fuel gas as the main, so isolation and gas testing apply when maintaining analyzers or their sample systems."
        ),
        operating_conditions=[
            nf("50", "ppm", "Workplace CO TWA reference often used when checking areas around gas equipment (Factories Act Second Schedule)", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=[
            "Sample line leak → local toxic atmosphere.",
            "Plugged filter/cooler → bad reading and possible overpressure of sample components.",
            "Calibration drift → false composition used for control decisions.",
        ],
        hazards_to_people=[
            "Exposure to sample or vented fuel gas containing high CO.",
            "Confined analyzer-shelter atmospheres if ventilation fails.",
        ],
        usual_safeguards=[
            "Typical: ventilation, fixed/portable CO monitors, isolation of sample points, SDS-based PPE.",
        ],
        why_humans_work_on_it=(
            "Analyzers need calibration gases, filter changes, sensor replacement and sample-line cleaning. Humans enter analyzer areas and open sample systems that may still contain process gas."
        ),
        related=["K08", "K13", "K07"],
    )
)

topic_docs.append(
    td(
        "K07",
        "Impulse lines (instrument impulse tubing)",
        "equipment",
        "Small-bore tubing that carries process pressure (and a small volume of process fluid or gas) from the pipe tap to a transmitter, switch or manifold.",
        "Lets the sensitive instrument be mounted in an accessible place while still seeing true process pressure.",
        "Run from root valves on gas mains or equipment to local instrument stands; may include condensate pots, drip legs and manifolds.",
        [S["control_impulse"], S["sg_book"]],
        "high",
        ["Tubing material, routing and drain points on each gas service"],
        how_it_works=(
            "When the root/block valve is open, process pressure communicates through the tube to the instrument. "
            "For gas service the tube volume is process gas. Before maintenance, lines are isolated and drained/vented so that opening fittings does not release pressurized toxic gas. "
            "SG/21 states gas impulse lines shall not be repaired under pressure and shall not be blown out with the mouth; cleaning uses compressed air/nitrogen after proper isolation."
        ),
        operating_conditions=[
            nf("missing", "missing", "Line pressure equals local process pressure; site-specific", "missing", "missing"),
        ],
        failure_modes=[
            "Leak at fitting → continuous gas release.",
            "Blockage → false instrument reading.",
            "Repair under pressure → sudden blowout of gas into the face/work area.",
        ],
        hazards_to_people=[
            "Direct jet or cloud of CO-bearing gas when a fitting is opened.",
            "Aspiration hazard if someone attempts to blow a line by mouth (prohibited in SG/21).",
        ],
        usual_safeguards=[
            "Typical: isolate both ends, drain/vent safely, gas test, never mouth-blow, use N2/air only after isolation.",
        ],
        why_humans_work_on_it=(
            "Impulse lines plug with dust, condensate or deposits and develop leaks. Clearing, re-tubing and remaking joints is routine instrument maintenance on gas systems."
        ),
        related=["K03", "K04", "K18"],
        common_confusions=[
            "Impulse line is not the main process pipe; it is the small instrument connection that still contains process gas when open to the tap.",
        ],
    )
)

topic_docs.append(
    td(
        "K08",
        "Portable CO / multi-gas monitor (calibrated portable monitor)",
        "equipment",
        "A hand-carried detector that measures carbon monoxide (and often other gases) in air and displays concentration in ppm.",
        "Gives workers a real-time check that the workplace atmosphere is within the accepted CO limit before and after isolating impulse lines.",
        "Carried by people entering gas-hazard areas; used at the job point around transmitters, flanges and drains.",
        [S["niosh_echem"], S["figaro_co"], S["sg_book"], S["osha_co"]],
        "high",
        ["Monitor make/model, alarm set points and calibration gas used on site"],
        how_it_works=(
            "Most portable CO sensors are electrochemical: CO diffuses to a working electrode, is oxidized, and produces a current proportional to concentration. "
            "Electronics convert that current to a ppm reading and trigger alarms. "
            "Calibration uses clean zero air and a certified CO span gas; NIOSH guidance stresses calibrating near expected temperature/humidity and checking often."
        ),
        operating_conditions=[
            nf("50", "ppm", "Common workplace reference / HIRA criterion for CO (8-h TWA basis in Factories Act Second Schedule)", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("1200", "ppm", "NIOSH IDLH for carbon monoxide", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            nf("20 to 50", "ppm", "Example span-gas concentration range often used to calibrate portable CO monitors (NIOSH NMAM method guidance)", "https://www.cdc.gov/niosh/nmam/pdf/6604.pdf", "NIOSH NMAM Method 6604 (CO)"),
        ],
        failure_modes=[
            "Out-of-calibration or expired sensor → false low reading (fail-dangerous for the worker).",
            "Blocked inlet filter → slow or no response.",
            "Cross-interference or damage from other gases → biased reading.",
        ],
        hazards_to_people=[
            "Relying on a faulty monitor can leave workers in a toxic atmosphere without warning.",
        ],
        usual_safeguards=[
            "Typical: bump test/calibration before use, fresh-air zero, spare batteries, two-person working in gas areas (SG/21).",
        ],
        why_humans_work_on_it=(
            "Monitors themselves need calibration, sensor replacement and battery care. More importantly, humans carry them as the primary atmospheric check during instrument jobs on gas systems."
        ),
        related=["K13", "K19", "K20"],
    )
)

# Substances K09-K13
def substance_doc(id_, term, one, purpose, where, sources, conf, plant, how, comps, numbers, hazards, related):
    return td(
        id_,
        term,
        "substance",
        one,
        purpose,
        where,
        sources,
        conf,
        plant,
        how_it_works=how,
        operating_conditions=numbers,
        failure_modes=["Leak from piping, flanges, valves or instrument taps → atmospheric exposure.", "Accumulation in poorly ventilated pockets → rapid poisoning."],
        hazards_to_people=hazards,
        usual_safeguards=["Typical: CO monitoring, isolation/purging, SDS-based PPE, ignition control, training (SG/21 style)."],
        substance_extras={
            "composition_notes": comps,
            "toxic_exposure_limits": [
                nf("50", "ppm", "Factories Act Second Schedule 8-hour TWA for carbon monoxide", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
                nf("400", "ppm", "Factories Act Second Schedule 15-minute STEL for carbon monoxide", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
                nf("35", "ppm", "NIOSH REL TWA for carbon monoxide (up to 10-hour)", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
                nf("200", "ppm", "NIOSH ceiling for carbon monoxide", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            ],
            "flammable_range_notes": "Fuel gases are flammable/explosive in air within gas-specific LEL–UEL bands (see SG/21 tables and SDS).",
            "density_versus_air": "CO vapor density about 0.97 (slightly lighter than air) per OSHA chemical data.",
            "odour": "Depends on gas: BFG/LDG/many mixed gases odourless; raw COG may have sulfur/tar odour.",
            "health_effects": "CO binds hemoglobin forming carboxyhemoglobin; symptoms progress from headache/irritation to confusion, unconsciousness and death. Eyes/nose/throat irritation also listed in this HIRA.",
            "first_aid_high_level": "Remove to fresh air, seek emergency medical care for CO poisoning; follow the specific SDS for the gas mixture. Site emergency arrangements belong in Part B.",
        },
        related=related,
    )


topic_docs.append(
    substance_doc(
        "K09",
        "Coke oven gas (COG)",
        "A flammable, toxic by-product gas from heating coal in coke ovens, containing hydrogen, methane, carbon monoxide and often sulfur compounds.",
        "Used as a medium-to-high calorific fuel within the steelworks after cleaning.",
        "Generated at coke ovens/by-product plant and distributed in COG mains to consumers and mixing stations.",
        [S["cog_sds"], S["sg_book"], S["aist_gas"]],
        "high",
        ["Actual cleaned vs raw COG composition and H2S residual at this plant"],
        "Coal is heated without air in ovens; volatile matter leaves as raw coke oven gas, is cooled and cleaned (tar, ammonia, light oil, sulfur removal to varying degrees), then compressed/distributed as fuel.",
        "Example raw COG SDS (Stelco): H2 about 52-59%, CH4 26-33%, CO 4.5-7%, plus H2S, HCN and other toxics. SG/21 lists cleaned COG CO typically 6-10% vol.",
        [
            nf("4.5-7.0", "% weight", "Carbon monoxide fraction in example raw coke oven gas SDS (Stelco)", S["cog_sds"]["url"], S["cog_sds"]["publisher"]),
            nf("6-10", "% by volume", "CO content of COG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("6", "% in air", "Lower explosive limit for COG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("31", "% in air", "Higher explosive limit for COG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        [
            "CO poisoning; additional toxicity from H2S/HCN/aromatics in raw gas.",
            "Fire/explosion; pyrophoric deposits can ignite when COG lines are opened to air (SG/21).",
            "Irritation of eyes, nose and throat.",
        ],
        ["K13", "K12", "K14"],
    )
)

topic_docs.append(
    substance_doc(
        "K10",
        "Blast furnace gas (BFG)",
        "A low-calorific, usually odourless process gas from the blast furnace that contains a large fraction of carbon monoxide mixed with nitrogen and carbon dioxide.",
        "Recovered as fuel for hot stoves, boilers and other consumers after cleaning and often storage in a gas holder.",
        "From blast-furnace top-gas cleaning plant through BFG mains and holders to users and mixing stations.",
        [S["bfg_sds"], S["sg_book"], S["aist_gas"]],
        "high",
        ["Plant BFG typical analysis and holder pressures"],
        "Air (often oxygen-enriched) blasts through a burden of ore, coke and flux; off-gas leaves the furnace top, is cleaned of dust, and is used as fuel. High nitrogen content lowers heating value but CO remains high enough to be lethal if leaked.",
        "Example SDS (Stelco): N2 47-60%, CO 19-25%, CO2 17-25%, H2 2-9.6%. SG/21: CO typically 23-27% vol; odourless; highly toxic.",
        [
            nf("19-25", "% weight", "Carbon monoxide in example blast furnace gas SDS (Stelco)", S["bfg_sds"]["url"], S["bfg_sds"]["publisher"]),
            nf("23-27", "% by volume", "CO content of BFG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("35", "% in air", "Lower explosive limit for BFG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("73.5", "% in air", "Higher explosive limit for BFG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        [
            "Rapid CO poisoning because leaks give no smell warning.",
            "Asphyxiation and flammability/explosion hazards.",
            "Irritation listed in HIRA for gas exposure.",
        ],
        ["K13", "K12", "K14"],
    )
)

topic_docs.append(
    substance_doc(
        "K11",
        "Converter gas (BOF / LD gas)",
        "A process gas recovered during basic oxygen steelmaking that is often extremely rich in carbon monoxide.",
        "Used as a high-CO fuel after recovery and cleaning, alone or blended into mixed gas.",
        "At the steel melting shop / converter gas recovery system, then into plant fuel-gas distribution.",
        [S["conv_sds"], S["sg_book"], S["ifrf_bof"], S["ispat_conv"]],
        "high",
        ["Whether converter gas is recovered on this site and its design composition"],
        "Oxygen blown onto hot metal decarburizes the bath; off-gas rich in CO is captured in a recovery hood/system during part of the blow, cleaned, and sent to holders or the mixed-gas network.",
        "ArcelorMittal SDS example: CO 50-85 vol%, N2 10-30%, CO2 10-25%, H2 0.4-7%. SG/21 LDG: CO 60-70% vol; extremely toxic; odourless.",
        [
            nf("50-85", "% by volume", "Carbon monoxide range in ArcelorMittal converter-gas SDS", S["conv_sds"]["url"], S["conv_sds"]["publisher"]),
            nf("60-70", "% by volume", "CO content of LDG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("15", "% in air", "Lower explosive limit for LDG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("72", "% in air", "Higher explosive limit for LDG in SG/21 Table 1", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        [
            "Very high acute toxicity from CO; short exposures to undiluted gas can be fatal.",
            "Extremely flammable compressed/process gas hazards.",
            "Reproductive toxicity classifications appear on some converter-gas SDS documents (confirm local SDS).",
        ],
        ["K13", "K12", "K14"],
    )
)

topic_docs.append(
    substance_doc(
        "K12",
        "Mixed gas (MG) – blended steel-plant fuel gas",
        "A blended fuel made from blast-furnace gas, coke-oven gas and/or converter gas mixed to a target heating value and flow.",
        "Stabilizes fuel quality for boilers, reheating furnaces and other consumers when individual by-product gases vary.",
        "At mixing stations / mixed-gas holders and on mixed-gas distribution mains and instrument taps.",
        [S["sg_book"], S["liu_mixed"], S["aist_gas"]],
        "high",
        ["Blend recipe and resulting CO% used at this plant"],
        "Individual process gases are metered into a mixer or holder so the outgoing stream meets a heating-value target. Composition—and therefore CO content and explosivity—changes with the recipe.",
        "SG/21: mixed gas highly toxic; CO 10-60% depending on composition; odourless; LEL/HEL depend on blend.",
        [
            nf("10-60", "% by volume", "CO content of mixed gas depending on composition (SG/21 Table 1)", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("10-30", "% in air", "Lower explosive limit range for mixed gas (SG/21 Table 1)", S["sg_book"]["url"], S["sg_book"]["publisher"]),
            nf("35-70", "% in air", "Higher explosive limit range for mixed gas (SG/21 Table 1)", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        [
            "CO poisoning risk varies with blend but remains serious.",
            "Fire/explosion; no reliable odour warning for many blends.",
        ],
        ["K09", "K10", "K11", "K13"],
    )
)

topic_docs.append(
    td(
        "K13",
        "Carbon monoxide (CO)",
        "substance",
        "A colorless, odorless, flammable gas that binds to hemoglobin more strongly than oxygen and causes chemical asphyxia.",
        "Present as a major toxic constituent of steel-plant fuel gases; workplace concentration is the key measured control parameter in this HIRA.",
        "Inside fuel-gas pipes and, after leaks or during venting/draining of impulse lines, in workplace air around gas systems and instrument jobs.",
        [S["osha_co"], S["niosh_co"], S["fac_sch2"], S["sg_book"]],
        "high",
        ["Plant alarm set points and response actions for given CO readings"],
        how_it_works=(
            "CO is produced whenever carbonaceous material reacts with limited oxygen (as in blast furnaces, coke ovens and converters). "
            "Inhaled CO forms carboxyhemoglobin, reducing oxygen delivery to tissues. SG/21 notes hemoglobin affinity for CO hundreds of times that for oxygen. "
            "Because CO is colorless and odorless, instruments—not smell—are required to detect it."
        ),
        operating_conditions=[
            nf("50", "ppm", "Factories Act Second Schedule 8-hour TWA; OSHA PEL 8-hour TWA", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("55", "mg/m3", "Factories Act Second Schedule / OSHA equivalent mass concentration for 50 ppm TWA", S["osha_co"]["url"], S["osha_co"]["publisher"]),
            nf("400", "ppm", "Factories Act Second Schedule 15-minute STEL", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("1200", "ppm", "NIOSH IDLH", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            nf("12.5", "% by volume", "Lower explosive limit (OSHA)", S["osha_co"]["url"], S["osha_co"]["publisher"]),
            nf("74", "% by volume", "Upper explosive limit (OSHA)", S["osha_co"]["url"], S["osha_co"]["publisher"]),
        ],
        failure_modes=["Undetected accumulation in work area.", "Monitor reading trusted despite failed calibration."],
        hazards_to_people=[
            "Headache, nausea, giddiness, impaired judgment, unconsciousness, death (SG/21 symptom progression).",
            "Irritation of eyes, nose and throat as listed in this HIRA for gas exposure.",
            "Fire/explosion within flammable range.",
        ],
        usual_safeguards=["Typical: exposure limits, continuous/portable monitoring, ventilation, isolation, respiratory PPE per SDS when required."],
        substance_extras={
            "cas": "630-08-0",
            "toxic_exposure_limits": [
                nf("50", "ppm", "8-hour TWA – Factories Act Second Schedule / OSHA PEL", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
                nf("400", "ppm", "15-minute STEL – Factories Act Second Schedule", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
                nf("35", "ppm", "NIOSH REL TWA", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
                nf("200", "ppm", "NIOSH ceiling", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
                nf("1200", "ppm", "NIOSH IDLH", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            ],
            "flammable_range": "LEL 12.5% to UEL 74% by volume (OSHA)",
            "density_versus_air": "Vapor density about 0.97 (OSHA)",
            "odour": "Odorless",
            "health_effects_by_dose": "Effects scale with concentration and time via carboxyhemoglobin; SG/21 blood-CO table links rising %COHb to headache, confusion, unconsciousness and death.",
            "first_aid_high_level": "Fresh air, emergency medical treatment; follow SDS. Do not treat plant emergency phone numbers as Part A facts.",
        },
        related=["K09", "K10", "K11", "K12", "K20"],
        common_confusions=[
            "50 ppm TWA is an 8-hour average limit, not a guarantee that short peaks are harmless; the Second Schedule also lists a 400 ppm 15-min STEL.",
            "The HIRA also lists a separate administrative limit of 15 minutes exposure time—confirm how the plant applies TWA vs short-duration rules in Part B.",
        ],
    )
)

# Hazards K14-K16
topic_docs.append(
    td(
        "K14",
        "Exposure to leakage of gases (gas poisoning / irritation)",
        "hazard",
        "Unplanned presence of fuel gas in the breathing zone leading to poisoning and irritation of eyes, nose and throat.",
        "Names the primary health hazard when maintaining instruments on toxic gas systems.",
        "At any leak path: impulse-line drains, opened transmitter flanges, valve packings, sample points, or poorly ventilated pockets near gas mains.",
        [S["sg_book"], S["osha_co"], S["aist_gas"]],
        "high",
        ["Historical leak locations and fixed monitor coverage on site"],
        hazards_to_people=[
            "Inhalation of CO-bearing gas → carboxyhemoglobin formation → headache to fatal poisoning.",
            "Irritation of eyes, nose and throat as stated in the HIRA.",
            "Secondary trauma if a worker collapses in a hazardous area.",
        ],
        operating_conditions=[
            nf("50", "ppm", "HIRA / Factories Act referenced CO TWA acceptance level", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=["Isolation omitted", "Drain directed into work area", "Monitor not used or not calibrated"],
        usual_safeguards=["Isolation, draining, CO measurement, time limits, PPE, MSDS, clearance, pre-job talk – as listed in the HIRA and detailed in SG/21 generically."],
        related=["K13", "K17", "K18", "K19"],
    )
)

topic_docs.append(
    td(
        "K15",
        "Equipment handling injuries",
        "hazard",
        "Injury from manually lifting, positioning or using tools and instruments—cuts, fractures and sprains.",
        "Captures mechanical injury risk during instrument removal and tool use, separate from gas toxicity.",
        "At local instrument racks, platforms and workshops where transmitters and tools are handled.",
        [S["sg_book"]],
        "medium",
        ["Typical instrument weights and preferred handling aids on site"],
        hazards_to_people=["Cuts from sharp edges or tools", "Sprains and fractures from drops, awkward posture or slips while carrying equipment"],
        usual_safeguards=["Typical: proper tools (including non-sparking where required), training, gloves, stable footing, team lifts for heavy items."],
        related=["K22", "K03"],
    )
)

topic_docs.append(
    td(
        "K16",
        "Slip and fall",
        "hazard",
        "Loss of footing or balance leading to sprain, cut injury or fracture.",
        "Addresses access hazards on plant floors, stairs and platforms around the job.",
        "Walkways, stairways, oily or wet floors, and elevated instrument platforms near gas systems.",
        [S["sg_book"]],
        "medium",
        ["Platform standards and known slip locations in applicable zones"],
        hazards_to_people=["Sprain, cut injury, fracture as listed in the HIRA", "Fall from height if handrails missing on elevated racks"],
        usual_safeguards=["Housekeeping, caution boards, training on safe practice, hand rails (as listed)."],
        related=["K32"],
    )
)

# Controls K17-K22, K28-K32 covered partly as explain
topic_docs.append(
    td(
        "K17",
        "Isolate transmitter from process line",
        "control",
        "Closing the valves that connect the live process pipe to the transmitter so process gas cannot reach the instrument being opened.",
        "Creates a physical barrier between the hazardous gas main and the work.",
        "At root valves and/or manifold block valves adjacent to the transmitter.",
        [S["control_impulse"], S["sg_book"]],
        "high",
        ["Valve tagging/LOTO practice and who verifies isolation"],
        how_it_works=(
            "A root or block valve in the impulse path is closed so the process pressure path is interrupted. "
            "Isolation alone may leave pressurized gas trapped between the valve and the transmitter; draining/venting (K18) is still required before opening fittings."
        ),
        operating_conditions=[],
        failure_modes=["Wrong valve closed", "Passing/leaking isolation valve", "Isolation not verified"],
        hazards_to_people=["False belief of isolation → opening a live gas connection"],
        usual_safeguards=["Typical: dual isolation where required, tagging, pressure-zero verification, independent check."],
        related=["K03", "K18", "K36"],
    )
)

topic_docs.append(
    td(
        "K18",
        "Shutdown / isolation and draining of impulse lines",
        "control",
        "Taking impulse tubing out of service and emptying trapped process gas/fluid to a safe relief path before starting mechanical work.",
        "Removes residual energy and toxic inventory from the small-bore lines workers will open.",
        "At manifold vents/drains and designated safe drain points for instrument tubing on gas services.",
        [S["control_impulse"], S["sg_book"]],
        "high",
        ["Approved drain/vent points and whether drains go to flare, safe area, or atmosphere"],
        how_it_works=(
            "After block valves are closed, vent/drain valves are opened slowly so trapped pressure falls. "
            "On gas service the discharged gas may be toxic—atmosphere monitoring is required. "
            "SG/21: do not repair gas impulse lines under pressure; do not blow them with the mouth; clean with air/N2 only after isolation."
        ),
        operating_conditions=[
            nf("50", "ppm", "CO acceptance referenced by HIRA for work atmosphere", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=["Drain into occupied area without monitoring", "Incomplete drain leaving pressure in fittings"],
        hazards_to_people=["Face-level CO release during venting", "Projectile injury from pressurized fittings"],
        usual_safeguards=["Monitor before/after, PPE, controlled vent path, verify zero energy."],
        related=["K07", "K19"],
    )
)

topic_docs.append(
    td(
        "K19",
        "Measuring CO with a calibrated portable monitor before and after isolating impulse lines",
        "control",
        "Using a working, calibrated detector to prove the air CO level is acceptable at the key moments of the job.",
        "Detects invisible CO that smell cannot warn about, both before workers trust isolation and after lines are disturbed.",
        "At the breathing zone and near drain/vent points of the instrument job.",
        [S["niosh_echem"], S["sg_book"], S["fac_sch2"]],
        "high",
        ["Exact alarm set points and actions if reading exceeds limit"],
        how_it_works=(
            "Worker zeros/bump-tests the monitor, measures before isolation work, performs isolation/drain, then measures again. "
            "If readings exceed the acceptance criterion, work stops and controls are reinforced."
        ),
        operating_conditions=[
            nf("50", "ppm", "HIRA stated CO criterion linked to 8-hour TWA", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=["Uncalibrated instrument", "Measuring at the wrong location", "Ignoring alarms"],
        hazards_to_people=["False negative reading → continued work in toxic air"],
        usual_safeguards=["Calibration regime, bump tests, two-person rule in gas areas (SG/21)."],
        related=["K08", "K20"],
    )
)

topic_docs.append(
    td(
        "K20",
        "CO < 50 ppm for 8-hour TWA",
        "control",
        "A numeric atmospheric acceptance rule: carbon monoxide in the work environment should be below 50 parts per million on an 8-hour time-weighted-average basis.",
        "Gives a clear go/no-go criterion aligned with the Factories Act Second Schedule limit cited in the HIRA.",
        "Applied to the workplace air where instrument maintenance on gas systems is performed.",
        [S["fac_sch2"], S["osha_co"], S["sg_book"]],
        "high",
        ["How the plant applies 50 ppm instantaneous portable readings versus true 8-hour TWA averaging"],
        how_it_works=(
            "TWA means the average concentration over an 8-hour workday. The Second Schedule lists CO at 50 ppm (55 mg/m3) TWA and also 400 ppm (440 mg/m3) as a 15-minute STEL. "
            "Portable monitors show instantaneous ppm; plants must define how that reading is used against the TWA rule."
        ),
        operating_conditions=[
            nf("50", "ppm", "8-hour TWA permissible limit for CO – Factories Act Second Schedule", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("55", "mg/m3", "Mass concentration equivalent listed with 50 ppm TWA", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("400", "ppm", "15-minute STEL for CO – Factories Act Second Schedule", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=["Treating any reading under 50 ppm as safe for unlimited time without considering peaks or STEL"],
        hazards_to_people=["Chronic or peak exposures still harmful if averaging rules are misunderstood"],
        usual_safeguards=["Combine with short-duration limits, continuous monitoring and stop-work triggers (Part B)."],
        related=["K23", "K21", "K37"],
        common_confusions=[
            "HIRA also limits exposure duration to 15 minutes—relationship to the legal 15-min STEL of 400 ppm must be confirmed in Part B, not assumed.",
        ],
    )
)

topic_docs.append(
    td(
        "K21",
        "Limiting exposure time to 15 minutes",
        "control",
        "An administrative rule that caps how long a person may remain exposed during the job at 15 minutes.",
        "Reduces dose when some exposure potential remains even with other controls.",
        "At the instrument job site during gas-system maintenance.",
        [S["fac_sch2"], S["sg_book"]],
        "medium",
        [
            "Whether 15 minutes is a hard stop-work limit regardless of CO reading",
            "How it interacts with the legal 15-minute STEL of 400 ppm CO",
        ],
        how_it_works=(
            "Time limiting reduces cumulative intake of toxic gas. It is a different control from the concentration limit: even at moderate concentrations, shorter time lowers dose. "
            "The Factories Act Second Schedule separately defines a 15-minute STEL of 400 ppm for CO; the HIRA's 15-minute exposure cap is an organisational control that Part B must explain."
        ),
        operating_conditions=[
            nf("15", "minutes", "HIRA administrative maximum exposure duration as written", "missing", "missing"),
            nf("400", "ppm", "Legal 15-minute STEL for CO in Factories Act Second Schedule (related but not identical concept)", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        failure_modes=["No timekeeping", "Multiple 15-minute entries without recovery intervals"],
        hazards_to_people=["Dose still accumulates if re-entry is repeated without limits"],
        usual_safeguards=["Rotation of workers, stopwatches/permits stating duration, atmosphere monitoring."],
        related=["K20", "K23"],
    )
)

topic_docs.append(
    td(
        "K22",
        "Non-sparking tools or grease-applied tools",
        "control",
        "Using tools that are less likely to create an ignition spark (non-sparking alloys) or that have grease applied to reduce sparking when working near flammable gas.",
        "Lowers the chance that a tool impact ignites a flammable gas-air mixture during equipment handling.",
        "At flanges, fittings and fasteners on or near fuel-gas instrument jobs.",
        [S["sg_book"]],
        "high",
        ["Approved tool list and when grease-applied steel tools are accepted versus true non-sparking alloys"],
        how_it_works=(
            "Friction or impact between certain metals can throw sparks. Non-ferrous non-sparking tools reduce that risk. "
            "SG/21 also mentions grease-smeared tools as a practice when opening flanges on gas systems to reduce spark generation. "
            "This control addresses ignition; it does not remove toxicity."
        ),
        operating_conditions=[],
        failure_modes=["Ordinary steel tools used in a flammable atmosphere", "Grease contaminated with grit still sparking"],
        hazards_to_people=["Fire/explosion if a spark meets a leak; also tool-related cuts if wrong tools improvised"],
        usual_safeguards=["Tool checks in permit, gas testing, remove ignition sources."],
        related=["K15", "K09", "K25"],
    )
)

# Standards K23-K25, K33
topic_docs.append(
    td(
        "K23",
        "Factories Act 1948 – Second Schedule (permissible exposure limits) – Carbon monoxide",
        "standard",
        "Indian factories legislation schedule that sets numerical workplace exposure limits for listed chemicals, including carbon monoxide.",
        "Provides the legal 50 ppm TWA figure cited in the HIRA for CO.",
        "Applies to factories in India for manufacturing processes; read with Section 41F on permissible limits.",
        [S["fac_sch2"], S["fac_pdf"], S["indiankanoon_41f"]],
        "high",
        ["Whether the plant still cites Factories Act schedules or successor OSHWC rules as the controlled legal copy"],
        standard_extras={
            "issuer": "Government of India (Factories Act, 1948)",
            "version_or_date": "Second Schedule as substituted (see S.O. notifications); CO entry as published in Schedule II tables",
            "who_it_applies_to": "Factories covered by the Act; Section 41F points to Second Schedule values as maximum permissible thresholds",
            "clause_summary": "For Carbon monoxide, Time-weighted average concentration (TWA) (8 hrs) is 50 ppm and 55 mg/m3; Short-term exposure limit (STEL) (15 min) is 400 ppm and 440 mg/m3.",
            "link": S["fac_sch2"]["url"],
        },
        where_in_plant="Referenced by safety/legal compliance teams and used to set workplace exposure criteria for CO.",
        related=["K20", "K13"],
        common_confusions=["HIRA text says 'second Schedule' and 'Carbon Mono Oxide gas 50 ppm TWA'—it does not restate the 400 ppm STEL; readers should still know STEL exists in the Schedule."],
    )
)

topic_docs.append(
    td(
        "K24",
        "Factories Act 1948 – Section 36 (precautions against dangerous fumes, gases, etc.)",
        "standard",
        "A legal provision requiring safe egress and atmospheric controls before people enter confined spaces where dangerous gas, fume, vapour or dust may overcome them.",
        "Underpins the duty to test/control dangerous atmospheres and not send people into hazardous confined spaces unprotected.",
        "Relevant wherever work could involve chambers, pits, pipes, flues or other confined spaces with dangerous fumes/gases—not only instrument racks in open air.",
        [S["sec36"], S["fac_pdf"]],
        "high",
        ["How the plant maps Section 36 duties to open-air impulse-line jobs versus true confined-space entry"],
        standard_extras={
            "issuer": "Government of India (Factories Act, 1948)",
            "version_or_date": "Section 36 as substituted by the Factories (Amendment) Act, 1987 (historical text widely cited; successor codes may now apply nationally)",
            "who_it_applies_to": "Factories; persons controlling entry to confined spaces with dangerous atmospheres",
            "clause_summary": "No entry to listed confined spaces with dangerous gas/fume/vapour/dust without adequate egress; before entry, practicable measures to bring levels within permissible limits and prevent ingress, plus either competent-person written certification after testing or suitable breathing apparatus with belt/rope held outside.",
            "link": S["sec36"]["url"],
        },
        where_in_plant="Cited in legal requirements of HIRAs involving dangerous fumes and gases.",
        related=["K14", "K45"],
    )
)

topic_docs.append(
    td(
        "K25",
        "SG/21 – Safety Guideline for Handling of Fuel Gases (Ministry of Steel)",
        "standard",
        "An Indian Ministry of Steel safety guideline for handling blast-furnace gas, coke-oven gas, LD/converter gas, mixed gas and LPG/propane in iron and steel plants.",
        "Gives sector practice for preventing fire, explosion and gas poisoning during work on fuel-gas systems—including instrument impulse lines.",
        "Intended for iron and steel works fuel-gas operations and maintenance activities.",
        [S["sg_book"]],
        "high",
        ["Controlled copy version in force at the organisation and any local stricter rules"],
        standard_extras={
            "issuer": "Ministry of Steel, Government of India",
            "version_or_date": "Doc. No: SG/21, Rev no. 00, Effective Date: 14.10.2019 (as published in the compiled Safety Guidelines book)",
            "who_it_applies_to": "Iron and steel industry workplaces handling the listed fuel gases",
            "clause_summary": "Sets properties/toxicity tables for BFG/COG/LDG/MG; CO health effects; non-sparking tools; CO monitoring (including working-area CO <= 50 ppm examples for hot work); permits/clearances; isolation; and specific rules such as not repairing gas impulse lines under pressure and not blowing them by mouth.",
            "link": S["sg_book"]["url"],
        },
        where_in_plant="Used as industry guidance referenced from HIRAs on fuel-gas work.",
        operating_conditions=[
            nf("50", "ppm", "Example SG/21 working-area CO check criterion before hot work near charged gas lines", S["sg_book"]["url"], S["sg_book"]["publisher"]),
        ],
        related=["K09", "K10", "K11", "K12", "K22"],
    )
)

topic_docs.append(
    td(
        "K26",
        "Integrated steel plant (generic)",
        "system",
        "A steelworks that links raw-material handling, coke making, ironmaking, steelmaking, rolling and energy networks on one site.",
        "Explains why coke-oven, blast-furnace, converter and mixed gases all appear in one instrumentation HIRA: they are by-products of that linked process chain.",
        "Typical layout stretches from coke plant and blast furnace through steel melting shop to mills, with a shared fuel-gas and utilities network.",
        [S["liu_mixed"], S["sg_book"], S["aist_gas"]],
        "medium",
        ["Site map and which production units exist here"],
        how_it_works=(
            "Iron ore and coke feed the blast furnace to make hot metal; converters refine hot metal to steel; coke ovens supply coke and COG; recovered gases become plant fuel. "
            "Instrumentation departments maintain field devices across these units."
        ),
        related=["K02"],
    )
)

topic_docs.append(
    td(
        "K27",
        "Instrumentation / C&I department context",
        "concept",
        "The plant function that owns field measurement and control hardware—transmitters, switches, analyzers—and keeps them working.",
        "Identifies who is exposed while maintaining instruments on hazardous gas services.",
        "Workshops, instrument racks and field locations across production units; document coding often uses C&I in the reference.",
        [S["sg_book"], S["control_impulse"]],
        "medium",
        ["Department structure and contractor supervision rules"],
        how_it_works=(
            "C&I technicians diagnose faults, calibrate and replace field instruments, working under permits from area owners. "
            "On gas systems they must combine instrument craft skill with gas-safety controls."
        ),
        related=["K44", "K47", "K46"],
    )
)

topic_docs.append(
    td(
        "K28",
        "Pre-job safety / behaviour discussion",
        "control",
        "A short meeting before work where hazards, controls and expected behaviours are talked through with the team.",
        "Aligns everyone on gas, handling and access risks before tools come out.",
        "At the workplace or muster point immediately before the job starts.",
        [S["sg_book"]],
        "medium",
        ["Required briefing checklist and attendance records"],
        how_it_works="Supervisor/competent person reviews the task, hazards, PPE, gas readings, isolation plan and stop-work rules; workers confirm understanding. SG/21 similarly expects toolbox/pep talks before gas work.",
        related=["K01"],
    )
)

topic_docs.append(
    td(
        "K29",
        "Clearance / permission from competent authority",
        "control",
        "Formal go-ahead from the role authorised to allow work in the area or on the system.",
        "Prevents unilateral start of work on hazardous gas equipment without area control.",
        "Issued by the nominated competent authority for the zone/system before maintenance begins.",
        [S["sg_book"], S["sec36"]],
        "medium",
        ["Exact role title, permit form IDs and validity duration"],
        how_it_works="Worker requests clearance; authority confirms process conditions, isolations and concurrent activities; written or system permit is issued; work proceeds only within that permission.",
        related=["K45"],
    )
)

topic_docs.append(
    td(
        "K30",
        "Usage of applicable PPE",
        "control",
        "Wearing the personal protective equipment required for the hazards of the job and area.",
        "Last line of defence against residual gas, mechanical and slip hazards after higher controls.",
        "On the person at the job site for the duration of exposure.",
        [S["sg_book"]],
        "medium",
        ["Mandatory PPE matrix for gas-instrument jobs including any respirator type"],
        how_it_works="Based on hazard assessment and SDS/SG-18 style guidance, select helmet, eye protection, gloves, footwear, clothing and respiratory protection as applicable; inspect before use; wear correctly.",
        related=["K33", "K38"],
    )
)

topic_docs.append(
    td(
        "K31",
        "Following MSDS guidelines for the related gas",
        "control",
        "Using the safety data sheet of the fuel gas as the reference for hazards, PPE, first aid and handling precautions.",
        "Connects the generic job controls to the specific chemistry of COG, BFG, converter or mixed gas.",
        "Referenced at planning and at the worksite whenever that gas is present.",
        [S["bfg_sds"], S["cog_sds"], S["conv_sds"]],
        "high",
        ["Which SDS revision is controlled for each site gas"],
        how_it_works="Before work, read the SDS sections on hazards, exposure controls, PPE and emergency measures for the gas in the line; apply those instructions together with plant permits.",
        related=["K34", "K40"],
    )
)

topic_docs.append(
    td(
        "K32",
        "Housekeeping, caution boards, training, hand rails",
        "control",
        "A bundle of slip-and-fall controls: clean access, warning signs, safe-practice training and physical edge protection.",
        "Keeps walking/working surfaces usable and warns people of hazards while preventing falls from edges.",
        "Along routes to instrument locations and on elevated platforms.",
        [S["sg_book"]],
        "medium",
        ["Inspection frequency for handrails and housekeeping ownership"],
        how_it_works="Remove oil/debris (housekeeping); post caution boards; train people in safe movement practices; maintain handrails on stairs and platforms.",
        related=["K16"],
    )
)

topic_docs.append(
    td(
        "K33",
        "SG/18 – Personal Protective Equipment (PPE) Management",
        "standard",
        "Ministry of Steel guideline on selecting, using, handling and maintaining PPE in iron and steel workplaces.",
        "Supports the HIRA control that applicable PPE must be used, and the citation of SG-18.",
        "Across iron and steel locations where PPE is required.",
        [S["sg_book"]],
        "high",
        ["Local PPE standard referencing SG/18"],
        standard_extras={
            "issuer": "Ministry of Steel, Government of India",
            "version_or_date": "Doc. No: SG/18, Rev no. 00, Effective Date: 14.10.2019",
            "who_it_applies_to": "Iron and steel industry workplaces needing PPE against physical, chemical and related hazards",
            "clause_summary": "Defines PPE as clothing/equipment protecting the wearer; treats PPE as last line of defence; assigns roles to managers, contractors and employees for selection, provision, use and maintenance.",
            "link": S["sg_book"]["url"],
        },
        where_in_plant="Referenced when specifying PPE programmes.",
        related=["K30", "K38"],
    )
)

topic_docs.append(
    td(
        "K34",
        "MSDS / SDS (safety data sheet method of informing hazards)",
        "method",
        "A standardized document that states a substance's hazards, composition, controls, PPE and emergency measures.",
        "Gives workers and planners the substance-specific rules the HIRA says must be followed for the related gas.",
        "Kept with chemical inventories and at points of use; consulted before maintenance on gas systems.",
        [S["bfg_sds"], S["osha_co"]],
        "high",
        ["Document control path for gas SDS binders"],
        method_extras={
            "steps": [
                "Identify the exact gas/service",
                "Obtain the current SDS",
                "Read hazard classification, exposure limits, PPE, handling and first aid",
                "Apply those controls in the job plan and briefing",
            ],
            "how_results_are_read": "SDS exposure limits and PPE tables are inputs to permits and PPE selection; they do not replace legal limits where law is stricter.",
        },
        how_it_works="Manufacturer/importer publishes SDS sections; users retrieve the sheet for the product and translate its controls into site practice.",
        related=["K31", "K40"],
    )
)

topic_docs.append(
    td(
        "K35",
        "Occupational risk rating method (likelihood × severity → category / RAL)",
        "method",
        "A structured way to judge how likely harm is and how bad it would be, then place the risk in a category such as 'very low' with a Risk Acceptable Level code.",
        "Lets readers interpret section 9 ratings without changing them; organisation-specific scales belong in Part B.",
        "Used when HIRAs are prepared and reviewed by safety and line organisations.",
        [S["sg_book"]],
        "medium",
        [
            "Exact likelihood and severity definitions",
            "Matrix and meaning of RAL - 4",
            "Acceptance rule used to declare 'no further action'",
        ],
        method_extras={
            "steps": [
                "Identify hazard",
                "Estimate likelihood using the organisation scale",
                "Estimate severity using the organisation scale",
                "Combine via the matrix into a risk category and RAL",
                "Decide actions from the acceptance rule",
            ],
            "scales": "Organisation-specific; Part A must not invent the plant matrix.",
            "how_results_are_read": "Report the stored rating only (R7). If scales are missing in Part B, say the plant has not provided them (R6).",
        },
        how_it_works="Assessors assign qualitative likelihood and severity labels, read the intersecting risk category from a matrix, and record an RAL. This HIRA states risks are acceptable with RAL - 4 for all three hazards.",
        related=["K41"],
    )
)

topic_docs.append(
    td(
        "K36",
        "Process line (live process piping)",
        "equipment",
        "The main piping that carries process fluid or gas at operating pressure, as distinct from the small impulse tubing to instruments.",
        "Is the hazardous inventory source that must be valved off before instrument work.",
        "Gas mains, branch lines and equipment nozzles where instrument root valves are welded or flanged.",
        [S["control_impulse"], S["sg_book"]],
        "medium",
        ["Line lists and P&IDs for in-scope services"],
        how_it_works="Process gas flows in the main line under controlled pressure. A root valve taps a small flow path into impulse lines. Closing that path isolates the instrument from the process line.",
        hazards_to_people=["Opening into a live process line releases large volumes of toxic/flammable gas compared with a short impulse tube."],
        related=["K17", "K07"],
    )
)

# Glossary entries (define)
glossary = [
    {
        "id": "K37",
        "term": "TWA",
        "expansion": "Time Weighted Average",
        "definition": "The average exposure to a substance over a stated working period, commonly 8 hours, used in occupational exposure limits.",
        "source": S["fac_sch2"],
    },
    {
        "id": "K38",
        "term": "PPE",
        "expansion": "Personal Protective Equipment",
        "definition": "Clothing and equipment worn to protect a person from workplace hazards when higher-order controls do not remove all risk.",
        "source": S["sg_book"],
    },
    {
        "id": "K39",
        "term": "CO",
        "expansion": "Carbon Monoxide",
        "definition": "A colorless, odorless, toxic and flammable gas (CAS 630-08-0) that is the principal poisonous constituent of concern in steel-plant fuel gases.",
        "source": S["osha_co"],
    },
    {
        "id": "K40",
        "term": "MSDS",
        "expansion": "Material Safety Data Sheet (now commonly Safety Data Sheet, SDS)",
        "definition": "A document giving hazard, handling, exposure-control and emergency information for a substance or mixture.",
        "source": S["bfg_sds"],
    },
    {
        "id": "K41",
        "term": "RAL",
        "expansion": "Risk Acceptable Level",
        "definition": "A code produced by the organisation's risk method indicating where a rated risk sits relative to acceptance and required action; the plant must define what RAL - 4 means.",
        "source": S["sg_book"],
    },
    {
        "id": "K42",
        "term": "OH&S",
        "expansion": "Occupational Health and Safety",
        "definition": "The discipline and management system concerned with preventing work-related injury and ill-health; in this HIRA, OH&S opportunities are recorded as Nil.",
        "source": S["sg_book"],
    },
    {
        "id": "K43",
        "term": "QSHE",
        "expansion": "Quality, Safety, Health and Environment (common expansion in industrial document coding; confirm locally if different)",
        "definition": "A document-series prefix used in the HIRA reference QSHE-H-C&I-G-01 for quality/safety/health/environment controlled documents.",
        "source": S["sg_book"],
    },
    {
        "id": "K44",
        "term": "C&I",
        "expansion": "Control and Instrumentation",
        "definition": "The engineering domain that deals with measurement, control devices and related systems; appears in the document reference QSHE-H-C&I-G-01.",
        "source": S["control_impulse"],
    },
    {
        "id": "K45",
        "term": "competent authority",
        "expansion": "missing",
        "definition": "The role empowered to grant clearance or permission for the job; the HIRA uses the phrase without naming the title—organisation must define who it is.",
        "source": S["sec36"],
    },
    {
        "id": "K46",
        "term": "contract workmen",
        "expansion": "missing",
        "definition": "Workers engaged through a contractor rather than as direct employees; listed alongside instrumentation department employees as personnel at risk.",
        "source": S["sg_book"],
    },
    {
        "id": "K47",
        "term": "Instrumentation department employees",
        "expansion": "missing",
        "definition": "Direct employees of the instrumentation department who perform or supervise field-instrument work and are listed as at risk in this HIRA.",
        "source": S["sg_book"],
    },
]

# Fix number_facts that used "missing" publisher incorrectly — validator requires source keys
# Replace bogus number_facts with plant_to_confirm only (omit invalid number_facts)
for t in topic_docs:
    ocs = t.get("operating_conditions")
    if not ocs:
        continue
    cleaned = []
    for n in ocs:
        src = n.get("source") or {}
        if src.get("url") in (None, "missing") or src.get("publisher") in (None, "missing"):
            # drop illegal number_fact; rely on plant_to_confirm
            continue
        cleaned.append(n)
    t["operating_conditions"] = cleaned

# K21 had one missing number_fact for 15 minutes — represent without illegal source
# Add note via plant_to_confirm already present.

part1 = {
    "knowledge_map": knowledge_map,
    "topic_docs": topic_docs,
    "glossary": glossary,
}
dump(OUT / "partA_part1.yaml", part1)
print("Wrote partA_part1.yaml", "items", len(km_items), "topic_docs", len(topic_docs), "glossary", len(glossary))
print("CACHE", written_cache)
