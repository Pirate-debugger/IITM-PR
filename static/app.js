/* ReadyBay Frontend — Zero build, zero emojis, zero innerHTML sinks, offline-safe map */

"use strict";

const SVG_NS = "http://www.w3.org/2000/svg";

const state = {
  presets: [],
  hospitals: [],
  incidents: [],
  activeIncidentId: null,
  activePresetId: null,
  lastEncodedSms: "",
  mapMode: "leaflet", // "leaflet" | "svg"
  leafletReady: false,
  leafletAttempted: false,
  leafletMap: null,
  leafletLayer: null,
  lang: "en",
  benchmark: null,
};

const TIER_LABELS = {
  TRAUMA_L1: "Full trauma center",
  DISTRICT: "District hospital",
  BASIC_CLINIC: "Basic local clinic",
};

const CAP_LABELS = {
  icu: "ICU beds",
  blood_bank: "Blood bank",
  ct_scan: "CT scan",
  neuro: "Neuro",
  ortho: "Ortho",
  er_bay: "ER bay",
  general_trauma: "General trauma",
};

const CRASH_LABELS = {
  two_wheeler: "Two-wheeler",
  four_wheeler: "Car / Four-wheeler",
  pedestrian: "Pedestrian",
  commercial: "Bus / Truck",
};

const STATUS_LABELS = {
  TRIAGED: "Waiting for dispatch",
  DISPATCHED: "Pre-arrival alert sent",
  ER_READY: "ER ready",
};

const SEV_LABELS = {
  CRITICAL: "Critical",
  URGENT: "Urgent",
  MODERATE: "Moderate",
};

/* Tiny local offline dictionary for Step 1 heading + 4-step first-aid card (EN / HI / OR) */
const I18N = {
  en: {
    heading: "Get the right trauma hospital ready faster",
    lead: "Report injuries, match a ready hospital, and alert the ER before arrival.",
    faTitle: "While waiting for help",
    faSteps: [
      "Call 108 (ambulance) or 112 (emergency) first if not already connected.",
      "Ensure scene safety: stay clear of moving traffic and turn on hazard lights.",
      "Do not move the victim if head or neck injury is possible, unless there is immediate fire danger.",
      "Press firmly on heavy bleeding with a clean cloth, keep the airway clear and warm, and wait for 108.",
    ],
    faNote: "General guidance only — not medical advice.",
    seeMatch: "See matched hospital",
  },
  hi: {
    heading: "सही ट्रॉमा अस्पताल को पहले से तैयार करें",
    lead: "चोट की जानकारी दें, सही अस्पताल चुनें, और पहुँचने से पहले ईआर को सूचित करें।",
    faTitle: "मदद आने तक क्या करें",
    faSteps: [
      "यदि अभी तक कॉल नहीं किया है, तो सबसे पहले 108 या 112 पर कॉल करें।",
      "पहले अपनी सुरक्षा देखें: चलते ट्रैफिक से दूर रहें और हज़ार्ड लाइट चालू करें।",
      "सिर या गर्दन में चोट की आशंका हो तो घायल को न हिलाएँ (तुरंत आग या ट्रैफिक खतरा न हो तो)।",
      "तेज़ खून बहने पर साफ कपड़े से दबाकर रखें, घायल को गर्म रखें और 108 का इंतज़ार करें।",
    ],
    faNote: "यह केवल सामान्य जानकारी है — चिकित्सकीय सलाह नहीं है।",
    seeMatch: "चुना गया अस्पताल देखें",
  },
  or: {
    heading: "ସଠିକ୍ ଟ୍ରମା ହସ୍ପିଟାଲକୁ ଆଗୁଆ ପ୍ରସ୍ତୁତ କରନ୍ତୁ",
    lead: "ଆଘାତ ସୂଚନା ଦିଅନ୍ତୁ, ଉପଯୁକ୍ତ ହସ୍ପିଟାଲ ଖୋଜନ୍ତୁ, ଏବଂ ପହଞ୍ଚିବା ପୂର୍ବରୁ ଇଆର୍ କୁ ସତର୍କ କରନ୍ତୁ।",
    faTitle: "ସହାୟତା ଆସିବା ପର୍ଯ୍ୟନ୍ତ କଣ କରିବେ",
    faSteps: [
      "ଯଦି ଏପର୍ଯ୍ୟନ୍ତ କଲ୍ କରିନାହାଁନ୍ତି, ତେବେ ପ୍ରଥମେ 108 କିମ୍ବା 112 କୁ କଲ୍ କରନ୍ତୁ।",
      "ନିଜ ସୁରକ୍ଷା ଆଗେ ଦେଖନ୍ତୁ: ଗାଡ଼ି ଚଳାଚଳରୁ ଦୂରରେ ରୁହନ୍ତୁ ଏବଂ ହାଜାର୍ଡ ଲାଇଟ୍ ଜଳାନ୍ତୁ।",
      "ମୁଣ୍ଡ କିମ୍ବା ବେକ ଆଘାତ ସନ୍ଦେହ ଥିଲେ ଆହତଙ୍କୁ ଘୁଞ୍ଚାନ୍ତୁ ନାହିଁ (ନିଆଁ କିମ୍ବା ତୁରନ୍ତ ବିପଦ ନ ଥିଲେ)।",
      "ଅଧିକ ରକ୍ତସ୍ରାବ ହେଲେ ସଫା କପଡ଼ାରେ ଚାପି ଧରନ୍ତୁ, ଶରୀର ଉଷୁମ ରଖନ୍ତୁ ଏବଂ 108 ଅପେକ୍ଷା କରନ୍ତୁ।",
    ],
    faNote: "ଏହା କେବଳ ସାଧାରଣ ମାର୍ଗଦର୍ଶିକା — ଚିକିତ୍ସା ପରାମର୍ଶ ନୁହେଁ।",
    seeMatch: "ମ୍ୟାଚ୍ ହୋଇଥିବା ହସ୍ପିଟାଲ ଦେଖନ୍ତୁ",
  },
};

/* -------------------------------------------------------------------------- */
/*  Safe DOM & SVG Element Builders (Zero innerHTML anywhere)                 */
/* -------------------------------------------------------------------------- */
const $ = (id) => document.getElementById(id);

function el(tag, attrs = null, ...children) {
  const node = document.createElement(tag);
  if (attrs) {
    Object.entries(attrs).forEach(([k, v]) => {
      if (v === null || v === undefined || v === false) return;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
      else if (v === true) node.setAttribute(k, "");
      else node.setAttribute(k, String(v));
    });
  }
  children.flat().forEach((child) => {
    if (child === null || child === undefined || child === false) return;
    node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
  });
  return node;
}

function svgEl(tag, attrs = null, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  if (attrs) {
    Object.entries(attrs).forEach(([k, v]) => {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    });
  }
  children.flat().forEach((child) => {
    if (child === null || child === undefined) return;
    node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
  });
  return node;
}

function clearNode(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function makeIcon(name, size = 18) {
  const s = svgEl("svg", {
    viewBox: "0 0 24 24",
    width: size,
    height: size,
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "2",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
  });
  if (name === "check") {
    s.appendChild(svgEl("path", { d: "M20 6L9 17l-5-5" }));
  } else if (name === "x") {
    s.appendChild(svgEl("path", { d: "M18 6L6 18M6 6l12 12" }));
  } else if (name === "warning") {
    s.appendChild(svgEl("path", { d: "M12 3l10 18H2L12 3z" }));
    s.appendChild(svgEl("path", { d: "M12 9v4M12 17h.01" }));
  } else if (name === "alert") {
    s.appendChild(svgEl("circle", { cx: 12, cy: 12, r: 9 }));
    s.appendChild(svgEl("path", { d: "M12 8v4M12 16h.01" }));
  } else if (name === "info") {
    s.appendChild(svgEl("circle", { cx: 12, cy: 12, r: 9 }));
    s.appendChild(svgEl("path", { d: "M12 11v5M12 8h.01" }));
  } else if (name === "arrow-right") {
    s.appendChild(svgEl("path", { d: "M5 12h14M13 6l6 6-6 6" }));
  }
  return s;
}

function announce(msg) {
  $("liveAnnouncer").textContent = msg;
}

let noticeTimer = null;
function showNotice(msg, isError = false) {
  const box = $("statusNotice");
  box.textContent = msg;
  box.className = isError ? "status-notice error" : "status-notice";
  announce(msg);
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => box.classList.add("hidden"), 4500);
}

/* -------------------------------------------------------------------------- */
/*  CRC32 RB1 SMS Preview (matches core/sms_codec.py byte-for-byte)           */
/* -------------------------------------------------------------------------- */
const CRC32_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[i] = c >>> 0;
  }
  return t;
})();

function crc32LowHex(asciiStr) {
  let crc = 0xffffffff;
  for (let i = 0; i < asciiStr.length; i++) {
    crc = CRC32_TABLE[(crc ^ asciiStr.charCodeAt(i)) & 0xff] ^ (crc >>> 8);
  }
  return (((crc ^ 0xffffffff) >>> 0) & 0xff).toString(16).toUpperCase().padStart(2, "0");
}

function estimateSeverityChar(p) {
  let score = 0;
  if (p.unconscious_count > 0) score += 25 + (p.unconscious_count >= 2 ? 5 : 0);
  if (p.severe_bleeding) score += 20;
  if (p.entrapment) score += 18;
  if (p.head_or_spine_risk) score += 15;
  score += { pedestrian: 12, two_wheeler: 10, commercial: 8, four_wheeler: 4 }[p.crash_type] || 0;
  score += { high: 15, medium: 7, low: 0 }[p.estimated_speed_band] || 0;
  if (p.crash_type === "two_wheeler") score += { no: 8, unknown: 4, yes: 0 }[p.protective_gear_worn] || 0;
  else if (p.crash_type === "four_wheeler") score += { no: 6, unknown: 2, yes: 0 }[p.protective_gear_worn] || 0;
  else if (p.crash_type === "commercial") score += { no: 4, unknown: 2, yes: 0 }[p.protective_gear_worn] || 0;
  if (p.victim_count >= 4) score += 12;
  else if (p.victim_count >= 2) score += 6;
  if (p.road_type === "highway" && p.estimated_speed_band === "high") score += 5;
  if (p.lighting === "night") score += 3;
  if (p.weather === "rain" || p.weather === "fog") score += 3;
  const s = Math.min(100, score);
  return s >= 65 ? "C" : s >= 35 ? "U" : "M";
}

function buildSmsPreview(payload) {
  const veh = { two_wheeler: "TW", four_wheeler: "FW", pedestrian: "PD", commercial: "CM" }[payload.crash_type] || "TW";
  const road = { highway: "HW", rural: "RL", urban: "UB" }[payload.road_type] || "HW";
  const light = payload.lighting === "night" ? "N" : "D";
  const weather = { clear: "C", rain: "R", fog: "F" }[payload.weather] || "C";
  const spd = { low: "SL", medium: "SM", high: "SH" }[payload.estimated_speed_band] || "SM";
  const gear = { yes: "GY", no: "GN", unknown: "GU" }[payload.protective_gear_worn] || "GU";
  const lat = Number.isFinite(payload.lat) ? payload.lat.toFixed(4) : "20.2420";
  const lon = Number.isFinite(payload.lon) ? payload.lon.toFixed(4) : "85.7455";
  const sev = estimateSeverityChar(payload);
  const v = Math.max(1, Math.min(99, parseInt(payload.victim_count, 10) || 1));
  const u = Math.max(0, Math.min(v, parseInt(payload.unconscious_count, 10) || 0));
  const body = `RB1|${lat},${lon}|${sev}|V${v}|U${u}|B${payload.severe_bleeding ? 1 : 0}|E${payload.entrapment ? 1 : 0}|H${payload.head_or_spine_risk ? 1 : 0}|${veh}|${road}|${light}${weather}|${spd}|${gear}`;
  return `${body}|${crc32LowHex(body)}`;
}

function updateSmsWidget(smsString) {
  state.lastEncodedSms = smsString;
  $("smsPreviewCode").textContent = smsString;
  $("smsCharCount").textContent = `${smsString.length} / 160 characters`;
}

/* -------------------------------------------------------------------------- */
/*  API Wrapper                                                               */
/* -------------------------------------------------------------------------- */
async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  let body = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  if (!res.ok) {
    const msg =
      body && body.detail
        ? typeof body.detail === "string"
          ? body.detail
          : "Please check the form values and try again."
        : `Request failed (HTTP ${res.status})`;
    throw new Error(msg);
  }
  return body;
}

/* -------------------------------------------------------------------------- */
/*  Step Navigation                                                           */
/* -------------------------------------------------------------------------- */
function updateStepIndicators(activeStep) {
  const inc = getActiveIncident();
  const hasIncident = Boolean(inc);
  const isDispatched = Boolean(inc && (inc.status === "DISPATCHED" || inc.status === "ER_READY"));
  const isErReady = Boolean(inc && inc.status === "ER_READY");

  const tabs = [
    ["report", "tabReport", "stepIndexReport", "1", hasIncident],
    ["match", "tabMatch", "stepIndexMatch", "2", isDispatched],
    ["er", "tabEr", "stepIndexEr", "3", isErReady],
  ];

  tabs.forEach(([key, tabId, idxId, num, done]) => {
    const btn = $(tabId);
    const active = key === activeStep;
    btn.classList.toggle("active", active);
    btn.classList.toggle("done", !active && done);
    if (active) btn.setAttribute("aria-current", "step");
    else btn.removeAttribute("aria-current");
    const idx = $(idxId);
    clearNode(idx);
    if (!active && done) idx.appendChild(makeIcon("check", 14));
    else idx.textContent = num;
  });
}

function goToStep(step) {
  ["report", "match", "er"].forEach((s) => {
    $(`step-${s}`).classList.toggle("active", s === step);
  });
  updateStepIndicators(step);
  if (step === "match") {
    renderMatchView();
    setTimeout(() => {
      if (state.leafletMap && state.mapMode === "leaflet") {
        state.leafletMap.invalidateSize();
      }
    }, 100);
  } else if (step === "er") {
    renderErView();
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
}

/* -------------------------------------------------------------------------- */
/*  Form Helpers & Language Switcher                                          */
/* -------------------------------------------------------------------------- */
function getRadioValue(name) {
  const checked = document.querySelector(`input[name="${name}"]:checked`);
  return checked ? checked.value : "";
}

function setRadioValue(name, value) {
  const node = document.querySelector(`input[name="${name}"][value="${value}"]`);
  if (node) node.checked = true;
}

function readFormPayload() {
  return {
    lat: parseFloat($("latInput").value),
    lon: parseFloat($("lonInput").value),
    crash_type: getRadioValue("crash_type") || "two_wheeler",
    road_type: getRadioValue("road_type") || "highway",
    lighting: getRadioValue("lighting") || "day",
    weather: getRadioValue("weather") || "clear",
    victim_count: parseInt($("victimCount").value, 10),
    unconscious_count: parseInt($("unconsciousCount").value, 10),
    severe_bleeding: $("severeBleeding").checked,
    entrapment: $("entrapment").checked,
    head_or_spine_risk: $("headOrSpineRisk").checked,
    estimated_speed_band: $("speedBand").value,
    protective_gear_worn: $("protectiveGear").value,
    location_note: $("locationNote").value.trim(),
  };
}

function populateForm(payload) {
  setRadioValue("crash_type", payload.crash_type);
  setRadioValue("road_type", payload.road_type);
  setRadioValue("lighting", payload.lighting);
  setRadioValue("weather", payload.weather);
  $("victimCount").value = String(payload.victim_count);
  $("unconsciousCount").value = String(payload.unconscious_count);
  $("severeBleeding").checked = Boolean(payload.severe_bleeding);
  $("entrapment").checked = Boolean(payload.entrapment);
  $("headOrSpineRisk").checked = Boolean(payload.head_or_spine_risk);
  $("speedBand").value = payload.estimated_speed_band;
  $("protectiveGear").value = payload.protective_gear_worn;
  $("latInput").value = Number(payload.lat).toFixed(4);
  $("lonInput").value = Number(payload.lon).toFixed(4);
  $("locationNote").value = payload.location_note || "";
  $("formError").classList.add("hidden");
  updateSmsWidget(buildSmsPreview(payload));
}

function renderPresetChips() {
  const wrap = $("presetChips");
  clearNode(wrap);
  state.presets.forEach((p) => {
    const btn = el("button", {
      type: "button",
      class: state.activePresetId === p.id ? "chip-btn active" : "chip-btn",
      "aria-pressed": state.activePresetId === p.id ? "true" : "false",
      text: p.short_label,
      onclick: () => {
        state.activePresetId = p.id;
        populateForm(p.payload);
        renderPresetChips();
        showNotice(`Loaded example: ${p.short_label}.`);
      },
    });
    wrap.appendChild(btn);
  });
}

function applyLanguage(lang) {
  state.lang = I18N[lang] ? lang : "en";
  const t = I18N[state.lang];
  $("reportHeading").textContent = t.heading;
  $("reportLead").textContent = t.lead;
  document.querySelectorAll(".lang-btn").forEach((b) => {
    const active = b.dataset.lang === state.lang;
    b.classList.toggle("active", active);
    b.setAttribute("aria-pressed", active ? "true" : "false");
  });
  if (getActiveIncident()) renderFirstAidCard();
}

function renderFirstAidCard() {
  const wrap = $("firstAidCard");
  clearNode(wrap);
  const inc = getActiveIncident();
  if (!inc) {
    wrap.classList.add("hidden");
    return;
  }
  const t = I18N[state.lang];
  const heading = el("h2", { id: "firstAidHeading", text: t.faTitle });
  const list = el("ol", { class: "plain-list" }, ...t.faSteps.map((s) => el("li", { text: s })));
  const note = el("p", { class: "hint", text: t.faNote });
  const nextBtn = el(
    "button",
    {
      type: "button",
      class: "btn-outline",
      style: "margin-top: 16px;",
      onclick: () => goToStep("match"),
    },
    t.seeMatch,
    makeIcon("arrow-right", 18)
  );
  wrap.append(heading, list, note, nextBtn);
  wrap.classList.remove("hidden");
}

/* -------------------------------------------------------------------------- */
/*  Active Incident helpers                                                   */
/* -------------------------------------------------------------------------- */
function getActiveIncident() {
  if (!state.incidents.length) return null;
  return state.incidents.find((x) => x.incident_id === state.activeIncidentId) || state.incidents[0];
}

function upsertIncident(record) {
  const idx = state.incidents.findIndex((x) => x.incident_id === record.incident_id);
  if (idx >= 0) state.incidents[idx] = record;
  else state.incidents.unshift(record);
  state.activeIncidentId = record.incident_id;
}

function makeSeverityBadge(level, scoreText = null) {
  const cls = level.toLowerCase();
  const icon = level === "CRITICAL" ? "alert" : level === "URGENT" ? "warning" : "check";
  const label = scoreText !== null ? `${SEV_LABELS[level]} · ${scoreText}` : SEV_LABELS[level];
  return el("span", { class: `status-badge ${cls}` }, makeIcon(icon, 16), label);
}

function populateIncidentSelect(selectEl, activeId) {
  clearNode(selectEl);
  state.incidents.forEach((item) => {
    const opt = el("option", {
      value: item.incident_id,
      selected: item.incident_id === activeId ? true : null,
      text: `${item.incident_id} · ${SEV_LABELS[item.triage.severity_level]}`,
    });
    selectEl.appendChild(opt);
  });
}

/* -------------------------------------------------------------------------- */
/*  Step 2: Match Ready Hospital                                              */
/* -------------------------------------------------------------------------- */
function renderWarningStrip(container, warnings, headingText) {
  clearNode(container);
  if (!warnings || !warnings.length) {
    container.classList.add("hidden");
    return;
  }
  const title = el("div", { class: "warning-strip-title" }, makeIcon("warning", 18), headingText);
  const ul = el("ul", null, ...warnings.map((w) => el("li", { text: w })));
  container.append(title, ul);
  container.classList.remove("hidden");
}

function renderMatchView() {
  const inc = getActiveIncident();
  if (!inc) {
    $("matchEmptyState").classList.remove("hidden");
    $("matchContent").classList.add("hidden");
    return;
  }
  $("matchEmptyState").classList.add("hidden");
  $("matchContent").classList.remove("hidden");

  const { triage, match, report } = inc;
  const sevCls = triage.severity_level.toLowerCase();
  const rec = match.recommended;

  // Hero Verdict Card
  const verdict = $("verdictCard");
  verdict.className = `surface verdict-card ${sevCls}`;
  const badgeWrap = $("verdictBadge");
  badgeWrap.className = `status-badge ${sevCls}`;
  clearNode(badgeWrap);
  badgeWrap.append(
    makeIcon(triage.severity_level === "CRITICAL" ? "alert" : triage.severity_level === "URGENT" ? "warning" : "check", 16),
    `${SEV_LABELS[triage.severity_level]} · ${triage.severity_score} / 100`
  );
  populateIncidentSelect($("matchIncidentSelect"), inc.incident_id);

  if (match.skipped_closer_alert) {
    const sk = match.skipped_closer_alert;
    $("verdictHeadline").textContent = `Send to ${rec.name.replace(" (Sim)", "")} — not ${sk.skipped_hospital_name.replace(" (Sim)", "")}`;
    const missingText = sk.missing_capabilities.length
      ? sk.missing_capabilities.map((c) => CAP_LABELS[c] || c).join(", ")
      : "needed readiness";
    $("verdictTradeoff").textContent = `Avoids missing ${missingText} at closer ${TIER_LABELS[sk.skipped_tier].toLowerCase()} (+${Math.max(0, sk.extra_travel_min).toFixed(1)} min simulated drive).`;
  } else {
    $("verdictHeadline").textContent = `Send to ${rec.name.replace(" (Sim)", "")}`;
    $("verdictTradeoff").textContent =
      triage.severity_level === "MODERATE"
        ? "Closest hospital already covers what is needed and keeps full trauma center ICU beds open."
        : "Closest hospital already meets all required capabilities for this case.";
  }

  // Conditional Honest Warnings (Night / Rain / Fog / Rural)
  renderWarningStrip(
    $("conditionWarningBox"),
    triage.condition_warnings,
    "Road and signal limits to keep in mind"
  );

  // Recommended Hospital Card
  $("recTierLabel").textContent = TIER_LABELS[rec.tier] || rec.tier;
  $("recHospitalName").textContent = rec.name.replace(" (Sim)", "");
  $("recEtaMeta").textContent = `About ${rec.estimated_simulated_min.toFixed(1)} min simulated drive · ${rec.road_distance_km.toFixed(1)} km`;

  const capList = $("recCapList");
  clearNode(capList);
  const capChecks = [
    ["ICU beds", rec.icu_beds_free > 0, rec.icu_beds_free > 0 ? `${rec.icu_beds_free} free (sim)` : "None"],
    ["Blood bank", rec.blood_bank_ready, rec.blood_bank_ready ? "Ready" : "Unavailable"],
    ["CT scan", rec.has_ct_scan, rec.has_ct_scan ? "Available" : "Unavailable"],
    ["Neuro", rec.specialists.includes("neuro"), rec.specialists.includes("neuro") ? "On call" : "Unavailable"],
    ["Ortho", rec.specialists.includes("ortho"), rec.specialists.includes("ortho") ? "On call" : "Unavailable"],
  ];
  capChecks.forEach(([label, ok, stateText]) => {
    capList.appendChild(
      el(
        "li",
        null,
        el("span", { class: "cap-name" }, makeIcon(ok ? "check" : "x", 16), label),
        el("span", { class: ok ? "cap-state yes" : "cap-state no", text: stateText })
      )
    );
  });

  const feedback = $("dispatchFeedback");
  const goErBtn = $("goToErBtn");
  if (inc.status === "ER_READY" && inc.ack) {
    const ackTime = new Date(inc.ack.acknowledged_at_iso).toLocaleTimeString();
    feedback.textContent = `ER ready confirmed at ${ackTime} (${inc.ack.completed_count} of ${inc.ack.total_items} items checked).${inc.dispatch ? ` Unit ${inc.dispatch.ambulance_id} (simulated).` : ""}`;
    feedback.classList.remove("hidden");
    goErBtn.classList.remove("hidden");
    $("sendAlertBtn").textContent = "Resend Pre-Arrival Alert";
  } else if (inc.dispatch) {
    feedback.textContent = `Alert sent (${inc.dispatch.ambulance_id}, simulated). ${inc.dispatch.bed_reserved_note}.`;
    feedback.classList.remove("hidden");
    goErBtn.classList.remove("hidden");
    $("sendAlertBtn").textContent = "Resend Pre-Arrival Alert";
  } else {
    feedback.classList.add("hidden");
    goErBtn.classList.add("hidden");
    $("sendAlertBtn").textContent = "Send Pre-Arrival Alert";
  }

  // Disclosure 1: Score Reasons
  const reasonsUl = $("scoreReasonsList");
  clearNode(reasonsUl);
  triage.reasons.forEach((r) => reasonsUl.appendChild(el("li", { text: r })));
  const penaltySum = rec.mismatch_penalty + Math.abs(Math.min(0, rec.conservation_adjustment));
  $("matcherBreakdownText").textContent =
    `Selected hospital score: ${rec.total_score.toFixed(1)} / 100 ` +
    `(capability ${rec.capability_score}, readiness ${rec.readiness_score}, drive time ${rec.eta_score}, penalty -${penaltySum.toFixed(1)}). ` +
    `Required capabilities: ${triage.required_capabilities.map((c) => CAP_LABELS[c] || c).join(", ")}.`;
  $("etaMethodHint").textContent =
    `Simulated drive time uses straight-line distance multiplied by road factor (${rec.road_factor}), ` +
    `adjusted for ${report.road_type}, ${report.lighting}, and ${report.weather} plus a 2-minute dispatch buffer. Not live traffic.`;

  // Disclosure 2: Compare all 9 hospitals
  const tbody = $("allHospitalsBody");
  clearNode(tbody);
  match.ranked_hospitals.forEach((h, idx) => {
    const isRec = h.hospital_id === rec.hospital_id;
    const isSkip =
      match.skipped_closer_alert && h.hospital_id === match.skipped_closer_alert.skipped_hospital_id;
    const missingCell = el("td");
    if (h.missing_capabilities.length) {
      h.missing_capabilities.forEach((c) => {
        missingCell.appendChild(el("span", { class: "missing-tag", text: CAP_LABELS[c] || c }));
      });
    } else {
      missingCell.textContent = "None";
    }
    const nameCell = el("td", null, el("strong", { text: h.name.replace(" (Sim)", "") }));
    if (isRec) nameCell.appendChild(el("div", { class: "hint", text: "Recommended" }));
    else if (isSkip) nameCell.appendChild(el("div", { class: "hint", text: "Skipped closer clinic" }));

    tbody.appendChild(
      el(
        "tr",
        { class: isRec ? "row-best" : isSkip ? "row-skip" : "" },
        el("td", { class: "tabular", text: String(idx + 1) }),
        nameCell,
        el("td", { text: TIER_LABELS[h.tier] || h.tier }),
        el("td", { class: "tabular", text: `${h.road_distance_km.toFixed(1)} km · ${h.estimated_simulated_min.toFixed(1)} min` }),
        missingCell,
        el("td", { class: "tabular", text: h.total_score.toFixed(1) })
      )
    );
  });

  renderCorridorMap(inc);
}

/* -------------------------------------------------------------------------- */
/*  Map: Leaflet + OpenStreetMap with Automatic Offline SVG Fallback          */
/* -------------------------------------------------------------------------- */
function tierColor(tier) {
  if (tier === "TRAUMA_L1") return "#005EB8";
  if (tier === "DISTRICT") return "#78350F";
  return "#637381";
}

function setMapViewMode(mode, captionText) {
  state.mapMode = mode;
  $("leafletMap").classList.toggle("hidden", mode !== "leaflet");
  $("svgMap").classList.toggle("hidden", mode !== "svg");
  $("mapCaption").textContent = captionText;
  $("toggleMapBtn").textContent = mode === "leaflet" ? "Use offline map" : "Try live map";
}

function loadLeaflet() {
  if (state.leafletReady) return Promise.resolve(true);
  if (state.leafletAttempted) return Promise.resolve(false);
  state.leafletAttempted = true;

  return new Promise((resolve) => {
    const timeout = setTimeout(() => resolve(false), 3500);
    const css = el("link", {
      rel: "stylesheet",
      href: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css",
    });
    css.onerror = () => {
      clearTimeout(timeout);
      resolve(false);
    };
    document.head.appendChild(css);

    const script = el("script", {
      src: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js",
      async: true,
    });
    script.onload = () => {
      clearTimeout(timeout);
      state.leafletReady = typeof window.L !== "undefined";
      resolve(state.leafletReady);
    };
    script.onerror = () => {
      clearTimeout(timeout);
      resolve(false);
    };
    document.head.appendChild(script);
  });
}

async function renderCorridorMap(inc) {
  if (!inc) return;
  if (state.mapMode === "svg") {
    renderSvgCorridorMap(inc);
    setMapViewMode("svg", "Offline schematic map (OpenStreetMap unavailable)");
    return;
  }

  const ok = await loadLeaflet();
  if (!ok || typeof window.L === "undefined") {
    renderSvgCorridorMap(inc);
    setMapViewMode("svg", "Offline schematic map (OpenStreetMap unavailable)");
    return;
  }

  try {
    setMapViewMode("leaflet", "NH-16 corridor map (simulated locations)");
    if (!state.leafletMap) {
      state.leafletMap = window.L.map("leafletMap", { zoomControl: true }).setView([20.30, 85.77], 11);
      const tiles = window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        attribution: "Map data: OpenStreetMap contributors",
      });
      let tileErrors = 0;
      tiles.on("tileerror", () => {
        tileErrors += 1;
        if (tileErrors >= 4 && state.mapMode === "leaflet") {
          renderSvgCorridorMap(getActiveIncident());
          setMapViewMode("svg", "Offline schematic map (OpenStreetMap unavailable)");
        }
      });
      tiles.addTo(state.leafletMap);
      state.leafletLayer = window.L.layerGroup().addTo(state.leafletMap);
    }

    state.leafletLayer.clearLayers();
    const { report, match } = inc;
    const crashPt = [report.lat, report.lon];
    const recPt = [match.recommended.lat, match.recommended.lon];
    const bounds = [crashPt, recPt];

    if (match.skipped_closer_alert) {
      const sk = match.ranked_hospitals.find(
        (h) => h.hospital_id === match.skipped_closer_alert.skipped_hospital_id
      );
      if (sk) {
        window.L.polyline([crashPt, [sk.lat, sk.lon]], {
          color: "#637381",
          weight: 3,
          dashArray: "6, 6",
        })
          .bindTooltip(`Skipped closer: ${sk.name.replace(" (Sim)", "")}`)
          .addTo(state.leafletLayer);
        bounds.push([sk.lat, sk.lon]);
      }
    }

    window.L.polyline([crashPt, recPt], {
      color: "#007F3B",
      weight: 4,
    })
      .bindTooltip(`Recommended: ${match.recommended.name.replace(" (Sim)", "")}`)
      .addTo(state.leafletLayer);

    match.ranked_hospitals.forEach((h) => {
      const isRec = h.hospital_id === match.recommended.hospital_id;
      const isSkip =
        match.skipped_closer_alert && h.hospital_id === match.skipped_closer_alert.skipped_hospital_id;
      const marker = window.L.circleMarker([h.lat, h.lon], {
        radius: isRec ? 10 : h.tier === "TRAUMA_L1" ? 8 : 6,
        fillColor: tierColor(h.tier),
        color: isRec ? "#065F46" : isSkip ? "#D5281B" : "#FFFFFF",
        weight: isRec || isSkip ? 3 : 2,
        fillOpacity: 0.95,
      });
      const popupEl = el(
        "div",
        null,
        el("strong", { text: h.name.replace(" (Sim)", "") }),
        el("br"),
        `${TIER_LABELS[h.tier] || h.tier}`,
        el("br"),
        `Simulated drive: ${h.estimated_simulated_min.toFixed(1)} min (${h.road_distance_km.toFixed(1)} km)`
      );
      marker.bindPopup(popupEl);
      marker.addTo(state.leafletLayer);
      bounds.push([h.lat, h.lon]);
    });

    const crashIcon = window.L.divIcon({
      className: "",
      html: '<div class="rb-crash-marker"></div>',
      iconSize: [16, 16],
      iconAnchor: [8, 8],
    });
    const crashPopup = el(
      "div",
      null,
      el("strong", { text: "Crash location (simulated)" }),
      el("br"),
      `${SEV_LABELS[inc.triage.severity_level]} · ${report.lat.toFixed(4)}, ${report.lon.toFixed(4)}`
    );
    window.L.marker(crashPt, { icon: crashIcon }).bindPopup(crashPopup).addTo(state.leafletLayer);

    state.leafletMap.fitBounds(bounds, { padding: [46, 46], maxZoom: 13 });
    setTimeout(() => state.leafletMap && state.leafletMap.invalidateSize(), 100);
  } catch {
    renderSvgCorridorMap(inc);
    setMapViewMode("svg", "Offline schematic map (OpenStreetMap unavailable)");
  }
}

function renderSvgCorridorMap(inc) {
  const wrap = $("svgMap");
  clearNode(wrap);
  if (!inc) return;

  const { report, match } = inc;
  const W = 760;
  const H = 360;
  const padX = 90;
  const padY = 48;
  const minLon = 85.59;
  const maxLon = 85.92;
  const minLat = 20.16;
  const maxLat = 20.49;

  const proj = (lat, lon) => [
    padX + ((lon - minLon) / (maxLon - minLon)) * (W - 2 * padX),
    H - padY - ((lat - minLat) / (maxLat - minLat)) * (H - 2 * padY),
  ];

  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  svg.appendChild(svgEl("rect", { width: W, height: H, fill: "#F7F9FA" }));

  // Subtle NH-16 corridor line
  const nhPts = [
    [20.184, 85.621],
    [20.220, 85.700],
    [20.242, 85.745],
    [20.268, 85.792],
    [20.300, 85.832],
    [20.335, 85.855],
    [20.369, 85.861],
    [20.462, 85.883],
  ]
    .map(([la, lo]) => proj(la, lo).join(","))
    .join(" ");
  svg.appendChild(svgEl("polyline", { points: nhPts, fill: "none", stroke: "#D8DDE0", "stroke-width": 10, "stroke-linecap": "round" }));

  svg.appendChild(svgEl("text", { x: 18, y: 24, "font-size": 12, "font-weight": 700, fill: "#4C6272" }, "NH-16 Bhubaneswar–Cuttack–Khordha (offline schematic)"));
  const [khX, khY] = proj(20.17, 85.62);
  svg.appendChild(svgEl("text", { x: khX, y: khY + 22, "font-size": 10.5, "font-weight": 700, fill: "#4C6272", "text-anchor": "middle" }, "Khordha axis"));
  const [ctX, ctY] = proj(20.4625, 85.8828);
  svg.appendChild(svgEl("text", { x: ctX + 14, y: ctY + 4, "font-size": 10.5, "font-weight": 700, fill: "#4C6272", "text-anchor": "start" }, "Cuttack"));

  const [cx, cy] = proj(report.lat, report.lon);
  const [rx, ry] = proj(match.recommended.lat, match.recommended.lon);

  if (match.skipped_closer_alert) {
    const sk = match.ranked_hospitals.find(
      (h) => h.hospital_id === match.skipped_closer_alert.skipped_hospital_id
    );
    if (sk) {
      const [sx, sy] = proj(sk.lat, sk.lon);
      svg.appendChild(
        svgEl("line", { x1: cx, y1: cy, x2: sx, y2: sy, stroke: "#637381", "stroke-width": 2.5, "stroke-dasharray": "6,5" })
      );
    }
  }

  svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: rx, y2: ry, stroke: "#007F3B", "stroke-width": 4, "stroke-linecap": "round" }));

  const shortNames = {
    H01: "Bhubaneswar Hub",
    H02: "Cuttack Trauma Ctr",
    H03: "Kalinga-Axis Hub",
    H04: "Khordha Hospital",
    H05: "Phulnakhara Hosp.",
    H06: "Tamando PHC",
    H07: "Mendhasal CHC",
    H08: "Hanspal Clinic",
    H09: "Khandagiri Aid",
  };

  const offsets = {
    H01: [-14, 4, "end"],
    H02: [-14, 4, "end"],
    H03: [0, 22, "middle"],
    H04: [14, 4, "start"],
    H05: [14, 4, "start"],
    H06: [-12, 18, "end"],
    H07: [-12, -12, "end"],
    H08: [12, 4, "start"],
    H09: [12, 0, "start"],
  };

  match.ranked_hospitals.forEach((h) => {
    const [hx, hy] = proj(h.lat, h.lon);
    const isRec = h.hospital_id === match.recommended.hospital_id;
    const isSkip =
      match.skipped_closer_alert && h.hospital_id === match.skipped_closer_alert.skipped_hospital_id;
    const g = svgEl("g");
    g.appendChild(svgEl("title", null, `${h.name.replace(" (Sim)", "")} · ${TIER_LABELS[h.tier] || h.tier} · ${h.estimated_simulated_min.toFixed(1)} min`));
    g.appendChild(
      svgEl("circle", {
        cx: hx,
        cy: hy,
        r: isRec ? 10 : h.tier === "TRAUMA_L1" ? 8 : 6,
        fill: tierColor(h.tier),
        stroke: isRec ? "#065F46" : isSkip ? "#D5281B" : "#FFFFFF",
        "stroke-width": isRec || isSkip ? 3 : 2,
      })
    );
    const [dx, dy, anchor] = offsets[h.hospital_id] || [0, -12, "middle"];
    const label = shortNames[h.hospital_id] || h.name.replace(" (Sim)", "");
    g.appendChild(
      svgEl(
        "text",
        {
          x: hx + dx,
          y: hy + dy,
          "font-size": isRec ? 11 : 10,
          "font-weight": isRec ? 700 : 400,
          fill: isRec ? "#065F46" : isSkip ? "#D5281B" : "#212B32",
          "text-anchor": anchor,
          "paint-order": "stroke",
          stroke: "#F7F9FA",
          "stroke-width": 4,
        },
        label
      )
    );
    svg.appendChild(g);
  });

  // Clean ETA pill centered slightly above midpoint
  const mx = (cx + rx) / 2;
  const my = (cy + ry) / 2 - 18;
  svg.appendChild(svgEl("rect", { x: mx - 46, y: my - 11, width: 92, height: 17, rx: 8, fill: "#007F3B" }));
  svg.appendChild(
    svgEl("text", { x: mx, y: my + 1, "font-size": 10, "font-weight": 700, fill: "#FFFFFF", "text-anchor": "middle" }, `${match.recommended.estimated_simulated_min.toFixed(1)} min sim`)
  );

  // Static crash pin
  svg.appendChild(svgEl("circle", { cx, cy, r: 8, fill: "#D5281B", stroke: "#FFFFFF", "stroke-width": 2.5 }));
  svg.appendChild(
    svgEl("text", { x: cx, y: cy - 15, "font-size": 11, "font-weight": 700, fill: "#D5281B", "text-anchor": "middle", "paint-order": "stroke", stroke: "#F7F9FA", "stroke-width": 4 }, "Crash")
  );

  wrap.appendChild(svg);
}

/* -------------------------------------------------------------------------- */
/*  Step 3: ER Readiness & Benchmark Summary                                  */
/* -------------------------------------------------------------------------- */
function renderErView() {
  const inc = getActiveIncident();
  if (!inc) {
    $("erEmptyState").classList.remove("hidden");
    $("erContent").classList.add("hidden");
    return;
  }
  $("erEmptyState").classList.add("hidden");
  $("erContent").classList.remove("hidden");

  populateIncidentSelect($("erIncidentSelect"), inc.incident_id);
  const b = inc.er_brief;

  const stBadge = $("erStatusBadge");
  stBadge.className = inc.status === "ER_READY" ? "status-badge ready" : inc.status === "DISPATCHED" ? "status-badge urgent" : "status-badge";
  stBadge.textContent = STATUS_LABELS[inc.status] || inc.status;

  const sevBadge = $("erSeverityBadge");
  sevBadge.className = `status-badge ${b.severity_level.toLowerCase()}`;
  clearNode(sevBadge);
  sevBadge.append(
    makeIcon(b.severity_level === "CRITICAL" ? "alert" : b.severity_level === "URGENT" ? "warning" : "check", 15),
    `${SEV_LABELS[b.severity_level]} · ${b.severity_score} / 100`
  );

  $("erHospitalHeading").textContent = b.target_hospital_name.replace(" (Sim)", "");
  $("erIncidentMeta").textContent = `${b.incident_id} · ${TIER_LABELS[b.target_tier] || b.target_tier}${inc.dispatch ? ` · Unit ${inc.dispatch.ambulance_id}` : ""}`;

  $("erEtaValue").textContent = `${b.estimated_simulated_min.toFixed(1)} min`;
  $("erVictimsValue").textContent = `${b.victim_count} (${b.unconscious_count} unconscious)`;
  $("erCrashContext").textContent = `${CRASH_LABELS[inc.report.crash_type] || inc.report.crash_type}, ${inc.report.lighting}, ${inc.report.weather}`;
  const locNote = inc.report.location_note ? ` — ${inc.report.location_note}` : " — NH-16 corridor (simulated)";
  $("erLocationValue").textContent = `${inc.report.lat.toFixed(4)}, ${inc.report.lon.toFixed(4)}${locNote}`;

  renderWarningStrip($("erHazardsNotice"), b.hazards, "Scene and injury hazards");

  const list = $("erChecklistRows");
  clearNode(list);
  const updateCount = () => {
    const checked = list.querySelectorAll('input[type="checkbox"]:checked').length;
    $("erChecklistCount").textContent = `${checked} of ${b.checklist.length} items ready`;
  };
  b.checklist.forEach((item) => {
    const chk = el("input", {
      type: "checkbox",
      checked: item.completed ? true : null,
      "data-item-id": item.id,
      onchange: (e) => {
        e.target.closest(".check-row").classList.toggle("done", e.target.checked);
        updateCount();
      },
    });
    const prioLabel = item.priority === "STAT" ? "Immediate" : item.priority === "HIGH" ? "Priority" : "Standard";
    const row = el(
      "label",
      { class: item.completed ? "check-row done" : "check-row" },
      chk,
      el("span", { text: item.label }),
      el("span", { class: "check-meta", text: prioLabel })
    );
    list.appendChild(row);
  });
  updateCount();

  const note = $("erConfirmNote");
  if (inc.ack) {
    note.textContent = `ER ready confirmed at ${new Date(inc.ack.acknowledged_at_iso).toLocaleTimeString()} (${inc.ack.completed_count} of ${inc.ack.total_items} items checked).`;
    note.classList.remove("hidden");
  } else {
    note.classList.add("hidden");
  }
}

async function loadBenchmark() {
  const tbody = $("benchmarkTableBody");
  try {
    const data = await apiFetch("/api/benchmark");
    state.benchmark = data;
    const base = data.nearest_baseline;
    const rb = data.readybay;
    clearNode(tbody);
    const rows = [
      ["Overall capability match", `${base.capability_match_rate_pct}%`, `${rb.capability_match_rate_pct}%`],
      ["Critical crash capability match", `${base.critical_capability_match_rate_pct}%`, `${rb.critical_capability_match_rate_pct}%`],
      ["Avoidable secondary referrals", `${base.secondary_referral_rate_pct}%`, `${rb.secondary_referral_rate_pct}%`],
      ["Mean initial simulated drive", `${base.mean_initial_drive_min_sim} min`, `${rb.mean_initial_drive_min_sim} min`],
      ["Mean effective care time*", `${base.mean_effective_definitive_care_min_sim} min`, `${rb.mean_effective_definitive_care_min_sim} min`],
    ];
    rows.forEach(([label, v1, v2]) => {
      tbody.appendChild(
        el("tr", null, el("td", { text: label }), el("td", { text: v1 }), el("td", null, el("strong", { text: v2 })))
      );
    });
    $("simFootnote").textContent =
      `Seed ${data.seed}: ${data.severity_distribution.CRITICAL} critical, ${data.severity_distribution.URGENT} urgent, ` +
      `${data.severity_distribution.MODERATE} moderate (${data.challenging_conditions.night} night, ` +
      `${data.challenging_conditions.rain_or_fog} rain/fog, ${data.challenging_conditions.rural} rural). ` +
      `Moderate cases sent to a full trauma center: ${base.moderate_l1_overload_rate_pct}% nearest vs. ${rb.moderate_l1_overload_rate_pct}% ReadyBay ` +
      `(basic clinics lack ortho for some moderate two-wheeler crashes).`;
  } catch {
    clearNode(tbody);
    tbody.appendChild(el("tr", null, el("td", { colspan: 3, class: "hint", text: "Simulation summary unavailable." })));
  }
}

/* -------------------------------------------------------------------------- */
/*  Events & Initialization                                                   */
/* -------------------------------------------------------------------------- */
function bindEvents() {
  $("brandHomeLink").addEventListener("click", (e) => {
    e.preventDefault();
    goToStep("report");
  });
  document.querySelectorAll(".step-tab").forEach((btn) => {
    btn.addEventListener("click", () => goToStep(btn.dataset.step));
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => goToStep(btn.dataset.goto));
  });
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyLanguage(btn.dataset.lang));
  });

  // Live SMS backup preview update
  $("crashForm").addEventListener("input", () => updateSmsWidget(buildSmsPreview(readFormPayload())));
  $("crashForm").addEventListener("change", () => updateSmsWidget(buildSmsPreview(readFormPayload())));

  // Submit crash report
  $("crashForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = $("formError");
    errBox.classList.add("hidden");
    const payload = readFormPayload();
    if (!Number.isFinite(payload.lat) || !Number.isFinite(payload.lon)) {
      errBox.textContent = "Please enter valid latitude and longitude numbers.";
      errBox.classList.remove("hidden");
      return;
    }
    if (!Number.isFinite(payload.victim_count) || payload.victim_count < 1) {
      errBox.textContent = "People injured must be at least 1.";
      errBox.classList.remove("hidden");
      return;
    }
    if (!Number.isFinite(payload.unconscious_count) || payload.unconscious_count > payload.victim_count) {
      errBox.textContent = "Unconscious count cannot be higher than people injured.";
      errBox.classList.remove("hidden");
      return;
    }
    const btn = $("submitReportBtn");
    btn.disabled = true;
    btn.textContent = "Finding hospital...";
    try {
      const res = await apiFetch("/api/incidents/report", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      upsertIncident(res.incident);
      updateSmsWidget(res.incident.sms.encoded);
      renderFirstAidCard();
      updateStepIndicators("report");
      showNotice(`Matched ${res.incident.match.recommended.name.replace(" (Sim)", "")}.`);
      $("firstAidCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
      showNotice(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Find Ready Hospital";
    }
  });

  // SMS drawer actions
  $("copySmsBtn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(state.lastEncodedSms);
      showNotice("SMS backup code copied.");
    } catch {
      showNotice("Copy blocked by browser. Select the code text manually.", true);
    }
  });

  $("loadCurrentSmsBtn").addEventListener("click", () => {
    $("smsGatewayInput").value = state.lastEncodedSms;
    $("smsDecodeResult").classList.add("hidden");
  });

  $("corruptSmsBtn").addEventListener("click", () => {
    const base = ($("smsGatewayInput").value || state.lastEncodedSms).trim();
    const parts = base.split("|");
    if (parts.length < 2) return;
    parts[parts.length - 1] = parts[parts.length - 1] === "00" ? "FF" : "00";
    $("smsGatewayInput").value = parts.join("|");
  });

  $("decodeSmsBtn").addEventListener("click", async () => {
    const resBox = $("smsDecodeResult");
    const raw = $("smsGatewayInput").value.trim();
    if (!raw) {
      resBox.className = "inline-alert critical";
      resBox.textContent = "Paste an SMS backup code first.";
      return;
    }
    try {
      const data = await apiFetch("/api/sms/decode", {
        method: "POST",
        body: JSON.stringify({ payload: raw, create_incident: true }),
      });
      upsertIncident(data.incident);
      populateForm(data.incident.report);
      updateSmsWidget(data.incident.sms.encoded);
      renderFirstAidCard();
      resBox.className = "inline-alert moderate";
      resBox.textContent = `Checksum verified (${data.sms_meta.raw_length} characters). Matched ${data.incident.match.recommended.name.replace(" (Sim)", "")}.`;
      showNotice("SMS backup decoded and hospital matched.");
    } catch (err) {
      resBox.className = "inline-alert critical";
      resBox.textContent = `Could not decode SMS: ${err.message}`;
      showNotice("Invalid SMS backup code rejected.", true);
    }
  });

  // Incident switching
  $("matchIncidentSelect").addEventListener("change", (e) => {
    state.activeIncidentId = e.target.value;
    renderMatchView();
  });
  $("erIncidentSelect").addEventListener("change", (e) => {
    state.activeIncidentId = e.target.value;
    renderErView();
  });

  // Map toggle
  $("toggleMapBtn").addEventListener("click", () => {
    const inc = getActiveIncident();
    if (!inc) return;
    state.mapMode = state.mapMode === "leaflet" ? "svg" : "leaflet";
    if (state.mapMode === "leaflet") state.leafletAttempted = false;
    renderCorridorMap(inc);
  });

  // Send Pre-Arrival Alert (dispatch)
  $("sendAlertBtn").addEventListener("click", async () => {
    const inc = getActiveIncident();
    if (!inc) return;
    const btn = $("sendAlertBtn");
    btn.disabled = true;
    try {
      const data = await apiFetch(`/api/incidents/${encodeURIComponent(inc.incident_id)}/dispatch`, {
        method: "POST",
        body: JSON.stringify({ hospital_id: inc.match.recommended.hospital_id }),
      });
      upsertIncident(data.incident);
      updateStepIndicators("match");
      renderMatchView();
      showNotice("Pre-arrival alert sent to ER (simulated).");
    } catch (err) {
      showNotice(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  $("goToErBtn").addEventListener("click", () => goToStep("er"));

  // Confirm ER Ready
  $("confirmErBtn").addEventListener("click", async () => {
    const inc = getActiveIncident();
    if (!inc) return;
    const ids = Array.from(document.querySelectorAll('#erChecklistRows input[type="checkbox"]:checked')).map(
      (c) => c.getAttribute("data-item-id")
    );
    try {
      const data = await apiFetch(`/api/incidents/${encodeURIComponent(inc.incident_id)}/ack`, {
        method: "POST",
        body: JSON.stringify({
          completed_item_ids: ids,
          acknowledged_by: "On-duty ER nurse (simulated)",
          notes: "",
        }),
      });
      upsertIncident(data.incident);
      updateStepIndicators("er");
      renderErView();
      showNotice("ER readiness confirmed.");
    } catch (err) {
      showNotice(err.message, true);
    }
  });

  $("printSheetBtn").addEventListener("click", () => window.print());

  // Reset
  $("resetBtn").addEventListener("click", async () => {
    try {
      await apiFetch("/api/reset", { method: "POST" });
      state.incidents = [];
      state.activeIncidentId = null;
      if (state.presets.length) {
        state.activePresetId = state.presets[0].id;
        populateForm(state.presets[0].payload);
        renderPresetChips();
      }
      $("firstAidCard").classList.add("hidden");
      $("smsDecodeResult").classList.add("hidden");
      $("smsGatewayInput").value = "";
      ["tabReport", "tabMatch", "tabEr"].forEach((id) => $(id).classList.remove("done"));
      $("stepIndexReport").textContent = "1";
      $("stepIndexMatch").textContent = "2";
      $("stepIndexEr").textContent = "3";
      renderMatchView();
      renderErView();
      goToStep("report");
      window.scrollTo({ top: 0, left: 0, behavior: "auto" });
      showNotice("Demo reset. Simulated hospitals restored.");
    } catch (err) {
      showNotice(err.message, true);
    }
  });
}

async function init() {
  bindEvents();
  try {
    const [presetsRes, hospRes, incRes] = await Promise.all([
      apiFetch("/api/presets"),
      apiFetch("/api/hospitals"),
      apiFetch("/api/incidents"),
    ]);
    state.presets = presetsRes.presets || [];
    state.hospitals = hospRes.hospitals || [];
    state.incidents = incRes.incidents || [];
    if (state.incidents.length) state.activeIncidentId = state.incidents[0].incident_id;

    if (state.presets.length) {
      state.activePresetId = state.presets[0].id;
      populateForm(state.presets[0].payload);
    } else {
      updateSmsWidget(buildSmsPreview(readFormPayload()));
    }
    renderPresetChips();
    updateStepIndicators("report");
  } catch (err) {
    showNotice(`Could not connect to ReadyBay server: ${err.message}`, true);
  }
  loadBenchmark();
}

document.addEventListener("DOMContentLoaded", init);
