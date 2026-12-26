# ReadyBay — Idea Submission (Unstop)

**Competition:** Road Safety Innovation Challenge and Hackathon 2027 (CoERS / IIT Madras × PanIIT Odisha Summit)  
**Product:** **ReadyBay** — *Pre-Arrival Trauma Care*  
**Positioning:** Non-diagnostic triage-support and trauma-logistics software (clinicians make final medical decisions).  
**Demo Disclosure:** All hospital beds, blood bank flags, CT status, ETAs, ambulance units, and modeled simulation outputs are synthetic demo data.

---

## 1. Theme

**`Emergency Care that Saves Crash Victims`**

ReadyBay focuses on reducing avoidable delays between a road crash and definitive trauma care. Ambulance routing is strictly one supporting step inside a broader pre-arrival trauma workflow: low-bandwidth reporting, explainable severity triage support, trauma-capable hospital matching, and structured ER readiness.

---

## 2. Problem Definition

Many serious crash victims lose Golden-Hour time due to four connected coordination gaps:

1. **Connectivity loss:** Rural feeder roads and bad weather weaken mobile data, breaking heavy web/video apps.
2. **Unstructured panic reports:** Callers struggle to convey injury severity flags (unconscious count, heavy bleeding, entrapment, head/neck risk) under stress.
3. **Nearest-clinic diversion trap:** Sending a critically injured rider to the closest basic clinic lacking ICU beds, blood bank, CT scan, or neurosurgery leads to costly secondary transfers.
4. **Cold ER arrival:** Hospitals receive little structured pre-arrival information to ready trauma bays, blood packs, scanners, or on-call specialists.

---

## 3. Road Users and Place

* **Focus corridor (PoC simulation):** National Highway **NH-16 (Bhubaneswar–Cuttack–Khordha, Odisha)**, combining high-speed highway lanes, city junctions, and unlit rural feeder links.
* **Priority road users:** Two-wheeler riders, highway commuters, and rural crash victims in weak-signal stretches — plus Good-Samaritan bystanders, 108/112 dispatchers, and receiving ER teams.
* **Scalable naming:** The brand `ReadyBay` keeps regional and agency names out of the product title so the workflow can be adapted to any highway corridor without implying government endorsement.

---

## 4. Proposed Solution

A calm, zero-login, mobile-first three-step web app (offline-safe, zero external build step):

1. **`1. Report`:** Plain-language crash form grouped into *What happened*, *Injuries*, and *Road and conditions*, plus 4 one-tap examples (`NH-16 crash`, `Night + rain rural`, `Multi-victim`, `Minor skid`), a calm `108 / 112` call bar, a local **EN / Hindi / Odia** switcher for the heading and 4-step bystander first-aid card (`While waiting for help`), and a hidden-by-default **`No internet? Show SMS backup code`** drawer using the `RB1|` single-SMS ASCII protocol (`<= 160` characters with CRC check).
2. **`2. Match`:** Explainable triage-support verdict (`Critical`, `Urgent`, `Moderate`), conditional honest warning strip for `night`, `rain`, `fog`, or `rural` limitations, side-by-side comparison explaining why a closer basic clinic was skipped, recommended facility capability checklist, **Leaflet + OpenStreetMap** map with **automatic offline SVG corridor schematic fallback**, **`Send Pre-Arrival Alert`**, and closed disclosures for score reasons and all 9 hospitals.
3. **`3. ER Ready`:** Incoming alert handoff sheet, tappable `>= 48px` ER preparation checklist (`Confirm ER Ready`), black-and-white **`Print Handoff Sheet`** (`@media print`), and a clearly labeled modeled simulation table.

---

## 5. Novelty

* **Offline-first dual ingest without app installs:** Zero-login browser form backed by a checksum-protected `<= 160`-char ASCII SMS (`RB1|`) decoder that rejects corrupted or truncated messages cleanly (`HTTP 400`).
* **Transparent skip-the-clinic decision support:** Rather than routing blindly to the nearest building or using a black-box model, ReadyBay scores all corridor facilities on trauma capability, simulated bed/blood/CT readiness, and weather-adjusted drive time — stating in one plain sentence what capability gap a closer clinic lacks.
* **Closed-loop pre-arrival ER readiness:** Connects bystander guidance (`108 / 112` + safe first-aid steps) directly to an actionable, printable hospital prep checklist.
* **Built-in honesty & accessibility:** NHS/GOV.UK-inspired high-contrast civic-health UI (zero emojis, zero dark neon clutter, `>= 48px` touch targets, `8.1:1` amber warning contrast), persistent demo-mode pill, automatic offline SVG map, and explicit night/rain/fog/rural limitation strips.

---

## 6. Road Safety Impact

* **Directly targets post-crash Golden-Hour survival factors:** Earlier structured alerting, reduced mismatch between injury severity and initial receiving facility, and prepared trauma bays on arrival.
* **Protects tertiary trauma capacity where appropriate:** Applies a balancing adjustment for minor/moderate incidents so full trauma center ICU beds stay open when a district hospital already meets requirements.
* **Empowers bystanders safely:** Supplies immediate, calm, conservative `While waiting for help` steps (with a clear *"General guidance only — not medical advice"* disclaimer) in English, Hindi, and Odia.
* **No unverified claims:** ReadyBay does not claim guaranteed mortality reductions or diagnostic accuracy prior to clinical validation and live field trials.

---

## 7. Evidence

* **Official Challenge Brief Baseline:** India's road crash severity reached **36.3 deaths per 100 accidents in 2024**, up from **21.6 in 2005**.
* **Reproducible Modeled Simulation (`python scripts/benchmark_sim.py`, `seed=42`, `n=100` synthetic NH-16 crashes):**
  * Severity mix: `29` critical, `24` urgent, `47` moderate (`35` night, `46` rain/fog, `28` rural).
  * Overall capability match: **52.0%** (Nearest basic) vs. **93.0%** (ReadyBay).
  * Critical crash capability match (`n=29`): **27.6%** (Nearest basic) vs. **100.0%** (ReadyBay).
  * Avoidable secondary referrals: **48.0%** vs. **7.0%** (`41` avoided).
  * Mean initial simulated drive: **7.9 min** vs. **17.1 min** (`+9.2 min`).
  * Mean effective care time (adds an illustrative **25-minute handover/re-dispatch delay** when a facility lacks required capability): **33.0 min** vs. **21.1 min** (`11.9 min` net modeled savings).
  * Honest trade-off: moderate crashes sent to a full trauma center rose slightly (`17.0%` → `21.3%`) because nearby basic local clinics lack orthopedics for some moderate two-wheeler crashes.
  * *Disclosure: Synthetic simulation only — not clinical trial or live EMS data.*

---

## 8. Feasibility

* **Target deployers:** State **Odisha 108 EMS** dispatch centers, district and tertiary trauma centers, traffic police, and **NHAI** corridor patrol teams.
* **Zero-friction prototype stack:** Python 3.10+, FastAPI, Uvicorn, Pydantic, and static HTML/CSS/Vanilla JS — runs locally in 2 commands (`₹0` software license cost, no Docker, no external database, no paid API key).
* **Illustrative pilot running costs (estimates, not vendor quotes):** Small cloud VM (`₹1,500–₹4,000/month`), telecom DLT-registered SMS gateway (`~₹0.15–₹0.35/SMS`), plus staff onboarding for hospital capability shift updates.
* **Manual fallback SOPs:** If mobile networks drop completely or software fails, bystanders revert directly to voice calls (`108 / 112`), dispatchers retain full manual hospital-selection override, and ER teams can print or transcribe the plain handoff sheet over radio/phone.
* **Key pre-pilot prerequisites:** Emergency-medicine clinician review of triage-support rules, verified hospital capability mapping, DPDP Act 2023 privacy alignment, and a shadow NH-16 pilot before live dispatch use.
