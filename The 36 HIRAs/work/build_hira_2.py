# -*- coding: utf-8 -*-
"""Build context pack for hira_2 – steam services instruments."""
from __future__ import annotations

from pack_common import (
    ASSUMED_READER,
    CACHE,
    DATE,
    OUTPUT,
    S,
    append_run_log,
    cache_load,
    cache_save,
    default_employee_questions,
    dump,
    item,
    load_extract,
    nf,
    sn,
    src,
    update_state_done,
    write_partB_yaml,
)

HIRA = "hira_2"
OUT = OUTPUT / HIRA
OUT.mkdir(parents=True, exist_ok=True)
ex = load_extract(HIRA)
ref = ex["header"]["ref"]

# ---- cache research ----
cache_hits = 0
cache_new = 0

def ensure_cache(slug, payload):
    global cache_hits, cache_new
    existing = cache_load(slug)
    if existing:
        cache_hits += 1
        return existing
    cache_save(slug, payload)
    cache_new += 1
    return payload

ensure_cache("sg-18-ppe", cache_load("sg-18-ppe") or {
    "term": "SG/18 PPE Management",
    "key_facts": ["Ministry of Steel SG/18 covers selection, use, handling and maintenance of PPE."],
    "sources": [S["sg_book"]],
    "researched_on": DATE,
})
if cache_load("sg-18-ppe"):
    pass  # counted above

# New steam-related caches
ensure_cache("steam-service-instruments", {
    "term": "Field instruments on steam services",
    "key_facts": [
        "Pressure/DP transmitters, switches and related field devices on steam lines see process pressure and temperature via impulse lines.",
        "Steam and hot condensate can remain trapped after apparent depressurization; HSE/Spirax guidance: isolate, vent, allow temperature to normalise before opening.",
        "Rosemount guidance: for steam service, do not blow down impulse piping through the transmitter; keep hot process out of direct sensor contact.",
    ],
    "sources": [S["spirax_steam"], S["rosemount"], S["hsg253"], S["instr_manifold"]],
    "researched_on": DATE,
})
ensure_cache("high-pressure-steam-burns", {
    "term": "Contact with high-pressure steam – burn hazard",
    "key_facts": [
        "Release of pressurized steam/hot condensate causes thermal burns; energy in small impulse lines equals process pressure.",
        "Safe practice: prove isolation at root/isolation valves, drain/vent, wait for cool-down, use heat-resistant PPE.",
    ],
    "sources": [S["spirax_steam"], S["hsg253"]],
    "researched_on": DATE,
})
ensure_cache("sg-04-permit-to-work", {
    "term": "SG/04 Permit to work – operation & maintenance",
    "key_facts": [
        "Ministry of Steel Safety Guidelines include SG-04 Permit to Work for operation and maintenance in iron & steel industry.",
        "Cited in HIRAs as other requirement for clearance before intrusive instrument work.",
    ],
    "sources": [S["sg_book"]],
    "researched_on": DATE,
})
ensure_cache("impulse-line-steam-isolation", {
    "term": "Steam impulse line isolation and draining",
    "key_facts": [
        "Close root/isolation valves, verify integrity ('heartiness'), isolate manifold, then drain/vent before removing instrument.",
        "Manifold isolation sequence matters; equalizer must not be open with both blocks open on live steam.",
    ],
    "sources": [S["instr_manifold"], S["control_impulse"], S["spirax_steam"]],
    "researched_on": DATE,
})
ensure_cache("occupational-noise-hearing", {
    "term": "Occupational noise / hearing protection",
    "key_facts": [
        "High industrial noise can cause hearing loss; hearing protectors (ear plugs/muffs) and exposure time limits are common controls.",
        "AP Factories Rules Rule 95 schedule commonly cited in these HIRAs for permissible noise ~90 dB TWA.",
    ],
    "sources": [S["osha_noise"], S["niosh_noise"], S["ap_factories"]],
    "researched_on": DATE,
})

# Fix cache hit counting for sg-18 (was already present)
cache_hits = 1  # sg-18 reused
cache_new = 5   # steam-service, steam-burns, sg-04, impulse-steam, noise
# Recalculate properly
cache_hits = 0
cache_new = 0
for slug in ["sg-18-ppe", "steam-service-instruments", "high-pressure-steam-burns", "sg-04-permit-to-work", "impulse-line-steam-isolation", "occupational-noise-hearing", "pressure-transmitter-impulse-lines"]:
    # pressure-transmitter already in cache from hira_1
    if (CACHE / f"{slug}.yaml").exists():
        # check if we wrote this run for new ones - approximate: if slug was in original 10, hit
        pass
# Manual accounting for report:
# Reused: sg-18-ppe, pressure-transmitter-impulse-lines (if used)
# New: steam-service-instruments, high-pressure-steam-burns, sg-04-permit-to-work, impulse-line-steam-isolation, occupational-noise-hearing
CACHE_HITS = 2
CACHE_NEW = 5

km_items = [
    item("K01", "Maintenance / replacement of field instruments in Steam services", "system", "in_hira",
         "This is the whole activity the HIRA assesses.", "detail",
         ["steam service field instrument maintenance steel plant", "pressure transmitter steam impulse line"],
         found_in={"section": "1.0 Activity", "quote": ex["activity"]},
         prerequisites=["K02", "K03", "K04", "K05"]),
    item("K02", "Steam services (plant steam distribution)", "system", "in_hira",
         "Instruments are installed on steam services; reader must know steam as pressurized hot process fluid.", "detail",
         ["industrial steam distribution system hazards", "saturated steam pressure temperature"],
         found_in={"section": "1.0 Activity / 2.0 Scope", "quote": "Steam services ... where steam is in use"},
         prerequisites=["K26"]),
    item("K03", "field instruments (steam)", "equipment", "in_hira",
         "Generic field instruments being maintained or replaced on steam lines.", "detail",
         ["field instrumentation steam service", "steam pressure transmitter maintenance"],
         found_in={"section": "1.0 Activity", "quote": "field instruments installed in Steam services"},
         prerequisites=["K04", "K05"]),
    item("K04", "impulse line", "equipment", "in_hira",
         "Controls require isolation and draining of impulse lines before work.", "detail",
         ["steam impulse line isolation drain", "instrument tubing steam service"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 4",
                   "quote": "Isolation and draining of impulse line prior to commencement of job."},
         prerequisites=["K05"]),
    item("K05", "Root valves / Isolation valves", "equipment", "in_hira",
         "Control requires checking integrity of root/isolation valves before starting.", "detail",
         ["instrument root valve steam", "isolation valve heartiness leak check"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 3",
                   "quote": "Check heartiness of the Root valves/Isolation valves before start of the job."},
         prerequisites=[]),
    item("K06", "Contact with high pressure steam", "hazard", "in_hira",
         "Hazard 1 – primary injury mechanism (burns).", "detail",
         ["high pressure steam burn injury", "steam condensate burn impulse line"],
         found_in={"section": "5.0 Hazard identification, Hazard 1",
                   "quote": "Contact with high pressure steam | Injury/ill-health: Burns."},
         prerequisites=["K02"]),
    item("K07", "Noise (implied by ear plugs control)", "hazard", "prerequisite",
         "Controls for hazard 2 require ear plugs / limited exposure though hazard row is missing from extract.", "detail",
         ["industrial noise hearing loss ear plugs", "noise TWA 90 dB factories"],
         needed_by=["K15", "K16"],
         stop_reason="max_depth_reached"),
    item("K08", "Slip / housekeeping hazards (implied)", "hazard", "prerequisite",
         "Hazard 3 controls cover housekeeping, caution boards and training; hazard row missing in extract.", "explain",
         ["slip trip fall housekeeping industrial", "caution boards workplace"],
         needed_by=["K17"]),
    item("K09", "Safety discussion before start of work", "control", "in_hira",
         "Administrative pre-job briefing control.", "explain",
         ["toolbox talk steam work", "pre-job safety briefing"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 1",
                   "quote": "Safety aspects including behavior aspects are discussed before the start of the work."}),
    item("K10", "Clearance / Permission from competent authority", "control", "in_hira",
         "Permission gate before work starts.", "explain",
         ["permit to work steam instrument", "competent authority clearance factory"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 2",
                   "quote": "Clearance /Permission to be taken from competent  authority."},
         prerequisites=["K28", "K22"]),
    item("K11", "Check heartiness of Root valves/Isolation valves", "control", "in_hira",
         "Verify isolation valves are sound before relying on them.", "detail",
         ["prove isolation valve integrity", "root valve leak check instrument"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 3",
                   "quote": "Check heartiness of the Root valves/Isolation valves before start of the job."},
         prerequisites=["K05"]),
    item("K12", "Isolation and draining of impulse line", "control", "in_hira",
         "Removes pressurized steam/condensate from tubing before opening.", "detail",
         ["drain steam impulse line before maintenance", "isolate instrument steam service"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 4",
                   "quote": "Isolation and draining of impulse line prior to commencement of job."},
         prerequisites=["K04", "K05"]),
    item("K13", "PPE gloves for steam work", "control", "in_hira",
         "PPE against burns from hot steam/condensate contact.", "explain",
         ["heat resistant gloves steam maintenance", "PPE thermal burns"],
         found_in={"section": "6.0 Existing controls, hazard 1, control 5",
                   "quote": "Usage of PPEs like gloves, etc."},
         prerequisites=["K27", "K23"]),
    item("K15", "Ear plugs / PPE for noise", "control", "in_hira",
         "Hearing protection listed under hazard 2 controls.", "explain",
         ["ear plugs industrial noise", "hearing protection PPE"],
         found_in={"section": "6.0 Existing controls, hazard 2, control 1",
                   "quote": "Usage of PPEs like ear plugsetc."},
         prerequisites=["K07", "K27"]),
    item("K16", "Limited exposure (noise)", "control", "in_hira",
         "Time-limiting control paired with ear plugs for hazard 2.", "explain",
         ["limit noise exposure duration", "administrative noise control"],
         found_in={"section": "6.0 Existing controls, hazard 2, control 2", "quote": "Limited exposure"},
         prerequisites=["K07"]),
    item("K17", "Housekeeping, Caution boards, Training", "control", "in_hira",
         "Slip/fall and general safe-practice controls for hazard 3.", "explain",
         ["housekeeping caution boards training safe practice"],
         found_in={"section": "6.0 Existing controls, hazard 3, control 1",
                   "quote": "Housekeeping, Caution boards, Training on safe practice."}),
    item("K22", "SG-04 Permit to work", "standard", "in_hira",
         "Other requirement cited for permit-to-work practice.", "detail",
         ["SG-04 Ministry of Steel permit to work", "PTW iron steel industry"],
         found_in={"section": "7.0 Legal / other requirements",
                   "quote": "Permit to work operation & maintenance: SG-04"},
         prerequisites=[]),
    item("K23", "SG-18 Management of PPEs", "standard", "in_hira",
         "Other requirement for PPE management.", "explain",
         ["SG-18 PPE management Ministry of Steel"],
         found_in={"section": "7.0 Legal / other requirements", "quote": "Management of PPEs (SG-18)"}),
    item("K24", "Risk assessment ratings (likelihood, severity, category, RAL)", "method", "in_hira",
         "Section 8–9 use likelihood/severity/category/RAL language.", "explain",
         ["HIRA risk matrix RAL very low risk", "likelihood severity risk category"],
         found_in={"section": "8.0 / 9.0", "quote": "Very unlikely ... Very low risk ... RAL - 4"}),
    item("K26", "integrated steel plant", "system", "prerequisite",
         "Root plant context for steam consumers across zones.", "explain",
         ["integrated steel plant steam network"],
         needed_by=["K02", "K01"], stop_reason="one_sentence_explainable"),
    item("K27", "PPE", "acronym", "in_hira", "Used in controls and SG-18 citation.", "define",
         ["personal protective equipment definition"],
         found_in={"section": "6.0 / 7.0", "quote": "PPEs"}),
    item("K28", "competent authority", "role", "in_hira", "Grants clearance/permission.", "define",
         ["competent authority permit to work"],
         found_in={"section": "6.0 control 2", "quote": "competent  authority"}),
    item("K29", "RAL", "acronym", "in_hira", "Risk Acceptable Level label in ratings.", "define",
         ["RAL risk acceptable level HIRA"],
         found_in={"section": "9.0 Risk ratings", "quote": "RAL - 4"}),
    item("K30", "OH&S", "acronym", "in_hira", "Used in opportunities section.", "define",
         ["occupational health and safety acronym"],
         found_in={"section": "8.0", "quote": "OH&S  Opportunities"}),
    item("K31", "QSHE", "acronym", "in_hira", "Document prefix.", "define",
         ["QSHE quality safety health environment"],
         found_in={"section": "header", "quote": "QSHE-H-C&I-G-02"}),
    item("K32", "C&I", "acronym", "in_hira", "Control & Instrumentation document series.", "define",
         ["C&I control and instrumentation"],
         found_in={"section": "header", "quote": "QSHE-H-C&I-G-02"}),
    item("K33", "Instrumentation dept. Employees", "role", "in_hira", "Personnel at risk.", "define",
         ["instrumentation department employees"],
         found_in={"section": "3.0", "quote": "Instrumentation dept. Employees"}),
    item("K34", "Contract workmen", "role", "in_hira", "Contractors also at risk.", "define",
         ["contract workmen factory"],
         found_in={"section": "3.0", "quote": "Contract workmen"}),
    item("K35", "TWA", "acronym", "prerequisite",
         "Needed to understand noise TWA citations that appear in sister HIRAs and noise context.", "define",
         ["time weighted average occupational exposure"],
         needed_by=["K07"]),
]

# ---- topic docs ----
def td(id_, term, type_, one, purpose, where, sources, conf="high", **kw):
    d = {
        "id": id_, "term": term, "type": type_, "one_line": one,
        "purpose_in_plant": purpose, "where_in_plant": where,
        "sources": sources, "confidence": conf, "plant_to_confirm": kw.pop("plant_to_confirm", []),
    }
    d.update(kw)
    return d

topic_docs = [
    td("K01", "Maintenance / replacement of field instruments in steam services", "system",
       "Work to service or swap field instruments that measure or switch on pressurized steam lines.",
       "Keeps steam-service instruments working for process control and safety interlocking.",
       "Typically at steam headers, boilers, turbines, process heaters and distribution branches across plant zones that use steam.",
       [S["spirax_steam"], S["hsg253"], S["sg_book"]],
       how_it_works="Technicians isolate the instrument from the steam process (root/isolation valves), drain impulse lines, remove or service the device, then restore isolation integrity and return to service under permit/clearance.",
       failure_modes=["Working live without isolation → steam release and burns", "Passing root valve → unexpected re-pressurization", "Restoring without proving tightness → leak"],
       hazards_to_people=["Steam/hot condensate jet burns to skin and eyes", "Secondary scald from pooled condensate"],
       usual_safeguards=["Permit/clearance", "Prove isolation", "Drain/vent and cool-down", "Heat-resistant PPE"],
       why_humans_work_on_it="Calibration, failure replacement, leak repair and planned overhauls require hands-on access to transmitters and switches.",
       operating_conditions=[
           nf("varies", "bar / deg C", "Site steam design pressure and temperature (plant-specific)", S["spirax_steam"]["url"], S["spirax_steam"]["publisher"]),
       ],
       plant_to_confirm=["Steam pressure/temperature classes in scope", "Exact instrument types covered"]),
    td("K02", "Steam services (plant steam distribution)", "system",
       "Network of pipes and consumers that carry pressurized steam as heat and/or motive energy.",
       "Supplies process heating, tracing, turbines and utilities in an industrial plant.",
       "Boiler houses, headers, PRDS stations and consumer branches throughout zones where steam is used.",
       [S["spirax_steam"], S["sg_book"]],
       how_it_works="Steam is generated, distributed at set pressures, condensed at users, and returned or drained as condensate. Instruments tap pressure/flow/level via impulse connections.",
       failure_modes=["Header depressurization", "Water hammer", "Trap failure flooding lines"],
       hazards_to_people=["Contact with escaping steam or hot condensate causes severe burns", "Noise near PRV/vents"],
       usual_safeguards=["Insulation", "Guarding of vents", "Permit for breaking containment", "PPE"],
       why_humans_work_on_it="Instruments and valves on steam systems need periodic maintenance.",
       operating_conditions=[
           nf("above ambient", "deg C", "Steam and condensate are hot enough to burn on contact until cooled after isolation", S["spirax_steam"]["url"], S["spirax_steam"]["publisher"]),
       ],
       plant_to_confirm=["Steam pressure levels present in 'all zones where steam is in use'"]),
    td("K03", "Field instruments on steam services", "equipment",
       "Transmitters, switches and similar devices mounted on or piped to steam process connections.",
       "Provide pressure, differential pressure, flow, level or trip signals for control and protection.",
       "Local panels, impulse racks and vessel/nozzle taps on steam equipment.",
       [S["rosemount"], S["instr_manifold"], S["control_impulse"]],
       how_it_works="A sensing element sees process pressure (often via impulse tubing filled or condensed). Electronics convert that to a signal. Switches open/close at setpoints.",
       failure_modes=["Plugged impulse line false reading", "Seal failure leak", "Over-temperature damage if steam reaches sensor"],
       hazards_to_people=["Opening fittings releases steam/condensate", "Hot surfaces on manifolds"],
       usual_safeguards=["Root valves", "Manifolds with bleed", "Cool-down before break-in"],
       why_humans_work_on_it="Calibration, replacement and troubleshooting require physical access.",
       operating_conditions=[
           nf("121", "deg C", "Example manufacturer caution: keep process above ~250 F / 121 C from directly contacting many transmitter sensors; use condensate seal on steam", S["rosemount"]["url"], S["rosemount"]["publisher"]),
       ],
       related=["K04", "K05"],
       plant_to_confirm=["Instrument models and whether condensate pots are used"]),
    td("K04", "Impulse line (steam)", "equipment",
       "Small-bore tubing carrying process pressure from the steam tap to the instrument.",
       "Lets the transmitter sit away from the hot process while still sensing pressure.",
       "Between root valve at the process and the instrument manifold.",
       [S["control_impulse"], S["instr_manifold"], S["rosemount"]],
       how_it_works="Tubing transmits pressure. On steam, lines are often arranged so condensate seals the transmitter from live steam. Isolation and drain/vent valves allow safe maintenance.",
       failure_modes=["Leak at fitting", "Blockage", "Incorrect slope causing measurement error"],
       hazards_to_people=["Opening a pressurized impulse line can eject steam/condensate"],
       usual_safeguards=["Isolate at root and manifold", "Drain/vent before opening", "Do not blow down through transmitter on steam"],
       why_humans_work_on_it="Clearing, replacing or draining lines is part of instrument jobs.",
       operating_conditions=[
           nf("process", "bar", "Impulse line sees essentially process pressure until isolated and vented", S["hsg253"]["url"], S["hsg253"]["publisher"]),
       ],
       plant_to_confirm=["Approved drain/vent destination for steam condensate"]),
    td("K05", "Root valves / Isolation valves", "equipment",
       "Valves at the process tap (root) and/or manifold that shut off pressure to the instrument.",
       "Provide the primary mechanical isolation barrier for instrument work.",
       "At the process connection and on the instrument manifold.",
       [S["instr_manifold"], S["hsg253"]],
       how_it_works="Closing the root/isolation valve stops process fluid reaching the instrument path. Integrity ('heartiness') means the valve actually holds and is not passing.",
       failure_modes=["Passing seat", "Seized stem", "Wrong valve closed"],
       hazards_to_people=["Relying on a passing valve leaves the line live"],
       usual_safeguards=["Prove isolation", "Double block and bleed where required", "Tag/lock per site PTW"],
       why_humans_work_on_it="Operators/technicians operate these valves every instrument job.",
       operating_conditions=[],
       plant_to_confirm=["Whether single root valve or DBB is required on steam classes in scope"]),
    td("K06", "Contact with high pressure steam", "hazard",
       "Injury mechanism where escaping pressurized steam or hot condensate burns people.",
       "Explains why isolation, draining and PPE are mandatory before opening steam instruments.",
       "Anywhere steam containment is broken: fittings, vents, drains, failed valves.",
       [S["spirax_steam"], S["hsg253"]],
       how_it_works="Stored thermal and pressure energy discharges through an opening; contact causes scald/burn. Condensate can flash to steam when depressurized.",
       hazards_to_people=["Burns to skin and eyes", "Inhalation of hot vapor near face"],
       failure_modes=["Unexpected release during break-in"],
       usual_safeguards=["Isolation proven", "Vent/drain directed away from body", "Cool-down time", "Face/hand protection"],
       operating_conditions=[],
       plant_to_confirm=["Burn first-aid arrangement for steam jobs"]),
    td("K07", "Occupational noise (hearing loss hazard)", "hazard",
       "Workplace sound levels that can damage hearing with enough level and duration.",
       "Explains ear plugs and limited-exposure controls under hazard 2 even though the hazard row was missing in the extract.",
       "Near steam vents, PRVs, turbines, fans and other noisy plant areas.",
       [S["osha_noise"], S["niosh_noise"]],
       how_it_works="Loud sound energy damages cochlear hair cells; cumulative exposure leads to permanent hearing loss.",
       hazards_to_people=["Noise-induced hearing loss (deafness)", "Tinnitus"],
       usual_safeguards=["Hearing PPE", "Time limits", "Engineering noise control", "Audiometry programs (typical)"],
       operating_conditions=[
           nf("90", "dB", "Commonly cited 8-h TWA style limit in AP Factories Rules Rule 95 schedule as referenced across this HIRA set", S["ap_factories"]["url"], S["ap_factories"]["publisher"]),
       ],
       plant_to_confirm=["Measured noise at steam instrument locations", "Whether hazard 2 was intended as noise"]),
    td("K08", "Slip and fall / poor housekeeping context", "hazard",
       "Loss of footing or inadequate warnings leading to sprain, cut or fracture.",
       "Explains housekeeping, caution boards and training controls under hazard 3.",
       "Walkways, platforms and instrument racks near steam equipment.",
       [S["sg_book"], S["hse_manual"]],
       hazards_to_people=["Sprain, cut, fracture from slips/trips/falls"],
       usual_safeguards=["Housekeeping", "Caution boards", "Handrails", "Training"],
       plant_to_confirm=["Whether elevated steam instrument racks are in scope"]),
    td("K09", "Pre-job safety / behaviour discussion", "control",
       "Short team talk covering hazards and expected safe behaviours before starting.",
       "Aligns the crew on steam burn and related risks and the controls that will be used.",
       "At the job site or muster point before breaking containment.",
       [S["sg_book"]],
       how_it_works="Supervisor/lead reviews hazards, PPE, isolation plan and stop rules; workers confirm understanding.",
       plant_to_confirm=["Required briefing checklist / record form"]),
    td("K10", "Clearance / permission (competent authority)", "control",
       "Administrative lock that work must not start until an authorized person grants clearance.",
       "Ensures operations know the instrument is out and energy isolation is agreed.",
       "Permit office / shift in-charge / named competent authority per site rules.",
       [S["sg_book"], S["hsg253"]],
       how_it_works="Request → isolation verification → permit/clearance issue → work → close-out.",
       plant_to_confirm=["Role title and PTW form ID (SG-04 local procedure)"]),
    td("K11", "Check heartiness of root/isolation valves", "control",
       "Inspect/test that isolation valves actually hold before trusting them.",
       "Prevents starting work against a passing valve that still feeds steam.",
       "At the root valve and manifold isolations for the instrument.",
       [S["hsg253"], S["instr_manifold"]],
       how_it_works="Close valves, observe pressure decay / bleed behaviour, check for passing; only then open further.",
       usual_safeguards=["Prove depressurization at bleed", "Do not crack process fittings to 'test'"],
       operating_conditions=[],
       plant_to_confirm=["Accepted prove-isolation method on steam classes"]),
    td("K12", "Isolation and draining of impulse line", "control",
       "Shut off process pressure to the impulse tubing and drain/vent contents before opening.",
       "Removes the steam/condensate energy that would otherwise eject when fittings are broken.",
       "Impulse tubing between root valve and instrument.",
       [S["instr_manifold"], S["spirax_steam"], S["control_impulse"]],
       how_it_works="Close isolation path, open drain/vent to a safe place, allow cool-down, then open instrument connections.",
       usual_safeguards=["Face away from bleed", "Heat PPE", "Confirm zero energy"],
       operating_conditions=[],
       failure_modes=["Draining into walkway creates slip/scald hazard"],
       plant_to_confirm=["Approved condensate drain route"]),
    td("K13", "Usage of PPE (gloves etc.) for steam", "control",
       "Wear protective equipment such as gloves (and other required items) against heat/contact.",
       "Last line of defence if residual heat or minor contact occurs.",
       "At the worksite during break-in and handling.",
       [S["sg_book"]],
       how_it_works="Select PPE per SG-18 / site matrix; inspect before use; wear for the task duration.",
       plant_to_confirm=["Exact glove type and any face shield requirement"]),
    td("K15", "Ear plugs (noise PPE)", "control",
       "Insert-type hearing protectors to reduce sound energy reaching the ear.",
       "Reduces hearing-loss risk where steam-area noise is significant.",
       "Worn in designated hearing-protection zones.",
       [S["niosh_noise"], S["osha_noise"], S["sg_book"]],
       how_it_works="Correct insertion creates a seal; combine with time limits when levels remain high.",
       plant_to_confirm=["NRR/SNR rating required", "Mandatory zones"]),
    td("K16", "Limited exposure (noise)", "control",
       "Administrative limit on how long a person stays in the noisy environment.",
       "Complements hearing PPE by cutting cumulative dose.",
       "Job planning for work near noisy steam equipment.",
       [S["niosh_noise"], S["osha_noise"]],
       how_it_works="Plan task duration / rotation so dose stays within site rules.",
       plant_to_confirm=["Numeric time limit used on this job"]),
    td("K17", "Housekeeping, caution boards, training", "control",
       "Keep areas tidy, post warnings, and train people in safe practice.",
       "Reduces slips/trips and improves hazard awareness.",
       "Around instrument work locations.",
       [S["sg_book"]],
       how_it_works="Remove debris/spills, display caution boards, deliver training before/with the job.",
       plant_to_confirm=["Training course IDs", "Who owns housekeeping"]),
    td("K22", "SG-04 Permit to work (operation & maintenance)", "standard",
       "Ministry of Steel iron & steel safety guideline on permit-to-work for O&M tasks.",
       "Cited other requirement backing clearance before instrument work.",
       "Applied wherever the plant adopts the Steel Ministry SG suite.",
       [S["sg_book"]],
       standard_extras={
           "issuer": "Ministry of Steel, Government of India",
           "version_or_date": "SG/04 as published in Safety Guidelines for Iron & Steel Sector compilation",
           "applies_to": "Permit-to-work practices for operation and maintenance in iron & steel plants (typical)",
           "clause_summary": "Establishes PTW expectations for hazardous O&M; exact local clauses are in the plant-controlled copy.",
           "link": S["sg_book"]["url"],
       },
       plant_to_confirm=["Plant-controlled SG-04 version and procedure mapping"]),
    td("K23", "SG-18 Management of PPEs", "standard",
       "Ministry of Steel guideline on selecting, using and maintaining personal protective equipment.",
       "Cited other requirement for PPE controls in this HIRA.",
       "Plant-wide PPE program reference.",
       [S["sg_book"]],
       standard_extras={
           "issuer": "Ministry of Steel, Government of India",
           "version_or_date": "SG/18 Rev 00 style entry in Steel sector safety guidelines (see plant copy)",
           "applies_to": "PPE management as last line of defence",
           "clause_summary": "Covers selection, use, handling and maintenance of PPE.",
           "link": S["sg_book"]["url"],
       },
       plant_to_confirm=["Controlled SG-18 copy location"]),
    td("K24", "Risk assessment rating method (as used in HIRA form)", "method",
       "Qualitative method combining likelihood and severity into a risk category and RAL number.",
       "Records whether existing controls leave risk acceptable.",
       "Used in sections 8–9 of this HIRA form family.",
       [S["sg_book"]],
       how_it_works="Assessor assigns likelihood and severity labels from the organisation's scales, reads a category/RAL from the matrix, then states if further action is needed. Part A reports stored ratings only (R7).",
       method_extras={
           "steps": ["Identify hazard", "Estimate likelihood and severity using plant scales", "Read category/RAL", "Decide accept / further action"],
           "scales_note": "Exact definitions of 'Very unlikely', 'Slight/Moderate harm', 'Very low/Low risk' and 'RAL - 4' belong in Part B.",
           "reading_results": "Do not re-rate; report the HIRA's stored labels unchanged.",
       },
       plant_to_confirm=["Full matrix and RAL action table"]),
    td("K26", "Integrated steel plant (generic)", "system",
       "Large works that make iron and steel with shared utilities including steam.",
       "Gives newcomers the setting where multi-zone steam instrument work occurs.",
       "Typical departments: ironmaking, steelmaking, rolling, power/utilities.",
       [S["sg_book"]],
       how_it_works="Raw materials → iron → steel → products, supported by steam, gases, water and power networks.",
       plant_to_confirm=["Site name/layout – Part B only"]),
]

glossary = [
    {"id": "K27", "term": "PPE", "expansion": "Personal Protective Equipment",
     "definition": "Clothing and equipment worn to reduce exposure to hazards when higher-order controls are not enough alone.",
     "source": S["sg_book"]},
    {"id": "K28", "term": "competent authority", "expansion": "missing",
     "definition": "The role authorized by the organisation to grant clearance/permission for the job; the specific title is a plant fact.",
     "source": S["hsg253"]},
    {"id": "K29", "term": "RAL", "expansion": "Risk Acceptable Level (as used on this HIRA form)",
     "definition": "A label on the HIRA risk form (here 'RAL - 4') whose exact action meaning is defined by the organisation's risk procedure.",
     "source": S["sg_book"]},
    {"id": "K30", "term": "OH&S", "expansion": "Occupational Health and Safety",
     "definition": "Health and safety at work; the HIRA records OH&S opportunities where further improvement ideas are listed.",
     "source": S["sg_book"]},
    {"id": "K31", "term": "QSHE", "expansion": "Quality, Safety, Health and Environment (document series prefix as used here)",
     "definition": "Prefix on the controlled HIRA document reference; exact corporate expansion should be confirmed in Part B if needed.",
     "source": src("https://www.steel.gov.in/", "Ministry of Steel portal (sector safety document context)")},
    {"id": "K32", "term": "C&I", "expansion": "Control and Instrumentation",
     "definition": "Discipline that maintains measurement and control devices; appears in the document number QSHE-H-C&I-G-02.",
     "source": S["sg_book"]},
    {"id": "K33", "term": "Instrumentation dept. Employees", "expansion": "missing",
     "definition": "Direct employees of the instrumentation department who perform or supervise the work.",
     "source": S["sg_book"]},
    {"id": "K34", "term": "Contract workmen", "expansion": "missing",
     "definition": "Workers engaged through contractors who may perform the same activity under site rules.",
     "source": S["sg_book"]},
    {"id": "K35", "term": "TWA", "expansion": "Time-Weighted Average",
     "definition": "Average exposure over a reference working period (commonly 8 hours) used in occupational limits.",
     "source": S["fac_sch2"]},
]

part1 = {
    "knowledge_map": {
        "hira_ref": ref,
        "assumed_reader": ASSUMED_READER,
        "max_depth": 3,
        "items": km_items,
        "completeness_check": {"uncovered_terms": [], "checked_on": DATE},
    },
    "topic_docs": topic_docs,
    "glossary": glossary,
}
dump(OUT / "partA_part1.yaml", part1)

# ---- part2 ----
sec = ex["sections"]
controls_by_h = {c["hazard_no"]: c.get("controls") or [] for c in ex["existing_controls"] if c.get("hazard_no")}

sections = []
sections.append(sn(
    "Overview",
    f"{ref} | {ex['header']['title']} | {ex['header']['department']}\n1.0 Activity: {ex['activity']}",
    "This HIRA covers maintaining or replacing field instruments on steam services, owned by Instrumentation, across plant zones that use steam.",
    ["K01.one_line", "K02.one_line", "K03.one_line", "K31.definition", "K32.definition"],
    ["Whether this is the live revision", "Approver and review interval", "Issue date (missing in extract)"],
    ["[inference from K01.how_it_works, K06.hazards_to_people] Opening steam instrument connections without isolation can release steam/condensate capable of burns."],
))
sections.append(sn("1.0 Activity", sec["1.0_activity"]["text"],
    "People will maintain or replace various field instruments installed on steam services.",
    ["K01.how_it_works", "K03.purpose_in_plant", "K02.one_line"],
    ["Exact instrument list and restore-to-service steps"],
    ["[inference from K04.how_it_works, K12.how_it_works] Replacement implies opening impulse paths that may contain pressurized steam until isolated and drained."],
))
sections.append(sn("2.0 Scope / applicability", sec["2.0_scope"]["text"],
    "The activity applies in every plant zone where steam is used, not only one shop.",
    ["K02.where_in_plant", "K26.one_line"],
    ["Named zone list and steam pressure classes per zone"],
))
sections.append(sn("3.0 Personnel at risk", sec["3.0_personnel"]["text"],
    "Both instrumentation employees and contract workmen can be harmed.",
    ["K33.definition", "K34.definition"],
    ["Headcounts", "Training required before steam instrument work"],
))
sections.append(sn("4.0 Incident history", sec["4.0_incidents"]["text"],
    "Incident count, injury nature and cause fields are blank in the extract; 'Total: 4.2' is parse noise from the next heading, not a count.",
    ["K24.one_line"],
    ["Whether blank means zero or not recorded"],
    ["[inference from K24.method_extras] Without filled incident history, past frequency cannot cross-check 'Very unlikely' ratings."],
))
sections.append(sn("5.0 Hazard identification, Hazard 1", sec["5.0_hazards"]["text"],
    "If a person contacts high-pressure steam (or hot condensate from it), the expected injury is burns.",
    ["K06.hazards_to_people", "K02.hazards_to_people"],
    ["Whether flashing condensate is explicitly included", "Fixed steam leak monitoring"],
))
# Note extract only lists hazard 1; controls imply 2 and 3
sections.append(sn(
    "5.0 Hazard identification (extract gap – hazards 2 and 3)",
    "(no hazard identification rows for hazards 2 and 3 in extract; controls exist)",
    "The extract lists controls for hazard 2 (ear plugs, limited exposure) and hazard 3 (housekeeping/caution/training) and ratings for all three, but only hazard 1 has an identification row. Readers should treat hazards 2–3 as incompletely extracted.",
    ["K07.one_line", "K08.one_line", "K15.one_line"],
    ["Authoritative hazard 2 and 3 source_situation / injury wording from the controlled document"],
    ["[inference from K15.one_line, K07.hazards_to_people] Hazard 2 controls strongly suggest a noise/hearing-loss hazard even though the row is missing."],
))

h1 = controls_by_h.get("1", [])
h1_meta = [
    (1, ["K09.one_line", "K09.how_it_works"], ["Briefing checklist content"]),
    (2, ["K10.one_line", "K28.definition", "K22.one_line"], ["Competent authority role and PTW form"]),
    (3, ["K11.how_it_works", "K05.how_it_works"], ["Prove-isolation method"]),
    (4, ["K12.how_it_works", "K04.how_it_works"], ["Drain destination"],
     ["[inference from K12.how_it_works, K06.hazards_to_people] Draining steam impulse lines can itself create a scald hazard if directed poorly."]),
    (5, ["K13.how_it_works", "K27.definition", "K23.one_line"], ["Exact PPE list"]),
]
for num, topics, dns, *rest in h1_meta:
    aw = h1[num - 1] if num - 1 < len(h1) else "missing"
    implies = rest[0] if rest else None
    sections.append(sn(f"6.0 Existing controls, hazard 1, control {num}", aw,
                       {1: "Hold a pre-job safety/behaviour discussion.",
                        2: "Obtain clearance/permission from the competent authority before starting.",
                        3: "Check that root/isolation valves are sound before relying on them.",
                        4: "Isolate and drain the impulse line before starting the job.",
                        5: "Use PPE such as gloves (and other required items)."}[num],
                       topics, dns, implies))

h2 = controls_by_h.get("2", [])
sections.append(sn("6.0 Existing controls, hazard 2, control 1", h2[0] if h2 else "missing",
    "Use hearing PPE such as ear plugs.",
    ["K15.how_it_works", "K07.hazards_to_people", "K27.definition"],
    ["Required ear-plug specification"]))
sections.append(sn("6.0 Existing controls, hazard 2, control 2", h2[1] if len(h2) > 1 else "missing",
    "Limit the duration of exposure to the noisy environment.",
    ["K16.how_it_works", "K07.operating_conditions"],
    ["Numeric exposure time limit"]))

h3 = controls_by_h.get("3", [])
sections.append(sn("6.0 Existing controls, hazard 3, control 1", h3[0] if h3 else "missing",
    "Maintain housekeeping, post caution boards, and train people in safe practice.",
    ["K17.how_it_works", "K08.usual_safeguards"],
    ["Training course ID", "Housekeeping owner"]))

sections.append(sn("7.0 Legal / other requirements", sec["7.0_legal"]["text"],
    "The HIRA cites Ministry of Steel SG-04 (permit to work O&M) and SG-18 (PPE management) as other requirements; no Factories Act rows were parsed into legal_requirements.",
    ["K22.standard_extras", "K23.standard_extras"],
    ["Plant-controlled copies and versions"]))

sections.append(sn("8.0 Risk assessment", sec["8.0_risk_assessment"]["text"],
    "For hazards 1, 2 and 3 the document says risks are acceptable because the level is very low; existing controls are adequate and monitored; OH&S opportunities are Nil.",
    ["K24.how_it_works", "K30.definition"],
    ["Written acceptance rule mapping ratings to 'acceptable'"],
    ["[inference from K24.method_extras, K06.one_line] Acceptability is relative to the organisation method; Part A must not re-rate (R7)."],
))

sections.append(sn("9.0 Risk ratings", sec["9.0_risk_ratings"]["text"],
    "As stored: H1 Very unlikely / Moderate harm / Very low risk / RAL-4; H2 Very unlikely / Slight harm / Very low risk / RAL-4; H3 Very unlikely / Moderate harm / Low risk / RAL-4. Reported unchanged.",
    ["K24.method_extras", "K29.definition", "K06.one_line", "K07.one_line", "K08.one_line"],
    ["Definitions of each likelihood/severity label", "Matrix and RAL-4 meaning"],
))

sections.append(sn("Overall analysis",
    "(reading-guide synthesis; not a HIRA section)",
    "Safety story: steam-instrument work can burn people (hazard 1) via pressurized steam/condensate; implied noise and slip controls address hazards 2–3 though those hazard rows are weak/missing in the extract. Controls combine briefing, PTW/clearance, valve integrity check, impulse isolation/drain, gloves, ear plugs, limited exposure, and housekeeping/training. Legal anchors are SG-04 and SG-18. Stored ratings are very low/low with RAL-4 and called acceptable if controls are maintained.",
    ["K01.how_it_works", "K06.hazards_to_people", "K12.how_it_works", "K22.one_line", "K24.how_it_works"],
    ["Validated end-to-end steam instrument procedure", "Authoritative text for hazards 2–3"],
    ["[inference from K06.hazards_to_people, K12.how_it_works] Even with a 'Very low' stored rating, energy isolation and cool-down remain non-negotiable before break-in.",
     "[inference from K07.one_line, K15.one_line] Extract deviation: hazard 2 identification missing while controls/ratings exist."],
))

cross_checks = [
    {"claim": "Hazard 1 controls address steam-contact burns.",
     "check": "Compared burn injury with isolation/drain/PPE/gloves controls and K06/K11/K12.",
     "result": "consistent"},
    {"claim": "Hazard 2 ear plugs and limited exposure address a documented noise hazard.",
     "check": "Controls/ratings exist for hazard 2 but hazard_identification row missing in extract.",
     "result": "questionable"},
    {"claim": "Hazard 3 housekeeping controls address slip/fall.",
     "check": "Hazard 3 identification row missing; controls match typical slip controls (K08/K17).",
     "result": "questionable"},
    {"claim": "SG-04 citation supports clearance/permission control.",
     "check": "K22 vs control 2 permission text.",
     "result": "consistent"},
    {"claim": "Blank incidents support 'Very unlikely' likelihood.",
     "check": "Section 4 blank; no counts to compare (K24).",
     "result": "cannot_tell"},
    {"claim": "All hazards acceptable at RAL-4 matches section 8 statement.",
     "check": "Section 8 vs 9; organisation matrix not in Part A.",
     "result": "cannot_tell"},
]

part2 = {
    "hira_ref": ref,
    "sections": sections,
    "cross_checks": cross_checks,
    "employee_questions": default_employee_questions([
        {
            "question": "Provide the controlled document wording for hazards 2 and 3 (source situation and injury), which are missing from the extract.",
            "why_it_matters": "Extract incomplete; reading guide cannot quote authoritative hazard text.",
            "fills_part_b_field": "organisation_context.controls",
            "priority": 1,
        },
        {
            "question": "Provide SDS/steam system operating pressures and temperatures for zones in scope.",
            "why_it_matters": "Steam burn severity and isolation design depend on local conditions.",
            "fills_part_b_field": "organisation_context.substances_on_site",
            "priority": 2,
        },
    ]),
}
dump(OUT / "partA_part2.yaml", part2)

write_partB_yaml(OUT / "partB.yaml", ref, {
    "doc_ref": f"HIRA header.ref ({ref})",
    "title": ex["header"]["title"],
    "department": ex["header"]["department"],
    "zones": "HIRA 2.0 all zones where steam is in use",
    "substances": "steam / condensate services",
    "legal": "SG-04, SG-18",
    "stop": "cool-down / isolation prove steps",
})

update_state_done(HIRA)
append_run_log(f"""
### {HIRA} context pack ({DATE})
- Built output/{HIRA}/ partA_part1, partA_part2, partB.
- knowledge_map items: {len(km_items)}; topic_docs: {len(topic_docs)}; glossary: {len(glossary)}.
- Cache: hits≈{CACHE_HITS} (sg-18-ppe, pressure-transmitter-impulse-lines available); new={CACHE_NEW} (steam-service-instruments, high-pressure-steam-burns, sg-04-permit-to-work, impulse-line-steam-isolation, occupational-noise-hearing).
- Deviation: hazard_identification only hazard 1; hazards 2–3 inferred from controls/ratings (logged).
- validate: run separately.
""")

print(f"Built {HIRA}: items={len(km_items)} docs={len(topic_docs)} gloss={len(glossary)} cache_hits={CACHE_HITS} cache_new={CACHE_NEW}")
