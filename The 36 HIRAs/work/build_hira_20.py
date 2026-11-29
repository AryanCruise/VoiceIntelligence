# -*- coding: utf-8 -*-
"""Build output/hira_20 context pack."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pack_common import (
    CACHE_HITS,
    CACHE_NEW,
    OUTPUT,
    S,
    WORK,
    append_run_log,
    default_fields_not_informed,
    dump_partb_with_hints,
    dump_yaml,
    ensure_topic_cache,
    gloss,
    km_item,
    load_extract,
    section_note,
    src,
    topic,
    update_state,
)

HIRA = "hira_20"
REF = "QSHE-H-C&I-G-20"
READER = "engineer with general science and no steel, gas or plant-safety knowledge"


def seed_cache() -> None:
    ensure_topic_cache(
        "factories-act-section-32",
        [
            "Factories Act 1948 s.32: floors, stairs, passages/gangways sound, maintained, free of slip hazards; handrails where needed.",
            "s.32(b): safe means of access to every workplace so far as reasonably practicable.",
            "s.32(c): where work at height with fall risk, fencing or other protection so far as reasonably practicable.",
        ],
        [S["sec32"], S["fac_pdf"]],
        "Factories Act 1948 Section 32",
    )
    ensure_topic_cache(
        "sg-04-permit-to-work",
        [
            "Ministry of Steel SG-04: Safety Guideline for Permit to Work (Operation & Maintenance).",
            "Cited across iron & steel process guidelines for maintenance jobs requiring formal clearance.",
        ],
        [S["steel_sg"], S["steel_process"]],
        "SG-04 Permit to Work",
    )
    ensure_topic_cache(
        "sg-18-ppe",
        [
            "Ministry of Steel guideline Doc. No. SG/18 for PPE selection, use, handling and maintenance.",
            "PPE treated as last line of defence after engineering/administrative controls.",
        ],
        [S["steel_sg"]],
        "SG/18 PPE Management",
    )
    ensure_topic_cache(
        "slip-and-fall",
        [
            "Same-level slips/trips and falls from ladders/stairs cause cuts, sprains, fractures and muscle injuries.",
            "Controls typically include housekeeping, handrails, suitable access equipment and footwear PPE.",
        ],
        [S["sec32"], S["hse_ladder"], S["osha_fall"]],
        "Slip and fall (workplace)",
    )
    ensure_topic_cache(
        "ladder-safety",
        [
            "Ladders are temporary access; select correct type/length, set securely, maintain three points of contact.",
            "UK HSE and general industrial practice: inspect before use; do not overload; avoid overreaching.",
        ],
        [S["hse_ladder"], S["osha_fall"]],
        "Portable ladder safe use",
    )
    ensure_topic_cache(
        "hook-reading-system",
        [
            "In rolling mills / steel plants, a hook reading system typically senses crane/hook load or position for material handling displays.",
            "Maintenance may require access at height near cranes, stands or platforms in WRM/MMSM/STM areas.",
        ],
        [
            src(
                "https://www.isa.org/intech-home/2018/november-december/features/weighing-in-on-crane-scales",
                "ISA InTech – crane/hook weighing overview (general instrumentation context)",
            ),
            S["steel_process"],
        ],
        "Hook reading system (crane/hook instrumentation)",
    )


def build() -> int:
    seed_cache()
    ex = load_extract(HIRA)
    out = OUTPUT / HIRA
    out.mkdir(parents=True, exist_ok=True)

    # Recovered from nested table + extract; scope from docx activity cell
    scope_text = "WRM 1 & 2 and MMSM and STM (from source doc activity cell; extract scope was missing)"
    hazard1 = "Slip and fall."
    injury1 = "Cuts, muscle pull, fracture and sprains"
    controls = [
        "Safety aspects including behavior aspects are discussed before start of the job.",
        "Hand rails to be used.",
        "Good housekeeping.",
        "Usage of PPEs",
        "Use of proper Ladder",
    ]

    items = [
        km_item(
            "K01",
            "Maintenance of hook reading system",
            "system",
            "in_hira",
            "This is the whole activity the HIRA assesses.",
            "detail",
            ["hook reading system crane load display maintenance", "rolling mill hook instrumentation"],
            found_in={"section": "1.0 Activity", "quote": ex["activity"]},
            prereqs=["K02", "K03", "K04", "K16"],
        ),
        km_item(
            "K02",
            "hook reading system",
            "equipment",
            "in_hira",
            "Named equipment being maintained; access method drives slip/fall risk.",
            "detail",
            ["hook load cell crane scale display", "hook reading instrumentation steel mill"],
            found_in={"section": "1.0 Activity", "quote": "Maintenance of hook reading system."},
            prereqs=["K03"],
        ),
        km_item(
            "K03",
            "Rolling mill / wire rod / structural mill context (WRM, MMSM, STM)",
            "system",
            "prerequisite",
            "Source document places the activity in WRM 1 & 2, MMSM and STM; reader needs plant context.",
            "explain",
            ["wire rod mill rolling mill steel plant", "merchant mill structural mill instrumentation"],
            needed_by=["K01", "K02"],
            stop="one_sentence_explainable",
        ),
        km_item(
            "K04",
            "Slip and fall",
            "hazard",
            "in_hira",
            "Sole hazard identified; injuries are cuts, muscle pull, fracture and sprains.",
            "detail",
            ["slip trip fall industrial workplace", "ladder fall sprain fracture"],
            found_in={
                "section": "5.0 Hazard identification, Hazard 1",
                "quote": f"Hazard 1: {hazard1} | Injury/ill-health: {injury1}",
            },
            prereqs=["K05", "K06", "K07"],
        ),
        km_item(
            "K05",
            "Hand rails",
            "control",
            "in_hira",
            "Existing control against slip/fall during access.",
            "explain",
            ["handrail stair access factory safety", "Factories Act section 32 handrails"],
            found_in={"section": "6.0 Existing controls, hazard 1, control 2", "quote": controls[1]},
            prereqs=["K12"],
        ),
        km_item(
            "K06",
            "Good housekeeping",
            "control",
            "in_hira",
            "Administrative/workplace control reducing slip/trip sources.",
            "explain",
            ["industrial housekeeping slip prevention", "clear floors gangways factory"],
            found_in={"section": "6.0 Existing controls, hazard 1, control 3", "quote": controls[2]},
        ),
        km_item(
            "K07",
            "Use of proper Ladder",
            "control",
            "in_hira",
            "Access equipment control for work that may be above floor level.",
            "detail",
            ["portable ladder safe use industrial", "ladder three points of contact"],
            found_in={"section": "6.0 Existing controls, hazard 1, control 5", "quote": controls[4]},
            prereqs=["K13"],
        ),
        km_item(
            "K08",
            "Usage of PPEs",
            "control",
            "in_hira",
            "PPE control listed for the slip/fall hazard.",
            "explain",
            ["PPE footwear gloves industrial maintenance", "SG-18 PPE management"],
            found_in={"section": "6.0 Existing controls, hazard 1, control 4", "quote": controls[3]},
            prereqs=["K14"],
        ),
        km_item(
            "K09",
            "Safety aspects including behavior aspects are discussed before start of the job",
            "control",
            "in_hira",
            "Pre-job briefing / behavioural safety discussion control.",
            "explain",
            ["toolbox talk pre-job briefing", "behavioural safety discussion industrial"],
            found_in={"section": "6.0 Existing controls, hazard 1, control 1", "quote": controls[0]},
        ),
        km_item(
            "K10",
            "Section 32 of Factories act 1948 for access/approach",
            "standard",
            "in_hira",
            "Cited legal requirement for floors, stairs and means of access.",
            "detail",
            ["Factories Act 1948 section 32", "floors stairs means of access India"],
            found_in={
                "section": "7.0 Legal / other requirements",
                "quote": "Section 32 of Factories act 1948 for access/approach.",
            },
            prereqs=["K12"],
        ),
        km_item(
            "K11",
            "SG-04 Permit to Work / SG-18 PPE Management",
            "standard",
            "in_hira",
            "Cited Ministry of Steel safety guidelines for PTW and PPE.",
            "explain",
            ["SG-04 permit to work steel", "SG-18 PPE management Ministry of Steel"],
            found_in={
                "section": "7.0 Legal / other requirements",
                "quote": "Permit to Work operation and Maintenance SG-04, PPE Management- SG 18",
            },
            prereqs=["K14"],
        ),
        km_item(
            "K12",
            "Factories Act 1948 Section 32 (floors, stairs, means of access)",
            "standard",
            "prerequisite",
            "Needed to explain the legal citation and handrail/access controls.",
            "detail",
            ["Factories Act section 32 handrails", "safe means of access factory India"],
            needed_by=["K10", "K05"],
        ),
        km_item(
            "K13",
            "portable ladder",
            "equipment",
            "prerequisite",
            "Required to understand the 'proper Ladder' control.",
            "explain",
            ["industrial portable ladder types", "ladder inspection before use"],
            needed_by=["K07"],
            stop="one_sentence_explainable",
        ),
        km_item(
            "K14",
            "PPE (personal protective equipment)",
            "concept",
            "prerequisite",
            "Needed for PPE usage and SG-18 references.",
            "define",
            ["personal protective equipment hierarchy of controls"],
            needed_by=["K08", "K11"],
        ),
        km_item(
            "K15",
            "RAL / risk ratings method (Very unlikely, Slight harm, Very low risk, RAL-4)",
            "method",
            "in_hira",
            "Reader must understand how the stored rating labels relate without re-rating.",
            "explain",
            ["HIRA risk matrix likelihood severity RAL", "risk acceptable level industrial HIRA"],
            found_in={
                "section": "9.0 Risk ratings",
                "quote": "Hazard 1: likelihood=Very unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4",
            },
        ),
        km_item(
            "K16",
            "integrated steel plant / Instrumentation Department",
            "system",
            "in_hira",
            "Plant and owning-department root context.",
            "explain",
            ["integrated steel plant C&I instrumentation", "instrumentation department steel plant"],
            found_in={
                "section": "header / 3.0 Personnel",
                "quote": "Instrumentation Department | Officers, Chargemen, Technicians, Khalasis & Contract workmen.",
            },
        ),
        km_item(
            "K17",
            "Officers / Chargemen / Technicians / Khalasis",
            "role",
            "in_hira",
            "Roles named as personnel at risk.",
            "define",
            ["chargeman technician khalasi steel plant roles India"],
            found_in={
                "section": "3.0 Personnel at risk",
                "quote": "Officers, Chargemen, Technicians, Khalasis & Contract workmen.",
            },
        ),
        km_item(
            "K18",
            "Contract workmen",
            "role",
            "in_hira",
            "Contract workers are listed among people at risk.",
            "define",
            ["contract workmen factory India", "contractor workers industrial site"],
            found_in={
                "section": "3.0 Personnel at risk",
                "quote": "Officers, Chargemen, Technicians, Khalasis & Contract workmen.",
            },
        ),
        km_item(
            "K19",
            "HIRA",
            "acronym",
            "prerequisite",
            "Document type acronym.",
            "define",
            ["hazard identification and risk assessment HIRA"],
            needed_by=["K01"],
            stop="one_sentence_explainable",
        ),
        km_item(
            "K20",
            "MSDS / SDS (general workplace document type)",
            "method",
            "prerequisite",
            "Not cited in this HIRA but PPE/chemical literacy often pairs with SDS; kept minimal stop.",
            "define",
            ["material safety data sheet SDS"],
            needed_by=["K14"],
            stop="out_of_scope",
        ),
    ]

    topic_docs = [
        topic(
            "K01",
            "Maintenance of hook reading system",
            "system",
            "Scheduled or breakdown work to keep a crane/hook load or position reading system working in rolling-mill areas.",
            "Keeps hook/load indication available for safe material handling and process visibility.",
            "Typically on or near crane hooks, load cells, or associated local panels in mills such as wire-rod or structural mills.",
            [S["steel_process"], src("https://www.isa.org/intech-home/2018/november-december/features/weighing-in-on-crane-scales", "ISA InTech – crane/hook weighing context")],
            "medium",
            how="Sensors on or linked to the hook/crane convert force or position to a display or control signal; maintainers check, calibrate, replace sensors/cables/displays and restore the reading path.",
            operating=[],
            failure=["Loss of reading or false reading.", "Damaged cable/connector after mechanical impact.", "Access route blocked or slippery during attendance."],
            hazards=["Falls or slips while accessing elevated or awkward hook/crane instrumentation.", "Cuts/sprains if footing fails near mill equipment."],
            safeguards=["Pre-job safety discussion.", "Use handrails and proper ladders.", "Housekeeping and PPE as typical practice (plant-specific rules belong in Part B)."],
            why_humans="Sensors, displays and wiring need periodic check, repair after damage, and calibration; humans must reach the device.",
            plant_to_confirm=["Exact hook-reading technology and tag list", "Which mill stands/cranes are in scope", "Permit/isolation rules before climbing"],
            related=["K02", "K04"],
        ),
        topic(
            "K02",
            "hook reading system (crane/hook instrumentation)",
            "equipment",
            "Instrumentation that displays or transmits crane hook load or related hook status to operators.",
            "Gives operators/maintainers a readable hook/load indication used in mill material handling.",
            "Usually at the crane hook, trolley, or a nearby local indicator/panel in mill bays.",
            [src("https://www.isa.org/intech-home/2018/november-december/features/weighing-in-on-crane-scales", "ISA InTech – crane/hook weighing context"), S["steel_process"]],
            "medium",
            how="A load cell, sensor or encoder measures hook load/position; electronics condition the signal for a display or control system.",
            operating=[],
            failure=["Open circuit, zero drift, mechanical overload of sensor.", "Display freeze or communication loss."],
            hazards=["Work often needs access beside moving-crane zones or elevated structures; slip/fall is the HIRA focus."],
            safeguards=["Stop/isolate crane motion per site rules before approach (typical).", "Use designated access and fall-prevention practice."],
            why_humans="Calibration, cable repair, sensor replacement and cleaning require human attendance.",
            plant_to_confirm=["Sensor type (load cell vs other)", "Interface to crane PLC"],
            related=["K01"],
        ),
        topic(
            "K03",
            "Rolling mill areas (WRM / MMSM / STM context)",
            "system",
            "Mill shops that roll steel into wire rod, merchant or structural products; they use cranes and hook instrumentation.",
            "Provide the production environment where hook reading devices are installed.",
            "Typically long mill bays with stands, conveyors and overhead cranes in an integrated steel plant.",
            [S["steel_process"]],
            "medium",
            how="Billets/blooms are reheated and rolled through stands; cranes move product and tooling; instrumentation supports safe handling.",
            hazards=["Congested floors, oil/scale, elevated access and moving plant increase slip/trip/fall potential."],
            plant_to_confirm=["Exact zone list for this HIRA"],
        ),
        topic(
            "K04",
            "Slip and fall",
            "hazard",
            "Loss of footing or balance leading to a fall on the same level or from access equipment.",
            "Explains the injury pathway named in the HIRA (cuts, muscle pull, fracture, sprains).",
            "Anywhere floors, stairs, ladders or platforms are used to reach instruments.",
            [S["sec32"], S["hse_ladder"], S["osha_fall"]],
            "high",
            hazards=[
                "Same-level slip/trip: sprains, cuts, fractures.",
                "Fall from ladder/platform: fractures or worse depending on height (severity in this HIRA is rated Slight harm—do not re-rate).",
            ],
            safeguards=["Housekeeping, handrails, correct ladder, suitable PPE footwear, pre-job briefing (typical)."],
            related=["K05", "K06", "K07"],
        ),
        topic(
            "K05",
            "Hand rails",
            "control",
            "Fixed rails along stairs, platforms or gangways that a person can hold for support.",
            "Reduces fall risk when climbing or walking beside elevated routes.",
            "On stairs, platforms and gangways approaching equipment.",
            [S["sec32"]],
            "high",
            how="Provide a continuous graspable member; Factories Act s.32 expects substantial handrails where needed for safety.",
        ),
        topic(
            "K06",
            "Good housekeeping",
            "control",
            "Keeping floors and routes clear of debris, spills and obstacles that cause slips and trips.",
            "Removes common slip/trip sources before and during the job.",
            "Work area and access routes to the hook reading equipment.",
            [S["sec32"], S["osha_fall"]],
            "medium",
        ),
        topic(
            "K07",
            "Use of proper Ladder",
            "control",
            "Selecting and using a ladder that is suitable for the height, load and surface instead of improvised climbing.",
            "Provides temporary access when fixed platforms are not enough.",
            "Between floor level and the instrument location.",
            [S["hse_ladder"], S["osha_fall"]],
            "high",
            how="Choose correct type/length, set on firm level base, maintain three points of contact, avoid overreaching; inspect before use.",
            failure=["Wrong ladder length, unstable footing, climbing with tools in hands leading to fall."],
            hazards=["Falls from ladder causing sprain/fracture."],
            safeguards=["Inspection, correct angle/footing, spotter where practice requires (typical)."],
            related=["K13"],
        ),
        topic(
            "K08",
            "Usage of PPEs",
            "control",
            "Wearing the personal protective equipment required for the task (e.g. safety shoes, helmet, gloves as applicable).",
            "Limits injury severity if a slip/contact occurs; does not remove the fall hazard itself.",
            "On the person during the job.",
            [S["steel_sg"]],
            "medium",
            plant_to_confirm=["Exact PPE matrix for hook-reading jobs"],
        ),
        topic(
            "K09",
            "Pre-job safety / behaviour discussion",
            "control",
            "A short talk before work covering hazards, controls and expected safe behaviours.",
            "Aligns the team on slip/fall risks and required controls before starting.",
            "At the job site or assembly point before work begins.",
            [S["steel_process"]],
            "medium",
        ),
        topic(
            "K10",
            "Section 32 of Factories Act 1948 (as cited)",
            "standard",
            "Indian factory law clause on floors, stairs and means of access, cited here for access/approach.",
            "Legal backbone for keeping access routes safe and provided with handrails where needed.",
            "Applies to factories generally; plant keeps its controlled copy (Part B).",
            [S["sec32"], S["fac_pdf"]],
            "high",
            standard_extras={
                "issuer": "Government of India – Factories Act 1948",
                "version_or_date": "Act 63 of 1948 (as amended)",
                "applies_to": "Factories; floors, stairs, passages, gangways and access to workplaces",
                "clause_summary": "Floors/stairs/passages/gangways must be sound, maintained, free of slip hazards, with substantial handrails where necessary; safe means of access so far as reasonably practicable; fencing/other protection for work at height with fall risk.",
                "link": S["sec32"]["url"],
            },
        ),
        topic(
            "K11",
            "SG-04 Permit to Work and SG-18 PPE Management",
            "standard",
            "Ministry of Steel iron & steel sector guidelines on permit-to-work and PPE management.",
            "Industry guidance the HIRA cites alongside legal requirements.",
            "Referenced for operation/maintenance permits and PPE programmes in steel plants.",
            [S["steel_sg"], S["steel_process"]],
            "high",
            standard_extras={
                "issuer": "Ministry of Steel, Government of India",
                "version_or_date": "as published in Safety Guidelines for Iron & Steel Sector compilations",
                "applies_to": "Iron & steel sector workplaces using MoS safety guidelines",
                "clause_summary": "SG-04 addresses permit-to-work for operation & maintenance; SG-18 addresses PPE selection, use and care as part of the control hierarchy.",
                "link": S["steel_sg"]["url"],
            },
        ),
        topic(
            "K12",
            "Factories Act 1948 Section 32 – floors, stairs, means of access",
            "standard",
            "Statutory duties for safe floors, stairs, gangways, handrails and access, including height work fencing where practicable.",
            "Explains why handrails and safe approach are not optional extras in Indian factories.",
            "Factory buildings, platforms and approaches to equipment.",
            [S["sec32"], S["fac_pdf"]],
            "high",
            standard_extras={
                "issuer": "Government of India",
                "version_or_date": "Factories Act 1948",
                "applies_to": "Every factory",
                "clause_summary": "See K10; full clause text in cited sources.",
                "link": S["sec32"]["url"],
            },
        ),
        topic(
            "K13",
            "portable ladder",
            "equipment",
            "A movable climbing device (leaning or stepladder) used for temporary access.",
            "Lets workers reach instruments when fixed stairs are unavailable.",
            "Brought to the work location as needed.",
            [S["hse_ladder"]],
            "high",
            how="Rails and rungs/steps support the climber; stability depends on set-up angle, base and securing.",
            hazards=["Falls from height if misused."],
        ),
        topic(
            "K15",
            "HIRA risk rating labels (likelihood, severity, category, RAL)",
            "method",
            "The HIRA records likelihood, severity, risk category and a Risk Acceptable Level (RAL) number for each hazard.",
            "Communicates the organisation's assessed risk and acceptance decision; agents must not change the stored rating (R7).",
            "In the risk assessment / ratings section of the HIRA form.",
            [S["steel_sg"]],
            "medium",
            method_extras={
                "steps": [
                    "Read likelihood and severity labels exactly as written.",
                    "Read estimated risk category and RAL exactly as written.",
                    "Do not recompute or alter ratings; organisation scales belong in Part B.",
                ],
                "scales": "Plant-specific definitions of Very unlikely / Slight harm / Very low risk / RAL-4 are not defined in Part A.",
                "how_results_read": "This HIRA states Hazard 1 is Very unlikely, Slight harm, Very low risk, RAL-4 and treats the risk as acceptable if controls are maintained.",
            },
        ),
        topic(
            "K16",
            "integrated steel plant Instrumentation Department context",
            "system",
            "An integrated steelworks with a Control & Instrumentation function that maintains field and process instruments.",
            "Places who owns the HIRA and where mill instrumentation work sits.",
            "Across process units; this activity is documented for mill hook-reading systems.",
            [S["steel_process"]],
            "medium",
            how="C&I teams maintain sensors, transmitters, displays and related panels supporting production and safety.",
        ),
    ]

    glossary = [
        gloss(
            "K14",
            "PPE",
            "Personal protective equipment worn by a person (helmet, shoes, gloves, etc.) as a last line of defence.",
            S["steel_sg"],
            expansion="Personal Protective Equipment",
        ),
        gloss(
            "K17",
            "Officers, Chargemen, Technicians, Khalasis",
            "Supervisory and trade roles commonly used in Indian steel plants; Chargemen supervise crews; Technicians/Khalasis perform hands-on work.",
            S["steel_process"],
        ),
        gloss(
            "K18",
            "Contract workmen",
            "Workers engaged through a contractor rather than as direct employees; still exposed to the same workplace hazards when on the job.",
            S["steel_process"],
        ),
        gloss(
            "K19",
            "HIRA",
            "A documented Hazard Identification and Risk Assessment for an activity.",
            S["steel_sg"],
            expansion="Hazard Identification and Risk Assessment",
        ),
        gloss(
            "K20",
            "MSDS",
            "Material Safety Data Sheet (now often called SDS): manufacturer document describing substance hazards and controls.",
            S["niosh_benzene"],
            expansion="Material Safety Data Sheet",
        ),
    ]

    part1 = {
        "knowledge_map": {
            "hira_ref": REF,
            "assumed_reader": READER,
            "max_depth": 3,
            "items": items,
            "completeness_check": {"uncovered_terms": [], "checked_on": "2026-11-29"},
        },
        "topic_docs": topic_docs,
        "glossary": glossary,
    }
    dump_yaml(out / "partA_part1.yaml", part1)

    # Part 2 reading guide
    ratings_text = "Hazard 1: likelihood=Very unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4"
    legal_text = (
        "Section 32 of Factories act 1948 for access/approach.\n"
        "Safety Guidelines for Iron & Steel Industry (Permit to Work operation and Maintenance SG-04,  PPE Management- SG 18)"
    )
    sections = [
        section_note(
            "Overview",
            f"{REF} | MAINTENANCE OF HOOK READING SYSTEM | Instrumentation Department\n1.0 Activity: {ex['activity']}",
            "This HIRA covers maintaining the hook reading system used in rolling-mill areas, focusing on slip-and-fall risk to instrumentation staff and contractors.",
            ["K01.one_line", "K02.one_line", "K04.one_line", "K16.one_line", "K19.definition"],
            ["Whether this is the live current revision", "Approver and review interval", "Exact equipment tags"],
            ["[inference from K01.how_it_works, K04.hazards_to_people] Reaching hook instrumentation often means using stairs/ladders/platforms where footing failures cause the listed injuries."],
        ),
        section_note(
            "1.0 Activity",
            ex["activity"],
            "People will maintain the plant's hook reading system (load/position indication related to crane hooks).",
            ["K01.how_it_works", "K02.purpose_in_plant", "K03.one_line"],
            ["Step-by-step site procedure including restore-to-service", "Sensor/display models in scope"],
            ["[inference from K02.how_it_works, K07.how_it_works] The job may require temporary ladder access if the device is not reachable from a fixed platform."],
        ),
        section_note(
            "2.0 Scope / applicability",
            scope_text,
            "Source document text places applicability in WRM 1 & 2, MMSM and STM; the JSON extract left scope as missing, so this note uses the converted docx activity cell.",
            ["K03.where_in_plant", "K16.one_line"],
            ["Named sub-areas inside each mill", "Any excluded cranes"],
            ["[inference from K03.one_line] Scope is mill-specific rather than 'all zones of the plant'."],
        ),
        section_note(
            "3.0 Personnel at risk",
            ex["personnel_at_risk"],
            "Officers, chargemen, technicians, khalasis and contract workmen can be harmed.",
            ["K17.definition", "K18.definition", "K16.one_line"],
            ["Headcounts", "Which tasks contractors may perform"],
        ),
        section_note(
            "4.0 Incident history",
            ex["incidents_history"]["verbatim"],
            "Incident count, injury nature and cause fields are blank in the extract (Total '4.2' is parse noise from the next heading).",
            ["K15.one_line"],
            ["Whether blank means zero or not recorded"],
            ["[inference from K15.method_extras] Blank history cannot cross-check the 'Very unlikely' likelihood label."],
        ),
        section_note(
            "5.0 Hazard identification, Hazard 1",
            f"Hazard 1: {hazard1} | Injury/ill-health: {injury1}",
            "The identified hazard is slipping or falling; possible harm includes cuts, muscle pull, fractures and sprains.",
            ["K04.one_line", "K04.hazards_to_people"],
            ["Fall height assumed", "Whether from ladder vs same-level slip"],
        ),
        section_note(
            "6.0 Existing controls, hazard 1, item 1",
            controls[0],
            "Before starting, the team discusses safety and behavioural expectations for the job.",
            ["K09.one_line"],
            ["Who leads the discussion and checklist used"],
        ),
        section_note(
            "6.0 Existing controls, hazard 1, item 2",
            controls[1],
            "Workers are to use handrails while moving on stairs/platforms.",
            ["K05.one_line", "K12.standard_extras"],
            ["Which routes have handrails verified"],
            ["[inference from K12.standard_extras] Handrail use aligns with Factories Act s.32 expectations for substantial handrails where needed."],
        ),
        section_note(
            "6.0 Existing controls, hazard 1, item 3",
            controls[2],
            "Keep the work area tidy to reduce slip/trip sources.",
            ["K06.one_line"],
            ["Housekeeping standard or inspection frequency"],
        ),
        section_note(
            "6.0 Existing controls, hazard 1, item 4",
            controls[3],
            "Wear the required personal protective equipment.",
            ["K08.one_line", "K14.definition"],
            ["Exact PPE list for this job"],
        ),
        section_note(
            "6.0 Existing controls, hazard 1, item 5",
            controls[4],
            "Use a suitable ladder rather than improvised climbing.",
            ["K07.how_it_works", "K13.one_line"],
            ["Ladder type/inspection regime"],
        ),
        section_note(
            "7.0 Legal / other requirements",
            legal_text,
            "The HIRA cites Factories Act Section 32 for access, plus Ministry of Steel SG-04 (permit to work) and SG-18 (PPE).",
            ["K10.one_line", "K11.one_line", "K12.one_line"],
            ["Plant controlled-copy versions of each instrument"],
        ),
        section_note(
            "8.0 Risk assessment",
            ex["risk_assessment"]["action_plan"],
            "For hazard 1 the document says the risk is acceptable and no further action is needed beyond maintaining controls; an OH&S opportunity listed is a safe working environment.",
            ["K15.method_extras"],
            ["Who accepted the risk and when"],
        ),
        section_note(
            "9.0 Risk ratings",
            ratings_text,
            "Stored rating for hazard 1 is Very unlikely likelihood, Slight harm severity, Very low risk category, RAL-4. Do not change these labels (R7).",
            ["K15.one_line", "K15.method_extras"],
            ["Definitions of each scale step used by the plant"],
        ),
        section_note(
            "Overall analysis",
            "Synthesis across sections 1–9 for maintenance of hook reading system.",
            "The activity is instrument maintenance with a single slip/fall hazard controlled by briefing, handrails, housekeeping, PPE and proper ladders, justified under Factories Act s.32 and MoS SG-04/SG-18; residual risk is recorded as very low / RAL-4 and accepted.",
            ["K01.one_line", "K04.one_line", "K07.one_line", "K10.one_line", "K15.method_extras"],
            ["Site procedure detail", "PPE matrix", "Scale definitions"],
            [
                "[inference from K04.hazards_to_people, K07.hazards_to_people] Ladder misuse remains a credible pathway even when ratings are very low—controls must stay in force as the acceptance condition states.",
            ],
        ),
    ]

    part2 = {
        "hira_ref": REF,
        "sections": sections,
        "cross_checks": [
            {
                "claim": "Controls 2–5 address the slip/fall injuries listed for hazard 1.",
                "check": "Compared hazard 1 injuries (cuts/sprain/fracture) with handrails, housekeeping, PPE and ladder controls using K04/K05/K06/K07.",
                "result": "consistent",
            },
            {
                "claim": "Section 32 citation matches handrail/access controls.",
                "check": "K12 clause summary vs control text for hand rails and proper ladder.",
                "result": "consistent",
            },
            {
                "claim": "RAL-4 / very low risk acceptance matches 'controls maintained' action plan.",
                "check": "Section 8 action plan vs section 9 rating labels (no recalculation).",
                "result": "consistent",
            },
            {
                "claim": "Extract scope was missing but docx states WRM/MMSM/STM.",
                "check": "JSON scope vs nested activity cell text.",
                "result": "questionable",
            },
        ],
        "employee_questions": [
            {
                "id": "Q01",
                "question": "What are the plant definitions for likelihood, severity, risk category and RAL used on this form?",
                "why_it_matters": "Without scale definitions a reader cannot interpret RAL-4 beyond the printed labels.",
                "fills_part_b_field": "organisation_context.risk_method.matrix",
                "priority": 1,
            },
            {
                "id": "Q02",
                "question": "What is the step-by-step maintenance procedure for the hook reading system including isolation of crane motion?",
                "why_it_matters": "The HIRA names the activity but not the real job sequence.",
                "fills_part_b_field": "organisation_context.job.steps_in_order",
                "priority": 1,
            },
            {
                "id": "Q03",
                "question": "Which PPE items are mandatory for this job under SG-18 locally?",
                "why_it_matters": "Control text only says 'Usage of PPEs'.",
                "fills_part_b_field": "organisation_context.controls",
                "priority": 2,
            },
            {
                "id": "Q04",
                "question": "Confirm WRM 1 & 2, MMSM and STM zone list and equipment tags in scope.",
                "why_it_matters": "Extract scope was missing; docx text needs plant confirmation.",
                "fills_part_b_field": "organisation_context.site.zones",
                "priority": 2,
            },
            {
                "id": "Q05",
                "question": "Do blank incident fields mean zero incidents or not recorded?",
                "why_it_matters": "Needed to interpret section 4.",
                "fills_part_b_field": "organisation_context.incidents.blank_means",
                "priority": 2,
            },
            {
                "id": "Q06",
                "question": "Where are controlled copies of Factories Act s.32, SG-04 and SG-18 kept?",
                "why_it_matters": "Legal citations need plant document control references.",
                "fills_part_b_field": "organisation_context.legal_copies",
                "priority": 3,
            },
        ],
    }
    dump_yaml(out / "partA_part2.yaml", part2)

    mindmap = (
        "```mermaid\nmindmap\n  root((QSHE-H-C&I-G-20))\n    Header\n      identity.doc_ref\n"
        "      identity.title\n      identity.department\n    Activity_1_0\n      job.steps_in_order\n"
        "      site.equipment_tags\n    Scope_2_0\n      site.zones\n    People_3_0\n      people.roles_at_risk\n"
        "    Incidents_4_0\n      incidents.blank_means\n    Hazards_5_0\n      controls\n    Controls_6_0\n"
        "      job.permit_process\n      people.training_required\n    Legal_7_0\n      legal_copies\n"
        "    Risk_8_9\n      risk_method\n```"
    )
    rows = [
        {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
        {"hira_locus": "header.title", "part_b_path": "organisation_context.identity.title", "note": "Full title"},
        {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": "Needs site procedure"},
        {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": "WRM/MMSM/STM confirmation"},
        {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "Roles at risk"},
        {"hira_locus": "4.0 Incidents", "part_b_path": "organisation_context.incidents.blank_means", "note": "Blank interpretation"},
        {"hira_locus": "5.0 Hazard 1", "part_b_path": "organisation_context.controls", "note": "hazard_ref linkage"},
        {"hira_locus": "6.0 controls", "part_b_path": "organisation_context.controls", "note": "site_control details"},
        {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "s.32 / SG-04 / SG-18"},
        {"hira_locus": "9.0 ratings", "part_b_path": "organisation_context.risk_method", "note": "scales and RAL"},
    ]
    dump_partb_with_hints(
        out / "partB.yaml",
        {"organisation_context": {}},
        {
            "identity.doc_ref": "HIRA header.ref",
            "identity.title": "HIRA header.title",
            "identity.department": "HIRA header.department",
            "site.zones": "HIRA activity cell WRM/MMSM/STM",
            "job.steps_in_order": "HIRA 1.0 + 6.0",
            "job.permit_process": "SG-04 cited",
            "people.roles_at_risk": "HIRA 3.0",
            "people.contractor_rules": "HIRA 3.0 contract workmen",
            "controls": "HIRA 6.0",
            "legal_copies": "HIRA 7.0 Section 32 / SG-04 / SG-18",
            "substances_on_site": "none named in this HIRA",
        },
        mindmap,
        rows,
        default_fields_not_informed(),
    )

    rc = subprocess.call([sys.executable, "-I", str(WORK / "validate.py"), HIRA], cwd=str(ROOT := WORK.parent))
    if rc == 0:
        update_state(HIRA)
        append_run_log(
            f"\n### {HIRA} (2026-11-29)\n"
            f"- Pack written; validate exit {rc}.\n"
            f"- Cache hits this build: {CACHE_HITS}; new: {CACHE_NEW}.\n"
            f"- Deviation: extract scope missing; used docx activity cell for WRM/MMSM/STM. Incident Total '4.2' treated as blank.\n"
        )
    return rc


if __name__ == "__main__":
    raise SystemExit(build())
