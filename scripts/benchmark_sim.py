"""Synthetic 100-scenario simulation comparing Nearest-Hospital vs. ReadyBay matching.

Uses fixed seed 42 for full judge reproducibility. All inputs, hospital capacities,
and transfer-overhead delays are illustrative synthetic assumptions — NO real patient
outcomes or mortality claims are made.
"""

from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import DATA_STATUS
from core.matcher import estimate_simulated_eta, haversine_km, match_hospitals
from core.models import Hospital, IncidentReportRequest
from core.triage import evaluate_triage

# Illustrative secondary-referral handover + stabilization + re-dispatch assumption (minutes).
ILLUSTRATIVE_REFERRAL_OVERHEAD_MIN = 25.0

# Representative NH-16 Bhubaneswar-Cuttack-Khordha anchor points for synthetic crashes.
_CORRIDOR_ANCHORS = [
    ("Tamando NH-16", 20.2420, 85.7455, "highway"),
    ("Mendhasal Rural Feeder", 20.2625, 85.6790, "rural"),
    ("Hanspal-Pahala NH-16", 20.3210, 85.8535, "highway"),
    ("Khandagiri Urban Stretch", 20.2568, 85.7905, "urban"),
    ("Phulnakhara Junction", 20.3650, 85.8590, "highway"),
    ("Khordha Town Bypass", 20.1905, 85.6290, "urban"),
    ("Jatni Feeder Road", 20.1950, 85.7020, "rural"),
    ("Cuttack South Approach", 20.4310, 85.8750, "highway"),
]


def load_hospitals(path: Path | None = None) -> list[Hospital]:
    hospitals_path = path or (ROOT_DIR / "data" / "hospitals.json")
    raw = json.loads(hospitals_path.read_text(encoding="utf-8"))
    return [Hospital(**item) for item in raw]


def _generate_scenario(rng: random.Random, index: int) -> IncidentReportRequest:
    anchor_name, base_lat, base_lon, road_type = rng.choice(_CORRIDOR_ANCHORS)
    lat = round(base_lat + rng.uniform(-0.018, 0.018), 4)
    lon = round(base_lon + rng.uniform(-0.018, 0.018), 4)

    crash_type = rng.choices(
        ["two_wheeler", "four_wheeler", "pedestrian", "commercial"],
        weights=[0.50, 0.25, 0.15, 0.10],
        k=1,
    )[0]
    lighting = rng.choices(["day", "night"], weights=[0.60, 0.40], k=1)[0]
    weather = rng.choices(["clear", "rain", "fog"], weights=[0.65, 0.25, 0.10], k=1)[0]

    # Sample balanced severity profiles (critical, urgent, moderate).
    archetype = rng.choices(["severe", "moderate_high", "minor"], weights=[0.48, 0.28, 0.24], k=1)[0]
    if archetype == "severe":
        victims = rng.choices([1, 2, 3, 4], weights=[0.40, 0.30, 0.15, 0.15], k=1)[0]
        unconscious = rng.randint(1, min(2, victims)) if rng.random() < 0.78 else 0
        bleeding = rng.random() < 0.80
        entrapment = rng.random() < 0.30
        head_spine = rng.random() < 0.85
        speed = rng.choices(["high", "medium"], weights=[0.70, 0.30], k=1)[0]
        gear = rng.choices(["no", "unknown", "yes"], weights=[0.40, 0.45, 0.15], k=1)[0]
    elif archetype == "moderate_high":
        victims = rng.choices([1, 2], weights=[0.70, 0.30], k=1)[0]
        unconscious = 0
        bleeding = rng.random() < 0.25
        entrapment = False
        head_spine = rng.random() < 0.45
        speed = rng.choices(["medium", "high", "low"], weights=[0.65, 0.20, 0.15], k=1)[0]
        gear = rng.choices(["yes", "unknown", "no"], weights=[0.40, 0.35, 0.25], k=1)[0]
    else:
        victims = 1
        unconscious = 0
        bleeding = False
        entrapment = False
        head_spine = False
        speed = "low"
        gear = "yes"
        if crash_type in {"pedestrian", "commercial"}:
            crash_type = "four_wheeler"

    return IncidentReportRequest(
        lat=lat,
        lon=lon,
        crash_type=crash_type,
        road_type=road_type,
        lighting=lighting,
        weather=weather,
        victim_count=victims,
        unconscious_count=unconscious,
        severe_bleeding=bleeding,
        entrapment=entrapment,
        head_or_spine_risk=head_spine,
        estimated_speed_band=speed,
        protective_gear_worn=gear,
        location_note=f"Synthetic scenario #{index + 1} near {anchor_name}",
    )


def _onward_transfer_min(
    from_hosp: Hospital,
    capable_candidates: list[Hospital],
    road_type: str,
    lighting: str,
    weather: str,
) -> float:
    """Illustrative transfer time from under-equipped facility to nearest fully capable hub."""
    if not capable_candidates:
        return ILLUSTRATIVE_REFERRAL_OVERHEAD_MIN
    best = min(
        capable_candidates,
        key=lambda h: haversine_km(from_hosp.lat, from_hosp.lon, h.lat, h.lon),
    )
    if best.id == from_hosp.id:
        return 0.0
    dist_km = haversine_km(from_hosp.lat, from_hosp.lon, best.lat, best.lon)
    _, _, _, eta_min = estimate_simulated_eta(dist_km, road_type, lighting, weather)
    return ILLUSTRATIVE_REFERRAL_OVERHEAD_MIN + eta_min


def run_benchmark(
    n_scenarios: int = 100,
    seed: int = 42,
    hospitals: list[Hospital] | None = None,
) -> dict:
    """Run deterministic Nearest-Hospital vs. ReadyBay simulation."""
    rng = random.Random(seed)
    facility_list = hospitals if hospitals is not None else load_hospitals()
    by_id = {h.id: h for h in facility_list}

    nearest_match_ok = 0
    tl_match_ok = 0
    nearest_crit_total = 0
    nearest_crit_ok = 0
    tl_crit_ok = 0
    nearest_referrals = 0
    tl_referrals = 0
    moderate_total = 0
    nearest_mod_l1 = 0
    tl_mod_l1 = 0
    skipped_closer_count = 0

    nearest_initial_etas: list[float] = []
    tl_initial_etas: list[float] = []
    nearest_effective_etas: list[float] = []
    tl_effective_etas: list[float] = []

    tier_counts = {"CRITICAL": 0, "URGENT": 0, "MODERATE": 0}
    env_counts = {"night": 0, "rain_or_fog": 0, "rural": 0}

    for i in range(n_scenarios):
        report = _generate_scenario(rng, i)
        triage = evaluate_triage(report)
        match = match_hospitals(report, triage, facility_list)

        tier_counts[triage.severity_level] += 1
        if report.lighting == "night":
            env_counts["night"] += 1
        if report.weather in {"rain", "fog"}:
            env_counts["rain_or_fog"] += 1
        if report.road_type == "rural":
            env_counts["rural"] += 1

        nearest = match.nearest_by_distance
        rec = match.recommended
        if match.skipped_closer_alert is not None:
            skipped_closer_count += 1

        capable_hospitals = [
            by_id[s.hospital_id] for s in match.ranked_hospitals if len(s.missing_capabilities) == 0
        ]

        nearest_ok = len(nearest.missing_capabilities) == 0
        tl_ok = len(rec.missing_capabilities) == 0
        if nearest_ok:
            nearest_match_ok += 1
        else:
            nearest_referrals += 1
        if tl_ok:
            tl_match_ok += 1
        else:
            tl_referrals += 1

        if triage.severity_level == "CRITICAL":
            nearest_crit_total += 1
            if nearest_ok:
                nearest_crit_ok += 1
            if tl_ok:
                tl_crit_ok += 1

        if triage.severity_level == "MODERATE":
            moderate_total += 1
            if nearest.tier == "TRAUMA_L1":
                nearest_mod_l1 += 1
            if rec.tier == "TRAUMA_L1":
                tl_mod_l1 += 1

        nearest_initial_etas.append(nearest.estimated_simulated_min)
        tl_initial_etas.append(rec.estimated_simulated_min)

        nearest_eff = nearest.estimated_simulated_min + (
            0.0
            if nearest_ok
            else _onward_transfer_min(
                by_id[nearest.hospital_id],
                capable_hospitals,
                report.road_type,
                report.lighting,
                report.weather,
            )
        )
        tl_eff = rec.estimated_simulated_min + (
            0.0
            if tl_ok
            else _onward_transfer_min(
                by_id[rec.hospital_id],
                capable_hospitals,
                report.road_type,
                report.lighting,
                report.weather,
            )
        )
        nearest_effective_etas.append(nearest_eff)
        tl_effective_etas.append(tl_eff)

    def _pct(num: int, denom: int) -> float:
        return round((num / denom) * 100.0, 1) if denom else 0.0

    nearest_mean_init = round(statistics.mean(nearest_initial_etas), 1)
    tl_mean_init = round(statistics.mean(tl_initial_etas), 1)
    nearest_mean_eff = round(statistics.mean(nearest_effective_etas), 1)
    tl_mean_eff = round(statistics.mean(tl_effective_etas), 1)

    return {
        "data_status": DATA_STATUS,
        "seed": seed,
        "n_scenarios": n_scenarios,
        "severity_distribution": tier_counts,
        "challenging_conditions": env_counts,
        "skipped_closer_count": skipped_closer_count,
        "skipped_closer_pct": _pct(skipped_closer_count, n_scenarios),
        "assumptions": {
            "referral_overhead_min_sim": ILLUSTRATIVE_REFERRAL_OVERHEAD_MIN,
            "note": (
                "Synthetic PoC simulation only. Effective definitive-care time adds an "
                f"illustrative {ILLUSTRATIVE_REFERRAL_OVERHEAD_MIN:.0f}-min handover/re-dispatch "
                "overhead plus onward simulated drive whenever the initial facility lacks a "
                "required capability. Does NOT claim real-world mortality reductions."
            ),
        },
        "nearest_baseline": {
            "label": "Nearest Hospital (Distance Only)",
            "capability_match_rate_pct": _pct(nearest_match_ok, n_scenarios),
            "critical_capability_match_rate_pct": _pct(nearest_crit_ok, nearest_crit_total),
            "secondary_referral_rate_pct": _pct(nearest_referrals, n_scenarios),
            "moderate_l1_overload_rate_pct": _pct(nearest_mod_l1, moderate_total),
            "mean_initial_drive_min_sim": nearest_mean_init,
            "mean_effective_definitive_care_min_sim": nearest_mean_eff,
        },
        "readybay": {
            "label": "ReadyBay (Capability-Weighted)",
            "capability_match_rate_pct": _pct(tl_match_ok, n_scenarios),
            "critical_capability_match_rate_pct": _pct(tl_crit_ok, nearest_crit_total),
            "secondary_referral_rate_pct": _pct(tl_referrals, n_scenarios),
            "moderate_l1_overload_rate_pct": _pct(tl_mod_l1, moderate_total),
            "mean_initial_drive_min_sim": tl_mean_init,
            "mean_effective_definitive_care_min_sim": tl_mean_eff,
        },
        "deltas": {
            "capability_match_gain_pct_pts": round(
                _pct(tl_match_ok, n_scenarios) - _pct(nearest_match_ok, n_scenarios), 1
            ),
            "secondary_referrals_avoided": nearest_referrals - tl_referrals,
            "extra_initial_drive_min_sim": round(tl_mean_init - nearest_mean_init, 1),
            "net_effective_time_saved_min_sim": round(nearest_mean_eff - tl_mean_eff, 1),
        },
    }


if __name__ == "__main__":
    result = run_benchmark()
    print(json.dumps(result, indent=2))
