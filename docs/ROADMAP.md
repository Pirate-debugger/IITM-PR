# ReadyBay — Post-Hackathon Roadmap

> **Important:** Everything listed under **Stage 1, Stage 2, and Stage 3** below is **planned future work — NOT implemented in this hackathon PoC**. The current repository implements only the offline-first local prototype using synthetic demo data.

---

## Stage 1 — 0 to 3 Months: NH-16 Shadow Field Pilot *(Planned)*
* **Clinician review & governance:** Co-design and validate triage-support criteria with emergency-medicine physicians; preserve explicit **clinician/dispatcher override** at every step.
* **Verified corridor registry:** Replace synthetic `data/hospitals.json` with audited NH-16 (Bhubaneswar–Cuttack–Khordha) facility coordinates, shift rosters, CT uptime, ICU beds, and blood-bank status.
* **Real SMS / USSD gateway:** Connect a DLT-registered Indian SMS shortcode (and optional USSD fallback) to the existing `RB1|` decoder (`/api/sms/decode`), adding rate limiting, deduplication, and spam checks.
* **Shadow-mode KPIs (measured, never fabricated):**
  * Call-to-definitive-care time (alert → capable trauma bay)
  * Secondary inter-facility referral rate within 6 hours
  * SMS backup completion rate in weak-signal stretches
  * ER pre-arrival checklist acknowledgement latency
  * Moderate-crash routing balance (protecting trauma ICU capacity)
  * False-positive / uncorroborated alert rate

---

## Stage 2 — 3 to 12 Months: Health Interoperability & Resilience *(Planned)*
* **ABDM / HL7 FHIR integration:** Standardize pre-arrival patient handoff envelopes aligned with Ayushman Bharat Digital Mission (ABDM) and HL7 FHIR emergency resources.
* **e-RaktKosh blood-bank feeds:** Replace static demo blood-bank flags with live authorized stock queries where available (with stale-data expiry warnings).
* **OSRM road-graph routing:** Swap straight-line × road-factor simulated ETAs for self-hosted open-source road-graph routing (OSRM) and corridor congestion profiles, keeping offline fallback intact.
* **DIGIPIN addressing:** Add India Post's DIGIPIN grid codes alongside `lat, lon` inside compact SMS alerts for clearer rural landmarks.
* **Regional voice ASR:** Local-language (Odia / Hindi / English) voice-to-structured-report capture for stressed bystanders unable to type.
* **TinyML crash-sensor fusion:** Research on-device phone/wearable impact detection with mandatory cancel-countdown to reduce false positives.
* **Good Samaritan protection:** Privacy-by-design zero-PII bystander reporting aligned with DPDP Act 2023 and India's Good Samaritan legal protections.

---

## Stage 3 — 12+ Months: Connected Corridor Ecosystem & Sustainability *(Planned)*
* **AIS-140 / helmet beacons:** Optional certified vehicle telematics (AIS-140) and smart-helmet beacon bridges encoding directly into `RB1|` fallback frames.
* **LoRaWAN rural relays:** Low-power roadside relay nodes covering persistent cellular dead zones along rural feeder roads and ghat sections.
* **V2X green corridors:** Coordinated traffic-signal priority hooks for confirmed critical trauma dispatches in urban bottlenecks.
* **Predictive staging & sustainability:** Historical anonymized crash-cluster analysis to guide ambulance standby positioning and sustainable public-health / insurer / highway-authority co-funding models.
