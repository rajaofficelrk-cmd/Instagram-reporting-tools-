<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=yes">
  <title>Raja Legend – Moderation</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      background: #0a0a0a;
      color: #00ffc8;
      font-family: 'Courier New', monospace;
      min-height: 100vh;
      padding: 16px;
      display: flex;
      justify-content: center;
      align-items: flex-start;
    }
    .container {
      max-width: 740px;
      width: 100%;
      background: #111;
      border: 2px solid #00ffc8;
      border-radius: 12px;
      padding: 24px 20px;
      box-shadow: 0 0 30px rgba(0, 255, 200, 0.15);
    }
    .header {
      text-align: center;
      font-size: 1.05rem;
      font-weight: bold;
      letter-spacing: 1px;
      word-break: break-word;
      color: #00ffc8;
      border-bottom: 1px solid #00ffc844;
      padding-bottom: 14px;
      margin-bottom: 18px;
      line-height: 1.5;
    }
    .card {
      background: #0d0d0d;
      border: 1px solid #00ffc844;
      border-radius: 8px;
      padding: 14px;
      margin-bottom: 14px;
    }
    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 10px;
    }
    .status-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      font-size: 0.88rem;
    }
    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #ff4466;
      display: inline-block;
    }
    .dot.on {
      background: #00ffc8;
      box-shadow: 0 0 12px #00ffc8;
    }
    .meta {
      font-size: 0.76rem;
      color: #00ffc8aa;
    }
    label {
      display: block;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 1.2px;
      color: #00ffc8aa;
      margin-bottom: 5px;
    }
    .field { margin-bottom: 12px; }
    .row-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    input, select, textarea {
      width: 100%;
      padding: 10px 12px;
      background: #181818;
      border: 1px solid #00ffc866;
      border-radius: 8px;
      color: #00ffc8;
      font-family: 'Courier New', monospace;
      font-size: 0.9rem;
      outline: none;
    }
    textarea {
      min-height: 68px;
      resize: vertical;
    }
    input:focus, select:focus, textarea:focus {
      border-color: #00ffc8;
      background: #000;
    }
    .btn-small {
      padding: 7px 12px;
      border: 1px solid #00ffc8;
      border-radius: 8px;
      background: transparent;
      color: #00ffc8;
      font-family: 'Courier New', monospace;
      font-size: 0.74rem;
      text-transform: uppercase;
      cursor: pointer;
      text-decoration: none;
      display: inline-block;
    }
    .btn-small:hover { background: #00ffc822; }
    .btn-small.danger { border-color: #ff4466; color: #ff4466; }
    .btn-small.danger:hover { background: #ff446622; }
    .btn-small.warn { border-color: #ffaa00; color: #ffaa00; }
    .btn-small.warn:hover { background: #ffaa0022; }
    .btn-group {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin: 12px 0;
    }
    .btn {
      flex: 1;
      min-width: 120px;
      padding: 13px 10px;
      border: 2px solid #00ffc8;
      border-radius: 8px;
      background: #00ffc822;
      color: #00ffc8;
      font-family: 'Courier New', monospace;
      font-weight: bold;
      font-size: 0.95rem;
      text-transform: uppercase;
      letter-spacing: 1.5px;
      cursor: pointer;
    }
    .btn:hover { background: #00ffc83b; }
    .btn-stop {
      border-color: #ff4466;
      color: #ff4466;
      background: transparent;
    }
    .btn-stop:hover { background: #ff446622; }
    .btn:disabled { opacity: 0.4; pointer-events: none; }

    .monitor {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px 16px;
      background: #0d0d0d;
      border: 1px solid #00ffc844;
      border-radius: 8px;
      padding: 12px 14px;
      margin-bottom: 14px;
      font-size: 0.88rem;
    }
    .monitor .full {
      grid-column: 1 / -1;
      display: flex;
      align-items: center;
      gap: 8px;
      border-bottom: 1px solid #00ffc833;
      padding-bottom: 6px;
    }
    .monitor .stat {
      display: flex;
      justify-content: space-between;
    }
    .media-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(135px, 1fr));
      gap: 10px;
      max-height: 240px;
      overflow-y: auto;
      margin-top: 6px;
    }
    .media-card {
      background: #171717;
      border: 1px solid #00ffc83d;
      border-radius: 8px;
      padding: 6px;
      font-size: 0.72rem;
      text-align: center;
    }
    .media-card img {
      width: 100%;
      aspect-ratio: 1;
      object-fit: cover;
      border-radius: 4px;
      background: #000;
    }
    .media-card .cap {
      margin-top: 4px;
      color: #00ffc8bb;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .log-box {
      background: #080808;
      border: 1px solid #00ffc833;
      border-radius: 8px;
      padding: 10px 12px;
      max-height: 165px;
      overflow-y: auto;
      font-size: 0.82rem;
      line-height: 1.5;
    }
    .log-entry {
      border-bottom: 1px solid #00ffc812;
      padding: 2px 0;
    }
    .log-time { color: #00ffc877; margin-right: 8px; }
    @media (max-width: 540px) {
      .row-2, .monitor { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
<div class="container">
  <div class="header">
    ◄⸻̅͟ˣ͠𓆩𝐑꯭꘍꯭֟፝͡᪂꘍꯭ 𝐋꯭𖾝ԍ𖾝꯭֟፝͡᎔꯭𑀘𓆪꯭ˣ͢
  </div>

  <!-- AUTH / MODE -->
  <div class="card">
    <div class="card-top">
      <div class="status-row">
        <span class="dot" id="authDot"></span>
        <span id="authStatus">Not connected</span>
        <span class="meta" id="modeBadge">[mode: cookie]</span>
      </div>
      <div>
        <button class="btn-small" id="loginBtn" type="button">🔑 OAuth Login</button>
        <button class="btn-small danger" id="logoutBtn" type="button" style="display:none;">Logout</button>
      </div>
    </div>
    <div class="row-2">
      <div class="field" style="margin:0;">
        <label for="authMode">Mode</label>
        <select id="authMode">
          <option value="cookie">Single ID Cookie</option>
          <option value="oauth">OAuth (Graph API)</option>
        </select>
      </div>
      <div class="field" style="margin:0;">
        <label for="interval">Interval (seconds)</label>
        <input type="number" id="interval" value="10" min="2" step="1">
      </div>
    </div>
  </div>

  <!-- STEP 1: SINGLE ID COOKIE -->
  <div class="card">
    <div class="card-top">
      <label style="margin:0;">1. Single ID Cookie</label>
      <span class="meta" id="cookieMeta">No cookie saved</span>
    </div>
    <div class="row-2">
      <div class="field">
        <label for="cookieLabel">Label</label>
        <input type="text" id="cookieLabel" placeholder="Instagram ID">
      </div>
      <div class="field">
        <label for="cookieUserId">Cookie User ID (ds_user_id)</label>
        <input type="text" id="cookieUserId" placeholder="Optional if inside cookie">
      </div>
    </div>
    <div class="field">
      <label for="rawCookie">Cookie String (sessionid, csrftoken, ds_user_id)</label>
      <textarea id="rawCookie" placeholder="sessionid=...; csrftoken=...; ds_user_id=..."></textarea>
    </div>
    <div class="btn-group" style="margin:0;">
      <button class="btn-small" id="saveCookieBtn" type="button">💾 Save Cookie</button>
      <button class="btn-small danger" id="clearCookieBtn" type="button">🗑 Clear Cookie</button>
    </div>
  </div>

  <!-- STEP 2: TARGET USER ID / LINK & REASON -->
  <div class="card">
    <div class="card-top">
      <label style="margin:0;">2. Target Instagram User ID / Link &amp; Reason</label>
      <a class="btn-small warn" href="/report-queue/export.csv">⬇ Export Queue CSV</a>
    </div>
    <div class="row-2">
      <div class="field">
        <label for="targetInput">Target User ID / Profile Link</label>
        <input type="text" id="targetInput" placeholder="https://www.instagram.com/username/ or ID">
      </div>
      <div class="field">
        <label for="reasonSelect">Violation Reason (Audit Queue)</label>
        <select id="reasonSelect">
          <option value="spam">Spam – Baar-baar spam karna</option>
          <option value="scam">Scam or Fraud – Fraud ya dhokha</option>
          <option value="bullying">Bullying or Harassment – Pareshan karna</option>
          <option value="hate_speech">Hate Speech or Symbols – Nafrat bhari baatein</option>
          <option value="violence">Violence or Dangerous Organizations – Hinsa ko badhava dena</option>
          <option value="false_info">False Information – Galat jaankari</option>
          <option value="impersonation">Pretending to Be Someone – Fake identity / impersonation</option>
          <option value="ip_violation">Intellectual Property – Copyright ya trademark violation</option>
          <option value="nudity">Nudity or Sexual Activity – Niyamon ke khilaf sexual content</option>
          <option value="self_harm">Suicide or Self-Injury – Self-harm related content</option>
          <option value="illegal_goods">Sale of Illegal or Regulated Goods – Illegal products ki selling</option>
          <option value="something_else">Something Else – Koi doosri genuine violation</option>
        </select>
      </div>
    </div>
    <div class="field" style="margin:0;">
      <label for="targetNotes">Notes (optional)</label>
      <input type="text" id="targetNotes" placeholder="Short review note">
    </div>
  </div>

  <!-- STEP 3: START / STOP -->
  <div class="btn-group">
    <button class="btn" id="startBtn" type="button">▶ Start</button>
    <button class="btn btn-stop" id="stopBtn" type="button" disabled>⏹ Stop</button>
  </div>

  <!-- LIVE MONITOR -->
  <div class="monitor">
    <div class="full">
      <span class="dot" id="runDot"></span>
      <strong id="runText">STOPPED</strong>
    </div>
    <div class="stat"><span class="meta">Next fetch</span><strong id="countdownVal">--</strong></div>
    <div class="stat"><span class="meta">Elapsed</span><strong id="elapsedVal">00:00:00</strong></div>
    <div class="stat"><span class="meta">Cycles</span><strong id="cyclesVal">0</strong></div>
    <div class="stat"><span class="meta">Queued</span><strong id="queueVal">0</strong></div>
  </div>

  <!-- MEDIA -->
  <div class="card">
    <label>Recent Media</label>
    <div class="media-grid" id="mediaGrid">
      <div class="meta" style="grid-column:1/-1; text-align:center;">No media loaded yet.</div>
    </div>
  </div>

  <!-- LOGS -->
  <div class="card" style="margin-bottom:0;">
    <label>Activity Log</label>
    <div class="log-box" id="logBox">
      <div class="log-entry"><span class="log-time">[init]</span> Ready.</div>
    </div>
  </div>
</div>

<script>
(function() {
  'use strict';

  const authDot = document.getElementById('authDot');
  const authStatus = document.getElementById('authStatus');
  const modeBadge = document.getElementById('modeBadge');
  const authMode = document.getElementById('authMode');
  const intervalInput = document.getElementById('interval');
  const loginBtn = document.getElementById('loginBtn');
  const logoutBtn = document.getElementById('logoutBtn');

  const cookieMeta = document.getElementById('cookieMeta');
  const cookieLabel = document.getElementById('cookieLabel');
  const cookieUserId = document.getElementById('cookieUserId');
  const rawCookie = document.getElementById('rawCookie');
  const saveCookieBtn = document.getElementById('saveCookieBtn');
  const clearCookieBtn = document.getElementById('clearCookieBtn');

  const targetInput = document.getElementById('targetInput');
  const reasonSelect = document.getElementById('reasonSelect');
  const targetNotes = document.getElementById('targetNotes');

  const startBtn = document.getElementById('startBtn');
  const stopBtn = document.getElementById('stopBtn');
  const runDot = document.getElementById('runDot');
  const runText = document.getElementById('runText');
  const countdownVal = document.getElementById('countdownVal');
  const elapsedVal = document.getElementById('elapsedVal');
  const cyclesVal = document.getElementById('cyclesVal');
  const queueVal = document.getElementById('queueVal');
  const mediaGrid = document.getElementById('mediaGrid');
  const logBox = document.getElementById('logBox');

  let modeDirty = false;
  let targetDirty = false;

  async function loadReasons() {
    try {
      const res = await fetch('/report-reasons');
      if (!res.ok) return;
      const data = await res.json();
      const prev = reasonSelect.value;
      const entries = Object.entries(data);
      if (!entries.length) return;
      reasonSelect.innerHTML = '';
      for (const [key, info] of entries) {
        const opt = document.createElement('option');
        opt.value = key;
        opt.textContent = `${info.label} – ${info.desc}`;
        reasonSelect.appendChild(opt);
      }
      if (data[prev]) reasonSelect.value = prev;
    } catch (_) {}
  }

  function renderMedia(items) {
    mediaGrid.innerHTML = '';
    if (!items || !items.length) {
      mediaGrid.innerHTML = '<div class="meta" style="grid-column:1/-1; text-align:center;">No media loaded yet.</div>';
      return;
    }
    items.forEach(item => {
      const card = document.createElement('div');
      card.className = 'media-card';
      if (item.media_url) {
        const img = document.createElement('img');
        img.src = item.media_url;
        img.alt = 'Media';
        img.onerror = () => { img.style.display = 'none'; };
        card.appendChild(img);
      }
      const cap = document.createElement('div');
      cap.className = 'cap';
      cap.textContent = item.caption || 'No caption';
      card.appendChild(cap);

      if (item.permalink) {
        const a = document.createElement('a');
        a.href = item.permalink;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.className = 'btn-small';
        a.style.marginTop = '5px';
        a.textContent = 'View';
        card.appendChild(a);
      }
      mediaGrid.appendChild(card);
    });
  }

  function renderLogs(logs) {
    logBox.innerHTML = '';
    if (!logs || !logs.length) {
      logBox.innerHTML = '<div class="log-entry"><span class="log-time">[init]</span> No logs.</div>';
      return;
    }
    logs.forEach(entry => {
      const div = document.createElement('div');
      div.className = 'log-entry';
      const span = document.createElement('span');
      span.className = 'log-time';
      span.textContent = `[${entry.time}]`;
      div.append(span, document.createTextNode(entry.msg));
      logBox.appendChild(div);
    });
  }

  async function fetchState() {
    try {
      const res = await fetch('/state');
      const data = await res.json();

      const mode = data.mode || 'cookie';
      modeBadge.textContent = `[mode: ${mode}]`;
      if (!modeDirty) authMode.value = mode;

      const c = data.cookie || {};
      if (c.ready) {
        cookieMeta.textContent = `${c.label || 'ID'} • uid: ${c.user_id || 'n/a'} • ${c.updated_at || ''}`;
        if (!cookieLabel.value && c.label) cookieLabel.value = c.label;
        if (!cookieUserId.value && c.user_id) cookieUserId.value = c.user_id;
      } else {
        cookieMeta.textContent = 'No cookie saved';
      }

      const authed = Boolean(data.authenticated);
      authDot.className = authed ? 'dot on' : 'dot';
      authStatus.textContent = mode === 'cookie'
        ? (c.ready ? `Cookie Ready (${c.user_id || 'ID'})` : 'Cookie missing')
        : (authed ? 'OAuth connected' : 'OAuth not connected');

      logoutBtn.style.display = mode === 'oauth' && authed ? 'inline-block' : 'none';

      const t = data.target || {};
      if (!targetDirty) {
        if (t.raw) targetInput.value = t.raw;
        if (t.reason) reasonSelect.value = t.reason;
        if (t.notes) targetNotes.value = t.notes;
      }

      const running = Boolean(data.running);
      runDot.className = running ? 'dot on' : 'dot';
      runText.textContent = running ? 'RUNNING' : 'STOPPED';
      startBtn.disabled = running;
      stopBtn.disabled = !running;

      countdownVal.textContent = running ? data.countdown : '--';
      elapsedVal.textContent = data.elapsed || '00:00:00';
      cyclesVal.textContent = data.cycles || 0;
      queueVal.textContent = data.report_queue_count || 0;

      renderMedia(data.media || []);
      renderLogs(data.logs || []);
    } catch (err) {
      console.error('State error:', err);
    }
  }

  async function saveCookie() {
    const raw = rawCookie.value.trim();
    if (!raw) {
      alert('Cookie string enter karein (sessionid zaroori hai).');
      return;
    }
    const res = await fetch('/cookie', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        label: cookieLabel.value.trim() || 'Instagram ID',
        user_id: cookieUserId.value.trim(),
        raw_cookie: raw
      })
    });
    const data = await res.json();
    if (!res.ok) {
      alert(data.error || 'Cookie save failed');
      return;
    }
    rawCookie.value = '';
    modeDirty = false;
    fetchState();
  }

  async function clearCookie() {
    await fetch('/cookie', { method: 'DELETE' });
    cookieUserId.value = '';
    rawCookie.value = '';
    modeDirty = false;
    fetchState();
  }

  async function startPolling() {
    const target = targetInput.value.trim();
    if (!target) {
      alert('Pehle target Instagram user ID ya link dalein.');
      return;
    }
    const payload = {
      interval: Math.max(2, parseInt(intervalInput.value, 10) || 10),
      target,
      reason: reasonSelect.value,
      notes: targetNotes.value.trim()
    };
    if (rawCookie.value.trim()) {
      payload.raw_cookie = rawCookie.value.trim();
      payload.label = cookieLabel.value.trim() || 'Instagram ID';
      payload.cookie_user_id = cookieUserId.value.trim();
    }
    const res = await fetch('/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
      alert(data.error || 'Start failed');
      return;
    }
    rawCookie.value = '';
    modeDirty = false;
    targetDirty = false;
    fetchState();
  }

  async function stopPolling() {
    await fetch('/stop', { method: 'POST' });
    fetchState();
  }

  authMode.addEventListener('change', async () => {
    modeDirty = true;
    if (authMode.value === 'oauth') {
      await fetch('/logout');
    }
    fetchState();
  });

  targetInput.addEventListener('input', () => { targetDirty = true; });
  reasonSelect.addEventListener('change', () => { targetDirty = true; });
  targetNotes.addEventListener('input', () => { targetDirty = true; });

  saveCookieBtn.addEventListener('click', saveCookie);
  clearCookieBtn.addEventListener('click', clearCookie);
  startBtn.addEventListener('click', startPolling);
  stopBtn.addEventListener('click', stopPolling);
  loginBtn.addEventListener('click', () => { window.location.href = '/login'; });
  logoutBtn.addEventListener('click', () => { window.location.href = '/logout'; });

  loadReasons();
  fetchState();
  setInterval(fetchState, 1000);
})();
</script>
</body>
</html>
