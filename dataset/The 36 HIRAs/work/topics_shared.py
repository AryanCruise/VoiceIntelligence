# -*- coding: utf-8 -*-
"""Reusable topic_doc / glossary content (general knowledge). Cache-backed where possible."""
from __future__ import annotations

from copy import deepcopy

from pack_common import S, DATE, cache_load, cache_save, nf, src


def _ensure_cache(slug: str, term: str, key_facts: list, sources: list) -> dict:
    hit = cache_load(slug)
    if hit:
        hit["_cache_hit"] = True
        return hit
    payload = {
        "term": term,
        "key_facts": key_facts,
        "sources": sources,
        "researched_on": DATE,
    }
    cache_save(slug, payload)
    payload["_cache_hit"] = False
    return payload


def remap_id(doc: dict, kid: str) -> dict:
    d = deepcopy(doc)
    d["id"] = kid
    return d


# ---------- builders for common topic docs ----------

def td_co(kid: str) -> dict:
    _ensure_cache(
        "carbon-monoxide",
        "Carbon monoxide",
        [
            "Colorless, odorless, flammable, toxic gas (CAS 630-08-0).",
            "India Factories Act Second Schedule: CO TWA 50 ppm / 55 mg/m3; STEL 400 ppm / 440 mg/m3.",
            "OSHA PEL 50 ppm 8-h TWA; NIOSH REL 35 ppm TWA, ceiling 200 ppm; IDLH 1200 ppm.",
            "LEL 12.5%, UEL 74% (OSHA).",
        ],
        [S["fac_sch2"], S["osha_co"], S["niosh_co"]],
    )
    return {
        "id": kid,
        "term": "Carbon monoxide (CO)",
        "type": "substance",
        "one_line": "A colorless, odorless toxic gas that binds to haemoglobin and can poison people before they smell danger.",
        "purpose_in_plant": "Not used as a product; it is the main toxic component of steel-plant fuel gases and incomplete combustion products that workers may meet when opening gas-side equipment.",
        "how_it_works": "CO is absorbed through the lungs, forms carboxyhaemoglobin, and reduces oxygen delivery; acute high exposure can cause unconsciousness and death without irritation warning.",
        "where_in_plant": "Typically present in blast-furnace gas, coke-oven gas, converter gas, mixed fuel gas, and flue streams where incomplete combustion occurs.",
        "operating_conditions": [
            nf("50", "ppm", "8-hour TWA listed for CO in Factories Act Second Schedule", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("400", "ppm", "STEL listed for CO in Factories Act Second Schedule", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            nf("1200", "ppm", "NIOSH IDLH for carbon monoxide", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            nf("12.5", "%", "Lower explosive limit (OSHA chemical data)", S["osha_co"]["url"], S["osha_co"]["publisher"]),
        ],
        "failure_modes": [
            "Portable monitors can be uncalibrated, oxygen-deficient, or cold-started and under-read.",
            "Because CO is odorless, people may stay in a leak zone without noticing.",
        ],
        "hazards_to_people": [
            "Inhalation causes headache, confusion, collapse and fatal poisoning at high concentration.",
            "Asphyxiation risk increases in poorly ventilated or nitrogen-purged spaces with CO present.",
        ],
        "usual_safeguards": [
            "Typical practice: continuous or portable CO monitoring, ventilation, isolation/purging, time limits, and respiratory protection as required by the job risk assessment.",
        ],
        "substance_extras": {
            "composition": "Elemental gas CO (CAS 630-08-0).",
            "toxic_limits": [
                nf("50", "ppm", "Factories Act Second Schedule 8-h TWA", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
                nf("35", "ppm", "NIOSH REL 8-h TWA", S["niosh_co"]["url"], S["niosh_co"]["publisher"]),
            ],
            "flammable_range": "LEL 12.5% to UEL 74% (OSHA).",
            "density_vs_air": "Slightly lighter than air (molecular weight 28 vs air ~29).",
            "odour": "Odourless.",
            "health_effects_by_dose": "Low ppm: headache; higher: nausea, confusion; very high: rapid unconsciousness and death.",
            "first_aid": "Move to fresh air, give oxygen if trained, seek emergency medical care; do not rely on smell.",
        },
        "sources": [S["fac_sch2"], S["osha_co"], S["niosh_co"]],
        "confidence": "high",
        "plant_to_confirm": [
            "Which gas streams can contain CO at the job location",
            "Plant alarm and evacuation setpoints for CO",
        ],
    }


def td_bfg(kid: str) -> dict:
    _ensure_cache(
        "blast-furnace-gas",
        "Blast furnace gas",
        [
            "By-product fuel gas from ironmaking; typically high N2/CO2 with substantial CO and low calorific value.",
            "Toxic and asphyxiant; can form explosive mixtures with air.",
        ],
        [S["bfg_sds"], S["sg_book"]],
    )
    return {
        "id": kid,
        "term": "Blast furnace gas (BFG)",
        "type": "substance",
        "one_line": "A low-calorific by-product fuel gas from the blast furnace that contains carbon monoxide and can poison or asphyxiate people if it leaks.",
        "purpose_in_plant": "Collected and burned as fuel elsewhere in an integrated steelworks; also appears around tuyere/top gas systems.",
        "how_it_works": "Reducing gases leave the furnace top and are cleaned and distributed; CO is the main toxic hazard to people.",
        "where_in_plant": "Blast-furnace top-gas and distribution piping, stove/burner systems, and instrument take-offs on BFG services.",
        "operating_conditions": [
            nf("20 to 30", "% vol", "Typical CO content order-of-magnitude in BFG (SDS/industry summaries vary by plant)", S["bfg_sds"]["url"], S["bfg_sds"]["publisher"]),
        ],
        "failure_modes": ["Leaks at flanges, impulse lines, peepsights and valves release CO-bearing gas into the breathing zone."],
        "hazards_to_people": [
            "CO poisoning and oxygen displacement from BFG leaks.",
            "Fire/explosion if BFG mixes with air in the flammable range and finds ignition.",
        ],
        "usual_safeguards": [
            "Typical practice: gas clearance, isolation, purging, CO monitoring, non-sparking tools and PPE per fuel-gas guidelines.",
        ],
        "substance_extras": {
            "composition": "Typically CO, CO2, N2, H2 and residual dust; exact composition is plant-specific.",
            "toxic_limits": [
                nf("50", "ppm", "CO 8-h TWA used as the toxic driver (Factories Act Schedule II)", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
            ],
            "flammable_range": "Depends on composition; treat as flammable fuel gas.",
            "density_vs_air": "Often near or slightly heavier/lighter than air depending on composition—do not assume safe layering.",
            "odour": "May be weakly odourised or effectively smell-unreliable; CO itself is odorless.",
            "health_effects_by_dose": "Driven mainly by CO content and oxygen displacement.",
            "first_aid": "Fresh air, emergency response for suspected gas exposure; follow site SDS.",
        },
        "sources": [S["bfg_sds"], S["sg_book"], S["fac_sch2"]],
        "confidence": "high",
        "plant_to_confirm": ["Actual BFG composition and MSDS used on site", "Odorization practice"],
    }


def td_sg21(kid: str) -> dict:
    _ensure_cache(
        "sg-21-fuel-gases",
        "SG/21 Handling of Fuel Gases",
        [
            "Ministry of Steel guideline Doc. No. SG/21, Rev 00, effective 14.10.2019.",
            "Covers BFG, COG, LDG, mixed gas and LPG/propane; fire, explosion, gas poisoning.",
            "Requires non-sparking tools, CO monitoring, permits, isolation.",
        ],
        [S["sg_book"]],
    )
    return {
        "id": kid,
        "term": "SG-21 Handling of Fuel Gases",
        "type": "standard",
        "one_line": "An Indian Ministry of Steel safety guideline for handling steel-plant fuel gases, including CO monitoring and isolation practices.",
        "purpose_in_plant": "Gives industry-level expectations for permits, isolation, monitoring and tools when working on fuel-gas systems.",
        "where_in_plant": "Cited wherever fuel-gas maintenance and hot work near charged gas lines are controlled.",
        "how_it_works": "Sets procedural and engineering expectations (permits, isolation, monitoring, non-sparking tools) rather than replacing plant procedures.",
        "standard_extras": {
            "issuer": "Ministry of Steel, Government of India (Safety Guidelines for Iron & Steel Sector)",
            "version_or_date": "SG/21, Rev 00, effective 14.10.2019 (as published in the compiled guidelines PDF)",
            "who_it_applies_to": "Iron and steel sector organisations following the Ministry guidelines",
            "clause_summary": "Addresses hazards of BFG/COG/LDG/mixed gas including poisoning and explosion; emphasises permits, isolation and CO monitoring.",
            "link": S["sg_book"]["url"],
        },
        "sources": [S["sg_book"]],
        "confidence": "high",
        "plant_to_confirm": ["Which revision the plant formally adopts", "Local implementing procedure IDs"],
    }


def td_sg18(kid: str) -> dict:
    _ensure_cache(
        "sg-18-ppe",
        "SG-18 PPE Management",
        ["Ministry of Steel guideline on personal protective equipment management for iron & steel sector."],
        [S["sg_book"]],
    )
    return {
        "id": kid,
        "term": "SG-18 PPE Management",
        "type": "standard",
        "one_line": "An Indian Ministry of Steel guideline on selecting, using and managing personal protective equipment.",
        "purpose_in_plant": "Supports consistent PPE expectations for hazardous jobs including gas, heat, dust and electrical work.",
        "where_in_plant": "Referenced in HIRAs and permit systems that list 'applicable PPEs'.",
        "how_it_works": "Describes PPE programme elements at guideline level; plant procedures define the exact kit per job.",
        "standard_extras": {
            "issuer": "Ministry of Steel, Government of India",
            "version_or_date": "SG-18 as compiled in Safety Guidelines for Iron & Steel Sector PDF",
            "who_it_applies_to": "Iron and steel sector organisations following the Ministry guidelines",
            "clause_summary": "PPE management expectations for selection, use and control.",
            "link": S["sg_book"]["url"],
        },
        "sources": [S["sg_book"]],
        "confidence": "high",
        "plant_to_confirm": ["Plant PPE matrix for the specific job"],
    }


def td_portable_co(kid: str) -> dict:
    _ensure_cache(
        "portable-co-monitor",
        "Portable CO monitor",
        [
            "Electrochemical portable detectors are widely used for personal/area CO checks.",
            "Must be calibrated and bump-tested; readings before/after isolation are common gas-work practice.",
        ],
        [S["niosh_echem"], S["sg_book"]],
    )
    return {
        "id": kid,
        "term": "Portable CO monitor",
        "type": "equipment",
        "one_line": "A hand-carried instrument that measures carbon monoxide in air so workers can check whether a work area is safe to enter or continue.",
        "purpose_in_plant": "Used before and during gas-side instrument work to confirm CO remains below the permitted working level.",
        "how_it_works": "Typically an electrochemical sensor converts CO to an electrical signal displayed as ppm; alarms trip at setpoints.",
        "where_in_plant": "Carried by workers at gas-risk jobs; sometimes supplemented by fixed area detectors.",
        "operating_conditions": [
            nf("50", "ppm", "Common work-area CO criterion cited with Factories Act TWA / SG-21 practice", S["fac_sch2"]["url"], S["fac_sch2"]["publisher"]),
        ],
        "failure_modes": [
            "Out-of-calibration sensors, depleted batteries, blocked inlets, and cross-sensitivities can give false low/high readings.",
        ],
        "hazards_to_people": [
            "If the monitor under-reads, workers may remain in a toxic atmosphere believing it is safe.",
        ],
        "usual_safeguards": [
            "Typical practice: bump test/calibration, fresh-air zero, alarm setpoints, and withdrawal when alarms or limits are reached.",
        ],
        "why_humans_work_on_it": "Monitors need charging, calibration, sensor replacement and periodic functional checks.",
        "sources": [S["niosh_echem"], S["fac_sch2"], S["sg_book"]],
        "confidence": "high",
        "plant_to_confirm": ["Monitor model, calibration interval, alarm setpoints"],
    }


def td_impulse(kid: str) -> dict:
    _ensure_cache(
        "pressure-transmitter-impulse-lines",
        "Impulse lines",
        [
            "Small-bore tubing connecting process taps to pressure/DP instruments; can contain process fluid/gas under pressure.",
            "Must be isolated and depressured before opening to avoid release.",
        ],
        [S["control_impulse"]],
    )
    return {
        "id": kid,
        "term": "Impulse lines",
        "type": "equipment",
        "one_line": "Small tubes that carry process pressure (and sometimes process gas or liquid) from a tap to an instrument.",
        "purpose_in_plant": "Connect field transmitters and switches to the process so pressure can be measured without putting the sensor in the main line.",
        "how_it_works": "Process pressure is transmitted through sealed tubing to the sensor; manifolds and isolation valves allow blocking and venting.",
        "where_in_plant": "At pressure/DP transmitters, switches and some analyzer sample take-offs, including on gas services.",
        "operating_conditions": [],
        "failure_modes": ["Blocked, leaking or incorrectly valved impulse lines give wrong readings or release process fluid when opened."],
        "hazards_to_people": [
            "Opening charged impulse lines can spray hot fluid or release toxic/flammable gas into the breathing zone.",
        ],
        "usual_safeguards": [
            "Typical practice: isolate, depressurise/vent, prove zero energy, and monitor atmosphere when the service is hazardous gas.",
        ],
        "why_humans_work_on_it": "Impulse lines are disconnected during transmitter/device replacement and must be remade leak-tight.",
        "sources": [S["control_impulse"]],
        "confidence": "high",
        "plant_to_confirm": ["Manifold standard and prove-isolation method used on site"],
    }


def td_fac_co(kid: str) -> dict:
    _ensure_cache(
        "factories-act-co-limits",
        "Factories Act Schedule II CO limits",
        ["Second Schedule lists CO TWA 50 ppm / 55 mg/m3 and STEL 400 ppm / 440 mg/m3."],
        [S["fac_sch2"], S["fac_pdf"]],
    )
    return {
        "id": kid,
        "term": "Factories Act 1948 Second Schedule – CO limits",
        "type": "standard",
        "one_line": "Indian factories law schedule that lists a 50 ppm 8-hour TWA occupational exposure limit for carbon monoxide.",
        "purpose_in_plant": "Provides the legal exposure number many HIRAs quote when setting CO work criteria.",
        "where_in_plant": "Cited in gas-work HIRAs and hygiene programmes.",
        "how_it_works": "Schedule II publishes exposure limits; Section 41F/related duties require control of exposure.",
        "standard_extras": {
            "issuer": "Government of India – Factories Act 1948",
            "version_or_date": "Factories Act 1948, Second Schedule (as published)",
            "who_it_applies_to": "Factories covered by the Act",
            "clause_summary": "Lists CO permissible exposure: 50 ppm (55 mg/m3) TWA and 400 ppm (440 mg/m3) STEL.",
            "link": S["fac_sch2"]["url"],
        },
        "sources": [S["fac_sch2"], S["fac_pdf"]],
        "confidence": "high",
        "plant_to_confirm": ["How the plant converts Schedule II into local permit limits"],
    }


def td_sec36(kid: str) -> dict:
    return {
        "id": kid,
        "term": "Factories Act 1948 Section 36 (dangerous fumes)",
        "type": "standard",
        "one_line": "A factories-law section requiring precautions against dangerous fumes and lack of oxygen in confined or hazardous spaces.",
        "purpose_in_plant": "Legal backbone for gas clearance, testing and safe entry before work where dangerous fumes may exist.",
        "where_in_plant": "Cited for jobs that open into gas-containing systems or confined spaces.",
        "how_it_works": "Requires that chambers/vats/etc. are not entered until fumes are removed or breathing apparatus and other precautions are used, with testing as applicable.",
        "standard_extras": {
            "issuer": "Government of India – Factories Act 1948",
            "version_or_date": "Section 36 as published",
            "who_it_applies_to": "Factories covered by the Act",
            "clause_summary": "Precautions against dangerous fumes and gases, including testing and respiratory protection expectations.",
            "link": S["sec36"]["url"],
        },
        "sources": [S["sec36"], S["fac_pdf"]],
        "confidence": "high",
        "plant_to_confirm": ["Plant confined-space / gas-clearance procedure that implements Section 36"],
    }


def gloss(kid, term, expansion, definition, source):
    return {
        "id": kid,
        "term": term,
        "expansion": expansion,
        "definition": definition,
        "source": source,
    }


GLOSS_BANK = {
    "TWA": ("Time Weighted Average", "An average exposure over a reference period (often 8 hours) used in occupational exposure limits."),
    "PPE": ("Personal Protective Equipment", "Clothing and equipment worn to reduce exposure when higher-order controls are not enough alone."),
    "CO": ("Carbon monoxide", "Chemical formula/acronym for the toxic gas carbon monoxide."),
    "MSDS": ("Material Safety Data Sheet", "Document (now usually called SDS) summarising hazards and safe handling for a substance."),
    "RAL": ("Risk Acceptable Level", "A plant risk-assessment code indicating the acceptability band of a rated risk; exact meaning is organisation-specific."),
    "OH&S": ("Occupational Health and Safety", "The discipline and management system for preventing work-related injury and ill health."),
    "QSHE": ("Quality, Safety, Health and Environment", "Common document-prefix acronym for integrated management system procedures."),
    "C&I": ("Control and Instrumentation", "The discipline that maintains measurement and control devices in a plant."),
    "SMS": ("Steel Melting Shop", "The steelmaking area (converters/EAFs, ladles, casters) in an integrated works; plant expansion may differ."),
    "PRDS": ("Pressure Reducing and Desuperheating Station", "A steam conditioning system that lowers steam pressure and temperature together."),
    "FR": ("Flame Retardant / Fire Resistant", "Clothing designed to resist ignition and limit burn injury from heat/flame exposure."),
    "JB": ("Junction Box", "An enclosure where electrical/instrument cables are terminated and connected."),
}


def make_gloss(kid: str, key: str) -> dict:
    exp, definition = GLOSS_BANK[key]
    return gloss(
        kid,
        key if key != "FR" else "F.R. Coats",
        exp,
        definition,
        S["sg_book"] if key in ("PPE", "FR", "QSHE", "C&I", "RAL", "OH&S") else S["fac_pdf"],
    )
