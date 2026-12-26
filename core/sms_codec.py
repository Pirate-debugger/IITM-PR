"""Compact <=160-character single-SMS ASCII protocol (RB1) for weak-signal 2G crash alerts."""

from __future__ import annotations

import zlib

from core.models import IncidentReportRequest, SeverityLevel, SmsPacket

SMS_PROTOCOL_VERSION = "RB1"
MAX_SMS_LENGTH = 160

_SEV_ENC = {"CRITICAL": "C", "URGENT": "U", "MODERATE": "M"}
_SEV_DEC: dict[str, SeverityLevel] = {"C": "CRITICAL", "U": "URGENT", "M": "MODERATE"}

_VEH_ENC = {"two_wheeler": "TW", "four_wheeler": "FW", "pedestrian": "PD", "commercial": "CM"}
_VEH_DEC = {v: k for k, v in _VEH_ENC.items()}

_ROAD_ENC = {"highway": "HW", "rural": "RL", "urban": "UB"}
_ROAD_DEC = {v: k for k, v in _ROAD_ENC.items()}

_LIGHT_ENC = {"day": "D", "night": "N"}
_LIGHT_DEC = {v: k for k, v in _LIGHT_ENC.items()}

_WEATHER_ENC = {"clear": "C", "rain": "R", "fog": "F"}
_WEATHER_DEC = {v: k for k, v in _WEATHER_ENC.items()}

_SPEED_ENC = {"low": "SL", "medium": "SM", "high": "SH"}
_SPEED_DEC = {v: k for k, v in _SPEED_ENC.items()}

_GEAR_ENC = {"yes": "GY", "no": "GN", "unknown": "GU"}
_GEAR_DEC = {v: k for k, v in _GEAR_ENC.items()}

SMS_LEGEND = (
    "RB1|lat,lon|Sev(C/U/M)|V#|U#|B0/1|E0/1|H0/1|Veh(TW/FW/PD/CM)|"
    "Road(HW/RL/UB)|Cond(D/N+C/R/F)|Spd(SL/SM/SH)|Gear(GY/GN/GU)|CRC"
)


def _checksum_hex(body: str) -> str:
    """2-hex-char CRC32 low-byte checksum to catch truncated or mistyped SMS alerts."""
    val = zlib.crc32(body.encode("ascii")) & 0xFF
    return f"{val:02X}"


def encode_sms(report: IncidentReportRequest, severity_level: SeverityLevel) -> SmsPacket:
    """Encode an incident report into a strictly <=160-character pure-ASCII single SMS."""
    lat_s = f"{report.lat:.4f}"
    lon_s = f"{report.lon:.4f}"
    cond = f"{_LIGHT_ENC[report.lighting]}{_WEATHER_ENC[report.weather]}"
    fields = [
        SMS_PROTOCOL_VERSION,
        f"{lat_s},{lon_s}",
        _SEV_ENC[severity_level],
        f"V{report.victim_count}",
        f"U{report.unconscious_count}",
        f"B{1 if report.severe_bleeding else 0}",
        f"E{1 if report.entrapment else 0}",
        f"H{1 if report.head_or_spine_risk else 0}",
        _VEH_ENC[report.crash_type],
        _ROAD_ENC[report.road_type],
        cond,
        _SPEED_ENC[report.estimated_speed_band],
        _GEAR_ENC[report.protective_gear_worn],
    ]
    body = "|".join(fields)
    checksum = _checksum_hex(body)
    encoded = f"{body}|{checksum}"

    if len(encoded) > MAX_SMS_LENGTH:
        raise ValueError(f"Encoded SMS exceeds {MAX_SMS_LENGTH} chars ({len(encoded)})")
    encoded.encode("ascii")

    return SmsPacket(
        protocol=SMS_PROTOCOL_VERSION,
        encoded=encoded,
        length=len(encoded),
        max_length=MAX_SMS_LENGTH,
        fits_single_sms=len(encoded) <= MAX_SMS_LENGTH,
        checksum=checksum,
        legend=SMS_LEGEND,
    )


def _parse_bool_flag(token: str, prefix: str, field_name: str) -> bool:
    if len(token) != 2 or not token.startswith(prefix) or token[1] not in {"0", "1"}:
        raise ValueError(f"Invalid {field_name} flag '{token}'; expected {prefix}0 or {prefix}1")
    return token[1] == "1"


def _parse_int_flag(token: str, prefix: str, field_name: str, low: int, high: int) -> int:
    if not token.startswith(prefix) or len(token) < 2 or not token[1:].isdigit():
        raise ValueError(f"Invalid {field_name} token '{token}'")
    value = int(token[1:])
    if not (low <= value <= high):
        raise ValueError(f"{field_name} {value} out of valid range [{low}, {high}]")
    return value


def decode_sms(payload: str) -> dict:
    """Validate and decode an RB1 compact SMS string back into an IncidentReportRequest."""
    cleaned = payload.strip()
    if not cleaned:
        raise ValueError("SMS payload is empty")
    if len(cleaned) > MAX_SMS_LENGTH:
        raise ValueError(f"SMS payload exceeds {MAX_SMS_LENGTH}-character single-SMS limit")
    try:
        cleaned.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("SMS payload must contain only standard ASCII characters") from exc

    parts = cleaned.split("|")
    if len(parts) != 14:
        raise ValueError(f"Expected 14 pipe-delimited RB1 fields, got {len(parts)}")

    if parts[0] != SMS_PROTOCOL_VERSION:
        raise ValueError(f"Unsupported SMS protocol '{parts[0]}'; expected '{SMS_PROTOCOL_VERSION}'")

    body = "|".join(parts[:-1])
    supplied_chk = parts[-1].upper()
    expected_chk = _checksum_hex(body)
    if supplied_chk != expected_chk:
        raise ValueError(
            f"Checksum mismatch: got '{supplied_chk}', expected '{expected_chk}' "
            "(message may be truncated or corrupted)"
        )

    coords = parts[1].split(",")
    if len(coords) != 2:
        raise ValueError(f"Invalid coordinate pair '{parts[1]}'; expected lat,lon")
    try:
        lat = float(coords[0])
        lon = float(coords[1])
    except ValueError as exc:
        raise ValueError(f"Non-numeric coordinates in '{parts[1]}'") from exc

    if parts[2] not in _SEV_DEC:
        raise ValueError(f"Invalid severity code '{parts[2]}'; expected C, U, or M")
    sms_severity_hint = _SEV_DEC[parts[2]]

    victim_count = _parse_int_flag(parts[3], "V", "victim_count", 1, 99)
    unconscious_count = _parse_int_flag(parts[4], "U", "unconscious_count", 0, 99)
    if unconscious_count > victim_count:
        raise ValueError("Decoded unconscious_count cannot exceed victim_count")

    severe_bleeding = _parse_bool_flag(parts[5], "B", "severe_bleeding")
    entrapment = _parse_bool_flag(parts[6], "E", "entrapment")
    head_or_spine_risk = _parse_bool_flag(parts[7], "H", "head_or_spine_risk")

    if parts[8] not in _VEH_DEC:
        raise ValueError(f"Invalid vehicle code '{parts[8]}'")
    if parts[9] not in _ROAD_DEC:
        raise ValueError(f"Invalid road code '{parts[9]}'")
    if len(parts[10]) != 2 or parts[10][0] not in _LIGHT_DEC or parts[10][1] not in _WEATHER_DEC:
        raise ValueError(f"Invalid lighting/weather code '{parts[10]}'")
    if parts[11] not in _SPEED_DEC:
        raise ValueError(f"Invalid speed band code '{parts[11]}'")
    if parts[12] not in _GEAR_DEC:
        raise ValueError(f"Invalid protective gear code '{parts[12]}'")

    report = IncidentReportRequest(
        lat=round(lat, 4),
        lon=round(lon, 4),
        crash_type=_VEH_DEC[parts[8]],
        road_type=_ROAD_DEC[parts[9]],
        lighting=_LIGHT_DEC[parts[10][0]],
        weather=_WEATHER_DEC[parts[10][1]],
        victim_count=victim_count,
        unconscious_count=unconscious_count,
        severe_bleeding=severe_bleeding,
        entrapment=entrapment,
        head_or_spine_risk=head_or_spine_risk,
        estimated_speed_band=_SPEED_DEC[parts[11]],
        protective_gear_worn=_GEAR_DEC[parts[12]],
        location_note="Ingested via 2G SMS gateway simulator (RB1 protocol)",
    )

    return {
        "protocol": SMS_PROTOCOL_VERSION,
        "checksum": expected_chk,
        "verified_checksum": True,
        "sms_severity_hint": sms_severity_hint,
        "raw_length": len(cleaned),
        "report": report,
    }
