# ReadyBay — Pitch Deck Outline (10 Slides)

**Constraints:** `<= 10` slides (exactly 10) · **Novelty FIRST on Slide 2** · Theme: `Emergency Care that Saves Crash Victims` · Positioning: Non-diagnostic triage-support & trauma-logistics software.

---

### Slide 1 — Title & Mission
* **Title:** **ReadyBay** — *Pre-Arrival Trauma Care*
* **Subtitle:** Road Safety Innovation Challenge & Hackathon 2027 · Theme: *Emergency Care that Saves Crash Victims*
* **Tagline:** Right trauma hospital. Ready before arrival. Works even on weak signal.
* **Quiet footer:** `Demo mode uses simulated NH-16 corridor hospitals — not live 108 or hospital telemetry.`

---

### Slide 2 — Novelty First *(Before Architecture & Walkthrough)*
* **Core distinction:** Not a generic ambulance GPS or navigation app — **routing is one supporting step inside a trauma-readiness workflow**.
* **4 Novelty Pillars:**
  1. **Single-SMS Offline Backup (`RB1|`):** `<= 160`-char pure-ASCII crash packet with CRC check when mobile data fails.
  2. **Explainable Skip-the-Clinic Logic:** Names the exact missing capability (`ICU beds`, `Blood bank`, `CT scan`, `Neuro`) behind skipping a closer basic clinic.
  3. **Closed-Loop ER Readiness:** Turns bystander input directly into a tappable hospital prep checklist and printable handoff sheet.
  4. **Honest Civic-Health UX:** Calm NHS/GOV.UK-inspired accessible interface, conditional night/rain/fog/rural warnings, offline EN/HI/OR first-aid card, and zero dark-pattern clutter.

---

### Slide 3 — Problem Definition & Evidence
* **Headline Stat (official challenge brief):** India crash severity rose from **21.6 deaths per 100 accidents (2005)** to **36.3 in 2024**.
* **NH-16 Corridor Reality:** Two-wheeler riders, highway commuters, and rural feeder victims lose Golden-Hour minutes to dead-signal spots, unstructured panic calls, nearest-clinic secondary referrals, and cold ER arrivals.

---

### Slide 4 — Road Users, Corridor & Design Ethos
* **Users:** Two-wheeler riders, highway commuters, rural victims, Good Samaritans (`108 / 112`), 108 dispatchers, receiving ER teams.
* **Simulated PoC Corridor:** NH-16 Bhubaneswar–Cuttack–Khordha (9 illustrative facilities: 3 full trauma centers, 2 district hospitals, 4 basic local clinics).
* **Calm 3-Second UX:** Flat white surfaces, `>= 48px` tap targets, WCAG AA/AAA focus and contrast, zero login wall, zero emojis.

---

### Slide 5 — Solution Workflow (`1. Report` → `2. Match` → `3. ER Ready`)
* **Step 1 (`Report`):** Vehicle cards, injury red flags, road/weather controls, `EN / हिंदी / ଓଡ଼ିଆ` first-aid card, hidden `No internet? Show SMS backup code` drawer.
* **Step 2 (`Match`):** Verdict card, conditional warning strip, hospital capability list, Leaflet+OSM / offline SVG map, **`Send Pre-Arrival Alert`**.
* **Step 3 (`ER Ready`):** Tappable checklist, **`Confirm ER Ready`**, black-and-white **`Print Handoff Sheet`**.

---

### Slide 6 — Working PoC Snapshot (Screenshots / Live Flow)
* Show the 4 one-tap examples:
  * **`NH-16 crash`** (`Critical · 94/100`) — skips closer basic clinic for full trauma center.
  * **`Night + rain rural`** (`Critical · 100/100`) — displays night, rain, and rural warning strip + adds warming kit to ER checklist.
  * **`Multi-victim`** (`Critical · 98/100`) — triggers blood bank and multi-casualty checklist tasks.
  * **`Minor skid`** (`Moderate · 10/100`) — matches district hospital directly to keep full trauma ICU beds open.

---

### Slide 7 — Modeled 100-Scenario Simulation (`seed=42`, Honest Label)
* **Source:** `python scripts/benchmark_sim.py` (100 synthetic NH-16 scenarios, clearly labeled *modeled simulation — not clinical trial data*):
  * Overall capability match: **52.0%** (Nearest basic) → **93.0%** (ReadyBay)
  * Critical capability match (`n=29`): **27.6%** → **100.0%**
  * Avoidable secondary referrals: **48.0%** → **7.0%** (`41` avoided)
  * Mean effective care time (`+25 min` illustrative handover assumption): **33.0 min** → **21.1 min** (`11.9 min` net modeled savings)
* **Disclosed trade-off:** Moderate-to-trauma-center share `21.3%` vs. `17.0%` (nearby basic clinics lack orthopedics for some two-wheeler skids).

---

### Slide 8 — Honest Failure Cases & Safety Guardrails
* **Night, rain, fog, rural roads:** Slower simulated travel (`15% / 22% / 30%`), GPS drift, signal drop; true zero-signal dead zones cannot transmit even SMS until signal returns.
* **Human & data limits:** Unverified bystander reports (false positives possible), simulated beds (no live 108/hospital APIs yet), unvalidated heuristic rules.
* **Non-diagnostic guardrails:** Zero diagnostic claims; clear *"General guidance only — not medical advice"* and *"dispatch and medical crew decide"* notices.

---

### Slide 9 — Feasibility, Deployers & Estimated Costs
* **Deployers:** Odisha 108 EMS, district/tertiary trauma centers, traffic police, NHAI corridor patrols.
* **Zero-build PoC cost:** `₹0` (Python, FastAPI, Uvicorn, Pydantic, static HTML/CSS/JS, Leaflet/OSM + offline SVG).
* **Illustrative pilot estimates:** Small cloud VM (`₹1,500–₹4,000/mo`), DLT SMS gateway (`~₹0.15–₹0.35/SMS`), hospital capability check-in SOP.
* **Manual fallback SOP:** Direct `108 / 112` voice call + dispatcher manual override + printed/radio ER handoff.

---

### Slide 10 — 3-Stage Roadmap & Verification
* **Stage 1 (0–3 mo):** NH-16 shadow field pilot, clinician rule review, DLT SMS/USSD gateway, KPI tracking.
* **Stage 2 (3–12 mo):** Planned ABDM/HL7 FHIR, e-RaktKosh, OSRM road-graph routing, DIGIPIN addressing, regional voice ASR, TinyML sensor fusion *(all future work)*.
* **Stage 3 (12+ mo):** Planned AIS-140/helmet beacons, LoRaWAN rural relays, V2X green corridors, predictive staging *(all future work)*.
* **Reproduce in 2 commands:** `pip install -r requirements.txt` && `python3 -m uvicorn app:app --reload` · ZIP: `readybay-submission.zip` · `pytest -v` (`12/12` passing).
