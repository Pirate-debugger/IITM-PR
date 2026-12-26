"""Unit and API smoke tests for ReadyBay PoC (pytest)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app, store
from core import DATA_STATUS
from core.er_brief import build_er_brief
from core.matcher import estimate_simulated_eta, haversine_km, match_hospitals
from core.models import Hospital, IncidentReportRequest
from core.sms_codec import MAX_SMS_LENGTH, decode_sms, encode_sms
from core.triage import evaluate_triage
from scripts.benchmark_sim import run_benchmark

ROOT = Path(__file__).resolve().parent.parent
HOSPITALS = [
    Hospital(**h) for h in json.loads((ROOT / "data" / "hospitals.json").read_text(encoding="utf-8"))
]
PRESETS = json.loads((ROOT / "data" / "presets.json").read_text(encoding="utf-8"))
PRESET_BY_ID = {p["id"]: IncidentReportRequest(**p["payload"]) for p in PRESETS}


@pytest.fixture(autouse=True)
def reset_store():
    store.reset(persist=False)
    yield
    store.reset(persist=False)


# ---------------------------------------------------------------------------
# 1. Dataset & Preset Sanity Tests
# ---------------------------------------------------------------------------
def test_corridor_dataset_has_nine_simulated_facilities():
    assert len(HOSPITALS) == 9
    tiers = [h.tier for h in HOSPITALS]
    assert tiers.count("TRAUMA_L1") == 3
    assert tiers.count("DISTRICT") == 2
    assert tiers.count("BASIC_CLINIC") == 4
    assert all(h.is_simulated for h in HOSPITALS)
    assert len(PRESETS) == 4


# ---------------------------------------------------------------------------
# 2. Triage Engine Tests
# ---------------------------------------------------------------------------
def test_preset_triage_levels_and_warnings():
    t1 = evaluate_triage(PRESET_BY_ID["preset_tw_day"])
    assert t1.severity_level == "CRITICAL"
    assert t1.severity_score >= 65
    assert {"icu", "blood_bank", "ct_scan", "neuro", "ortho"}.issubset(t1.required_capabilities)
    assert t1.condition_warnings == []

    t2 = evaluate_triage(PRESET_BY_ID["preset_rural_night_rain"])
    assert t2.severity_level == "CRITICAL"
    assert any("night" in w.lower() for w in t2.condition_warnings)
    assert any("rain" in w.lower() for w in t2.condition_warnings)
    assert any("rural" in w.lower() for w in t2.condition_warnings)

    t3 = evaluate_triage(PRESET_BY_ID["preset_highway_multi"])
    assert t3.severity_level == "CRITICAL"
    assert t3.is_multi_casualty is True
    assert "blood_bank" in t3.required_capabilities

    t4 = evaluate_triage(PRESET_BY_ID["preset_minor_skid"])
    assert t4.severity_level == "MODERATE"
    assert t4.severity_score < 35
    assert "icu" not in t4.required_capabilities


def test_urgent_triage_band():
    req = IncidentReportRequest(
        lat=20.28,
        lon=85.81,
        crash_type="two_wheeler",
        road_type="urban",
        lighting="day",
        weather="clear",
        victim_count=1,
        unconscious_count=0,
        severe_bleeding=False,
        entrapment=False,
        head_or_spine_risk=True,
        estimated_speed_band="medium",
        protective_gear_worn="no",
    )
    triage = evaluate_triage(req)
    assert triage.severity_level == "URGENT"
    assert 35 <= triage.severity_score <= 64
    assert "ct_scan" in triage.required_capabilities


def test_unconscious_cannot_exceed_victims():
    with pytest.raises(ValueError):
        IncidentReportRequest(
            lat=20.25,
            lon=85.75,
            crash_type="two_wheeler",
            road_type="highway",
            lighting="day",
            weather="clear",
            victim_count=1,
            unconscious_count=2,
        )


# ---------------------------------------------------------------------------
# 3. Matcher & ETA Tests
# ---------------------------------------------------------------------------
def test_haversine_and_weather_eta_penalties():
    dist = haversine_km(20.2420, 85.7455, 20.2968, 85.8189)
    assert 8.0 < dist < 12.0

    _, sp_day, _, eta_day = estimate_simulated_eta(10.0, "highway", "day", "clear")
    _, sp_nr, _, eta_nr = estimate_simulated_eta(10.0, "highway", "night", "rain")
    assert sp_nr < sp_day
    assert eta_nr > eta_day


def test_presets_skip_under_equipped_clinics_and_protect_icu_for_minor():
    # Presets 1, 2, 3 must skip closer BASIC_CLINIC and match a TRAUMA_L1 hub.
    for pid in ("preset_tw_day", "preset_rural_night_rain", "preset_highway_multi"):
        rep = PRESET_BY_ID[pid]
        tri = evaluate_triage(rep)
        res = match_hospitals(rep, tri, HOSPITALS)
        assert res.nearest_by_distance.tier == "BASIC_CLINIC"
        assert res.recommended.tier == "TRAUMA_L1"
        assert res.skipped_closer_alert is not None
        assert res.skipped_closer_alert.skipped_hospital_id == res.nearest_by_distance.hospital_id
        assert len(res.recommended.missing_capabilities) == 0

    # Preset 4 (minor urban skid) should choose DISTRICT (H04) and NOT overload L1 ICU.
    rep4 = PRESET_BY_ID["preset_minor_skid"]
    tri4 = evaluate_triage(rep4)
    res4 = match_hospitals(rep4, tri4, HOSPITALS)
    assert res4.recommended.tier == "DISTRICT"
    assert res4.recommended.hospital_id == "H04"


# ---------------------------------------------------------------------------
# 4. Offline 2G SMS Codec Tests
# ---------------------------------------------------------------------------
def test_sms_round_trip_all_presets_under_160_ascii():
    for pid, rep in PRESET_BY_ID.items():
        tri = evaluate_triage(rep)
        pkt = encode_sms(rep, tri.severity_level)
        assert pkt.fits_single_sms is True
        assert pkt.length <= MAX_SMS_LENGTH
        pkt.encoded.encode("ascii")

        decoded = decode_sms(pkt.encoded)
        assert decoded["verified_checksum"] is True
        assert decoded["sms_severity_hint"] == tri.severity_level
        rt = decoded["report"]
        assert rt.lat == round(rep.lat, 4)
        assert rt.lon == round(rep.lon, 4)
        assert rt.crash_type == rep.crash_type
        assert rt.road_type == rep.road_type
        assert rt.lighting == rep.lighting
        assert rt.weather == rep.weather
        assert rt.victim_count == rep.victim_count
        assert rt.unconscious_count == rep.unconscious_count
        assert rt.severe_bleeding == rep.severe_bleeding
        assert rt.entrapment == rep.entrapment
        assert rt.head_or_spine_risk == rep.head_or_spine_risk


def test_sms_worst_case_bounds_still_under_160():
    rep = IncidentReportRequest(
        lat=-89.9999,
        lon=-179.9999,
        crash_type="commercial",
        road_type="rural",
        lighting="night",
        weather="fog",
        victim_count=99,
        unconscious_count=99,
        severe_bleeding=True,
        entrapment=True,
        head_or_spine_risk=True,
        estimated_speed_band="high",
        protective_gear_worn="unknown",
    )
    pkt = encode_sms(rep, "CRITICAL")
    assert len(pkt.encoded) <= 160
    assert decode_sms(pkt.encoded)["report"].victim_count == 99


def test_sms_rejects_corrupted_checksum_and_malformed_strings():
    pkt = encode_sms(PRESET_BY_ID["preset_tw_day"], "CRITICAL")
    parts = pkt.encoded.split("|")
    parts[-1] = "00" if parts[-1] != "00" else "FF"
    with pytest.raises(ValueError, match="Checksum mismatch"):
        decode_sms("|".join(parts))

    with pytest.raises(ValueError, match="14 pipe-delimited"):
        decode_sms("RB1|bad|payload")

    with pytest.raises(ValueError, match="Unsupported SMS protocol"):
        decode_sms("XX9|20.2,85.7|C|V1|U0|B0|E0|H0|TW|HW|DC|SL|GY|00")

    with pytest.raises(ValueError, match="Unsupported SMS protocol"):
        decode_sms("OL1|20.2,85.7|C|V1|U0|B0|E0|H0|TW|HW|DC|SL|GY|00")

    with pytest.raises(ValueError, match="ASCII"):
        decode_sms("RB1|20.2,85.7|C|X\u2603")


# ---------------------------------------------------------------------------
# 5. ER Brief & First-Aid Card Tests
# ---------------------------------------------------------------------------
def test_er_brief_tailors_checklist_and_disclaimer():
    rep = PRESET_BY_ID["preset_rural_night_rain"]
    tri = evaluate_triage(rep)
    mat = match_hospitals(rep, tri, HOSPITALS)
    brief = build_er_brief("RB-TEST-01", rep, tri, mat)
    ids = {c.id for c in brief.checklist}
    assert {"trauma_bay", "icu_hold", "blood_bank", "ct_scanner", "page_neuro", "warming_kit", "crush_protocol"}.issubset(ids)
    assert any("108" in n for n in brief.first_aid_card.emergency_numbers)
    assert "not medical advice" in brief.first_aid_card.disclaimer.lower()
    assert brief.data_status == DATA_STATUS


# ---------------------------------------------------------------------------
# 6. Synthetic Benchmark Determinism Tests
# ---------------------------------------------------------------------------
def test_benchmark_is_deterministic_and_labeled_simulated():
    b1 = run_benchmark(n_scenarios=100, seed=42, hospitals=HOSPITALS)
    b2 = run_benchmark(n_scenarios=100, seed=42, hospitals=HOSPITALS)
    assert b1 == b2
    assert b1["seed"] == 42
    assert b1["data_status"] == DATA_STATUS
    assert b1["n_scenarios"] == 100
    assert b1["readybay"]["critical_capability_match_rate_pct"] >= b1["nearest_baseline"]["critical_capability_match_rate_pct"]


# ---------------------------------------------------------------------------
# 7. FastAPI End-to-End API Smoke Tests
# ---------------------------------------------------------------------------
def test_full_api_workflow():
    client = TestClient(app)

    # Index HTML + static assets
    home = client.get("/")
    assert home.status_code == 200
    assert "ReadyBay" in home.text
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200

    # Health, Presets, Hospitals
    h = client.get("/api/health").json()
    assert h["status"] == "ok"
    assert h["service"] == "readybay"
    assert h["app"] == "ReadyBay"
    assert h["data_status"] == DATA_STATUS
    assert len(client.get("/api/presets").json()["presets"]) == 4
    assert len(client.get("/api/hospitals").json()["hospitals"]) == 9

    # Report incident (Preset 2: Rural Night Rain)
    r = client.post("/api/incidents/report", json=PRESETS[1]["payload"])
    assert r.status_code == 200
    body = r.json()
    assert body["data_status"] == DATA_STATUS
    inc = body["incident"]
    inc_id = inc["incident_id"]
    assert inc_id.startswith("RB-")
    assert inc["status"] == "TRIAGED"
    assert inc["triage"]["severity_level"] == "CRITICAL"
    assert inc["sms"]["protocol"] == "RB1"
    assert inc["sms"]["encoded"].startswith("RB1|")
    assert inc["sms"]["fits_single_sms"] is True
    assert inc["match"]["skipped_closer_alert"] is not None

    # SMS decode endpoint (valid + invalid)
    sms_res = client.post("/api/sms/decode", json={"payload": inc["sms"]["encoded"]})
    assert sms_res.status_code == 200
    assert sms_res.json()["incident"]["ingest_channel"] == "SMS_2G_GATEWAY"

    bad_sms = client.post("/api/sms/decode", json={"payload": "RB1|corrupted"})
    assert bad_sms.status_code == 400

    # Dispatch incident
    d = client.post(f"/api/incidents/{inc_id}/dispatch", json={"dispatcher_note": "Unit moving"})
    assert d.status_code == 200
    assert d.json()["incident"]["status"] == "DISPATCHED"
    assert d.json()["incident"]["dispatch"]["ambulance_id"].startswith("AMB-NH16-")

    # Acknowledge incident
    first_two = [c["id"] for c in inc["er_brief"]["checklist"][:2]]
    a = client.post(
        f"/api/incidents/{inc_id}/ack",
        json={"completed_item_ids": first_two, "acknowledged_by": "Nurse Test", "notes": "Bay ready"},
    )
    assert a.status_code == 200
    assert a.json()["incident"]["status"] == "ER_READY"
    assert a.json()["incident"]["ack"]["completed_count"] == 2

    # List & 404 checks
    assert client.get("/api/incidents").json()["count"] == 2
    assert client.post("/api/incidents/DOES-NOT-EXIST/dispatch").status_code == 404

    # Benchmark endpoint
    bench = client.get("/api/benchmark")
    assert bench.status_code == 200
    assert bench.json()["data_status"] == DATA_STATUS

    # Reset Demo
    rst = client.post("/api/reset")
    assert rst.status_code == 200
    assert rst.json()["incident_count"] == 0
    assert client.get("/api/incidents").json()["count"] == 0
