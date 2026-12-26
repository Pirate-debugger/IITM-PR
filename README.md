# ReadyBay — Pre-Arrival Trauma Care

> **Demo data notice:** All hospital locations (representative corridor coordinates), ICU/ER bed counts, blood-bank readiness flags, CT scan availability, drive times, ambulance IDs, and simulation metrics in this repository are **synthetic demo data** (`"data_status": "SIMULATED_DEMO_DATA"` in API responses). ReadyBay does **not** connect to live hospitals, live 108/112 dispatch systems, or real patient records, and makes **no** claims of real-world mortality reductions or clinical validation.

Built for the **Road Safety Innovation Challenge and Hackathon 2027** (CoERS / IIT Madras × PanIIT Odisha Summit).

* **Theme:** `Emergency Care that Saves Crash Victims`
* **Focus Corridor (PoC simulation):** National Highway NH-16 (Bhubaneswar–Cuttack–Khordha, Odisha)
* **Branding Note:** The core brand **`ReadyBay`** intentionally keeps regional and government identifiers (`IITM`, `Odisha`, `NH16`, `108`) out of the product name so it scales nationally without implying official government affiliation.
* **Positioning:** **Non-diagnostic triage-support and trauma-logistics software.** Clinicians and emergency responders make all final medical decisions. Ambulance routing is one supporting step inside a pre-arrival trauma-readiness workflow — this is **not** a generic GPS navigation or traffic-flow app.
* **Evidence Baseline (official challenge brief):** In **2024**, India's crash severity reached **36.3 deaths per 100 accidents**, up from **21.6 in 2005**.

---

## Problem Definition

On high-speed corridors such as NH-16 (Bhubaneswar–Cuttack–Khordha), two-wheeler riders, highway commuters, and rural feeder crash victims lose critical Golden-Hour minutes through four linked breakdowns:

1. Weak or failed mobile data on rural stretches blocks photo/map-heavy reporting apps.
2. Panic calls lack structured injury flags (unconsciousness, heavy bleeding, entrapment, head/spine risk).
3. Ambulances often go to the geographically closest local clinic lacking ICU beds, blood bank, CT scan, or neurosurgery, triggering delayed secondary referrals.
4. Receiving emergency rooms get little structured notice to clear trauma bays, alert blood banks, or page specialists before arrival.

## Solution Overview

**ReadyBay** links bystander reporting, explainable severity triage support, trauma-capable hospital matching, and pre-arrival ER checklists in a calm, mobile-first three-step web app (`1. Report` → `2. Match` → `3. ER Ready`) with zero login friction:

* **Step 1 — Report:** Large tactile vehicle cards, injury counts/red flags, road/lighting/weather selectors, 4 one-tap examples (`NH-16 crash`, `Night + rain rural`, `Multi-victim`, `Minor skid`), a calm `108 / 112` call strip, an **offline EN / Hindi / Odia switcher** for the heading and 4-step bystander first-aid card (`While waiting for help`), and a hidden-by-default **`No internet? Show SMS backup code`** drawer (`RB1|` single-SMS ASCII protocol with CRC check).
* **Step 2 — Match:** Plain-English severity verdict (`Critical`, `Urgent`, `Moderate`), side-by-side recommendation naming why a closer under-equipped clinic was skipped, conditional honest warning strips for night/rain/fog/rural limits, a recommended hospital capability checklist, an interactive **Leaflet + OpenStreetMap** corridor map with **automatic offline SVG fallback**, and closed disclosures for score reasons and all 9 hospitals.
* **Step 3 — ER Ready:** Incoming alert summary, tappable `>= 48px` ER preparation checklist persisted via `/api/incidents/{id}/ack`, **`Confirm ER Ready`**, a clean black-and-white **`Print Handoff Sheet`** (`@media print`), and a compact modeled simulation table (`seed=42`).

## How It Works

```text
  [1. Report] Web Form or 4 Examples    OR    Offline SMS Backup (RB1|... <=160 chars)
                |                                        |
                +---> POST /api/incidents/report         | POST /api/sms/decode
                |                                        v
                v                               CRC32 low-byte validator
  +------------------------------------------------------------------------+
  |  core/triage.py   -> Deterministic 0-100 triage-support heuristic      |
  |                      + night/rain/fog/rural limitation warnings        |
  |  core/matcher.py  -> Straight-line x road factor (1.30-1.45) sim ETA   |
  |                      + capability-weighted score + skip comparison     |
  |  core/er_brief.py -> Tailored ER checklist + safe bystander steps      |
  +------------------------------------------------------------------------+
                |
                v
  [2. Match] Verdict + Warnings + Map (OSM / Offline SVG) -> Send Pre-Arrival Alert
                |
                v
  [3. ER Ready] Checklist -> Confirm ER Ready -> Print Handoff Sheet
```

### Offline SMS Backup Protocol (`RB1|`)

Example encoded message (`54` ASCII characters — fits well inside a single 160-character GSM-7 SMS):

```text
RB1|20.2420,85.7455|C|V1|U1|B1|E0|H1|TW|HW|DC|SH|GU|6A
```

Fields (14 pipe-delimited tokens): `RB1 | lat,lon | Severity(C/U/M) | V# | U# | Bleeding(0/1) | Entrapment(0/1) | HeadSpine(0/1) | Vehicle(TW/FW/PD/CM) | Road(HW/RL/UB) | Light+Weather(D/N + C/R/F) | Speed(SL/SM/SH) | Gear(GY/GN/GU) | CRC`

* Corrupt checksums, wrong field counts, non-ASCII text, or legacy prefixes are rejected cleanly with HTTP `400`.
* Note: Even a compact SMS requires weak 2G signal; true zero-signal dead zones still require delayed retry or voice relay once signal returns.

---

## Setup & Run (<= 2 Commands — No DB, No Docker, No API Keys)

Requires **Python 3.10+**.

```bash
pip install -r requirements.txt
python3 -m uvicorn app:app --reload
```

On Windows PowerShell/CMD, use `py -m uvicorn app:app --reload` (or `python -m uvicorn app:app --reload`).

Open **http://127.0.0.1:8000**. Interactive API docs are at **http://127.0.0.1:8000/docs**.

### Run Tests & Modeled Simulation

```bash
pytest -v
python scripts/benchmark_sim.py
```

* Suggested archive filename for Google Drive submission: **`readybay-submission.zip`** (exclude `__pycache__/`, `.pytest_cache/`, `.venv/`, `.env`, and `data/runtime_state.json`).

---

## Components, Data & Estimated Costs

| Component | Implementation in PoC | Prototype Cost | Illustrative Pilot Estimate\* |
| :--- | :--- | ---: | :--- |
| Backend API & Triage Engine | Python 3.10+, FastAPI, Uvicorn, Pydantic | ₹0 (open source) | ₹1,500–₹4,000 / month small cloud VM |
| Frontend UI & Offline Map | Static HTML5, CSS3, Vanilla ES6 JS, inline SVG | ₹0 (zero build) | Included in API host |
| Live Map Tiles (when online) | Leaflet.js `1.9.4` + OpenStreetMap tiles (SVG fallback offline) | ₹0 (public demo) | Self-hosted tiles / provider quota per pilot load |
| 2G SMS Backup Gateway | Local `/api/sms/decode` simulator (`RB1|` codec) | ₹0 (simulated) | Telecom DLT shortcode + per-SMS gateway fee (estimate: ₹0.15–₹0.35 / SMS) |
| Corridor Facility Data | `data/hospitals.json` (9 synthetic NH-16 facilities) | ₹0 (synthetic) | Staff time for verified hospital registry & shift check-in |
| Tests & Simulation | `pytest`, `httpx`, `scripts/benchmark_sim.py` (`seed=42`) | ₹0 (open source) | ₹0 |

*\*Pilot figures are rough planning estimates only — not vendor quotes.*

---

## Actual Test & Simulation Results

### Automated Tests (`pytest -v`)
* `12 passed, 0 failed` (covering the 9-facility dataset, all 4 examples, `URGENT` band, input bounds, Haversine & weather ETA penalties, clinic skip & minor ICU conservation, `RB1|` round-trip + worst-case `<=160` ASCII bounds + CRC/prefix rejection, ER brief tailoring, deterministic `seed=42` benchmark, and full API lifecycle including static CSS/JS HTTP `200`).

### Modeled 100-Scenario Simulation (`python scripts/benchmark_sim.py`, `seed=42`)

Mix: `29` critical, `24` urgent, `47` moderate (`35` night, `46` rain/fog, `28` rural). Skipped closer facility: `56 / 100` (`56.0%`).

| Measure (100 modeled NH-16 scenarios) | Nearest basic (baseline) | ReadyBay (capability-weighted) | Delta |
| :--- | ---: | ---: | ---: |
| Overall capability match | 52.0% | **93.0%** | +41.0 pct pts |
| Critical crash capability match (`n=29`) | 27.6% | **100.0%** | +72.4 pct pts |
| Avoidable secondary referrals | 48.0% | **7.0%** | 41 avoided |
| Mean initial simulated drive | 7.9 min | 17.1 min | +9.2 min initial |
| Mean effective care time\* | 33.0 min | **21.1 min** | **11.9 min net saved (sim)** |
| Moderate sent to full trauma center (`n=47`) | 17.0% | 21.3% | Trade-off noted below |

*\*Modeled assumption: adds an illustrative 25-minute referral handover + onward simulated drive whenever an initial facility lacks a required capability. **Honest trade-off:** moderate-to-trauma-center share is 21.3% vs. 17.0% because nearby basic local clinics lack orthopedics for some moderate two-wheeler crashes. No real-world mortality or clinical outcome claims are made.*

---

## Honest Failure Points & Limitations

| Risk / Condition | Failure Mode / Limitation | Current Guardrail / Planned Mitigation |
| :--- | :--- | :--- |
| **Night / unlit roads** | Low visibility raises secondary-crash hazard and slows transit. | Visible warning strip, 15% slower simulated speed factor, roadside lighting step in first-aid card. |
| **Rain and fog** | Wet roads slow transit, weaken GPS/signal, and raise chilling risk. | Warning strip, 22% (rain) / 30% (fog) slower simulated speed, warming kit added to ER checklist. |
| **Rural roads / dead zones** | Data drops and GPS drifts; true zero-signal areas block even 2G SMS until signal returns. | `RB1|` single-SMS backup drawer + manual coordinate adjustment + voice/radio SOP planned. |
| **False-positive / unverified reports** | Stressed bystanders may miscount victims or over/under-estimate bleeding or speed. | Non-diagnostic framing; 108 dispatcher and clinician always decide final dispatch and care. |
| **Simulated beds & no live APIs** | Bed counts, blood bank, CT status, and ETAs are static seeded demo figures — not live 108/hospital feeds. | Persistent `Demo mode · Simulated hospitals` pill, API `data_status` field, and print-sheet banner. |
| **Unvalidated triage rules** | Additive `0–100` heuristic weights and 25-min referral overhead are unvalidated engineering PoC rules. | Transparent `See score reasons` drawer; clinician sign-off required before any field pilot. |

---

## Links & Team Contribution

* **Demo Video URL:** `[ADD GOOGLE DRIVE / YOUTUBE UNLISTED LINK BEFORE SUBMITTING]`
* **Pitch Deck URL:** `[ADD PITCH DECK PDF / SLIDES LINK BEFORE SUBMITTING]`
* **Source Repository:** `[ADD REPO / DRIVE FOLDER LINK]`
* **Team Contribution:** `[Add team member names and roles — e.g., Backend & SMS codec, Frontend & Accessibility, Corridor Data & Docs, Demo Video & Testing]`

---

## Credits & Transparency

* **Open-source libraries:** FastAPI, Uvicorn, Pydantic, pytest, HTTPX, and the Python standard library (`math`, `json`, `datetime`, `uuid`, `statistics`, `zlib`, `random`, `pathlib`).
* **Frontend & mapping:** Pure HTML5, CSS3, Vanilla ES6 JavaScript, system font stack (zero external CDN fonts), monochrome inline SVG icons, Leaflet.js `1.9.4` (loaded dynamically when online), and OpenStreetMap contributors (with automatic offline SVG corridor schematic fallback).
* **Challenge evidence:** 2024 India crash severity (`36.3` deaths/100 accidents vs. `21.6` in 2005) from the official Road Safety Innovation Challenge and Hackathon 2027 brief.
* **Synthetic dataset:** `data/hospitals.json` and `data/presets.json` are illustrative demo fixtures modeled loosely on the NH-16 Bhubaneswar–Cuttack–Khordha corridor.
* **AI-assisted development transparency:** Code, accessibility refactor, tests, and documentation drafts were developed with AI coding assistance and verified locally via `pytest`, `benchmark_sim.py`, HTTP smoke tests, and visual browser checks.
