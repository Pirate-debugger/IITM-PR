"""Pre-arrival ER readiness brief and safe Good-Samaritan bystander first-aid card."""

from __future__ import annotations

from datetime import datetime, timezone

from core.models import (
    ChecklistItem,
    ERBrief,
    FirstAidCard,
    IncidentReportRequest,
    MatchResult,
    TriageResult,
)


def build_first_aid_card(report: IncidentReportRequest, triage: TriageResult) -> FirstAidCard:
    """Build conservative, non-clinical bystander first-aid steps tailored to crash flags."""
    steps: list[str] = [
        "Call 108 (ambulance) or 112 (emergency) first if not already connected.",
        "Keep yourself safe: move clear of moving traffic and turn on hazard lights before approaching.",
        "Share the nearest landmark or map coordinates with the dispatcher while waiting for responders.",
    ]
    do_not_do: list[str] = [
        "Do not give food, water, or medicine to an injured, drowsy, or unconscious person.",
        "Do not crowd the victim or block space needed by an approaching ambulance.",
    ]

    if report.head_or_spine_risk or report.unconscious_count > 0:
        steps.append(
            "Do not move the victim or force-remove a helmet if head or neck injury is possible, unless there is immediate fire or traffic danger."
        )
        do_not_do.append(
            "Do not twist or lift the victim's head or neck while checking responsiveness."
        )

    if report.severe_bleeding:
        steps.append(
            "Press firmly on heavy bleeding with a clean cloth or bandage if safe to do so."
        )

    if report.entrapment:
        steps.append(
            "Tell 108 / 112 that someone is trapped so rescue cutting tools are sent; stay clear of sharp metal and fuel leaks."
        )
        do_not_do.append(
            "Do not pull trapped limbs free or cut vehicle wiring."
        )

    if report.weather in {"rain", "fog"} or report.lighting == "night":
        steps.append(
            "Warn oncoming vehicles well ahead using hazard lights, reflective gear, or a phone light from the roadside."
        )
    if report.weather == "rain":
        steps.append(
            "Shelter the victim from rain with a dry cloth or jacket to reduce chilling while waiting for 108."
        )

    headline = {
        "CRITICAL": "While waiting for help — urgent emergency steps",
        "URGENT": "While waiting for help — keep the scene safe",
        "MODERATE": "While waiting for help — monitor and arrange assessment",
    }[triage.severity_level]

    return FirstAidCard(
        headline=headline,
        emergency_numbers=["108", "112"],
        steps=steps,
        do_not_do=do_not_do,
        disclaimer="General guidance only — not medical advice. Clinicians and responders make final decisions.",
    )


def build_er_brief(
    incident_id: str,
    report: IncidentReportRequest,
    triage: TriageResult,
    match: MatchResult,
    created_at_iso: str | None = None,
) -> ERBrief:
    """Create a structured ER pre-arrival readiness brief and printable handoff summary."""
    rec = match.recommended
    ts = created_at_iso or datetime.now(timezone.utc).isoformat()
    checklist: list[ChecklistItem] = []

    if triage.severity_level == "CRITICAL":
        checklist.append(
            ChecklistItem(
                id="trauma_bay",
                label=f"Stage {min(report.victim_count, 3)} resuscitation/trauma bay(s) with airway & suction ready",
                priority="STAT",
            )
        )
        checklist.append(
            ChecklistItem(
                id="icu_hold",
                label=f"Hold 1 trauma ICU bed on standby (sim free: {rec.icu_beds_free})",
                priority="STAT",
            )
        )
    elif triage.severity_level == "URGENT":
        checklist.append(
            ChecklistItem(
                id="er_bay_prep",
                label=f"Prepare {min(report.victim_count, 2)} acute ER bay(s) with vitals monitor & IV line kit",
                priority="HIGH",
            )
        )
    else:
        checklist.append(
            ChecklistItem(
                id="minor_bay",
                label="Assign fast-track minor injury bay (keeps L1 ICU free for critical cases)",
                priority="STANDARD",
            )
        )

    if "blood_bank" in triage.required_capabilities:
        checklist.append(
            ChecklistItem(
                id="blood_bank",
                label="Alert blood bank: prepare O-negative emergency trauma pack & cross-match tray",
                priority="STAT",
            )
        )

    if "ct_scan" in triage.required_capabilities:
        checklist.append(
            ChecklistItem(
                id="ct_scanner",
                label="Clear & stage CT scanner bay for rapid head/cervical spine trauma imaging",
                priority="STAT" if triage.severity_level == "CRITICAL" else "HIGH",
            )
        )

    if "neuro" in triage.required_capabilities:
        checklist.append(
            ChecklistItem(
                id="page_neuro",
                label="Page on-call neurosurgery / neuro-trauma physician pre-arrival",
                priority="STAT",
            )
        )

    if "ortho" in triage.required_capabilities:
        checklist.append(
            ChecklistItem(
                id="page_ortho",
                label="Alert orthopedic team for limb/pelvic stabilization & splinting tray",
                priority="HIGH" if triage.severity_level != "MODERATE" else "STANDARD",
            )
        )

    if report.victim_count >= 2:
        checklist.append(
            ChecklistItem(
                id="multi_victim",
                label=f"Activate multi-casualty triage nurse assignment ({report.victim_count} victims reported)",
                priority="HIGH",
            )
        )

    if report.entrapment:
        checklist.append(
            ChecklistItem(
                id="crush_protocol",
                label="Stage crush/extrication injury protocol & analgesia tray",
                priority="HIGH",
            )
        )

    if report.weather in {"rain", "fog"}:
        checklist.append(
            ChecklistItem(
                id="warming_kit",
                label="Prepare warming blankets / dry linens (adverse weather hypothermia risk)",
                priority="STANDARD",
            )
        )

    if report.head_or_spine_risk or report.unconscious_count > 0:
        checklist.append(
            ChecklistItem(
                id="spine_board",
                label="Keep cervical collar & spine-immobilization transfer board at ambulance bay",
                priority="HIGH",
            )
        )

    hazards: list[str] = []
    if report.lighting == "night":
        hazards.append("Night / low visibility")
    if report.weather != "clear":
        hazards.append(f"Weather: {report.weather}")
    if report.road_type == "rural":
        hazards.append("Rural weak-signal stretch")
    if report.entrapment:
        hazards.append("Entrapment / extrication")
    if report.severe_bleeding:
        hazards.append("Severe active bleeding")
    if report.head_or_spine_risk:
        hazards.append("Head / spine risk")

    hazard_line = ", ".join(hazards) if hazards else "None flagged"
    skip_line = (
        f"Skipped closer facility: {match.skipped_closer_alert.skipped_hospital_name} "
        f"(+{max(0.0, match.skipped_closer_alert.extra_travel_min):.1f} min sim; avoided gap: "
        f"{', '.join(match.skipped_closer_alert.missing_capabilities) or 'readiness/balance'})"
        if match.skipped_closer_alert
        else "Closest appropriate facility selected"
    )

    handoff_lines = [
        "=== READYBAY — PRE-ARRIVAL TRAUMA CARE [DEMO DATA] ===",
        f"Incident ID : {incident_id}",
        f"Generated   : {ts}",
        f"Receiving   : {rec.name} ({rec.tier})",
        f"Severity    : {triage.severity_level} (Score {triage.severity_score}/100)",
        f"Sim ETA     : {rec.estimated_simulated_min:.1f} min ({rec.road_distance_km:.2f} km sim road dist)",
        f"Victims     : {report.victim_count} total | {report.unconscious_count} unconscious",
        f"Crash Type  : {report.crash_type} | Road: {report.road_type} | Speed: {report.estimated_speed_band}",
        f"Gear Worn   : {report.protective_gear_worn} | Lighting: {report.lighting} | Weather: {report.weather}",
        f"Coords      : {report.lat:.4f}, {report.lon:.4f} ({report.location_note or 'Corridor pin'})",
        f"Hazards     : {hazard_line}",
        f"Routing Note: {skip_line}",
        "Required    : " + ", ".join(triage.required_capabilities),
        "Prep Tasks  :",
    ]
    for item in checklist:
        handoff_lines.append(f"  [ ] ({item.priority}) {item.label}")
    handoff_lines.append("NOTE: Synthetic PoC data — not verified live hospital or patient telemetry.")

    return ERBrief(
        incident_id=incident_id,
        generated_at_iso=ts,
        target_hospital_id=rec.hospital_id,
        target_hospital_name=rec.name,
        target_tier=rec.tier,
        severity_level=triage.severity_level,
        severity_score=triage.severity_score,
        estimated_simulated_min=rec.estimated_simulated_min,
        victim_count=report.victim_count,
        unconscious_count=report.unconscious_count,
        hazards=hazards,
        required_capabilities=list(triage.required_capabilities),
        checklist=checklist,
        handoff_text="\n".join(handoff_lines),
        first_aid_card=build_first_aid_card(report, triage),
        data_status="SIMULATED_DEMO_DATA",
    )
