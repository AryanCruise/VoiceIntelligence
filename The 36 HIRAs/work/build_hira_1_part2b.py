# -*- coding: utf-8 -*-
"""Build hira_1 partA_part2 and partB."""
from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "hira_1"


def dump(path, data):
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100)


def sn(section, as_written, plain, topics, does_not_say, implies=None):
    d = {
        "section": section,
        "as_written": as_written,
        "plain_meaning": plain,
        "topics_used": topics,
        "does_not_say": does_not_say,
    }
    if implies:
        d["implies"] = implies
    return d


sections = []

sections.append(
    sn(
        "Overview",
        "QSHE-H-C&I-G-01 | MAINTENANCE OF FIELD INSTRUMENTS IN POISONOUS / HAZARDOUS GAS SYSTEMS AND SERVICES | Instrumentation Department | Issue date 20-01-2024\n1.0 Activity: Maintenance / Replacement of instruments like pressure transmitters, differential pressure transmitters, switches and other instruments like Analyzer ,which are used in systems and services of Coke oven gas, Blast furnace gas, Converter gas, and Mixed gas.",
        "This controlled HIRA covers maintaining or replacing field instruments (pressure and DP transmitters, switches, analyzers) that sit on toxic fuel-gas services—coke oven gas, blast furnace gas, converter gas and mixed gas—owned by the instrumentation department.",
        [
            "K01.one_line",
            "K01.how_it_works",
            "K02.one_line",
            "K03.one_line",
            "K04.one_line",
            "K09.one_line",
            "K10.one_line",
            "K11.one_line",
            "K12.one_line",
            "K27.one_line",
            "K43.definition",
            "K44.definition",
        ],
        [
            "Whether this is the live current revision",
            "Approver name/role and review interval",
            "Linked procedure IDs (permits, gas clearance, SMP)",
        ],
        [
            "[inference from K01.how_it_works, K02.how_it_works] The job is not generic instrument work in a safe area; every named device may contain or release CO-bearing fuel gas when opened.",
        ],
    )
)

sections.append(
    sn(
        "1.0 Activity",
        "Maintenance / Replacement of instruments like pressure transmitters, differential pressure transmitters, switches and other instruments like Analyzer ,which are used in systems and services of Coke oven gas, Blast furnace gas, Converter gas, and Mixed gas.",
        "People will service or swap pressure transmitters, differential-pressure transmitters, switches and analyzers that are connected to four steel-plant fuel gases: coke oven gas, blast furnace gas, converter gas and mixed gas.",
        [
            "K01.how_it_works",
            "K03.purpose_in_plant",
            "K04.how_it_works",
            "K05.one_line",
            "K06.one_line",
            "K09.substance_extras",
            "K10.substance_extras",
            "K11.substance_extras",
            "K12.one_line",
        ],
        [
            "Step-by-step site procedure including restore-to-service",
            "Which analyzer types and switch types are in scope",
        ],
        [
            "[inference from K01.how_it_works, K07.how_it_works] Replacement implies opening process connections and impulse paths that can release gas unless isolated and drained.",
        ],
    )
)

sections.append(
    sn(
        "2.0 Scope / applicability",
        "all zones of the plant",
        "The activity is said to apply in every plant zone, not only one shop.",
        ["K02.where_in_plant", "K26.one_line"],
        [
            "Named zone list and which gas systems run through each zone",
            "Any zones excluded in practice despite the wording",
        ],
        [
            "[inference from K02.where_in_plant, K26.one_line] 'All zones' means instrument workers may face these gas hazards anywhere fuel-gas services exist across the integrated plant.",
        ],
    )
)

sections.append(
    sn(
        "3.0 Personnel at risk",
        "Instrumentation department employees & contract workmen.",
        "Both direct instrumentation staff and contractor workers can be harmed by this activity.",
        ["K47.definition", "K46.definition", "K27.one_line"],
        [
            "Headcounts and which tasks contractors may perform",
            "Training/competency required before gas-instrument work",
            "Contractor induction and supervision rules",
        ],
    )
)

sections.append(
    sn(
        "4.0 Incident history",
        "4.1 | Number of incidents | With injury: | Without injury: | Total:\n4.2 | Nature of injuries | ---------------\n4.3 | Causes | ----------------",
        "The incident fields for counts, injury nature and causes are blank in the extracted document. Blank count boxes should be read as empty (not as the section number '4.2' which is parse noise for Total).",
        ["K35.one_line"],
        [
            "Whether blank means zero incidents or not recorded",
            "Any near misses relevant to gas-instrument work",
        ],
        [
            "[inference from K35.method_extras] Without a filled incident history, past frequency cannot be used to cross-check the 'Un Likely' / 'Very unlikely' ratings.",
        ],
    )
)

sections.append(
    sn(
        "5.0 Hazard identification, Hazard 1",
        "Hazard 1: Exposure to leakage of gases | Injury/ill-health: Gas poisoning, Irritation of eyes, nose, throat",
        "If fuel gas leaks into the breathing zone during the job, people can be poisoned and their eyes, nose and throat irritated—driven mainly by carbon monoxide and other gas constituents.",
        [
            "K14.hazards_to_people",
            "K13.one_line",
            "K13.substance_extras",
            "K09.hazards_to_people",
            "K10.hazards_to_people",
            "K11.hazards_to_people",
            "K12.hazards_to_people",
        ],
        [
            "Which gas services historically leak at instrument taps",
            "Fixed CO monitor coverage at typical job points",
        ],
        [
            "[inference from K13.how_it_works, K14.hazards_to_people] Because CO is odorless, leakage exposure can progress without smell warning; portable monitoring is therefore central to the later controls.",
        ],
    )
)

sections.append(
    sn(
        "5.0 Hazard identification, Hazard 2",
        "Hazard 2: Equipment Handling. | Injury/ill-health: Cuts. Fracture, sprain",
        "Moving or working with instruments and tools can cut people or cause fractures and sprains.",
        ["K15.hazards_to_people", "K03.why_humans_work_on_it"],
        ["Weight of typical assemblies and required lifting aids"],
    )
)

sections.append(
    sn(
        "5.0 Hazard identification, Hazard 3",
        "Hazard 3: Slip & Fall | Injury/ill-health: Sprain, cut injury, fracture",
        "Losing footing at the worksite can cause sprains, cuts or fractures.",
        ["K16.hazards_to_people", "K32.one_line"],
        ["Whether elevated instrument racks are in scope and fall-protection rules"],
    )
)

# Hazard 1 controls individually
h1_controls = [
    (
        "1",
        "Safety aspects including behavior aspects are discussed before start of the job.",
        "Before starting, the team holds a safety discussion covering hazards and expected safe behaviours.",
        ["K28.one_line", "K28.how_it_works"],
        ["Required briefing checklist content and record form"],
    ),
    (
        "2",
        "Clearance /Permission to be taken from competent  authority.",
        "Work must not start until the competent authority gives clearance/permission.",
        ["K29.one_line", "K45.definition"],
        ["Role title of competent authority and permit document ID"],
    ),
    (
        "3",
        "Isolate the transmitter from process line before start of the job.",
        "Close the path from the live process pipe to the transmitter before mechanical work begins.",
        ["K17.how_it_works", "K36.one_line", "K03.how_it_works"],
        ["Root/manifold valve sequence and lock-out practice"],
    ),
    (
        "4",
        "Shutdown / isolation of the impulse lines and draining of impulse lines prior to commencement of job.",
        "Take impulse tubing out of service and drain/vent trapped gas/fluid before opening the system.",
        ["K18.how_it_works", "K07.how_it_works", "K07.usual_safeguards"],
        ["Approved drain/vent destination for fuel-gas impulse lines"],
        [
            "[inference from K07.how_it_works, K18.how_it_works] Draining on gas service can itself create a local CO hazard, so monitoring (control 5) is needed around this step.",
        ],
    ),
    (
        "5",
        "Measuring the concentration of Carbon Monoxide (CO) gas with properly calibrated portablemonitor before and after isolating impulse lines.",
        "Use a calibrated portable CO monitor to check the air before and after impulse-line isolation.",
        ["K19.how_it_works", "K08.how_it_works", "K13.one_line", "K39.definition"],
        ["Monitor model, calibration frequency and alarm set points"],
    ),
    (
        "6",
        "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
        "The accepted CO level is below 50 ppm on an 8-hour time-weighted-average basis, matching the cited legal TWA.",
        ["K20.how_it_works", "K20.operating_conditions", "K37.definition", "K23.standard_extras"],
        [
            "How portable instantaneous readings are judged against the 8-hour TWA wording",
            "Stop-work trigger if reading reaches or exceeds 50 ppm",
        ],
        [
            "[inference from K20.common_confusions, K23.standard_extras] The Second Schedule also lists a 400 ppm 15-minute STEL; the HIRA text only quotes the 50 ppm TWA.",
        ],
    ),
    (
        "7",
        "Limiting the time of exposure to 15 minutes",
        "Even with other controls, time in the exposure situation is capped at 15 minutes.",
        ["K21.how_it_works", "K21.plant_to_confirm"],
        [
            "Whether 15 minutes is independent of the CO reading",
            "Allowed number of entries and rest intervals",
        ],
        [
            "[inference from K21.how_it_works, K23.standard_extras] The legal STEL uses a 15-minute window at up to 400 ppm; this HIRA control uses 15 minutes as an exposure-duration cap—Part B must say how both are applied.",
        ],
    ),
    (
        "8",
        "Usage of all applicable PPEs.",
        "Workers must wear all PPE required for the job and gases present.",
        ["K30.how_it_works", "K33.standard_extras", "K38.definition"],
        ["Exact PPE list including any breathing apparatus / gas mask type"],
    ),
    (
        "9",
        "Following guidelines of MSDS for related gas.",
        "Follow the safety data sheet for whichever fuel gas is in the line being worked.",
        ["K31.how_it_works", "K34.method_extras", "K40.definition"],
        ["Controlled SDS references for COG, BFG, converter gas and mixed gas"],
    ),
]

for num, aw, plain, topics, dns, *rest in h1_controls:
    implies = rest[0] if rest else None
    sections.append(
        sn(
            f"6.0 Existing controls, hazard 1, control {num}",
            aw,
            plain,
            topics,
            dns,
            implies,
        )
    )

sections.append(
    sn(
        "6.0 Existing controls, hazard 2, control 1",
        "Proper tools are to be used (Non-sparking tools or grease applied tools.)",
        "Use proper tools—specifically non-sparking tools or tools with grease applied—when handling equipment, reducing both mechanical injury risk and ignition risk near flammable gas.",
        ["K22.how_it_works", "K15.one_line", "K25.standard_extras"],
        ["Approved non-sparking tool inventory and inspection rules"],
        [
            "[inference from K22.how_it_works, K14.one_line] Although listed under equipment handling, this control also addresses fire/explosion potential from fuel-gas leaks.",
        ],
    )
)

sections.append(
    sn(
        "6.0 Existing controls, hazard 3, control 1",
        "Housekeeping, Caution boards , Training on safe practice, hand rails",
        "Keep the area tidy, post caution boards, train people in safe practice, and provide handrails to prevent slips and falls.",
        ["K32.how_it_works", "K16.usual_safeguards"],
        ["Who owns housekeeping and handrail inspection frequency"],
    )
)

sections.append(
    sn(
        "7.0 Legal / other requirements",
        "The second Schedule of the Factories Act 1948, Carbon Mono Oxide gas 50 ppm TWA.\nSection 36 of factories act 1948 for dangerous fumes and gases.\na). Safety Guidelines for Iron & Steel Industry  (Handling of Fuel Gases : SG-21)\nb). Management & use of PPEs. (SG-18)",
        "The HIRA cites the Factories Act Second Schedule CO 50 ppm TWA, Section 36 on dangerous fumes/gases, Ministry of Steel SG-21 for fuel-gas handling, and SG-18 for PPE management.",
        [
            "K23.standard_extras",
            "K24.standard_extras",
            "K25.standard_extras",
            "K33.standard_extras",
            "K20.operating_conditions",
        ],
        [
            "Plant-controlled copy versions of SG-21, SG-18 and the legal schedules in force",
            "Whether successor OSHWC Code rules have replaced Factories Act citations administratively",
        ],
    )
)

sections.append(
    sn(
        "8.0 Risk assessment",
        "Risk Control Action Plan: For hazards 1 and 2 and 3 :\nThese risks are considered acceptable\nNo further action is necessary other than to ensure that the controls are maintained.\nOH&S Opportunities: Nil.",
        "For all three hazards the document concludes the risks are acceptable if existing controls are kept in place; no extra actions and no OH&S opportunities are listed.",
        ["K35.how_it_works", "K42.definition"],
        [
            "Written acceptance rule that maps ratings to 'acceptable'",
            "Who signed the acceptance decision and when",
        ],
        [
            "[inference from K35.method_extras, K20.one_line] Acceptability is declared relative to the organisation's method and the listed controls; Part A must not re-rate the hazards (R7).",
        ],
    )
)

sections.append(
    sn(
        "9.0 Risk ratings",
        "Hazard 1: likelihood=Un Likely; severity=Slight harm; category=Very Low risk; RAL=RAL - 4\nHazard 2: likelihood=Very unlikely; severity=Moderate harm; category=Very low risk; RAL=RAL - 4\nHazard 3: likelihood=Very unlikely; severity=Slight harm; category=Very low risk; RAL=RAL - 4",
        "As stored: Hazard 1 is Un Likely / Slight harm / Very Low risk / RAL-4; Hazard 2 is Very unlikely / Moderate harm / Very low risk / RAL-4; Hazard 3 is Very unlikely / Slight harm / Very low risk / RAL-4. These ratings are reported unchanged.",
        ["K35.method_extras", "K41.definition", "K14.one_line", "K15.one_line", "K16.one_line"],
        [
            "Definitions of each likelihood and severity label",
            "Matrix showing how Un Likely + Slight harm becomes Very Low / RAL-4",
            "Meaning of RAL - 4 and required actions",
        ],
    )
)

sections.append(
    sn(
        "Overall analysis",
        "(reading-guide synthesis; not a HIRA section)",
        "The HIRA's safety story is: instrument work on CO-bearing fuel gases can poison or irritate people (hazard 1), with secondary handling and slip hazards. Controls combine permission, isolation, impulse-line drain, calibrated CO checks against a 50 ppm TWA-linked limit, a 15-minute exposure cap, PPE, SDS use, non-sparking/greased tools, and slip prevention. Legal anchors are Factories Act Schedule II / Section 36 plus SG-21 and SG-18. All three hazards are rated very low / RAL-4 and called acceptable if controls are maintained. Organisation-specific scales, competent-authority identity, PPE lists, SDS copies and blank incident meaning remain for Part B.",
        [
            "K01.how_it_works",
            "K14.hazards_to_people",
            "K20.operating_conditions",
            "K25.one_line",
            "K35.how_it_works",
        ],
        [
            "End-to-end validated job procedure tying every control to a verifier",
            "Emergency response specific to CO incidents on instrument jobs",
        ],
        [
            "[inference from K13.hazards_to_people, K09.operating_conditions, K11.operating_conditions] Severity labelled 'Slight harm' for hazard 1 is a plant rating judgment; general knowledge of undiluted converter/BF gas CO content shows why atmosphere control and isolation are non-negotiable even when the stored rating is very low.",
            "[inference from K21.how_it_works, K20.how_it_works] The pair of concentration and duration controls needs a plant rule explaining joint use before a reading agent can fully check adequacy.",
        ],
    )
)

cross_checks = [
    {
        "claim": "Hazard 1 controls address gas poisoning and eye/nose/throat irritation from leakage.",
        "check": "Compared hazard 1 injury list with controls 1–9 and topic docs K14/K13/K17–K21/K30/K31.",
        "result": "consistent",
    },
    {
        "claim": "Control 'CO < 50 ppm 8-hour TWA' matches the Factories Act Second Schedule citation.",
        "check": "Compared control 6 text and legal section to K23.standard_extras (50 ppm TWA).",
        "result": "consistent",
    },
    {
        "claim": "15-minute exposure limit is the same thing as the legal 15-minute STEL of 400 ppm CO.",
        "check": "Compared K21 plain text (duration cap) with Second Schedule STEL in K23; HIRA never states 400 ppm.",
        "result": "questionable",
    },
    {
        "claim": "Hazard 2 control (non-sparking/grease tools) addresses cuts/fracture/sprain.",
        "check": "Tool-type control primarily mitigates ignition and 'proper tools'; musculoskeletal link is indirect versus injury list.",
        "result": "questionable",
    },
    {
        "claim": "Hazard 3 controls (housekeeping, caution boards, training, handrails) address slip & fall injuries.",
        "check": "Compared K16 and K32 with hazard 3 injury list.",
        "result": "consistent",
    },
    {
        "claim": "Risk ratings are consistent with 'risks considered acceptable' and RAL-4 for all hazards.",
        "check": "Section 8 acceptance statement vs section 9 categories; organisation matrix for RAL-4 not in Part A.",
        "result": "cannot_tell",
    },
    {
        "claim": "Blank incident history supports 'Un Likely' / 'Very unlikely' likelihood labels.",
        "check": "Section 4 fields blank; no counts to compare with likelihood ratings (K35).",
        "result": "cannot_tell",
    },
    {
        "claim": "SG-21 citation supports impulse-line isolation/drain and portable CO monitoring controls.",
        "check": "K25.standard_extras and SG/21 impulse-line / portable detector clauses vs controls 4–5.",
        "result": "consistent",
    },
]

employee_questions = [
    {
        "id": "Q01",
        "question": "Provide the organisation's likelihood scale, severity scale, risk matrix and the meaning of RAL - 4, including the acceptance rule used in this HIRA.",
        "why_it_matters": "Without these definitions a reading agent cannot explain or check the stored ratings (priority for R7/R6).",
        "fills_part_b_field": "organisation_context.risk_method.matrix",
        "priority": 1,
    },
    {
        "id": "Q02",
        "question": "Who is the 'competent authority' that grants clearance/permission for this job, and what permit/clearance form is used?",
        "why_it_matters": "Control 2 is otherwise an unnamed role; agents cannot verify the permission path.",
        "fills_part_b_field": "organisation_context.job.competent_authority",
        "priority": 1,
    },
    {
        "id": "Q03",
        "question": "What is the step-by-step site procedure for isolating, draining and restoring transmitters/impulse lines on each gas service, including stop-work triggers?",
        "why_it_matters": "Needed to explain how controls 3–5 are actually performed and verified.",
        "fills_part_b_field": "organisation_context.job.steps_in_order",
        "priority": 1,
    },
    {
        "id": "Q04",
        "question": "Does a blank incident-history section mean zero incidents or not recorded, and for what period?",
        "why_it_matters": "Required to interpret section 4 and to avoid misreading parse noise in totals.",
        "fills_part_b_field": "organisation_context.incidents.blank_means",
        "priority": 1,
    },
    {
        "id": "Q05",
        "question": "List the mandatory PPE (including respirator/gas-mask type if any) for this activity and the controlled reference to SG-18.",
        "why_it_matters": "Control 8 says 'all applicable PPEs' without listing them.",
        "fills_part_b_field": "organisation_context.controls",
        "priority": 2,
    },
    {
        "id": "Q06",
        "question": "Provide controlled SDS references and actual compositions for coke oven gas, blast furnace gas, converter gas and mixed gas used on site.",
        "why_it_matters": "Control 9 and substance hazards need plant-specific SDS/composition.",
        "fills_part_b_field": "organisation_context.substances_on_site",
        "priority": 2,
    },
    {
        "id": "Q07",
        "question": "How should workers apply the 'CO < 50 ppm 8-hour TWA' rule together with the '15 minutes exposure' limit using portable monitor readings?",
        "why_it_matters": "Resolves the questionable relationship between TWA, STEL and the administrative time cap.",
        "fills_part_b_field": "organisation_context.job.stop_work_triggers",
        "priority": 1,
    },
    {
        "id": "Q08",
        "question": "Confirm whether this issue (20-01-2024) is the live version, who approved it, and the review interval.",
        "why_it_matters": "Identity/currency of the HIRA is required before relying on it operationally.",
        "fills_part_b_field": "organisation_context.identity.is_current_version",
        "priority": 2,
    },
    {
        "id": "Q09",
        "question": "Name the zones/units where this HIRA applies and which of the four gas systems are present in each.",
        "why_it_matters": "'All zones of the plant' needs a concrete zone inventory for briefing and checks.",
        "fills_part_b_field": "organisation_context.site.zones",
        "priority": 2,
    },
    {
        "id": "Q10",
        "question": "Provide the plant-controlled copies (version and file location) of SG-21, SG-18 and the Factories Act schedules cited.",
        "why_it_matters": "Legal/other requirements must be tied to the texts the organisation actually follows.",
        "fills_part_b_field": "organisation_context.legal_copies",
        "priority": 2,
    },
    {
        "id": "Q11",
        "question": "What emergency arrangements and contacts apply for CO poisoning or gas leak during this instrument work?",
        "why_it_matters": "HIRA does not describe rescue/first aid/evacuation for hazard 1.",
        "fills_part_b_field": "organisation_context.emergency.arrangements",
        "priority": 2,
    },
    {
        "id": "Q12",
        "question": "What training is required for instrumentation employees and contract workmen before this job?",
        "why_it_matters": "Personnel-at-risk section does not state competency requirements.",
        "fills_part_b_field": "organisation_context.people.training_required",
        "priority": 3,
    },
]

part2 = {
    "hira_ref": "QSHE-H-C&I-G-01",
    "sections": sections,
    "cross_checks": cross_checks,
    "employee_questions": employee_questions,
}
dump(OUT / "partA_part2.yaml", part2)
print("Wrote partA_part2.yaml sections", len(sections))

# ---- partB ----
missing = "missing"

def miss_level():
    return {"name": missing, "definition": missing}


def miss_procedure():
    return {"proc_id": missing, "title": missing, "acronym_expansions": [missing], "file_ref": missing}


def miss_zone():
    return {
        "zone_name": missing,
        "units_inside": [missing],
        "gas_systems_present": [missing],
        "access_rules": missing,
    }


def miss_substance():
    return {
        "topic_id": missing,
        "local_name": missing,
        "actual_composition": missing,
        "msds_ref": missing,
        "where_found": [missing],
    }


def miss_control():
    return {
        "control_id": missing,
        "hazard_ref": missing,
        "text": missing,
        "type": missing,
        "owner": missing,
        "how_verified": missing,
        "frequency": missing,
        "equipment_or_ppe": [missing],
        "parameters": [
            {
                "value": missing,
                "unit": missing,
                "basis": missing,
                "source": {"url": missing, "publisher": missing, "date_read": missing},
            }
        ],
    }


def miss_copy():
    return {"instrument": missing, "version": missing, "clause_text_or_file": missing}


organisation_context = {
    "identity": {
        "doc_ref": missing,  # hint: HIRA header ref
        "title": missing,  # hint: HIRA header title
        "department": missing,  # hint: HIRA header department
        "issue_date": missing,  # hint: HIRA header issue_date
        "current_revision": missing,
        "is_current_version": missing,
        "approver": missing,
        "review_interval": missing,
        "linked_procedures": [miss_procedure()],
    },
    "site": {
        "zones": [miss_zone()],  # hint: HIRA 2.0 scope all zones
        "layout_refs": [missing],
        "equipment_tags": [missing],
    },
    "job": {
        "steps_in_order": [missing],  # hint: HIRA 1.0 + 6.0 controls sequence
        "permit_process": missing,  # hint: HIRA 6.0 control 2 clearance
        "competent_authority": missing,  # hint: HIRA 6.0 control 2
        "team_and_duration": missing,  # hint: HIRA 6.0 control 7 fifteen minutes
        "stop_work_triggers": [missing],  # hint: HIRA 6.0 controls 6–7 CO limits
    },
    "people": {
        "roles_at_risk": [missing],  # hint: HIRA 3.0
        "training_required": [missing],  # hint: HIRA 6.0 hazard 3 training
        "contractor_rules": missing,  # hint: HIRA 3.0 contract workmen
    },
    "substances_on_site": [miss_substance()],  # hint: HIRA 1.0 gases + CO
    "controls": [miss_control()],  # hint: HIRA 6.0 existing controls
    "risk_method": {
        "likelihood_scale": [miss_level()],  # hint: HIRA 9.0 likelihood labels
        "severity_scale": [miss_level()],  # hint: HIRA 9.0 severity labels
        "matrix": missing,  # hint: HIRA 9.0 categories
        "category_definitions": [miss_level()],  # hint: HIRA 9.0 Very Low risk
        "RAL_meaning": missing,  # hint: HIRA 9.0 RAL - 4
        "acceptance_rule": missing,  # hint: HIRA 8.0 acceptable / no further action
        "procedure_ref": missing,
        "rated_by_and_date": missing,
    },
    "incidents": {
        "summary": missing,  # hint: HIRA 4.0 blank counts
        "blank_means": missing,  # hint: HIRA 4.0 blank fields
        "causes_and_actions": [missing],
        "near_misses": [missing],
    },
    "emergency": {
        "arrangements": missing,
        "contacts": [missing],
    },
    "legal_copies": [miss_copy()],  # hint: HIRA 7.0 Factories Act / SG-21 / SG-18
}

# Re-dump with comments via manual write for hints
mindmap = """```mermaid
mindmap
  root((QSHE-H-C&I-G-01))
    Header
      identity.doc_ref
      identity.title
      identity.department
      identity.issue_date
    Activity_1_0
      job.steps_in_order
      substances_on_site
      site.equipment_tags
    Scope_2_0
      site.zones
    People_3_0
      people.roles_at_risk
      people.contractor_rules
    Incidents_4_0
      incidents.summary
      incidents.blank_means
    Hazards_5_0
      controls
      emergency.arrangements
    Controls_6_0
      job.permit_process
      job.competent_authority
      job.stop_work_triggers
      people.training_required
    Legal_7_0
      legal_copies
    Risk_8_9
      risk_method
```"""

rows = [
    {"hira_locus": "header.ref", "part_b_path": "organisation_context.identity.doc_ref", "note": "Document reference"},
    {"hira_locus": "header.title", "part_b_path": "organisation_context.identity.title", "note": "Full title"},
    {"hira_locus": "header.department", "part_b_path": "organisation_context.identity.department", "note": "Owning department"},
    {"hira_locus": "header.issue_date", "part_b_path": "organisation_context.identity.issue_date", "note": "Issue date on face"},
    {"hira_locus": "1.0 Activity", "part_b_path": "organisation_context.job.steps_in_order", "note": "Needs site procedure expansion"},
    {"hira_locus": "1.0 gases named", "part_b_path": "organisation_context.substances_on_site", "note": "COG/BFG/converter/mixed + CO"},
    {"hira_locus": "2.0 Scope", "part_b_path": "organisation_context.site.zones", "note": "all zones → concrete zone list"},
    {"hira_locus": "3.0 Personnel", "part_b_path": "organisation_context.people.roles_at_risk", "note": "employees & contract workmen"},
    {"hira_locus": "4.0 Incidents", "part_b_path": "organisation_context.incidents.blank_means", "note": "blank fields interpretation"},
    {"hira_locus": "5.0 Hazards 1-3", "part_b_path": "organisation_context.controls", "note": "hazard_ref linkage"},
    {"hira_locus": "6.0 control 2", "part_b_path": "organisation_context.job.competent_authority", "note": "permission grantor"},
    {"hira_locus": "6.0 control 2", "part_b_path": "organisation_context.job.permit_process", "note": "clearance process"},
    {"hira_locus": "6.0 controls 6-7", "part_b_path": "organisation_context.job.stop_work_triggers", "note": "CO and time limits"},
    {"hira_locus": "6.0 control 8 / SG-18", "part_b_path": "organisation_context.controls", "note": "PPE details in site_control"},
    {"hira_locus": "7.0 Legal", "part_b_path": "organisation_context.legal_copies", "note": "controlled copies of cited instruments"},
    {"hira_locus": "8.0 acceptance", "part_b_path": "organisation_context.risk_method.acceptance_rule", "note": "acceptable / maintain controls"},
    {"hira_locus": "9.0 ratings", "part_b_path": "organisation_context.risk_method", "note": "scales, matrix, RAL meaning"},
]

fields_not_informed = [
    "organisation_context.identity.current_revision",
    "organisation_context.identity.is_current_version",
    "organisation_context.identity.approver",
    "organisation_context.identity.review_interval",
    "organisation_context.identity.linked_procedures",
    "organisation_context.site.layout_refs",
    "organisation_context.site.equipment_tags",
    "organisation_context.job.team_and_duration",
    "organisation_context.people.training_required",
    "organisation_context.people.contractor_rules",
    "organisation_context.risk_method.likelihood_scale",
    "organisation_context.risk_method.severity_scale",
    "organisation_context.risk_method.matrix",
    "organisation_context.risk_method.category_definitions",
    "organisation_context.risk_method.RAL_meaning",
    "organisation_context.risk_method.procedure_ref",
    "organisation_context.risk_method.rated_by_and_date",
    "organisation_context.incidents.causes_and_actions",
    "organisation_context.incidents.near_misses",
    "organisation_context.emergency.arrangements",
    "organisation_context.emergency.contacts",
]

# Write partB with YAML comments for hints using a text template for identity leaves
partb_path = OUT / "partB.yaml"

# Use yaml dump then prepend comment note at top; also inject comments by custom emitter.
# Simpler: dump structure, then post-process file to add hint comments near keys.

partb = {
    "organisation_context": organisation_context,
    "hira_to_partB_map": {
        "mindmap": mindmap,
        "rows": rows,
        "fields_not_informed_by_hira": fields_not_informed,
    },
}
dump(partb_path, partb)

# Post-process hints into organisation_context section
text = partb_path.read_text(encoding="utf-8")
hint_replacements = [
    ("doc_ref: missing", "doc_ref: missing  # hint: HIRA header.ref"),
    ("title: missing", "title: missing  # hint: HIRA header.title"),
    ("department: missing", "department: missing  # hint: HIRA header.department"),
    ("issue_date: missing", "issue_date: missing  # hint: HIRA header.issue_date"),
    ("current_revision: missing", "current_revision: missing  # hint: HIRA revision block (blank in extract)"),
    ("is_current_version: missing", "is_current_version: missing  # hint: not stated in HIRA"),
    ("approver: missing", "approver: missing  # hint: not stated in HIRA"),
    ("review_interval: missing", "review_interval: missing  # hint: not stated in HIRA"),
    ("permit_process: missing", "permit_process: missing  # hint: HIRA 6.0 control 2 Clearance/Permission"),
    ("competent_authority: missing", "competent_authority: missing  # hint: HIRA 6.0 control 2 competent authority"),
    ("team_and_duration: missing", "team_and_duration: missing  # hint: HIRA 6.0 control 7 fifteen minutes"),
    ("contractor_rules: missing", "contractor_rules: missing  # hint: HIRA 3.0 contract workmen"),
    ("matrix: missing", "matrix: missing  # hint: HIRA 9.0 risk categories / RAL"),
    ("RAL_meaning: missing", "RAL_meaning: missing  # hint: HIRA 9.0 RAL - 4"),
    ("acceptance_rule: missing", "acceptance_rule: missing  # hint: HIRA 8.0 risks considered acceptable"),
    ("procedure_ref: missing", "procedure_ref: missing  # hint: risk method procedure not cited"),
    ("rated_by_and_date: missing", "rated_by_and_date: missing  # hint: not stated in HIRA"),
    ("summary: missing", "summary: missing  # hint: HIRA 4.0 blank incident counts"),
    ("blank_means: missing", "blank_means: missing  # hint: HIRA 4.0 blank fields (not parse '4.2')"),
    ("arrangements: missing", "arrangements: missing  # hint: not stated in HIRA"),
]
for old, new in hint_replacements:
    text = text.replace(old, new, 1)

# Additional list field hints
text = text.replace(
    "zones:\n",
    "zones:  # hint: HIRA 2.0 all zones of the plant\n",
    1,
)
text = text.replace(
    "steps_in_order:\n",
    "steps_in_order:  # hint: HIRA 1.0 activity + 6.0 control sequence\n",
    1,
)
text = text.replace(
    "stop_work_triggers:\n",
    "stop_work_triggers:  # hint: HIRA 6.0 controls 6–7 CO 50 ppm / 15 minutes\n",
    1,
)
text = text.replace(
    "roles_at_risk:\n",
    "roles_at_risk:  # hint: HIRA 3.0 Instrumentation employees & contract workmen\n",
    1,
)
text = text.replace(
    "training_required:\n",
    "training_required:  # hint: HIRA 6.0 hazard 3 Training on safe practice\n",
    1,
)
text = text.replace(
    "substances_on_site:\n",
    "substances_on_site:  # hint: HIRA 1.0 COG/BFG/converter/mixed gas + CO\n",
    1,
)
text = text.replace(
    "controls:\n",
    "controls:  # hint: HIRA 6.0 Existing controls\n",
    1,
)
text = text.replace(
    "likelihood_scale:\n",
    "likelihood_scale:  # hint: HIRA 9.0 Un Likely / Very unlikely\n",
    1,
)
text = text.replace(
    "severity_scale:\n",
    "severity_scale:  # hint: HIRA 9.0 Slight harm / Moderate harm\n",
    1,
)
text = text.replace(
    "category_definitions:\n",
    "category_definitions:  # hint: HIRA 9.0 Very Low risk\n",
    1,
)
text = text.replace(
    "legal_copies:\n",
    "legal_copies:  # hint: HIRA 7.0 Factories Act / SG-21 / SG-18\n",
    1,
)

partb_path.write_text(text, encoding="utf-8")
print("Wrote partB.yaml")
