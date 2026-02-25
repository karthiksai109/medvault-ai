"""MedVault AI — Live Clinical Dashboard

Dark, professional healthcare dashboard showing:
- Agent status and uptime
- Clinical case processing stats
- Venice AI endpoint usage with clinical purpose labels
- Smart router decisions (PHI → Venice, structured → AkashML)
- Encrypted pipeline status
- Processed case reports with privacy indicators
"""
import time
import structlog
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

logger = structlog.get_logger()

app = FastAPI(title="MedVault AI", docs_url=None, redoc_url=None)

# Will be set by main.py
_db = None
_crypto = None


def init_dashboard(db, crypto):
    global _db, _crypto
    _db = db
    _crypto = crypto


VENICE_ENDPOINT_LABELS = {
    "chat/completions": {"label": "Private Clinical Analysis", "icon": "🔒", "color": "#00e5ff"},
    "images/generations": {"label": "Clinical Summary Cards", "icon": "🖼️", "color": "#e040fb"},
    "audio/speech": {"label": "Patient Audio Explanations", "icon": "🔊", "color": "#76ff03"},
    "embeddings": {"label": "Case Similarity Search", "icon": "🔗", "color": "#ffab40"},
    "vision": {"label": "Lab Report / Image Reading", "icon": "👁️", "color": "#ff5252"},
}


@app.get("/health")
def health():
    return {"status": "healthy", "uptime_seconds": round(time.time() - _start, 1) if _start else 0}


_start = time.time()


@app.get("/api/stats")
def api_stats():
    if not _db:
        return {"error": "not initialized"}
    return JSONResponse(_db.get_stats())


@app.get("/api/cases")
def api_cases():
    if not _db or not _crypto:
        return {"error": "not initialized"}
    cases = _db.get_cases()
    decrypted = []
    for c in cases[-20:]:
        d = _crypto.decrypt_case(c)
        decrypted.append({
            "case_id": d.get("case_id"),
            "severity": d.get("severity"),
            "patient_summary": (d.get("patient_summary", "")[:120] + "...") if d.get("patient_summary") else "",
            "clinical_question": (d.get("clinical_question", "")[:150] + "...") if d.get("clinical_question") else "",
            "venice_endpoints_used": d.get("venice_endpoints_used", []),
            "routed_tasks": d.get("routed_tasks", []),
            "why_privacy_matters": d.get("why_privacy_matters", ""),
            "proposed_drug": d.get("proposed_drug", ""),
            "icd10_codes": (d.get("icd10_codes", "")[:200]) if d.get("icd10_codes") else "",
            "has_audio": bool(d.get("patient_audio_path")),
            "has_image": bool(d.get("clinical_card_path")),
            "has_embedding": bool(d.get("embedding_dims")),
            "similar_cases": d.get("similar_cases", []),
            "encrypted": c.get("_encrypted", False),
        })
    return JSONResponse(decrypted)


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(DASHBOARD_HTML)


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MedVault AI — Private Clinical Intelligence</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    font-family:'Inter',system-ui,sans-serif; background:#0a0e17; color:#c8d6e5;
    min-height:100vh; overflow-x:hidden;
  }
  a { color:#00e5ff; text-decoration:none; }

  /* Header */
  .header {
    display:flex; justify-content:space-between; align-items:center;
    padding:18px 32px; border-bottom:1px solid #1a2233;
    background:linear-gradient(90deg,#0a0e17 0%,#0f1923 100%);
  }
  .logo { display:flex; align-items:center; gap:12px; }
  .logo h1 { font-size:22px; font-weight:800; color:#e0f7fa; letter-spacing:-0.5px; }
  .logo h1 span { color:#00e5ff; }
  .live-badge {
    background:#00e676; color:#0a0e17; font-size:10px; font-weight:700;
    padding:3px 10px; border-radius:3px; text-transform:uppercase; letter-spacing:1px;
    animation: pulse 2s infinite;
  }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.6} }
  .header-sub { font-size:12px; color:#546e7a; letter-spacing:0.5px; }

  /* Stats Row */
  .stats-row {
    display:grid; grid-template-columns:repeat(6,1fr); gap:12px;
    padding:20px 32px;
  }
  .stat-card {
    background:#111927; border:1px solid #1a2d42; border-radius:8px; padding:16px;
  }
  .stat-label { font-size:10px; color:#546e7a; text-transform:uppercase; letter-spacing:1px; margin-bottom:6px; }
  .stat-value { font-size:28px; font-weight:800; color:#e0f7fa; }
  .stat-sub { font-size:11px; color:#455a64; margin-top:4px; }

  /* Privacy Banner */
  .privacy-banner {
    margin:0 32px 16px; padding:14px 20px; border-radius:8px;
    background:linear-gradient(90deg,#1b2838 0%,#0d2137 100%);
    border:1px solid #00e5ff33; display:flex; align-items:center; gap:12px;
  }
  .privacy-icon { font-size:20px; }
  .privacy-text { font-size:12px; color:#80cbc4; }
  .privacy-text strong { color:#00e5ff; }

  /* Sections */
  .section { padding:0 32px 20px; }
  .section-title {
    font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:2px;
    color:#37474f; margin-bottom:12px; padding-bottom:8px; border-bottom:1px solid #1a2233;
  }

  /* Venice Endpoints */
  .endpoints-grid { display:flex; flex-wrap:wrap; gap:10px; margin-bottom:8px; }
  .endpoint-chip {
    display:flex; align-items:center; gap:8px; padding:10px 16px;
    border-radius:6px; font-size:12px; font-weight:600;
    background:#111927; border:1px solid #1a2d42; transition:all 0.3s;
  }
  .endpoint-chip.active { border-color:var(--chip-color); box-shadow:0 0 12px var(--chip-color)33; }
  .endpoint-chip .ep-icon { font-size:16px; }
  .endpoint-chip .ep-name { color:#78909c; font-size:10px; font-family:monospace; }
  .endpoint-chip .ep-label { color:#e0f7fa; }
  .endpoint-chip.active .ep-label { color:var(--chip-color); }

  /* Why Not OpenAI Box */
  .why-box {
    margin:0 32px 20px; padding:16px 20px; border-radius:8px;
    background:#1a1020; border:1px solid #e040fb33;
  }
  .why-box h3 { font-size:13px; color:#e040fb; margin-bottom:8px; font-weight:700; }
  .why-box ul { list-style:none; }
  .why-box li { font-size:12px; color:#b0bec5; padding:4px 0; }
  .why-box li::before { content:'✗ '; color:#ff5252; font-weight:bold; }
  .why-box li.yes::before { content:'✓ '; color:#00e676; }

  /* Router Stats */
  .router-row { display:flex; gap:12px; margin-bottom:16px; flex-wrap:wrap; }
  .router-stat {
    padding:8px 16px; border-radius:6px; font-size:12px; font-weight:600;
    background:#111927; border:1px solid #1a2d42;
  }
  .router-stat .r-label { color:#546e7a; font-size:10px; }
  .router-stat .r-value { color:#e0f7fa; font-size:18px; font-weight:800; }
  .router-stat.venice .r-value { color:#00e5ff; }
  .router-stat.akash .r-value { color:#76ff03; }
  .router-stat.phi .r-value { color:#ff5252; }

  /* Severity Bar */
  .severity-bar {
    display:grid; grid-template-columns:repeat(4,1fr); gap:0; margin-bottom:20px;
    border-radius:6px; overflow:hidden;
  }
  .sev-cell {
    text-align:center; padding:10px; font-size:13px; font-weight:700;
    border:1px solid #1a2233;
  }
  .sev-critical { background:#b71c1c22; color:#ff5252; }
  .sev-high { background:#e6510022; color:#ff9100; }
  .sev-moderate { background:#f9a82522; color:#ffd740; }
  .sev-low { background:#2e7d3222; color:#69f0ae; }

  /* Cases Table */
  .cases-table { width:100%; border-collapse:collapse; }
  .cases-table th {
    text-align:left; padding:10px 12px; font-size:10px; color:#37474f;
    text-transform:uppercase; letter-spacing:1px; border-bottom:1px solid #1a2d42;
  }
  .cases-table td {
    padding:12px; font-size:12px; border-bottom:1px solid #111927; vertical-align:top;
  }
  .cases-table tr:hover { background:#111927; }
  .sev-badge {
    display:inline-block; padding:3px 10px; border-radius:3px;
    font-size:10px; font-weight:700; text-transform:uppercase;
  }
  .sev-badge.CRITICAL { background:#b71c1c44; color:#ff5252; }
  .sev-badge.HIGH { background:#e6510033; color:#ff9100; }
  .sev-badge.MODERATE { background:#f9a82533; color:#ffd740; }
  .sev-badge.LOW { background:#2e7d3233; color:#69f0ae; }
  .feature-icons { display:flex; gap:6px; font-size:14px; }
  .feature-icon { opacity:0.3; }
  .feature-icon.active { opacity:1; }
  .privacy-reason { font-size:11px; color:#ef9a9a; font-style:italic; margin-top:4px; }
  .routing-tags { display:flex; gap:4px; flex-wrap:wrap; margin-top:4px; }
  .route-tag {
    font-size:9px; padding:2px 6px; border-radius:3px; font-weight:600;
  }
  .route-tag.venice { background:#00e5ff22; color:#00e5ff; }
  .route-tag.akashml { background:#76ff0322; color:#76ff03; }

  .footer {
    text-align:center; padding:20px; font-size:11px; color:#263238;
    border-top:1px solid #1a2233; margin-top:20px;
  }
</style>
</head>
<body>

<div class="header">
  <div class="logo">
    <h1><span>Med</span>Vault AI <span class="live-badge">LIVE</span></h1>
  </div>
  <div class="header-sub">privacy-first clinical intelligence · venice ai · akash network · encrypted pipeline</div>
</div>

<div class="stats-row" id="statsRow">
  <div class="stat-card"><div class="stat-label">Status</div><div class="stat-value" id="sStatus">—</div><div class="stat-sub" id="sUptime"></div></div>
  <div class="stat-card"><div class="stat-label">Cases Processed</div><div class="stat-value" id="sCases">0</div><div class="stat-sub">clinical reports</div></div>
  <div class="stat-card"><div class="stat-label">Venice Calls</div><div class="stat-value" id="sVenice" style="color:#00e5ff">0</div><div class="stat-sub">PHI-protected</div></div>
  <div class="stat-card"><div class="stat-label">AkashML Calls</div><div class="stat-value" id="sAkash" style="color:#76ff03">0</div><div class="stat-sub">structured output</div></div>
  <div class="stat-card"><div class="stat-label">PHI Protected</div><div class="stat-value" id="sPhi" style="color:#ff5252">0</div><div class="stat-sub">zero retention</div></div>
  <div class="stat-card"><div class="stat-label">Restarts</div><div class="stat-value" id="sRestarts">0</div><div class="stat-sub">state persisted</div></div>
</div>

<div class="privacy-banner">
  <div class="privacy-icon">🔐</div>
  <div class="privacy-text">
    <strong>HIPAA-Grade Encrypted Pipeline</strong> — All patient data encrypted at rest.
    Venice AI = zero data retention. No PHI ever touches OpenAI, Google, or Anthropic.
    Decryption only in-memory during active analysis. Akash decentralized storage.
  </div>
</div>

<div class="section">
  <div class="section-title">Venice AI Endpoints — Each Serving a Clinical Purpose</div>
  <div class="endpoints-grid" id="endpointsGrid"></div>
</div>

<div class="why-box">
  <h3>Why Venice AI, Not OpenAI?</h3>
  <ul>
    <li>OpenAI retains patient data for 30 days minimum — HIPAA liability</li>
    <li>OpenAI's content policy blocks discussion of overdose thresholds, drug abuse scenarios</li>
    <li>OpenAI requires enterprise BAA ($100K+/yr) for HIPAA compliance</li>
    <li class="yes">Venice AI = zero data retention — data deleted after response</li>
    <li class="yes">Venice uncensored — analyzes ANY clinical scenario without content filtering</li>
    <li class="yes">Akash decentralized compute — no single point of data concentration</li>
  </ul>
</div>

<div class="section">
  <div class="section-title">Smart Clinical Router</div>
  <div class="router-row" id="routerRow"></div>
</div>

<div class="section">
  <div class="severity-bar">
    <div class="sev-cell sev-critical">CRITICAL <span id="sevCrit">0</span></div>
    <div class="sev-cell sev-high">HIGH <span id="sevHigh">0</span></div>
    <div class="sev-cell sev-moderate">MODERATE <span id="sevMod">0</span></div>
    <div class="sev-cell sev-low">LOW <span id="sevLow">0</span></div>
  </div>
</div>

<div class="section">
  <div class="section-title">Clinical Case Reports</div>
  <table class="cases-table">
    <thead>
      <tr>
        <th>Case ID</th>
        <th>Severity</th>
        <th>Patient Summary</th>
        <th>Routing</th>
        <th>Features</th>
        <th>Why Privacy Matters</th>
      </tr>
    </thead>
    <tbody id="casesBody"></tbody>
  </table>
</div>

<div class="footer">medvault ai · akash x venice ai open agents hackathon 2026 · built by karthik</div>

<script>
const EP_META = {
  "chat/completions": {icon:"🔒", label:"Private Clinical Analysis", color:"#00e5ff"},
  "images/generations": {icon:"🖼️", label:"Clinical Summary Cards", color:"#e040fb"},
  "audio/speech": {icon:"🔊", label:"Patient Audio Explanations", color:"#76ff03"},
  "embeddings": {icon:"🔗", label:"Case Similarity Search", color:"#ffab40"},
  "vision": {icon:"👁️", label:"Lab Report / Image Reading", color:"#ff5252"},
};

async function refresh() {
  try {
    const [statsR, casesR] = await Promise.all([
      fetch('/api/stats').then(r=>r.json()),
      fetch('/api/cases').then(r=>r.json()),
    ]);
    // Stats
    const st = statsR;
    const state = (st.agent_state||'initializing').split(' ')[0].toUpperCase();
    document.getElementById('sStatus').textContent = state;
    document.getElementById('sUptime').textContent = st.uptime_seconds ? Math.round(st.uptime_seconds)+'s uptime' : '';
    document.getElementById('sCases').textContent = st.total_cases_processed||0;
    document.getElementById('sRestarts').textContent = st.restart_count||0;

    const rs = st.router_stats||{};
    document.getElementById('sVenice').textContent = rs.venice_calls||0;
    document.getElementById('sAkash').textContent = rs.akashml_calls||0;
    document.getElementById('sPhi').textContent = rs.phi_protected||0;

    // Severity
    const sc = st.severity_counts||{};
    document.getElementById('sevCrit').textContent = sc.CRITICAL||0;
    document.getElementById('sevHigh').textContent = sc.HIGH||0;
    document.getElementById('sevMod').textContent = sc.MODERATE||0;
    document.getElementById('sevLow').textContent = sc.LOW||0;

    // Venice endpoints
    const active = new Set(st.venice_endpoints_used||[]);
    const grid = document.getElementById('endpointsGrid');
    grid.innerHTML = '';
    for (const [ep, meta] of Object.entries(EP_META)) {
      const isActive = active.has(ep);
      const chip = document.createElement('div');
      chip.className = 'endpoint-chip' + (isActive?' active':'');
      chip.style.setProperty('--chip-color', meta.color);
      chip.innerHTML = `<span class="ep-icon">${meta.icon}</span><div><div class="ep-label">${meta.label}</div><div class="ep-name">${ep}</div></div>`;
      grid.appendChild(chip);
    }

    // Router
    const rr = document.getElementById('routerRow');
    rr.innerHTML = `
      <div class="router-stat venice"><div class="r-label">Venice (PHI-safe)</div><div class="r-value">${rs.venice_calls||0}</div></div>
      <div class="router-stat akash"><div class="r-label">AkashML (efficient)</div><div class="r-value">${rs.akashml_calls||0}</div></div>
      <div class="router-stat phi"><div class="r-label">PHI Operations Protected</div><div class="r-value">${rs.phi_protected||0}</div></div>
      <div class="router-stat"><div class="r-label">Tokens Saved Est.</div><div class="r-value" style="color:#ffd740">~${rs.tokens_saved_estimate||0}</div></div>
    `;

    // Cases
    const tbody = document.getElementById('casesBody');
    tbody.innerHTML = '';
    for (const c of casesR.reverse()) {
      const eps = c.venice_endpoints_used||[];
      const tasks = c.routed_tasks||[];
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td style="font-family:monospace;color:#80cbc4;font-weight:600">${c.case_id}</td>
        <td><span class="sev-badge ${c.severity}">${c.severity}</span></td>
        <td style="max-width:250px">
          <div style="color:#b0bec5">${c.patient_summary||''}</div>
          <div style="color:#78909c;font-size:11px;margin-top:4px">${c.clinical_question||''}</div>
        </td>
        <td>
          <div class="routing-tags">
            ${tasks.map(t=>`<span class="route-tag ${t.provider}">${t.task} → ${t.provider}</span>`).join('')}
          </div>
        </td>
        <td>
          <div class="feature-icons">
            <span class="feature-icon ${c.encrypted?'active':''}" title="Encrypted">🔐</span>
            <span class="feature-icon ${c.has_image?'active':''}" title="Clinical Card">🖼️</span>
            <span class="feature-icon ${c.has_audio?'active':''}" title="Patient Audio">🔊</span>
            <span class="feature-icon ${c.has_embedding?'active':''}" title="Embedded">🔗</span>
          </div>
        </td>
        <td>
          <div class="privacy-reason">${c.why_privacy_matters||''}</div>
        </td>
      `;
      tbody.appendChild(tr);
    }
  } catch(e) { console.error('refresh error', e); }
}

refresh();
setInterval(refresh, 15000);
</script>
</body>
</html>"""
