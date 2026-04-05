/* ============================================================
   static/js/app.js — EdgeCampus AI
   Frontend JavaScript — appels vers l'API Flask (/api/*)
   ============================================================ */

"use strict";

// ============================================================
//  STATE
// ============================================================
const state = {
  cloudEnabled:    true,
  cacheEnabled:    true,
  sentimentEnabled:true,
  totalRequests:   0,
  cacheHits:       0,
  cloudCalls:      0,
  localCalls:      0,
  latencies:       [],
  history:         [],
};

const ROUTE_COLORS = {
  "Cache local":  "#10b981",
  "Cloud API":    "#3b82f6",
  "Mode dégradé": "#ef4444",
};

// ============================================================
//  NAVIGATION
// ============================================================
function navigate(page) {
  document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
  document.getElementById("page-" + page).classList.add("active");
  document.getElementById("nav-" + page)?.classList.add("active");
  if (page === "dashboard") updateDashboard();
}

// ============================================================
//  TOGGLES
// ============================================================
function toggleCloud() {
  state.cloudEnabled = !state.cloudEnabled;
  ["t-cloud", "st-cloud"].forEach(id =>
    document.getElementById(id)?.classList.toggle("on", state.cloudEnabled)
  );
  const dot = document.getElementById("cloud-status-dot");
  const txt = document.getElementById("cloud-status-txt");
  if (state.cloudEnabled) {
    dot.className = "ss-dot dot-green";
    txt.textContent = "ACTIVE"; txt.style.color = "var(--green)";
  } else {
    dot.className = "ss-dot dot-red";
    txt.textContent = "OFF"; txt.style.color = "var(--red)";
  }
  addLog(`[CONFIG] Cloud ${state.cloudEnabled ? "activé" : "désactivé"}`,
         state.cloudEnabled ? "log-green" : "log-red");
}

function toggleCache() {
  state.cacheEnabled = !state.cacheEnabled;
  ["t-cache", "st-cache"].forEach(id =>
    document.getElementById(id)?.classList.toggle("on", state.cacheEnabled)
  );
  addLog(`[CONFIG] Cache ${state.cacheEnabled ? "activé" : "désactivé"}`,
         state.cacheEnabled ? "log-green" : "log-amber");
}

function toggleSentiment() {
  state.sentimentEnabled = !state.sentimentEnabled;
  ["t-sentiment", "st-sentiment"].forEach(id =>
    document.getElementById(id)?.classList.toggle("on", state.sentimentEnabled)
  );
  addLog(`[CONFIG] Sentiment ${state.sentimentEnabled ? "activé" : "désactivé"}`, "log-blue");
}

function syncThreshold(val) {
  document.getElementById("threshold").value = val;
  document.getElementById("threshold-disp").textContent = val + "%";
  const stVal = document.getElementById("st-threshold-val");
  if (stVal) stVal.textContent = val + "%";
}

// ============================================================
//  CHAT — Helpers
// ============================================================
function handleKey(e) {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 120) + "px";
}

async function sendQ(q) {
  document.getElementById("chat-input").value = q;
  await sendMessage();
}

function addLog(msg, cls = "") {
  const log = document.getElementById("log-terminal");
  log.innerHTML += `<span class="${cls}">${msg}</span><br>`;
  log.scrollTop = log.scrollHeight;
}

function lightStep(id) {
  document.querySelectorAll(".arch-step").forEach(s => s.classList.remove("lit"));
  document.getElementById(id)?.classList.add("lit");
}

function addUserMsg(text) {
  const msgs = document.getElementById("messages");
  const d = document.createElement("div");
  d.className = "msg user";
  d.innerHTML = `<div class="msg-avatar av-user">Étd</div>
    <div class="msg-body"><div class="msg-bubble">${escHtml(text)}</div></div>`;
  msgs.appendChild(d);
  msgs.scrollTop = msgs.scrollHeight;
}

function addBotMsg(text, lat, conf, route) {
  const msgs = document.getElementById("messages");
  const d = document.createElement("div");
  d.className = "msg bot";
  d.innerHTML = `<div class="msg-avatar av-bot">IA</div>
    <div class="msg-body">
      <div class="msg-bubble">${formatResponse(text)}</div>
      <div class="msg-meta">${route} · ${lat}ms · Confiance: ${conf}%</div>
    </div>`;
  msgs.appendChild(d);
  msgs.scrollTop = msgs.scrollHeight;
}

function showTyping() {
  const msgs = document.getElementById("messages");
  const d = document.createElement("div");
  d.className = "msg bot"; d.id = "typing-indicator";
  d.innerHTML = `<div class="msg-avatar av-bot">IA</div>
    <div class="msg-body"><div class="msg-bubble">
      <div class="typing-dots"><span></span><span></span><span></span></div>
    </div></div>`;
  msgs.appendChild(d);
  msgs.scrollTop = msgs.scrollHeight;
}

function removeTyping() {
  document.getElementById("typing-indicator")?.remove();
}

function formatResponse(text) {
  return escHtml(text)
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/`(.*?)`/g,
      `<code style="background:var(--bg3);padding:1px 5px;border-radius:4px;
        font-family:var(--ff-mono);font-size:12px;">$1</code>`)
    .replace(/\n/g, "<br>");
}

function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

function setRouteDisplay(route, latency) {
  const badge = document.getElementById("route-badge");
  badge.textContent = route;
  badge.className = "badge " +
    (route === "Cache local" ? "badge-green" :
     route === "Cloud API"   ? "badge-blue"  : "badge-red");
  document.getElementById("latency-badge").textContent =
    latency ? latency + "ms" : "—";
}

// ============================================================
//  CHAT — Send Message (appel API Flask)
// ============================================================
async function sendMessage() {
  const input = document.getElementById("chat-input");
  const text  = input.value.trim();
  if (!text) return;

  const btn = document.getElementById("send-btn");
  btn.disabled = true;
  input.value = ""; input.style.height = "auto";

  addUserMsg(text);
  showTyping();

  const threshold = parseInt(document.getElementById("threshold").value);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message:       text,
        threshold:     threshold,
        cloud_enabled: state.cloudEnabled,
        cache_enabled: state.cacheEnabled,
      }),
    });

    const data = await res.json();
    removeTyping();

    // ── Afficher la trace dans le journal ──
    if (data.log && Array.isArray(data.log)) {
      data.log.forEach(line => {
        const cls =
          line.includes("SENTIMENT") ? "log-pink"  :
          line.includes("CACHE")     ? "log-green" :
          line.includes("LOCAL")     ? "log-blue"  :
          line.includes("ROUTER")    ? "log-amber" :
          line.includes("CLOUD")     ? "log-blue"  :
          line.includes("DÉGRADÉ") || line.includes("ERREUR") ? "log-red" : "";
        addLog(line, cls);
      });
    }

    // ── Allumer l'étape correspondante ──
    const stepMap = {
      "Cache local":  "s-cache",
      "Cloud API":    "s-cloud",
      "Mode dégradé": "s-degraded",
    };
    lightStep(stepMap[data.route] || "s-local");

    // ── Bannière stress ──
    document.getElementById("stress-banner")
      .classList.toggle("show", !!data.stressed && state.sentimentEnabled);

    // ── Mise à jour du state ──
    state.totalRequests++;
    if (data.cached)           state.cacheHits++;
    if (data.route === "Cloud API") state.cloudCalls++;
    else                            state.localCalls++;
    state.latencies.push(data.latency_ms);

    state.history.push({
      q:       text,
      route:   data.route,
      lat:     data.latency_ms,
      conf:    data.confidence,
      stressed:data.stressed,
    });

    // ── Badge cache count ──
    document.getElementById("cache-count").textContent = state.cacheHits;

    addBotMsg(data.response, data.latency_ms, data.confidence, data.route);
    updateSidebarStats();
    setRouteDisplay(data.route, data.latency_ms);

  } catch (err) {
    removeTyping();
    addLog(`[ERREUR] ${err.message}`, "log-red");
    addBotMsg("Erreur de communication avec le serveur Flask.", 0, 0, "Erreur");
  }

  btn.disabled = false;
}

// ============================================================
//  SIDEBAR STATS
// ============================================================
function updateSidebarStats() {
  document.getElementById("s-total").textContent = state.totalRequests;
  document.getElementById("s-cache-hits").textContent = state.cacheHits;

  const avg = state.latencies.length
    ? Math.round(state.latencies.reduce((a, b) => a + b, 0) / state.latencies.length)
    : null;
  document.getElementById("s-latency").textContent = avg ? avg + "ms" : "—";

  const avgConf = state.history.length
    ? Math.round(state.history.reduce((a, h) => a + h.conf, 0) / state.history.length)
    : null;
  document.getElementById("s-conf").textContent = avgConf ? avgConf + "%" : "—";
}

// ============================================================
//  DASHBOARD
// ============================================================
function updateDashboard() {
  const total = state.totalRequests;
  document.getElementById("d-total").textContent = total;
  document.getElementById("d-cloud-calls").textContent = state.cloudCalls;

  const avg = state.latencies.length
    ? Math.round(state.latencies.reduce((a, b) => a + b, 0) / state.latencies.length)
    : null;
  document.getElementById("d-latency").textContent = avg ?? "—";

  const cacheRate = total ? Math.round(state.cacheHits / total * 100) : null;
  document.getElementById("d-cache-rate").textContent =
    cacheRate !== null ? cacheRate + "%" : "—";

  // Donut
  document.getElementById("donut-center").textContent = total;
  const cacheP = total ? Math.round(state.cacheHits / total * 100) : 0;
  const cloudP = total ? Math.round(state.cloudCalls / total * 100) : 0;
  const localP = Math.max(0, 100 - cacheP - cloudP);
  document.getElementById("leg-cache").textContent = cacheP + "%";
  document.getElementById("leg-cloud").textContent = cloudP + "%";
  document.getElementById("leg-local").textContent = localP + "%";

  const circ     = 2 * Math.PI * 40;
  const cacheLen = circ * cacheP / 100;
  const cloudLen = circ * cloudP / 100;
  document.getElementById("donut-cache")
    .setAttribute("stroke-dasharray", `${cacheLen} ${circ - cacheLen}`);
  document.getElementById("donut-cloud")
    .setAttribute("stroke-dasharray", `${cloudLen} ${circ - cloudLen}`);
  document.getElementById("donut-cloud")
    .setAttribute("stroke-dashoffset", -cacheLen);

  updateBarChart();
  updateHistoryTable();
}

function updateBarChart() {
  const el = document.getElementById("latency-chart");
  if (!state.latencies.length) return;
  const recent = state.latencies.slice(-10);
  const max    = Math.max(...recent, 1);
  const colors = ["#3b82f6","#10b981","#f59e0b","#ec4899",
                  "#60a5fa","#10b981","#3b82f6","#f59e0b","#10b981","#3b82f6"];
  el.innerHTML = recent.map((l, i) => `
    <div class="bar-wrap">
      <div class="bar" style="height:${Math.round(l / max * 100)}%;background:${colors[i]};"></div>
      <div class="bar-lbl">${l}</div>
    </div>
  `).join("");
}

function updateHistoryTable() {
  const tbody = document.getElementById("history-table");
  if (!state.history.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="table-empty">Aucune requête encore</td></tr>`;
    return;
  }
  tbody.innerHTML = state.history.slice().reverse().slice(0, 15).map((h, i) => {
    const color = ROUTE_COLORS[h.route] || "var(--muted)";
    const q     = h.q.length > 45 ? h.q.substring(0, 45) + "…" : h.q;
    return `<tr>
      <td style="color:var(--faint);font-family:var(--ff-mono)">${state.history.length - i}</td>
      <td title="${escHtml(h.q)}">${escHtml(q)}</td>
      <td><span style="color:${color};font-family:var(--ff-mono);font-size:11px">${h.route}</span></td>
      <td style="font-family:var(--ff-mono)">${h.lat}ms</td>
      <td style="font-family:var(--ff-mono)">${h.conf}%</td>
      <td>${h.stressed
            ? `<span style="color:var(--pink)">✓</span>`
            : `<span style="color:var(--faint)">—</span>`}</td>
    </tr>`;
  }).join("");
}

// ============================================================
//  PLANNING (appel API Flask)
// ============================================================
async function generatePlanning() {
  const subjects = document.getElementById("pl-subjects").value || "Matières générales";
  const duration = document.getElementById("pl-duration").value;
  const goal     = document.getElementById("pl-goal").value;
  const extra    = document.getElementById("pl-extra").value;

  const btn    = document.getElementById("plan-btn");
  const result = document.getElementById("ai-planning-result");
  const output = document.getElementById("planning-output");

  btn.disabled = true;
  btn.textContent = "⏳ Génération en cours...";
  result.style.display = "block";
  output.textContent = "Génération du planning par Claude…";

  try {
    const res = await fetch("/api/planning", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subjects, duration, goal, extra }),
    });
    const data = await res.json();
    output.textContent = data.planning || "Erreur de génération.";
  } catch (e) {
    output.textContent =
      "Serveur inaccessible.\n\nExemple de planning :\n\n" +
      "Lundi   : 2h Machine Learning (théorie)\n" +
      "Mardi   : 2h Cybersécurité (exercices)\n" +
      "Mercredi: 2h Edge Computing (projet)\n" +
      "…\n\nLancez le serveur Flask pour activer le cloud.";
  }

  btn.disabled = false;
  btn.innerHTML = "<span>✨</span> Générer avec Claude";
}

// ============================================================
//  CALENDAR
// ============================================================
let currentMonth = new Date().getMonth();
let currentYear  = new Date().getFullYear();

const EXAM_DAYS  = [15, 22, 28];
const EVENT_DAYS = [3, 7, 10, 14, 18, 24];

function renderCalendar() {
  const months = ["Janvier","Février","Mars","Avril","Mai","Juin",
                  "Juillet","Août","Septembre","Octobre","Novembre","Décembre"];
  document.getElementById("cal-month-label").textContent =
    `${months[currentMonth]} ${currentYear}`;

  const grid  = document.getElementById("cal-grid");
  const days  = ["LUN","MAR","MER","JEU","VEN","SAM","DIM"];
  const today = new Date();

  grid.innerHTML = days.map(d =>
    `<div class="cal-day-label">${d}</div>`
  ).join("");

  const first    = new Date(currentYear, currentMonth, 1);
  let startDay   = first.getDay() - 1;
  if (startDay < 0) startDay = 6;

  const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
  const prevDays    = new Date(currentYear, currentMonth, 0).getDate();

  for (let i = startDay - 1; i >= 0; i--) {
    grid.innerHTML += `<div class="cal-day other-month">${prevDays - i}</div>`;
  }

  for (let d = 1; d <= daysInMonth; d++) {
    const isToday =
      d === today.getDate() &&
      currentMonth === today.getMonth() &&
      currentYear  === today.getFullYear();
    const isExam  = EXAM_DAYS.includes(d);
    const hasEvt  = EVENT_DAYS.includes(d);
    grid.innerHTML +=
      `<div class="cal-day ${isToday ? "today" : ""} ${isExam ? "exam" : ""} ${hasEvt && !isExam ? "has-event" : ""}">${d}</div>`;
  }
}

function changeMonth(dir) {
  currentMonth += dir;
  if (currentMonth > 11) { currentMonth = 0; currentYear++; }
  if (currentMonth < 0)  { currentMonth = 11; currentYear--; }
  renderCalendar();
}

// ============================================================
//  INIT
// ============================================================
renderCalendar();
