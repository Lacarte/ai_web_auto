/**
 * Popup UI controller — discovery pipeline, connection status, config, activity log.
 */

const wsBadge = document.getElementById('ws-badge');
const authInput = document.getElementById('auth-token');
const portInput = document.getElementById('ws-port');
const logContainer = document.getElementById('log-container');
const logCount = document.getElementById('log-count');

// Pipeline step elements
const steps = {
  sw:       { dot: q('#step-sw .step-dot'),       val: q('#val-sw') },
  port:     { dot: q('#step-port .step-dot'),      val: q('#val-port') },
  socket:   { dot: q('#step-socket .step-dot'),    val: q('#val-socket') },
  auth:     { dot: q('#step-auth .step-dot'),      val: q('#val-auth') },
  identity: { dot: q('#step-identity .step-dot'),  val: q('#val-identity') },
};
function q(sel) { return document.querySelector(sel); }

// ── Load saved settings ─────────────────────────────────────────────────

chrome.storage.local.get(['ws_auth_token', 'ws_port'], (res) => {
  if (res.ws_auth_token) authInput.value = res.ws_auth_token;
  if (res.ws_port) portInput.value = res.ws_port;
});

// ── Badge map ───────────────────────────────────────────────────────────

const BADGES = {
  connected:      { label: 'Connected', cls: 'connected' },
  connecting:     { label: 'Connecting', cls: 'connecting' },
  'auth-denied':  { label: 'Auth Denied', cls: 'error' },
  'wrong-server': { label: 'Wrong Server', cls: 'error' },
  disconnected:   { label: 'Disconnected', cls: 'disconnected' },
  unreachable:    { label: 'Unreachable', cls: 'disconnected' },
};

// ── Pipeline rendering ──────────────────────────────────────────────────

function setStep(key, state, text, textCls) {
  const s = steps[key];
  if (!s) return;
  s.dot.setAttribute('data-state', state);
  s.val.textContent = text;
  s.val.className = 'step-value' + (textCls ? ` ${textCls}` : '');
}

function renderPipeline(resp) {
  if (!resp) {
    // Service worker unreachable
    setStep('sw',       'fail', 'not responding', 'fail');
    setStep('port',     'wait', '--', 'dim');
    setStep('socket',   'wait', '--', 'dim');
    setStep('auth',     'wait', '--', 'dim');
    setStep('identity', 'wait', '--', 'dim');
    return;
  }

  const state = resp.state || (resp.connected ? 'connected' : 'disconnected');

  // 1. Service Worker — always alive if we got a response
  setStep('sw', 'ok', 'alive', 'ok');

  // 2. Port — where is the target port coming from?
  const port = resp.url ? resp.url.split(':').pop() : null;
  if (resp.scanning) {
    setStep('port', 'run', 'scanning...', 'warn');
  } else if (resp.preferredPort) {
    setStep('port', 'ok', `${resp.preferredPort} (pinned)`, '');
  } else if (port) {
    const idx = (resp.urlIndex || 0) + 1;
    const total = resp.urlList ? resp.urlList.length : '?';
    setStep('port', state === 'connected' ? 'ok' : 'run', `${port} (auto ${idx}/${total})`, '');
  } else {
    setStep('port', 'wait', 'auto', 'dim');
  }

  // 3. Socket — TCP connection state
  if (state === 'connected') {
    setStep('socket', 'ok', resp.url, 'ok');
  } else if (state === 'connecting') {
    setStep('socket', 'run', resp.url || 'opening...', 'warn');
  } else if (state === 'wrong-server') {
    setStep('socket', 'fail', `${resp.url} (wrong app)`, 'fail');
  } else if (state === 'auth-denied') {
    setStep('socket', 'ok', resp.url, '');
  } else {
    setStep('socket', 'fail', resp.url || 'no connection', 'fail');
  }

  // 4. Auth — token handshake
  if (state === 'connected') {
    setStep('auth', 'ok', 'token accepted', 'ok');
  } else if (state === 'auth-denied') {
    setStep('auth', 'fail', 'token rejected', 'fail');
  } else if (state === 'connecting') {
    setStep('auth', 'run', 'waiting...', 'warn');
  } else if (state === 'wrong-server') {
    setStep('auth', 'ok', 'token ok', '');
  } else {
    setStep('auth', 'wait', '--', 'dim');
  }

  // 5. Identity — app_id verification
  if (state === 'connected') {
    const id = resp.connectedAppId || '(any)';
    setStep('identity', 'ok', id, 'ok');
  } else if (state === 'wrong-server') {
    const expected = resp.expectedAppId || '?';
    const got = resp.connectedAppId || '?';
    setStep('identity', 'fail', `want "${expected}"`, 'fail');
  } else if (state === 'connecting' || state === 'auth-denied') {
    setStep('identity', 'wait', '--', 'dim');
  } else {
    const expected = resp.expectedAppId;
    setStep('identity', 'wait', expected ? `expects "${expected}"` : '(any)', 'dim');
  }
}

// ── Poll status ─────────────────────────────────────────────────────────

function refreshStatus() {
  chrome.runtime.sendMessage({ channel: 'popup-to-bg' }, (resp) => {
    if (chrome.runtime.lastError || !resp) {
      const b = BADGES.unreachable;
      wsBadge.textContent = b.label;
      wsBadge.className = `badge ${b.cls}`;
      renderPipeline(null);
      return;
    }

    const state = resp.state || (resp.connected ? 'connected' : 'disconnected');
    const b = BADGES[state] || BADGES.disconnected;
    wsBadge.textContent = b.label;
    wsBadge.className = `badge ${b.cls}`;

    renderPipeline(resp);

    // Activity log
    const logs = resp.taskLog || [];
    if (logCount) {
      logCount.textContent = `${logs.length} event${logs.length === 1 ? '' : 's'}`;
    }

    const atBottom = logContainer.scrollHeight - logContainer.scrollTop - logContainer.clientHeight < 24;
    logContainer.innerHTML = '';

    if (logs.length === 0) {
      const emptyDiv = document.createElement('div');
      emptyDiv.className = 'log-entry';
      emptyDiv.style.opacity = '0.5';
      emptyDiv.textContent = 'Waiting for engine activity...';
      logContainer.appendChild(emptyDiv);
    } else {
      logs.slice(-40).forEach((entry) => {
        const div = document.createElement('div');
        const isHandshake = entry.action === 'handshake';
        const entryClass = isHandshake ? 'handshake'
          : entry.status === 'running' ? 'running'
          : entry.status === 'error' || entry.status === 'failed' ? 'error'
          : entry.status === 'success' || entry.status?.startsWith('connected') ? 'success'
          : '';
        div.className = `log-entry ${entryClass}`;

        const time = new Date(entry.timestamp).toLocaleTimeString();
        const actionLabel = isHandshake ? 'Handshake' : (entry.action || entry.event || 'info');
        const took = typeof entry.ms === 'number' ? ` ${entry.ms}ms` : '';
        const why = entry.error ? ` — ${entry.error}` : '';
        const detail = entry.details ? ` - ${entry.details}` : '';
        div.textContent = `[${time}] ${actionLabel} [${entry.status || 'ok'}]${took}${why}${detail}`;
        if (entry.error) div.title = entry.error;
        logContainer.appendChild(div);
      });
    }
    if (atBottom) logContainer.scrollTop = logContainer.scrollHeight;
  });
}

refreshStatus();
setInterval(refreshStatus, 1000);

// ── Buttons ─────────────────────────────────────────────────────────────

document.getElementById('save-port').addEventListener('click', () => {
  const raw = portInput.value.trim();
  const port = raw === '' ? null : parseInt(raw, 10);
  if (raw !== '' && (!port || port < 1024 || port > 65535)) {
    return appendLocalLog('Invalid port (1024-65535 or blank for auto)', 'error');
  }
  chrome.storage.local.set({ ws_port: port }, () => {
    appendLocalLog(port ? `Port set to ${port} — reconnecting...` : 'Port set to auto — reconnecting...', 'success');
  });
});

document.getElementById('save-token').addEventListener('click', () => {
  const token = authInput.value.trim();
  if (!token) return;
  chrome.storage.local.set({ ws_auth_token: token }, () => {
    appendLocalLog('Security token saved — reconnecting...', 'success');
  });
});

document.getElementById('btn-reconnect').addEventListener('click', () => {
  chrome.runtime.sendMessage({ channel: 'popup-to-bg', action: 'reconnect' });
  appendLocalLog('Reconnecting socket...', 'running');
});

document.getElementById('btn-screenshot').addEventListener('click', async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) return appendLocalLog('No active tab', 'error');
  try {
    const dataUrl = await chrome.tabs.captureVisibleTab(null, { format: 'png' });
    if (dataUrl) appendLocalLog('Viewport captured (PNG)', 'success');
    else appendLocalLog('Screenshot failed', 'error');
  } catch (e) {
    appendLocalLog(`Screenshot failed: ${e.message}`, 'error');
  }
});

document.getElementById('btn-extract').addEventListener('click', async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return appendLocalLog('No active tab', 'error');
  if (tab.url?.startsWith('chrome://') || tab.url?.startsWith('chrome-extension://') || tab.url?.startsWith('edge://')) {
    return appendLocalLog('Cannot extract from internal browser pages', 'error');
  }

  try {
    await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      files: ['js/content/content-main.js'],
    });
  } catch {}

  chrome.tabs.sendMessage(tab.id, {
    channel: 'bg-to-content',
    payload: { id: 'manual', action: 'extract', target: {}, params: { type: 'text' } },
  }, (resp) => {
    if (chrome.runtime.lastError) {
      appendLocalLog('Content script not accessible on this page', 'error');
    } else if (resp?.status === 'success') {
      appendLocalLog('DOM text extracted successfully', 'success');
    } else {
      appendLocalLog(`Extract failed: ${resp?.error || 'unknown'}`, 'error');
    }
  });
});

function appendLocalLog(text, cls = 'success') {
  const div = document.createElement('div');
  div.className = `log-entry ${cls}`;
  const time = new Date().toLocaleTimeString();
  div.textContent = `[${time}] ${text}`;
  logContainer.appendChild(div);
  logContainer.scrollTop = logContainer.scrollHeight;
}
