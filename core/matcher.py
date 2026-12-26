"""Trauma-capable hospital weighted scoring matcher with closer-clinic skip comparison."""

from __future__ import annotations

import math

from core.models import (
    Hospital,
    HospitalMatchScore,
    IncidentReportRequest,
    MatchResult,
    SkippedCloserAlert,
    TriageResult,
)

EARTH_RADIUS_KM = 6371.0

_ROAD_FACTORS = {
    "highway": 1.30,
    "urban": 1.35,
    "rural": 1.45,
}

_BASE_SPEED_KMH = {
    "highway": 52.0,
    "urban": 28.0,
    "rural": 30.0,
}

_LIGHTING_SPEED_MULT = {
    "day": 1.00,
    "night": 0.85,
}

_WEATHER_SPEED_MULT = {
    "clear": 1.00,
    "rain": 0.78,
    "fog": 0.70,
}

_SEVERITY_WEIGHTS = {
    "CRITICAL": {"cap": 50.0, "ready": 25.0, "eta": 25.0},
    "URGENT": {"cap": 40.0, "ready": 25.0, "eta": 35.0},
    "MODERATE": {"cap": 25.0, "ready": 25.0, "eta": 50.0},
}

_CAP_LABELS = {
    "icu": "ICU beds",
    "blood_bank": "blood bank",
    "ct_scan": "CT scan",
    "neuro": "neurosurgery",
    "ortho": "orthopedics",
    "er_bay": "ER bay",
    "general_trauma": "general trauma",
}

_DISPATCH_MOBILIZATION_MIN = 2.0
_ETA_NORMALIZATION_MIN = 45.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two decimal-degree coordinates in kilometers."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_KM * c


def estimate_simulated_eta(
    straight_line_km: float,
    road_type: str,
    lighting: str,
    weather: str,
) -> tuple[float, float, float, float]:
    """Return (road_distance_km, effective_speed_kmh, road_factor, estimated_simulated_min)."""
    road_factor = _ROAD_FACTORS[road_type]
    road_km = straight_line_km * road_factor
    eff_speed = (
        _BASE_SPEED_KMH[road_type]
        * _LIGHTING_SPEED_MULT[lighting]
        * _WEATHER_SPEED_MULT[weather]
    )
    eff_speed = max(14.0, eff_speed)
    eta_min = (road_km / eff_speed) * 60.0 + _DISPATCH_MOBILIZATION_MIN
    return road_km, eff_speed, road_factor, eta_min


def _hospital_capabilities(hospital: Hospital, victim_count: int) -> set[str]:
    caps: set[str] = set(hospital.specialists)
    needed_bays = min(max(victim_count, 1), 3)
    if hospital.er_bays_free >= needed_bays:
        caps.add("er_bay")
    if hospital.icu_beds_free > 0:
        caps.add("icu")
    if hospital.blood_bank_ready:
        caps.add("blood_bank")
    if hospital.has_ct_scan:
        caps.add("ct_scan")
    return caps


def match_hospitals(
    report: IncidentReportRequest,
    triage: TriageResult,
    hospitals: list[Hospital],
) -> MatchResult:
    """Rank corridor facilities by weighted capability, readiness, and simulated ETA."""
    if not hospitals:
        raise ValueError("Hospital registry cannot be empty")

    weights = _SEVERITY_WEIGHTS[triage.severity_level]
    req_caps = triage.required_capabilities
    scored: list[HospitalMatchScore] = []

    for hospital in hospitals:
        straight_km = haversine_km(report.lat, report.lon, hospital.lat, hospital.lon)
        road_km, eff_speed, road_factor, eta_min = estimate_simulated_eta(
            straight_km,
            report.road_type,
            report.lighting,
            report.weather,
        )

        available_caps = _hospital_capabilities(hospital, report.victim_count)
        matched = [c for c in req_caps if c in available_caps]
        missing = [c for c in req_caps if c not in available_caps]

        cap_ratio = (len(matched) / len(req_caps)) if req_caps else 1.0
        capability_score = cap_ratio * weights["cap"]

        # Readiness (0..1 before weighting): ICU headroom, ER bays, blood/CT, intake prep speed.
        icu_factor = min(hospital.icu_beds_free / 4.0, 1.0)
        needed_bays = max(report.victim_count, 1)
        bay_factor = min(hospital.er_bays_free / max(needed_bays, 3), 1.0)
        aux_factor = (0.5 if hospital.blood_bank_ready else 0.0) + (
            0.5 if hospital.has_ct_scan else 0.0
        )
        prep_factor = max(0.0, min(1.0, (12.0 - hospital.avg_intake_prep_min) / 8.0))
        readiness_ratio = (
            0.30 * icu_factor + 0.30 * bay_factor + 0.25 * aux_factor + 0.15 * prep_factor
        )
        readiness_score = readiness_ratio * weights["ready"]

        # ETA score decreases linearly over 0..45 simulated minutes.
        eta_ratio = max(0.0, 1.0 - (eta_min / _ETA_NORMALIZATION_MIN))
        eta_score = eta_ratio * weights["eta"]
        eta_penalty = weights["eta"] - eta_score

        # Hard clinical mismatch penalties protect critical patients from under-equipped clinics.
        mismatch_penalty = 0.0
        if triage.severity_level == "CRITICAL":
            if "icu" in missing:
                mismatch_penalty += 35.0
            if "neuro" in missing:
                mismatch_penalty += 18.0
            if "blood_bank" in missing:
                mismatch_penalty += 18.0
            if "ct_scan" in missing:
                mismatch_penalty += 10.0
            if "er_bay" in missing:
                mismatch_penalty += 15.0
            if "ortho" in missing:
                mismatch_penalty += 8.0
        elif triage.severity_level == "URGENT":
            for cap in missing:
                if cap in {"icu", "blood_bank"}:
                    mismatch_penalty += 15.0
                else:
                    mismatch_penalty += 8.0

        # Preserve Level-1 Trauma ICU beds during minor/moderate incidents.
        conservation_adjustment = 0.0
        if triage.severity_level == "MODERATE" and hospital.tier == "TRAUMA_L1":
            conservation_adjustment = -14.0

        raw_total = (
            capability_score + readiness_score + eta_score - mismatch_penalty + conservation_adjustment
        )
        total_score = round(min(100.0, max(0.0, raw_total)), 1)

        if triage.severity_level == "CRITICAL" and any(
            c in missing for c in ("icu", "neuro", "blood_bank", "ct_scan")
        ):
            diversion_risk = "HIGH"
        elif missing:
            diversion_risk = "MODERATE"
        else:
            diversion_risk = "LOW"

        scored.append(
            HospitalMatchScore(
                hospital_id=hospital.id,
                name=hospital.name,
                tier=hospital.tier,
                zone=hospital.zone,
                lat=hospital.lat,
                lon=hospital.lon,
                straight_line_km=round(straight_km, 2),
                road_distance_km=round(road_km, 2),
                estimated_simulated_min=round(eta_min, 1),
                eta_speed_kmh_sim=round(eff_speed, 1),
                road_factor=road_factor,
                icu_beds_free=hospital.icu_beds_free,
                er_bays_free=hospital.er_bays_free,
                blood_bank_ready=hospital.blood_bank_ready,
                has_ct_scan=hospital.has_ct_scan,
                specialists=list(hospital.specialists),
                ambulance_staging_count=hospital.ambulance_staging_count,
                avg_intake_prep_min=hospital.avg_intake_prep_min,
                capability_score=round(capability_score, 1),
                readiness_score=round(readiness_score, 1),
                eta_score=round(eta_score, 1),
                eta_penalty=round(eta_penalty, 1),
                mismatch_penalty=round(mismatch_penalty, 1),
                conservation_adjustment=round(conservation_adjustment, 1),
                total_score=total_score,
                matched_capabilities=matched,
                missing_capabilities=missing,
                estimated_diversion_risk=diversion_risk,
                is_simulated=hospital.is_simulated,
            )
        )

    ranked = sorted(
        scored,
        key=lambda h: (-h.total_score, len(h.missing_capabilities), h.estimated_simulated_min),
    )
    nearest = min(scored, key=lambda h: (h.straight_line_km, h.estimated_simulated_min))
    recommended = ranked[0]

    skipped_alert: SkippedCloserAlert | None = None
    if recommended.hospital_id != nearest.hospital_id:
        extra_min = round(recommended.estimated_simulated_min - nearest.estimated_simulated_min, 1)
        extra_km = round(recommended.road_distance_km - nearest.road_distance_km, 2)
        if nearest.missing_capabilities:
            miss_str = ", ".join(_CAP_LABELS.get(c, c.replace("_", " ")) for c in nearest.missing_capabilities)
            note = (
                f"Avoids missing {miss_str} at closer {nearest.name} "
                f"({nearest.estimated_simulated_min:.1f} min simulated drive) by routing to "
                f"{recommended.name} (+{max(0.0, extra_min):.1f} min simulated drive). "
                "Direct matching helps avoid an inter-facility referral delay in this model."
            )
        else:
            note = (
                f"Selected {recommended.name} over closer {nearest.name} "
                f"(+{max(0.0, extra_min):.1f} min simulated drive) for stronger simulated bed "
                "readiness and trauma-center ICU balance."
            )
        skipped_alert = SkippedCloserAlert(
            skipped_hospital_id=nearest.hospital_id,
            skipped_hospital_name=nearest.name,
            skipped_tier=nearest.tier,
            skipped_distance_km=nearest.road_distance_km,
            skipped_eta_min=nearest.estimated_simulated_min,
            recommended_hospital_id=recommended.hospital_id,
            recommended_hospital_name=recommended.name,
            recommended_tier=recommended.tier,
            recommended_distance_km=recommended.road_distance_km,
            recommended_eta_min=recommended.estimated_simulated_min,
            extra_travel_min=extra_min,
            extra_distance_km=extra_km,
            missing_capabilities=list(nearest.missing_capabilities),
            avoided_diversion_note=note,
        )

    eta_note = (
        "Simulated ETA only (Haversine x road factor 1.30–1.45, adjusted for road type, "
        "lighting, weather + 2.0 min dispatch buffer). Not live traffic or GPS navigation."
    )

    return MatchResult(
        recommended=recommended,
        nearest_by_distance=nearest,
        ranked_hospitals=ranked,
        skipped_closer_alert=skipped_alert,
        eta_methodology_note=eta_note,
    )
