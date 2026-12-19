/**
 * WebSocket client with auto-reconnect, auth handshake, app-id verification,
 * and port discovery.
 *
 * Connection states (surfaced to the popup via `status`):
 *   connected     — authenticated, identity verified, and live
 *   connecting    — socket opening, auth in flight, or a reconnect scheduled
 *   auth-denied   — the server refused the token; auto-reconnect STOPS so a
 *                   wrong token doesn't hammer the server. Cleared by an
 *                   explicit reconnect() or a token change.
 *   wrong-server  — connected to a server with a different app_id; cycling
 *   disconnected  — idle and not trying
 *
 * Discovery protocol:
 *   1. Try the preferred port (from ws_port in storage, or ws-port.txt)
 *   2. On auth_response, verify app_id matches expectedAppId
 *   3. If wrong app_id → disconnect, try next URL in the list
 *   4. If all URLs exhausted → scan ±10 ports around preferred, verifying identity
 *   5. Backoff and retry
 */

const DEFAULT_TOKEN = 'local-dev-token';
const SCAN_RANGE = 10;

export class WebSocketClient {
  // urls: default list tried in turn; overridden by ws_port in chrome.storage.local
  // expectedAppId: if set, only stay connected to servers announcing this app_id
  constructor(urls, expectedAppId = null) {
    this._defaultUrls = Array.isArray(urls) ? urls : [urls];
    this.urls = this._defaultUrls;
    this._urlIndex = 0;
    this.url = this.urls[0];
    this._ws = null;
    this._authToken = DEFAULT_TOKEN;
    this._expectedAppId = expectedAppId;
    this._reconnectDelay = 1000;
    this._maxReconnectDelay = 5000;
    this._pingInterval = null;
    this._commandHandler = null;
    this._connected = false;
    this._authDenied = false;
    this._wrongServer = false;
    this._intentionalClose = false;
    this._tokenReady = false;
    this._reconnectTimer = null;
    this._authTimeout = null;
    this._onAuthSuccess = null;
    this._onAuthFail = null;
    this._scanning = false;
    this._preferredPort = null;
    this.connectedAppId = null;

    // Load auth token and port from storage before connecting
    this._loadSettings();

    // Listen for token/port changes from popup or ws-port.txt override
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== 'local') return;
      if (changes.ws_auth_token) {
        this._authToken = changes.ws_auth_token.newValue || DEFAULT_TOKEN;
        this._tokenReady = true;
        console.log('[WS] Token updated from storage');
        if (this._authDenied) {
          this._authDenied = false;
          this.reconnect();
        }
      }
      if (changes.ws_port) {
        this._applyPort(changes.ws_port.newValue);
        console.log('[WS] Port changed to', changes.ws_port.newValue || 'auto', '— reconnecting');
        this.reconnect();
      }
      if (changes.ws_expected_app_id) {
        this._expectedAppId = changes.ws_expected_app_id.newValue || null;
        console.log('[WS] Expected app_id changed to', this._expectedAppId || '(any)');
        if (this._connected && this._expectedAppId && this.connectedAppId !== this._expectedAppId) {
          this.reconnect();
        }
      }
    });
  }

  get connected() { return this._connected; }

  get status() {
    if (this._authDenied) return 'auth-denied';
    if (this._wrongServer) return 'wrong-server';
    if (this._connected) return 'connected';
    if (this._reconnectTimer || this._scanning) return 'connecting';
    if (this._ws && this._ws.readyState <= 1) return 'connecting';
    return 'disconnected';
  }

  _loadSettings() {
    return new Promise((resolve) => {
      chrome.storage.local.get(['ws_auth_token', 'ws_port', 'ws_expected_app_id'], (res) => {
        this._authToken = res.ws_auth_token || DEFAULT_TOKEN;
        this._applyPort(res.ws_port);
        if (res.ws_expected_app_id) this._expectedAppId = res.ws_expected_app_id;
        this._tokenReady = true;
        resolve();
      });
    });
  }

  _applyPort(port) {
    if (port && Number(port)) {
      const p = Number(port);
      this._preferredPort = p;
      this.urls = [`ws://localhost:${p}`];
    } else {
      this._preferredPort = null;
      this.urls = this._defaultUrls;
    }
    this._urlIndex = 0;
    this.url = this.urls[0];
  }

  setAuthToken(token) {
    this._authToken = token;
    this._tokenReady = !!token;
    chrome.storage.local.set({ ws_auth_token: token });
  }

  async connect() {
    if (this._ws && this._ws.readyState <= 1) return;
    // A scheduled reconnect must not stack with an explicit connect().
    if (this._reconnectTimer) {
      clearTimeout(this._reconnectTimer);
      this._reconnectTimer = null;
    }
    this._intentionalClose = false;

    // Wait for settings to be loaded from storage
    if (!this._tokenReady) {
      await this._loadSettings();
    }

    console.log('[WS] Connecting to', this.url);

    try {
      this._ws = new WebSocket(this.url);
    } catch {
      this._scheduleReconnect();
      return;
    }

    this._ws.onopen = () => {
      console.log('[WS] Connected to', this.url, '— authenticating...');
      this._reconnectDelay = 1000;
      this._sendRaw({
        type: 'auth', token: this._authToken,
        capabilities: ['tab_id', 'background_nav', 'close_tab', 'wheel', 'script_fallback'],
      });
      // If the server doesn't respond to auth within 4s it's the wrong program — move on
      this._authTimeout = setTimeout(() => {
        if (!this._connected) {
          console.log('[WS] Auth timeout on', this.url, '— trying next port');
          this._ws.close();
        }
      }, 4000);
    };

    this._ws.onmessage = (event) => {
      let msg;
      try { msg = JSON.parse(event.data); } catch { return; }

      if (msg.type === 'auth_response') {
        clearTimeout(this._authTimeout);
        if (msg.status === 'accepted') {
          // Verify app_id if we have an expectation
          if (this._expectedAppId && msg.app_id && msg.app_id !== this._expectedAppId) {
            console.log(`[WS] Wrong server: expected "${this._expectedAppId}", got "${msg.app_id}" on ${this.url}`);
            this._wrongServer = true;
            this._ws.close();
            return;
          }
          this._authDenied = false;
          this._wrongServer = false;
          this._connected = true;
          this.connectedAppId = msg.app_id || null;
          this._startPing();
          console.log('[WS] Authenticated on', this.url, msg.app_id ? `(app: ${msg.app_id})` : '');
          if (this._onAuthSuccess) this._onAuthSuccess(msg);
        } else {
          console.error('[WS] Auth denied — fix the token in the popup, then Reconnect');
          this._authDenied = true;
          this._connected = false;
          this._stopPing();
          this._intentionalClose = true;
          if (this._onAuthFail) this._onAuthFail(msg);
          this._ws.close();
        }
        return;
      }

      if (msg.type === 'command' && this._commandHandler) {
        this._commandHandler(msg);
      }
    };

    this._ws.onclose = () => {
      clearTimeout(this._authTimeout);
      const wasConnected = this._connected;
      this._connected = false;
      this.connectedAppId = null;
      this._stopPing();
      // Cycle to the next URL when auth failed, wrong server, or was never established
      if (!wasConnected && this.urls.length > 1) {
        this._urlIndex = (this._urlIndex + 1) % this.urls.length;
        this.url = this.urls[this._urlIndex];
      }
      const intentional = this._intentionalClose;
      this._intentionalClose = false;
      if (!intentional && !this._authDenied) {
        // If we've cycled through all URLs and still not connected, try port scan
        if (!wasConnected && this._urlIndex === 0 && this._expectedAppId && !this._scanning) {
          this._scanPorts();
          return;
        }
        if (wasConnected) {
          console.log('[WS] Disconnected, reconnecting...');
        }
        this._wrongServer = false;
        this._scheduleReconnect();
      }
    };

    this._ws.onerror = () => {};
  }

  /**
   * Scan ±SCAN_RANGE ports around the preferred port looking for a server
   * with the matching app_id. Tries each port with a fast connect + auth + verify.
   */
  async _scanPorts() {
    const center = this._preferredPort || 8765;
    const start = Math.max(1024, center - SCAN_RANGE);
    const end = Math.min(65535, center + SCAN_RANGE);
    const known = new Set(this.urls.map(u => parseInt(u.split(':').pop())));

    console.log(`[WS] Scanning ports ${start}-${end} for app_id="${this._expectedAppId}"`);
    this._scanning = true;

    for (let port = start; port <= end; port++) {
      if (known.has(port)) continue;
      if (this._intentionalClose) break;

      const found = await this._probePort(port);
      if (found) {
        console.log(`[WS] Found matching server on port ${port}`);
        this._scanning = false;
        this._wrongServer = false;
        this.urls = [`ws://localhost:${port}`];
        this._urlIndex = 0;
        this.url = this.urls[0];
        this.connect();
        return;
      }
    }

    console.log('[WS] Port scan found no matching server');
    this._scanning = false;
    this._wrongServer = false;
    // Reset to original URLs and schedule normal retry
    this.urls = this._preferredPort ? [`ws://localhost:${this._preferredPort}`] : this._defaultUrls;
    this._urlIndex = 0;
    this.url = this.urls[0];
    this._scheduleReconnect();
  }

  _probePort(port) {
    return new Promise((resolve) => {
      const timeout = setTimeout(() => { try { ws.close(); } catch {} resolve(false); }, 3000);
      let ws;
      try {
        ws = new WebSocket(`ws://localhost:${port}`);
      } catch { clearTimeout(timeout); resolve(false); return; }

      ws.onopen = () => {
        ws.send(JSON.stringify({ type: 'auth', token: this._authToken, capabilities: [] }));
      };
      ws.onmessage = (e) => {
        clearTimeout(timeout);
        try {
          const msg = JSON.parse(e.data);
          if (msg.type === 'auth_response' && msg.status === 'accepted') {
            const match = !this._expectedAppId || msg.app_id === this._expectedAppId;
            ws.close();
            resolve(match);
            return;
          }
        } catch {}
        ws.close();
        resolve(false);
      };
      ws.onerror = () => { clearTimeout(timeout); resolve(false); };
      ws.onclose = () => { clearTimeout(timeout); resolve(false); };
    });
  }

  disconnect() {
    this._intentionalClose = true;
    this._stopPing();
    if (this._reconnectTimer) {
      clearTimeout(this._reconnectTimer);
      this._reconnectTimer = null;
    }
    if (this._ws) this._ws.close();
  }

  async reconnect() {
    this._authDenied = false;
    this._wrongServer = false;
    this.disconnect();
    this._intentionalClose = false;
    await this._loadSettings();
    await new Promise((r) => setTimeout(r, 500));
    this.connect();
  }

  onCommand(handler) {
    this._commandHandler = handler;
  }

  onAuthSuccess(callback) {
    this._onAuthSuccess = callback;
  }

  onAuthFail(callback) {
    this._onAuthFail = callback;
  }

  sendResponse(correlationId, status, data, error = null) {
    this._sendRaw({
      id: crypto.randomUUID(),
      correlation_id: correlationId,
      timestamp: new Date().toISOString(),
      type: 'response',
      status,
      data,
      error,
    });
  }

  sendEvent(eventType, data) {
    this._sendRaw({
      id: crypto.randomUUID(),
      timestamp: new Date().toISOString(),
      type: 'event',
      event: eventType,
      data,
    });
  }

  // ── Internal ──────────────────────────────────────────────────────────

  _sendRaw(obj) {
    if (this._ws && this._ws.readyState === WebSocket.OPEN) {
      this._ws.send(JSON.stringify(obj));
    }
  }

  _scheduleReconnect() {
    if (this._reconnectTimer) clearTimeout(this._reconnectTimer);
    this._reconnectTimer = setTimeout(() => {
      this._reconnectTimer = null;
      this.connect();
    }, this._reconnectDelay);
    this._reconnectDelay = Math.min(this._reconnectDelay * 2, this._maxReconnectDelay);
  }

  _startPing() {
    this._stopPing();
    this._pingInterval = setInterval(() => {
      if (this._ws && this._ws.readyState === WebSocket.OPEN) {
        this._sendRaw({ type: 'ping', timestamp: new Date().toISOString() });
      }
    }, 20000);
  }

  _stopPing() {
    if (this._pingInterval) {
      clearInterval(this._pingInterval);
      this._pingInterval = null;
    }
  }
}
