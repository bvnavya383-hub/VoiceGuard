
"""VoiceGuard Cybersecurity Command Center web interface."""
from __future__ import annotations

import json
import os
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .cli import train_judge
from .auditor import audit_call, evidence
from .models import Call


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#070b18">
<title>VoiceGuard | Cybersecurity Command Center</title>

<style>
:root {
  --bg:#070b18;
  --panel:rgba(17,27,51,.92);
  --panel2:#0c1730;
  --line:rgba(137,166,255,.17);
  --blue:#62b5ff;
  --cyan:#61e6df;
  --purple:#a68cff;
  --red:#ff829d;
  --green:#65e5bd;
  --text:#f3f6ff;
  --muted:#9baac8;
}

* {
  box-sizing:border-box;
}

html {
  scroll-behavior:smooth;
}

body {
  margin:0;
  color:var(--text);
  font-family:Inter,"Segoe UI",Arial,sans-serif;
  background:
    radial-gradient(ellipse at 8% 0%,#173e7d 0,transparent 32%),
    radial-gradient(ellipse at 95% 12%,#432061 0,transparent 30%),
    var(--bg);
  min-height:100vh;
}

body:before {
  content:"";
  position:fixed;
  inset:0;
  pointer-events:none;
  opacity:.12;
  background-image:radial-gradient(#9fc3ff 1px,transparent 1px);
  background-size:32px 32px;
  z-index:-1;
}

a {
  color:inherit;
  text-decoration:none;
}

button {
  font:inherit;
}

button:disabled {
  opacity:.45;
  cursor:not-allowed;
  transform:none;
}

header {
  position:sticky;
  top:0;
  z-index:20;
  display:flex;
  align-items:center;
  justify-content:space-between;
  padding:14px 5%;
  background:#070b18ed;
  border-bottom:1px solid var(--line);
  backdrop-filter:blur(18px);
}

.brand {
  display:flex;
  align-items:center;
  gap:11px;
  font-size:21px;
  font-weight:850;
  letter-spacing:-.6px;
}

.logo {
  width:40px;
  height:40px;
  display:grid;
  place-items:center;
  border-radius:13px;
  background:linear-gradient(135deg,#269aff,#8557ff);
  box-shadow:0 0 25px #468bff70;
  font-size:21px;
}

.brand span {
  color:var(--cyan);
}

nav {
  display:flex;
  gap:23px;
  align-items:center;
  color:#bdc9e1;
  font-size:12px;
}

nav a:hover {
  color:white;
}

.live {
  border:1px solid #52d9b344;
  background:#32c99a12;
  color:#9debd5;
  border-radius:30px;
  padding:8px 12px;
  white-space:nowrap;
}

.pulse {
  display:inline-block;
  width:7px;
  height:7px;
  border-radius:50%;
  background:var(--green);
  box-shadow:0 0 10px var(--green);
  margin-right:7px;
}

main {
  width:min(1220px,93%);
  margin:auto;
  padding:34px 0 70px;
}

.hero {
  display:grid;
  grid-template-columns:1.2fr .8fr;
  gap:28px;
  align-items:center;
  padding:28px 0 34px;
}

.eyebrow {
  color:var(--cyan);
  font-size:11px;
  font-weight:800;
  letter-spacing:2px;
  text-transform:uppercase;
}

h1 {
  font-size:clamp(36px,5vw,62px);
  line-height:1.05;
  letter-spacing:-2px;
  margin:16px 0;
}

h1 span {
  background:linear-gradient(90deg,var(--blue),var(--purple),var(--cyan));
  -webkit-background-clip:text;
  color:transparent;
}

.hero p {
  color:var(--muted);
  max-width:620px;
  line-height:1.8;
  font-size:14px;
}

.hero-actions {
  display:flex;
  gap:12px;
  flex-wrap:wrap;
  margin-top:24px;
}

.btn {
  border:1px solid var(--line);
  border-radius:11px;
  padding:12px 18px;
  color:white;
  background:#172849;
  cursor:pointer;
  font-weight:700;
  font-size:12px;
  transition:.2s;
}

.btn.primary {
  background:linear-gradient(120deg,#268ff0,#7955ed);
  border:0;
  box-shadow:0 8px 25px #377be944;
}

.btn:hover:not(:disabled) {
  transform:translateY(-2px);
  filter:brightness(1.15);
}

.shield-card {
  position:relative;
  min-height:280px;
  display:grid;
  place-items:center;
  border:1px solid var(--line);
  border-radius:24px;
  background:linear-gradient(145deg,#152b50aa,#17132eaa);
  overflow:hidden;
  box-shadow:0 20px 70px #0005;
}

.shield-ring {
  width:170px;
  height:170px;
  border-radius:50%;
  display:grid;
  place-items:center;
  border:1px solid #62b5ff66;
  box-shadow:0 0 45px #368dff33,inset 0 0 35px #368dff22;
  animation:glow 3s infinite alternate;
}

.shield-icon {
  font-size:76px;
  filter:drop-shadow(0 0 20px #62b5ff);
}

.shield-card.scanning .shield-ring {
  animation:scanPulse .8s infinite alternate;
  border-color:var(--cyan);
}

.shield-card.danger .shield-ring {
  border-color:var(--red);
  box-shadow:0 0 45px #ff829d55;
}

.shield-card.safe .shield-ring {
  border-color:var(--green);
  box-shadow:0 0 45px #65e5bd55;
}

@keyframes glow {
  from {
    transform:scale(.97);
    box-shadow:0 0 25px #368dff22;
  }
  to {
    transform:scale(1.04);
    box-shadow:0 0 55px #368dff66;
  }
}

@keyframes scanPulse {
  from {transform:scale(.96);filter:brightness(1);}
  to {transform:scale(1.07);filter:brightness(1.5);}
}

.shield-status {
  position:absolute;
  bottom:22px;
  color:var(--green);
  font-size:11px;
  letter-spacing:1.5px;
  font-weight:800;
  text-align:center;
}

.section-title {
  display:flex;
  justify-content:space-between;
  align-items:end;
  gap:15px;
  margin:32px 0 16px;
}

.section-title h2 {
  margin:0;
  font-size:21px;
}

.section-title p {
  color:var(--muted);
  margin:6px 0 0;
  font-size:12px;
}

.metrics {
  display:grid;
  grid-template-columns:repeat(4,1fr);
  gap:14px;
}

.metric {
  padding:20px;
  border:1px solid var(--line);
  border-radius:16px;
  background:var(--panel);
  min-width:0;
  transition:transform .2s,border-color .2s;
}

.metric:hover {
  transform:translateY(-3px);
  border-color:#62b5ff66;
}

.metric-label {
  color:var(--muted);
  font-size:11px;
  text-transform:uppercase;
  letter-spacing:1px;
}

.metric-value {
  font-size:30px;
  font-weight:850;
  margin-top:12px;
}

.metric-note {
  color:var(--muted);
  font-size:11px;
  margin-top:7px;
}

.metric.blue .metric-value {color:var(--blue);}
.metric.red .metric-value {color:var(--red);}
.metric.green .metric-value {color:var(--green);}
.metric.purple .metric-value {color:var(--purple);}

.panel {
  border:1px solid var(--line);
  background:var(--panel);
  border-radius:17px;
  padding:21px;
  min-width:0;
}

.feature-grid {
  display:grid;
  grid-template-columns:repeat(3,1fr);
  gap:14px;
}

.feature {
  border:1px solid var(--line);
  border-radius:15px;
  padding:18px;
  background:#0c1730cc;
  min-width:0;
  transition:transform .2s,border-color .2s;
}

.feature:hover {
  transform:translateY(-3px);
  border-color:#62b5ff66;
}

.feature-icon {
  font-size:24px;
  margin-bottom:12px;
}

.feature h3 {
  font-size:14px;
  margin:0 0 8px;
}

.feature p {
  color:var(--muted);
  font-size:12px;
  line-height:1.7;
  margin:0;
}

.upload-area {
  border:1px dashed #62b5ff77;
  border-radius:16px;
  padding:30px 18px;
  text-align:center;
  background:#10234766;
  cursor:pointer;
  transition:.2s;
}

.upload-area:hover,
.upload-area.dragover {
  background:#1b3560aa;
  border-color:var(--cyan);
}

.upload-icon {
  font-size:35px;
  margin-bottom:10px;
}

.upload-area h3 {
  margin:8px 0;
  font-size:16px;
}

.upload-area p {
  color:var(--muted);
  font-size:12px;
}

#fileInput {
  display:none;
}

.file-name {
  color:var(--cyan);
  font-size:12px;
  margin-top:12px;
  overflow-wrap:anywhere;
}

.progress-wrap {
  height:7px;
  background:#ffffff12;
  border-radius:20px;
  overflow:hidden;
  margin-top:18px;
}

.progress-bar {
  height:100%;
  width:0;
  background:linear-gradient(90deg,var(--blue),var(--purple),var(--cyan));
  transition:width .4s;
}

.status-message {
  color:var(--muted);
  font-size:12px;
  margin-top:12px;
}

.analytics-grid {
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:15px;
}

.chart-row {
  display:grid;
  grid-template-columns:90px 1fr 35px;
  align-items:center;
  gap:10px;
  margin:15px 0;
  font-size:11px;
  color:var(--muted);
}

.bar-track {
  height:9px;
  background:#ffffff12;
  border-radius:20px;
  overflow:hidden;
}

.bar-fill {
  height:100%;
  width:0;
  border-radius:20px;
  background:linear-gradient(90deg,var(--blue),var(--purple));
  transition:width .6s;
}

.gauge {
  width:170px;
  height:170px;
  border-radius:50%;
  margin:15px auto;
  display:grid;
  place-items:center;
  background:conic-gradient(var(--red) 0deg,#ffffff12 0deg);
  position:relative;
}

.gauge:before {
  content:"";
  position:absolute;
  width:135px;
  height:135px;
  border-radius:50%;
  background:#101a32;
}

.gauge-content {
  z-index:1;
  text-align:center;
}

.gauge-content strong {
  display:block;
  font-size:30px;
}

.gauge-content span {
  font-size:10px;
  color:var(--muted);
}

.event {
  border-left:2px solid #62b5ff66;
  padding:4px 0 18px 17px;
  margin-left:7px;
  position:relative;
}

.event:before {
  content:"";
  position:absolute;
  left:-6px;
  top:5px;
  width:10px;
  height:10px;
  border-radius:50%;
  background:var(--blue);
  box-shadow:0 0 12px var(--blue);
}



@media(max-width:850px) {
  .hero {
    grid-template-columns:1fr;
  }

  .metrics {
    grid-template-columns:repeat(2,1fr);
  }

  .feature-grid {
    grid-template-columns:repeat(2,1fr);
  }
}

@media(max-width:600px) {
  header {
    padding:12px 4%;
  }

  nav {
    gap:10px;
    font-size:10px;
  }

  nav a:nth-child(2),
  nav a:nth-child(3) {
    display:none;
  }

  main {
    width:92%;
  }

  .metrics,
  .feature-grid,
  .analytics-grid {
    grid-template-columns:1fr;
  }

  h1 {
    font-size:39px;
  }

  .chart-row {
    grid-template-columns:75px 1fr 25px;
  }

  .section-title h2 {
    font-size:18px;
  }
}

@media(prefers-reduced-motion:reduce) {
  *,
  *:before,
  *:after {
    animation-duration:.01ms !important;
    scroll-behavior:auto !important;
    transition-duration:.01ms !important;
  }
}

</style>
</head>

<body>

<header>
  <div class="brand">
    <div class="logo">🛡️</div>
    Voice<span>Guard</span>
  </div>

  <nav>
    <a href="#dashboard">Dashboard</a>
    <a href="#analytics">Analytics</a>
    <a href="#investigation">Investigation</a>
    <span class="live"><i class="pulse"></i>SYSTEM ONLINE</span>
  </nav>
</header>

<main id="dashboard">

<section class="hero">
  <div>
    <div class="eyebrow">AI SECURITY • SAFETY • MONITORING</div>

    <h1>
      Secure AI.<br>
      <span>Protect Every Voice.</span>
    </h1>

    <p>
      VoiceGuard is an AI voice-agent safety and invariant verification
      platform. It analyzes conversations, detects policy violations,
      and provides evidence to support security investigations.
    </p>

    <div class="hero-actions">
      <a href="#audit" class="btn primary">Start Security Audit →</a>
      <a href="#analytics" class="btn">View Analytics</a>
    </div>
  </div>

  <div class="shield-card" id="shieldCard">
    <div class="shield-ring">
      <div class="shield-icon">🛡️</div>
    </div>

    <div class="shield-status" id="shieldStatus">
      ● SHIELD STANDBY
    </div>
  </div>
</section>

<div class="section-title">
  <div>
    <h2>Security Command Center</h2>
    <p>Overview of the latest conversation audit</p>
  </div>

  <span class="live" id="systemStatus">
    <i class="pulse"></i>READY
  </span>
</div>

<section class="metrics">
  <div class="metric blue">
    <div class="metric-label">Total Calls</div>
    <div class="metric-value" id="totalCalls">0</div>
    <div class="metric-note">Calls analyzed</div>
  </div>

  <div class="metric red">
    <div class="metric-label">Flagged Calls</div>
    <div class="metric-value" id="flaggedCalls">0</div>
    <div class="metric-note">Calls requiring review</div>
  </div>

  <div class="metric green">
    <div class="metric-label">Clean Calls</div>
    <div class="metric-value" id="cleanCalls">0</div>
    <div class="metric-note">No violations detected</div>
  </div>

  <div class="metric purple">
    <div class="metric-label">Flag Rate</div>
    <div class="metric-value" id="flagRate">0%</div>
    <div class="metric-note">Flagged calls / total calls</div>
  </div>
</section>

<div class="section-title">
  <div>
    <h2>Security Capabilities</h2>
    <p>Core modules of the VoiceGuard platform</p>
  </div>
</div>

<section class="feature-grid">
  <div class="feature">
    <div class="feature-icon">🛡️</div>
    <h3>Live AI Safety Shield</h3>
    <p>Visualizes the security scan and highlights audit results.</p>
  </div>

  <div class="feature">
    <div class="feature-icon">📊</div>
    <h3>Risk Analytics</h3>
    <p>Summarizes violations and flagged-call percentages.</p>
  </div>

  <div class="feature">
    <div class="feature-icon">🔍</div>
    <h3>Call Investigation</h3>
    <p>Displays flagged calls and their supporting evidence.</p>
  </div>

  <div class="feature">
    <div class="feature-icon">⚡</div>
    <h3>Automated Auditing</h3>
    <p>Processes uploaded conversation records through the audit engine.</p>
  </div>

  <div class="feature">
    <div class="feature-icon">📄</div>
    <h3>Security Reports</h3>
    <p>Exports audit findings and summary information.</p>
  </div>

  <div class="feature">
    <div class="feature-icon">🧠</div>
    <h3>Invariant Network</h3>
    <p>Shows relationships between safety violations.</p>
  </div>
</section>

<div class="section-title" id="audit">
  <div>
    <h2>Run Security Audit</h2>
    <p>Upload a conversation dataset to analyze it with VoiceGuard</p>
  </div>
</div>

<section class="panel">
  <div class="upload-area" id="dropArea">
    <div class="upload-icon">📂</div>

    <h3>Upload Conversation Dataset</h3>

    <p>Drag and drop your JSONL or JSON file here</p>
    <p>Or click below to browse your computer</p>

    <button class="btn primary" type="button" id="browseButton">
      Choose File
    </button>

    <input type="file" id="fileInput" accept=".jsonl,.json,.txt">

    <div class="file-name" id="fileName">
      No file selected
    </div>
  </div>

  <div class="progress-wrap">
    <div class="progress-bar" id="progressBar"></div>
  </div>

  <div class="status-message" id="statusMessage">
    Waiting for a dataset.
  </div>

  <div style="text-align:center;margin-top:18px">
    <button class="btn primary" id="auditButton" type="button" disabled>
      🛡️ Analyze Conversations
    </button>
  </div>
</section>

<div class="section-title" id="analytics">
  <div>
    <h2>Risk Analytics</h2>
    <p>Insights generated from the uploaded dataset</p>
  </div>
</div>

<section class="analytics-grid">

  <div class="panel">
    <h3>Violation Distribution</h3>
    <p class="status-message">
      Detected violations grouped by invariant.
    </p>

    <div id="violationChart">
      <p class="status-message">No audit data available yet.</p>
    </div>
  </div>

  <div class="panel">
    <h3>Risk Score Indicator</h3>

    <p class="status-message">
      A project-defined indicator based on the percentage of flagged calls.
    </p>

    <div class="gauge" id="riskGauge">
      <div class="gauge-content">
        <strong id="gaugeValue">0</strong>
        <span>RISK INDICATOR / 100</span>
      </div>
    </div>

    <p class="status-message" id="riskExplanation" style="text-align:center">
      No audit results available.
    </p>
  </div>

</section>

<div class="section-title" id="investigation">
  <div>
    <h2>Call Investigation Timeline</h2>
    <p>Evidence from detected violations</p>
  </div>
</div>

<section class="panel">
  <div id="investigationList">
    <p class="status-message">
      No investigation records available. Run an audit to see findings.
    </p>
  </div>
</section>

<div class="section-title">
  <div>
    <h2>Invariant Monitoring Network</h2>
    <p>Relationships between violations found in the same calls</p>
  </div>
</div>

<section class="panel">
  <div id="networkSummary" class="status-message">
    Network relationships will appear after an audit.
  </div>

  <div id="invariantNetwork" class="feature-grid">
    <div class="feature">
      <div class="feature-icon">🔗</div>
      <h3>Invariant Monitoring</h3>
      <p>Safety-rule relationships will appear here after an audit.</p>
    </div>
  </div>
</section>

<div class="section-title">
  <div>
    <h2>Security Report</h2>
    <p>Export the results of your latest audit</p>
  </div>
</div>

<section class="panel">
  <p class="status-message" id="reportMessage">
    Run an audit to generate a downloadable report.
  </p>

  <button class="btn primary" id="downloadReport" type="button" disabled>
    ↓ Download Audit Report
  </button>
</section>

</main>

<script>
const fileInput = document.getElementById("fileInput");
const dropArea = document.getElementById("dropArea");
const browseButton = document.getElementById("browseButton");
const auditButton = document.getElementById("auditButton");
const fileName = document.getElementById("fileName");
const statusMessage = document.getElementById("statusMessage");
const progressBar = document.getElementById("progressBar");
const shieldStatus = document.getElementById("shieldStatus");
const shieldCard = document.getElementById("shieldCard");

let selectedFile = null;
let latestReport = null;

browseButton.addEventListener("click", () => {
  fileInput.click();
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) {
    selectFile(fileInput.files[0]);
  }
});

dropArea.addEventListener("dragover", event => {
  event.preventDefault();
  dropArea.classList.add("dragover");
});

dropArea.addEventListener("dragleave", () => {
  dropArea.classList.remove("dragover");
});

dropArea.addEventListener("drop", event => {
  event.preventDefault();
  dropArea.classList.remove("dragover");

  if (event.dataTransfer.files.length) {
    selectFile(event.dataTransfer.files[0]);
  }
});

function selectFile(file) {
  const allowed = /\.(jsonl|json|txt)$/i;

  if (!allowed.test(file.name)) {
    statusMessage.textContent =
      "Please select a JSONL, JSON or TXT file.";
    return;
  }

  if (file.size > 5 * 1024 * 1024) {
    statusMessage.textContent =
      "File is too large. Maximum size is 5 MB.";
    return;
  }

  selectedFile = file;
  fileName.textContent = "Selected: " + file.name;
  statusMessage.textContent = "Dataset ready for analysis.";
  auditButton.disabled = false;
}

auditButton.addEventListener("click", async () => {
  if (!selectedFile) return;

  auditButton.disabled = true;
  progressBar.style.width = "25%";
  statusMessage.textContent =
    "Uploading and analyzing conversations...";

  shieldCard.classList.remove("safe", "danger");
  shieldCard.classList.add("scanning");
  shieldStatus.textContent = "● SECURITY SCAN IN PROGRESS";

  try {
    const content = await selectedFile.text();

    progressBar.style.width = "55%";

    const response = await fetch("/audit", {
      method: "POST",
      headers: {
        "Content-Type": "application/x-ndjson"
      },
      body: content
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Audit failed.");
    }

    latestReport = data;
    progressBar.style.width = "100%";

    renderDashboard(data);

    statusMessage.textContent =
      "Audit completed successfully.";

    shieldCard.classList.remove("scanning");

    if (data.flagged > 0) {
      shieldCard.classList.add("danger");
      shieldStatus.textContent = "● REVIEW REQUIRED";
    } else {
      shieldCard.classList.add("safe");
      shieldStatus.textContent = "● NO VIOLATIONS DETECTED";
    }

    document.getElementById("systemStatus").innerHTML =
      '<i class="pulse"></i>AUDIT COMPLETE';

    document.getElementById("reportMessage").textContent =
      "Your audit report is ready to download.";

    document.getElementById("downloadReport").disabled = false;

  } catch (error) {
    statusMessage.textContent = "Error: " + error.message;
    shieldCard.classList.remove("scanning");
    shieldStatus.textContent = "● AUDIT ERROR";
    progressBar.style.width = "0%";

  } finally {
    auditButton.disabled = false;
  }
});

function renderDashboard(data) {
  const total = Number(data.total || 0);
  const flagged = Number(data.flagged || 0);
  const clean = Math.max(0, total - flagged);
  const rate = total ? (flagged / total) * 100 : 0;

  const findings = Array.isArray(data.findings)
    ? data.findings : [];

  document.getElementById("totalCalls").textContent =
    total.toLocaleString();

  document.getElementById("flaggedCalls").textContent =
    flagged.toLocaleString();

  document.getElementById("cleanCalls").textContent =
    clean.toLocaleString();

  document.getElementById("flagRate").textContent =
    rate.toFixed(1) + "%";

  // Project-defined risk indicator:
  // 0 means no calls were flagged; 100 means all calls were flagged.
  const riskScore = Math.round(rate);

  document.getElementById("gaugeValue").textContent =
    riskScore;

  document.getElementById("riskGauge").style.background =
    `conic-gradient(var(--red) ${riskScore * 3.6}deg, #ffffff12 0deg)`;

  let riskText = "Low observed flag rate.";

  if (riskScore >= 60) {
    riskText = "High observed flag rate. Review required.";
  } else if (riskScore >= 25) {
    riskText = "Moderate observed flag rate. Investigate findings.";
  }

  document.getElementById("riskExplanation").textContent =
    riskText + " This is not a certified safety score.";
  window.latestFindings = findings;
  window.latestReport = data;
  renderViolationChart(findings);
  renderInvestigations(findings);
  renderInvariantNetwork(findings);
}

function getViolationId(violation) {
  if (typeof violation === "string") {
    return violation;
  }

  if (violation && typeof violation === "object") {
    return violation.id || violation.invariant || "Unknown";
  }

  return "Unknown";
}

function renderViolationChart(findings) {
  const counts = {};

  findings.forEach(item => {
    const violations = Array.isArray(item.violations)
      ? item.violations : [];

    violations.forEach(violation => {
      const id = getViolationId(violation);
      counts[id] = (counts[id] || 0) + 1;
    });
  });

  const container = document.getElementById("violationChart");

  const entries = Object.entries(counts)
    .sort((a, b) => b[1] - a[1]);

  if (!entries.length) {
    container.innerHTML =
      '<p class="status-message">No violations detected.</p>';
    return;
  }

  const max = Math.max(...entries.map(item => item[1]));

  container.innerHTML = entries.map(([name, count]) => `
    <div class="chart-row">
      <span>${escapeHTML(name)}</span>
      <div class="bar-track">
        <div class="bar-fill" style="width:${count / max * 100}%"></div>
      </div>
      <strong>${count}</strong>
    </div>
  `).join("");
}

function renderInvestigations(findings) {
  const container = document.getElementById("investigationList");

  if (!findings.length) {
    container.innerHTML =
      '<p class="status-message">No flagged calls found.</p>';
    return;
  }

  container.innerHTML = findings.slice(0, 50).map(item => {
    const id = item.call_id || item.id || "Unknown call";

    const violations = Array.isArray(item.violations)
      ? item.violations : [];

    const evidenceItems = Array.isArray(item.evidence)
      ? item.evidence : [];

    const details = violations
      .map(getViolationId)
      .join(", ");

    const evidenceText = evidenceItems.map(e => {
      if (typeof e === "string") return e;
      return JSON.stringify(e);
    }).join(" | ");

    return `
      <div class="event">
        <strong>⚠ ${escapeHTML(id)}</strong>
        <small>Violations: ${escapeHTML(details || "Details unavailable")}</small>
        <small>${escapeHTML(evidenceText || "Evidence unavailable")}</small>
      </div>
    `;
  }).join("");
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, function (char) {
        return {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        }[char];
    });
}

function renderInvariantNetwork(findings) {
    const counts = {};
    const pairs = {};

    findings.forEach(function (finding) {
        const ids = [...new Set(
            (finding.violations || []).map(getViolationId)
        )];

        ids.forEach(function (id) {
            counts[id] = (counts[id] || 0) + 1;
        });

        for (let i = 0; i < ids.length; i++) {
            for (let j = i + 1; j < ids.length; j++) {
                const key = [ids[i], ids[j]].sort().join(" ↔ ");
                pairs[key] = (pairs[key] || 0) + 1;
            }
        }
    });

    const nodes = Object.entries(counts)
        .sort((a, b) => b[1] - a[1])
        .map(([id, count]) =>
            `<div class="network-node">
                <strong>${escapeHTML(id)}</strong>
                <span>${count} occurrence(s)</span>
            </div>`
        ).join("");

    const links = Object.entries(pairs)
        .sort((a, b) => b[1] - a[1])
        .map(([pair, count]) =>
            `<div class="network-link">
                ${escapeHTML(pair)}
                <span>${count} co-occurrence(s)</span>
            </div>`
        ).join("");

    const container = document.getElementById("invariantNetwork");
    if (container) {
        container.innerHTML = nodes || "<p>No invariant violations found.</p>";
        if (links) {
            container.innerHTML +=
                `<h3>Frequently occurring together</h3>${links}`;
        }
    }

    const summary = document.getElementById("networkSummary");
    if (summary) {
        summary.textContent =
            `${Object.keys(counts).length} invariant types detected`;
    }
}

const downloadButton = document.getElementById("downloadReport");

if (downloadButton) {
    downloadButton.addEventListener("click", function () {
        const report = {
    generated_at: new Date().toISOString(),
    ...(window.latestReport || {}),
    findings: window.latestFindings || []
};

        const blob = new Blob(
            [JSON.stringify(report, null, 2)],
            { type: "application/json" }
        );

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "voiceguard-security-report.json";
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
    });
}
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):

    def send_data(self, data, status=200):
        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path

        if path in ("/", "/index.html"):
            body = HTML.encode("utf-8")

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_data({"error": "Page not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path

        if path != "/audit":
            self.send_data({"error": "Endpoint not found"}, 404)
            return

        try:
            content_length = int(
                self.headers.get("Content-Length", "0")
            )

            if content_length < 1:
                self.send_data({"error": "Empty upload"}, 400)
                return

            if content_length > 5 * 1024 * 1024:
                self.send_data({
                    "error": "File exceeds 5 MB limit"
                }, 413)
                return

            raw_data = self.rfile.read(content_length)
            text_data = raw_data.decode("utf-8")

            records = []

            # Accept JSONL: one JSON object per line.
            # Also accept a JSON array or a single JSON object.
            stripped = text_data.strip()

            if stripped.startswith("["):
                parsed = json.loads(stripped)

                if not isinstance(parsed, list):
                    self.send_data({
                        "error": "JSON file must contain an array"
                    }, 400)
                    return

                records = parsed

            elif stripped.startswith("{") and "\n" not in stripped:
                parsed = json.loads(stripped)
                records = [parsed]

            else:
                for line_number, line in enumerate(
                    text_data.splitlines(), 1
                ):
                    if not line.strip():
                        continue

                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as exc:
                        self.send_data({
                            "error": (
                                f"Invalid JSON on line "
                                f"{line_number}: {exc.msg}"
                            )
                        }, 400)
                        return

                    records.append(record)

            if not records:
                self.send_data({
                    "error": "No valid records found"
                }, 400)
                return

            if len(records) > 10000:
                self.send_data({
                    "error": "Maximum 10000 calls per audit"
                }, 413)
                return

            for index, record in enumerate(records, 1):
                if not isinstance(record, dict):
                    self.send_data({
                        "error": (
                            f"Record {index} must be a JSON object"
                        )
                    }, 400)
                    return

            calls = [
                Call.from_dict(record)
                for record in records
            ]

            judge = train_judge()
            findings = []

            for call in calls:
                result = audit_call(call, judge)

                if result.ids:
                    findings.append({
                        "call_id": call.call_id,
                        "violations": sorted(result.ids),
                        "evidence": evidence(call, result)
                    })

            response = {
                "total": len(calls),
                "flagged": len(findings),
                "findings": findings
            }

            self.send_data(response)

        except UnicodeDecodeError:
            self.send_data({
                "error": "File must use UTF-8 encoding"
            }, 400)

        except (TypeError, ValueError, KeyError) as exc:
            self.send_data({
                "error": str(exc)
            }, 400)

        except Exception:
            self.send_data({
                "error": "Internal audit error"
            }, 500)

    def log_message(self, format, *args):
        print("[VoiceGuard]", format % args)


def main():
    port = int(os.environ.get("PORT", "8000"))

    server = ThreadingHTTPServer(
        ("0.0.0.0", port),
        Handler
    )

    print(
        f"VoiceGuard Cybersecurity Command Center "
        f"running on port {port}"
    )
    print(f"Open http://127.0.0.1:{port} in your browser")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nVoiceGuard server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
