"""Deterministic, explainable severity triage-support engine for ReadyBay (PoC rules)."""

from __future__ import annotations

from core.models import IncidentReportRequest, SeverityLevel, TriageResult

# Explainable additive rule weights (unvalidated PoC heuristic — not a clinical protocol).
_CRASH_TYPE_WEIGHTS = {
    "pedestrian": (12, "Vulnerable road user (pedestrian impact)"),
    "two_wheeler": (10, "Vulnerable road user (two-wheeler crash)"),
    "commercial": (8, "Heavy/commercial vehicle involvement"),
    "four_wheeler": (4, "Four-wheeler occupant crash"),
}

_SPEED_WEIGHTS = {
    "high": (15, "High estimated impact speed band"),
    "medium": (7, "Medium estimated impact speed band"),
    "low": (0, None),
}

_GEAR_PENALTIES = {
    "two_wheeler": {
        "no": (8, "No helmet / protective gear reported"),
        "unknown": (4, "Helmet / protective gear status unknown"),
        "yes": (0, None),
    },
    "four_wheeler": {
        "no": (6, "No seatbelt / restraint reported"),
        "unknown": (2, "Seatbelt / restraint status unknown"),
        "yes": (0, None),
    },
    "commercial": {
        "no": (4, "Restraint not worn reported"),
        "unknown": (2, "Restraint status unknown"),
        "yes": (0, None),
    },
    "pedestrian": {
        "no": (0, None),
        "unknown": (0, None),
        "yes": (0, None),
    },
}


def evaluate_triage(report: IncidentReportRequest) -> TriageResult:
    """Compute transparent 0–100 severity score, required capabilities, and honest warnings."""
    score = 0
    reasons: list[str] = []

    if report.unconscious_count > 0:
        pts = 25
        score += pts
        reasons.append(f"+{pts}: Unconscious victim reported ({report.unconscious_count})")
        if report.unconscious_count >= 2:
            extra = 5
            score += extra
            reasons.append(f"+{extra}: Multiple unconscious victims ({report.unconscious_count})")

    if report.severe_bleeding:
        pts = 20
        score += pts
        reasons.append(f"+{pts}: Severe active bleeding reported")

    if report.entrapment:
        pts = 18
        score += pts
        reasons.append(f"+{pts}: Victim entrapment / extrication required")

    if report.head_or_spine_risk:
        pts = 15
        score += pts
        reasons.append(f"+{pts}: Suspected head or spinal trauma risk")

    ct_pts, ct_label = _CRASH_TYPE_WEIGHTS[report.crash_type]
    score += ct_pts
    reasons.append(f"+{ct_pts}: {ct_label}")

    sp_pts, sp_label = _SPEED_WEIGHTS[report.estimated_speed_band]
    if sp_pts > 0 and sp_label:
        score += sp_pts
        reasons.append(f"+{sp_pts}: {sp_label}")

    g_pts, g_label = _GEAR_PENALTIES[report.crash_type][report.protective_gear_worn]
    if g_pts > 0 and g_label:
        score += g_pts
        reasons.append(f"+{g_pts}: {g_label}")

    is_multi_casualty = report.victim_count >= 4
    if report.victim_count >= 4:
        pts = 12
        score += pts
        reasons.append(f"+{pts}: Multi-occupant / mass-casualty load ({report.victim_count} victims)")
    elif report.victim_count >= 2:
        pts = 6
        score += pts
        reasons.append(f"+{pts}: Multiple victims reported ({report.victim_count} victims)")

    if report.road_type == "highway" and report.estimated_speed_band == "high":
        pts = 5
        score += pts
        reasons.append(f"+{pts}: Compound high-speed National Highway energy")

    if report.lighting == "night":
        pts = 3
        score += pts
        reasons.append(f"+{pts}: Nighttime low-visibility scene factor")

    if report.weather in {"rain", "fog"}:
        pts = 3
        score += pts
        reasons.append(f"+{pts}: Adverse weather ({report.weather}) exposure risk")

    raw_score = score
    final_score = min(100, max(0, score))
    if raw_score > 100:
        reasons.append(f"Capped at 100 (raw additive score: {raw_score})")

    if final_score >= 65:
        severity_level: SeverityLevel = "CRITICAL"
    elif final_score >= 35:
        severity_level = "URGENT"
    else:
        severity_level = "MODERATE"

    required: list[str] = ["er_bay", "general_trauma"]

    if severity_level == "CRITICAL":
        required.append("icu")
        if report.severe_bleeding or report.victim_count >= 3 or report.entrapment:
            required.append("blood_bank")
        if report.head_or_spine_risk or report.unconscious_count > 0:
            required.extend(["ct_scan", "neuro"])
        if (
            report.crash_type in {"two_wheeler", "pedestrian", "commercial"}
            or report.estimated_speed_band == "high"
        ):
            required.append("ortho")
    elif severity_level == "URGENT":
        if report.unconscious_count > 0 or report.entrapment:
            required.append("icu")
        if report.severe_bleeding:
            required.append("blood_bank")
        if report.head_or_spine_risk:
            required.append("ct_scan")
        if (
            report.crash_type in {"two_wheeler", "pedestrian"}
            or report.estimated_speed_band != "low"
        ):
            required.append("ortho")
    else:
        if report.crash_type in {"two_wheeler", "pedestrian"}:
            required.append("ortho")

    # Preserve order while deduplicating
    required_capabilities = list(dict.fromkeys(required))

    condition_warnings: list[str] = []
    if report.lighting == "night":
        condition_warnings.append(
            "Night lighting: reduced visibility increases secondary-crash risk and slows "
            "simulated ambulance travel (15% lower speed assumption). ETA is not live traffic."
        )
    if report.weather == "rain":
        condition_warnings.append(
            "Rain: wet roads slow simulated travel (22% lower speed assumption), weaken GPS/cell "
            "signal, and increase hypothermia risk for injured victims."
        )
    if report.weather == "fog":
        condition_warnings.append(
            "Fog: poor sightlines slow simulated travel (30% lower speed assumption) and raise "
            "secondary pile-up risk."
        )
    if report.road_type == "rural":
        condition_warnings.append(
            "Rural road: mobile signal may drop and GPS can drift on feeder stretches. "
            "Use the SMS backup code if internet fails."
        )

    return TriageResult(
        severity_level=severity_level,
        severity_score=final_score,
        required_capabilities=required_capabilities,
        reasons=reasons,
        condition_warnings=condition_warnings,
        is_multi_casualty=is_multi_casualty,
    )
