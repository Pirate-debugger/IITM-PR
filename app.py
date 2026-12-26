"""ReadyBay API — offline-first pre-arrival trauma triage-support and ER readiness PoC."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core import APP_NAME, APP_SLUG, APP_TAGLINE, APP_VERSION, DATA_STATUS
from core.er_brief import build_er_brief
from core.matcher import match_hospitals
from core.models import (
    AckInfo,
    AckRequest,
    DispatchInfo,
    DispatchRequest,
    Hospital,
    IncidentRecord,
    IncidentReportRequest,
    IngestChannel,
    SmsDecodeRequest,
)
from core.sms_codec import decode_sms, encode_sms
from core.triage import evaluate_triage
from scripts.benchmark_sim import run_benchmark

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
HOSPITALS_FILE = DATA_DIR / "hospitals.json"
PRESETS_FILE = DATA_DIR / "presets.json"
SNAPSHOT_FILE = DATA_DIR / "runtime_state.json"


class RuntimeStore:
    """In-memory runtime store seeded from JSON files, with optional snapshot write."""

    def __init__(self) -> None:
        self._base_hospitals: list[Hospital] = [
            Hospital(**item) for item in json.loads(HOSPITALS_FILE.read_text(encoding="utf-8"))
        ]
        self.presets: list[dict[str, Any]] = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
        self.hospitals: list[Hospital] = []
        self.incidents: dict[str, IncidentRecord] = {}
        self._ambulance_seq = 1
        self._benchmark_cache: dict[str, Any] | None = None
        self.reset(persist=False)

    def reset(self, persist: bool = True) -> None:
        """Restore simulated hospital capacities and clear active incident queue."""
        self.hospitals = [h.model_copy(deep=True) for h in self._base_hospitals]
        self.incidents = {}
        self._ambulance_seq = 1
        self._benchmark_cache = None
        if persist:
            self._persist_snapshot()

    def _persist_snapshot(self) -> None:
        """Best-effort snapshot write so the demo stays runnable even on read-only disks."""
        try:
            payload = {
                "data_status": DATA_STATUS,
                "saved_at_iso": datetime.now(timezone.utc).isoformat(),
                "incident_count": len(self.incidents),
                "incidents": [inc.model_dump() for inc in self.incidents.values()],
                "hospitals": [h.model_dump() for h in self.hospitals],
            }
            SNAPSHOT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass

    def get_hospital(self, hospital_id: str) -> Hospital | None:
        for h in self.hospitals:
            if h.id == hospital_id:
                return h
        return None

    def create_incident(
        self,
        report: IncidentReportRequest,
        ingest_channel: IngestChannel = "WEB_FORM",
    ) -> IncidentRecord:
        now_iso = datetime.now(timezone.utc).isoformat()
        incident_id = f"RB-{datetime.now(timezone.utc).strftime('%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
        triage = evaluate_triage(report)
        match = match_hospitals(report, triage, self.hospitals)
        sms = encode_sms(report, triage.severity_level)
        er_brief = build_er_brief(incident_id, report, triage, match, created_at_iso=now_iso)

        record = IncidentRecord(
            incident_id=incident_id,
            created_at_iso=now_iso,
            status="TRIAGED",
            ingest_channel=ingest_channel,
            report=report,
            triage=triage,
            match=match,
            sms=sms,
            er_brief=er_brief,
            data_status=DATA_STATUS,
        )
        self.incidents[incident_id] = record
        self._persist_snapshot()
        return record

    def dispatch_incident(self, incident_id: str, req: DispatchRequest) -> IncidentRecord:
        record = self.incidents.get(incident_id)
        if not record:
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found")

        target_id = req.hospital_id or record.match.recommended.hospital_id
        hospital = self.get_hospital(target_id)
        if not hospital:
            raise HTTPException(status_code=404, detail=f"Hospital '{target_id}' not found")

        if record.status == "TRIAGED":
            amb_id = f"AMB-NH16-{self._ambulance_seq:02d}"
            self._ambulance_seq += 1
            reserved_parts: list[str] = []
            if hospital.er_bays_free > 0:
                hospital.er_bays_free -= 1
                reserved_parts.append("1 ER bay held")
            if record.triage.severity_level == "CRITICAL" and hospital.icu_beds_free > 0:
                hospital.icu_beds_free -= 1
                reserved_parts.append("1 ICU bed held")
            if hospital.ambulance_staging_count > 0:
                hospital.ambulance_staging_count -= 1
                reserved_parts.append("staged unit assigned")
            bed_note = (
                ", ".join(reserved_parts) + " (simulated)"
                if reserved_parts
                else "No free staged unit/bay to decrement — standby alert sent (simulated)"
            )
        else:
            amb_id = record.dispatch.ambulance_id if record.dispatch else f"AMB-NH16-{self._ambulance_seq:02d}"
            bed_note = (
                record.dispatch.bed_reserved_note
                if record.dispatch
                else "Updated dispatch target (simulated)"
            )

        # If dispatcher chose a different hospital than top-ranked, rebuild brief target header.
        if record.er_brief.target_hospital_id != hospital.id:
            target_score = next(
                (h for h in record.match.ranked_hospitals if h.hospital_id == hospital.id),
                record.match.recommended,
            )
            record.er_brief.target_hospital_id = hospital.id
            record.er_brief.target_hospital_name = hospital.name
            record.er_brief.target_tier = hospital.tier
            record.er_brief.estimated_simulated_min = target_score.estimated_simulated_min

        record.dispatch = DispatchInfo(
            ambulance_id=amb_id,
            dispatched_at_iso=datetime.now(timezone.utc).isoformat(),
            hospital_id=hospital.id,
            hospital_name=hospital.name,
            bed_reserved_note=bed_note,
            dispatcher_note=req.dispatcher_note.strip(),
        )
        record.status = "DISPATCHED"
        self._persist_snapshot()
        return record

    def ack_incident(self, incident_id: str, req: AckRequest) -> IncidentRecord:
        record = self.incidents.get(incident_id)
        if not record:
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found")

        done_ids = set(req.completed_item_ids)
        completed_count = 0
        for item in record.er_brief.checklist:
            item.completed = item.id in done_ids
            if item.completed:
                completed_count += 1

        record.ack = AckInfo(
            acknowledged_at_iso=datetime.now(timezone.utc).isoformat(),
            acknowledged_by=req.acknowledged_by.strip() or "On-Duty ER Charge Nurse (Sim)",
            notes=req.notes.strip(),
            completed_count=completed_count,
            total_items=len(record.er_brief.checklist),
        )
        record.status = "ER_READY"
        self._persist_snapshot()
        return record

    def get_benchmark(self) -> dict[str, Any]:
        if self._benchmark_cache is None:
            self._benchmark_cache = run_benchmark(
                n_scenarios=100,
                seed=42,
                hospitals=[h.model_copy(deep=True) for h in self._base_hospitals],
            )
        return self._benchmark_cache


store = RuntimeStore()

app = FastAPI(
    title="ReadyBay API",
    version=APP_VERSION,
    description=(
        "Non-diagnostic pre-arrival trauma care triage-support, hospital capability matching, "
        "RB1 2G SMS backup codec, and ER readiness PoC for the Road Safety Innovation Challenge "
        "and Hackathon 2027. All facility telemetry, ETAs, and benchmarks are SIMULATED_DEMO_DATA."
    ),
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend static/index.html not found")
    return FileResponse(str(index_path))


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": APP_SLUG,
        "app": APP_NAME,
        "tagline": APP_TAGLINE,
        "version": APP_VERSION,
        "theme": "Emergency Care that Saves Crash Victims",
        "corridor": "NH-16 Bhubaneswar-Cuttack-Khordha (Odisha)",
        "data_status": DATA_STATUS,
        "hospital_count": len(store.hospitals),
        "incident_count": len(store.incidents),
    }


@app.get("/api/presets")
def get_presets() -> dict[str, Any]:
    return {
        "data_status": DATA_STATUS,
        "presets": store.presets,
    }


@app.get("/api/hospitals")
def get_hospitals() -> dict[str, Any]:
    return {
        "data_status": DATA_STATUS,
        "count": len(store.hospitals),
        "hospitals": [h.model_dump() for h in store.hospitals],
    }


@app.post("/api/incidents/report")
def report_incident(payload: IncidentReportRequest) -> dict[str, Any]:
    record = store.create_incident(payload, ingest_channel="WEB_FORM")
    return {
        "data_status": DATA_STATUS,
        "incident": record.model_dump(),
    }


@app.post("/api/sms/decode")
def sms_decode(req: SmsDecodeRequest) -> dict[str, Any]:
    try:
        decoded = decode_sms(req.payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    report: IncidentReportRequest = decoded["report"]
    if req.create_incident:
        record = store.create_incident(report, ingest_channel="SMS_2G_GATEWAY")
        return {
            "data_status": DATA_STATUS,
            "sms_meta": {
                "protocol": decoded["protocol"],
                "checksum": decoded["checksum"],
                "verified_checksum": decoded["verified_checksum"],
                "sms_severity_hint": decoded["sms_severity_hint"],
                "raw_length": decoded["raw_length"],
            },
            "incident": record.model_dump(),
        }

    triage = evaluate_triage(report)
    match = match_hospitals(report, triage, store.hospitals)
    return {
        "data_status": DATA_STATUS,
        "sms_meta": {
            "protocol": decoded["protocol"],
            "checksum": decoded["checksum"],
            "verified_checksum": decoded["verified_checksum"],
            "sms_severity_hint": decoded["sms_severity_hint"],
            "raw_length": decoded["raw_length"],
        },
        "report": report.model_dump(),
        "triage": triage.model_dump(),
        "match": match.model_dump(),
    }


@app.post("/api/incidents/{incident_id}/dispatch")
def dispatch(incident_id: str, req: DispatchRequest | None = None) -> dict[str, Any]:
    record = store.dispatch_incident(incident_id, req or DispatchRequest())
    return {
        "data_status": DATA_STATUS,
        "incident": record.model_dump(),
        "pre_arrival_alert": record.er_brief.model_dump(),
    }


@app.post("/api/incidents/{incident_id}/ack")
def ack(incident_id: str, req: AckRequest) -> dict[str, Any]:
    record = store.ack_incident(incident_id, req)
    return {
        "data_status": DATA_STATUS,
        "incident": record.model_dump(),
    }


@app.get("/api/incidents")
def list_incidents() -> dict[str, Any]:
    ordered = sorted(
        store.incidents.values(),
        key=lambda r: r.created_at_iso,
        reverse=True,
    )
    return {
        "data_status": DATA_STATUS,
        "count": len(ordered),
        "incidents": [inc.model_dump() for inc in ordered],
    }


@app.get("/api/benchmark")
def get_benchmark() -> dict[str, Any]:
    return store.get_benchmark()


@app.post("/api/reset")
def reset_demo() -> dict[str, Any]:
    store.reset(persist=True)
    return {
        "data_status": DATA_STATUS,
        "status": "reset_complete",
        "hospital_count": len(store.hospitals),
        "incident_count": 0,
    }
