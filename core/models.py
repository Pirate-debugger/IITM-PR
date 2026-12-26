"""Pydantic schemas for ReadyBay requests, triage outputs, matching, SMS, and ER briefs."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

CrashType = Literal["two_wheeler", "four_wheeler", "pedestrian", "commercial"]
RoadType = Literal["highway", "rural", "urban"]
Lighting = Literal["day", "night"]
Weather = Literal["clear", "rain", "fog"]
SpeedBand = Literal["low", "medium", "high"]
ProtectiveGear = Literal["yes", "no", "unknown"]
SeverityLevel = Literal["CRITICAL", "URGENT", "MODERATE"]
HospitalTier = Literal["TRAUMA_L1", "DISTRICT", "BASIC_CLINIC"]
IncidentStatus = Literal["TRIAGED", "DISPATCHED", "ER_READY"]
IngestChannel = Literal["WEB_FORM", "SMS_2G_GATEWAY"]


class Hospital(BaseModel):
    id: str
    name: str
    tier: HospitalTier
    zone: str = ""
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    icu_beds_free: int = Field(..., ge=0)
    er_bays_free: int = Field(..., ge=0)
    blood_bank_ready: bool
    has_ct_scan: bool
    specialists: list[str]
    ambulance_staging_count: int = Field(..., ge=0)
    avg_intake_prep_min: int = Field(..., ge=0)
    is_simulated: bool = True
    coord_note: str = (
        "Representative corridor position for PoC simulation — "
        "not verified emergency dispatch coordinates"
    )


class IncidentReportRequest(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    crash_type: CrashType
    road_type: RoadType
    lighting: Lighting
    weather: Weather
    victim_count: int = Field(..., ge=1, le=99)
    unconscious_count: int = Field(..., ge=0, le=99)
    severe_bleeding: bool = False
    entrapment: bool = False
    head_or_spine_risk: bool = False
    estimated_speed_band: SpeedBand = "medium"
    protective_gear_worn: ProtectiveGear = "unknown"
    location_note: str = Field(default="", max_length=240)

    @model_validator(mode="after")
    def validate_unconscious_bounds(self) -> "IncidentReportRequest":
        if self.unconscious_count > self.victim_count:
            raise ValueError("unconscious_count cannot exceed victim_count")
        return self


class TriageResult(BaseModel):
    severity_level: SeverityLevel
    severity_score: int = Field(..., ge=0, le=100)
    required_capabilities: list[str]
    reasons: list[str]
    condition_warnings: list[str]
    is_multi_casualty: bool = False


class HospitalMatchScore(BaseModel):
    hospital_id: str
    name: str
    tier: HospitalTier
    zone: str
    lat: float
    lon: float
    straight_line_km: float
    road_distance_km: float
    estimated_simulated_min: float
    eta_speed_kmh_sim: float
    road_factor: float
    icu_beds_free: int
    er_bays_free: int
    blood_bank_ready: bool
    has_ct_scan: bool
    specialists: list[str]
    ambulance_staging_count: int
    avg_intake_prep_min: int
    capability_score: float
    readiness_score: float
    eta_score: float
    eta_penalty: float
    mismatch_penalty: float
    conservation_adjustment: float
    total_score: float
    matched_capabilities: list[str]
    missing_capabilities: list[str]
    estimated_diversion_risk: Literal["LOW", "MODERATE", "HIGH"]
    is_simulated: bool = True


class SkippedCloserAlert(BaseModel):
    skipped_hospital_id: str
    skipped_hospital_name: str
    skipped_tier: HospitalTier
    skipped_distance_km: float
    skipped_eta_min: float
    recommended_hospital_id: str
    recommended_hospital_name: str
    recommended_tier: HospitalTier
    recommended_distance_km: float
    recommended_eta_min: float
    extra_travel_min: float
    extra_distance_km: float
    missing_capabilities: list[str]
    avoided_diversion_note: str


class MatchResult(BaseModel):
    recommended: HospitalMatchScore
    nearest_by_distance: HospitalMatchScore
    ranked_hospitals: list[HospitalMatchScore]
    skipped_closer_alert: SkippedCloserAlert | None = None
    eta_methodology_note: str


class ChecklistItem(BaseModel):
    id: str
    label: str
    priority: Literal["STAT", "HIGH", "STANDARD"]
    completed: bool = False


class FirstAidCard(BaseModel):
    headline: str
    emergency_numbers: list[str]
    steps: list[str]
    do_not_do: list[str]
    disclaimer: str


class ERBrief(BaseModel):
    incident_id: str
    generated_at_iso: str
    target_hospital_id: str
    target_hospital_name: str
    target_tier: HospitalTier
    severity_level: SeverityLevel
    severity_score: int
    estimated_simulated_min: float
    victim_count: int
    unconscious_count: int
    hazards: list[str]
    required_capabilities: list[str]
    checklist: list[ChecklistItem]
    handoff_text: str
    first_aid_card: FirstAidCard
    data_status: str = "SIMULATED_DEMO_DATA"


class SmsPacket(BaseModel):
    protocol: str = "RB1"
    encoded: str
    length: int
    max_length: int = 160
    fits_single_sms: bool
    checksum: str
    legend: str


class SmsDecodeRequest(BaseModel):
    payload: str = Field(..., min_length=1, max_length=240)
    create_incident: bool = True


class DispatchRequest(BaseModel):
    hospital_id: str | None = None
    dispatcher_note: str = Field(default="", max_length=240)


class AckRequest(BaseModel):
    completed_item_ids: list[str] = Field(default_factory=list)
    acknowledged_by: str = Field(default="On-Duty ER Charge Nurse (Sim)", max_length=120)
    notes: str = Field(default="", max_length=320)


class DispatchInfo(BaseModel):
    ambulance_id: str
    dispatched_at_iso: str
    hospital_id: str
    hospital_name: str
    bed_reserved_note: str
    dispatcher_note: str = ""


class AckInfo(BaseModel):
    acknowledged_at_iso: str
    acknowledged_by: str
    notes: str = ""
    completed_count: int
    total_items: int


class IncidentRecord(BaseModel):
    incident_id: str
    created_at_iso: str
    status: IncidentStatus
    ingest_channel: IngestChannel
    report: IncidentReportRequest
    triage: TriageResult
    match: MatchResult
    sms: SmsPacket
    er_brief: ERBrief
    dispatch: DispatchInfo | None = None
    ack: AckInfo | None = None
    data_status: str = "SIMULATED_DEMO_DATA"
