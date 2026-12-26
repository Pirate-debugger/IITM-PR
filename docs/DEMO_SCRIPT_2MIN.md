# ReadyBay — 2-Minute Demo Script (`<= 120s`)

**Structure:** `0:00–0:20` realistic crash scenario · `0:20–1:30` live screen recording strictly clicking `1. Report` → `2. Match` → `3. ER Ready` (zero slides) · `1:30–2:00` modeled impact, honest limits, and pilot plan.  
**Pre-check:** Run `python3 -m uvicorn app:app --reload`, open `http://127.0.0.1:8000`, click **`Reset`** so the app starts clean on **`1. Report`**.

---

### `[0:00 – 0:20]` Realistic Crash Scenario (No Slides)
* **On screen:** Calm **`ReadyBay`** landing page (`Demo mode · Simulated hospitals` pill visible top-right, **`1. Report`** active).
* **Say:**  
  *"Picture a two-wheeler crash on an unlit rural feeder off NH-16 in heavy rain. Two people are hurt, one is unconscious, mobile data is failing, and the nearest clinic has no ICU or blood bank. In 2024, India's crash severity hit 36.3 deaths per 100 accidents — up from 21.6 in 2005. ReadyBay helps get the right trauma hospital ready before arrival."*

### `[0:20 – 1:30]` Live Product Walkthrough (`1. Report` → `2. Match` → `3. ER Ready`)
* **`0:20 – 0:42` · Step 1 (`1. Report`):**
  * Click example chip **`Night + rain rural`**.
  * Click **`Find Ready Hospital`**.
  * Briefly toggle **`हिंदी`** / **`ଓଡ଼ିଆ`** on the **`While waiting for help`** first-aid card, then switch back to **`EN`**.
  * Expand **`No internet? Show SMS backup code`** briefly (point out `54 / 160 characters`, `RB1|...`), click **`Use code above`**, click **`Decode & Match Hospital`** to show live checksum decoding.
  * **Say:** *"With zero login, one tap fills the injuries and conditions. Bystanders immediately see calm 108/112 first-aid steps in English, Hindi, or Odia — and if internet fails, the entire report fits in one 54-character checksum-protected SMS backup code."*

* **`0:42 – 1:10` · Step 2 (`2. Match`):**
  * Click **`See matched hospital`**.
  * Point to the **verdict card**: `Critical · 100 / 100` — **`Send to Kalinga-Axis Tertiary Trauma Hub — not Mendhasal Rural CHC`**.
  * Point to the amber **warning strip** (`Night lighting`, `Rain`, `Rural road`).
  * Click **`Use offline map`** briefly to show the built-in NH-16 schematic SVG fallback, then point to the capability rows (`ICU beds`, `Blood bank`, `CT scan`, `Neuro`, `Ortho`).
  * Click **`Send Pre-Arrival Alert`**.
  * **Say:** *"ReadyBay clearly flags night, rain, and rural limits. Instead of sending a critical patient to a closer local clinic lacking ICU, blood, and CT, it recommends a ready trauma center — with an automatic offline SVG map if tiles fail. One button sends the pre-arrival alert."*

* **`1:10 – 1:30` · Step 3 (`3. ER Ready`):**
  * Click **`Open Step 3: ER Ready`**.
  * Check off 2–3 tasks on the **`ER preparation checklist`**.
  * Click **`Confirm ER Ready`**, then hover/click **`Print Handoff Sheet`** briefly (cancel preview).
  * **Say:** *"The ER already sees the injuries, simulated ETA, and hazards — including warming linens for rain. Staff tap off prep items, confirm ER ready, or print a clean black-and-white handoff sheet."*

### `[1:30 – 2:00]` Modeled Impact, Honest Limits & Next Step
* **On screen:** Scroll down briefly to **`Nearest clinic vs. ReadyBay (100 simulated crashes)`**.
* **Say:**  
  *"Across 100 modeled NH-16 scenarios with fixed seed 42, critical capability match went from 27.6% to 100%, avoiding 41 secondary referrals — using clearly labeled simulated data and an illustrative 25-minute handover delay. All rules are non-diagnostic heuristics awaiting clinician validation, real dead zones still need voice fallback, and our next step is a 90-day shadow pilot with Odisha 108 and trauma centers. Thank you."*
