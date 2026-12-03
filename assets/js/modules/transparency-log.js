const STORAGE_KEY = 'vitanusa_transparency_log_v1';
const KEY_STORAGE = 'vitanusa_transparency_key_v1';
const PANEL_CLASS = 'vitanusa-transparency-panel';
const BTN_CLASS = 'vitanusa-transparency-btn';
const MAX_ENTRIES = 500;

let panelOpen = false;
let styleInjected = false;

function hexToBytes(hex) {
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(hex.substr(i * 2, 2), 16);
  }
  return out;
}

function bytesToHex(buf) {
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function sha256Hex(text) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return bytesToHex(digest);
}

function canonicalBody(entry) {
  return JSON.stringify({
    seq: entry.seq,
    ts: entry.ts,
    type: entry.type,
    destination: entry.destination,
    detail: entry.detail,
    prev: entry.prev
  });
}

async function getHmacKey() {
  let raw = null;
  try {
    raw = localStorage.getItem(KEY_STORAGE);
  } catch {
    raw = null;
  }
  if (!raw) {
    raw = bytesToHex(crypto.getRandomValues(new Uint8Array(32)));
    try {
      localStorage.setItem(KEY_STORAGE, raw);
    } catch {}
  }
  return crypto.subtle.importKey(
    'raw',
    hexToBytes(raw),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign', 'verify']
  );
}

async function signBody(key, body) {
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(body));
  return bytesToHex(sig);
}

function readLog() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function writeLog(entries) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries.slice(-MAX_ENTRIES)));
  } catch {}
}

export async function recordTransparencyEvent({ type, destination, detail = '' }) {
  const entries = readLog();
  const prev = entries.length ? entries[entries.length - 1].hash : '0'.repeat(64);
  const seq = entries.length ? entries[entries.length - 1].seq + 1 : 1;
  const ts = new Date().toISOString();
  const body = canonicalBody({ seq, ts, type, destination, detail, prev });
  const hash = await sha256Hex(body);
  const key = await getHmacKey();
  const signature = await signBody(key, `${body}.${hash}`);
  entries.push({ seq, ts, type, destination, detail, prev, hash, signature });
  writeLog(entries);
  return { seq, hash };
}

export async function verifyTransparencyLog() {
  const entries = readLog();
  if (!entries.length) return { ok: true, count: 0, brokenAt: null };
  const key = await getHmacKey();
  let prev = '0'.repeat(64);
  for (let i = 0; i < entries.length; i++) {
    const e = entries[i];
    const body = canonicalBody(e);
    const hash = await sha256Hex(body);
    const sigOk = await crypto.subtle.verify(
      'HMAC',
      key,
      hexToBytes(e.signature),
      new TextEncoder().encode(`${body}.${hash}`)
    );
    if (e.seq !== i + 1 || e.prev !== prev || hash !== e.hash || !sigOk) {
      return { ok: false, count: entries.length, brokenAt: e.seq };
    }
    prev = e.hash;
  }
  return { ok: true, count: entries.length, brokenAt: null };
}

export function getTransparencyLog() {
  return readLog();
}

export function clearTransparencyLog() {
  writeLog([]);
}

function injectStyle() {
  if (styleInjected || typeof document === 'undefined') return;
  const style = document.createElement('style');
  style.id = 'vitanusa-transparency-style';
  style.textContent = `
    .${BTN_CLASS} {
      position: fixed;
      left: 16px;
      bottom: 16px;
      z-index: 9998;
      border: 1px solid #4f9e6b;
      background: rgba(20, 28, 24, 0.9);
      color: #9fe6b8;
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 13px;
      cursor: pointer;
      font-family: system-ui, sans-serif;
    }
    .${PANEL_CLASS} {
      position: fixed;
      left: 16px;
      bottom: 60px;
      z-index: 9998;
      width: min(420px, calc(100vw - 32px));
      max-height: calc(100vh - 90px);
      overflow: auto;
      box-sizing: border-box;
      padding: 16px 18px;
      border-radius: 16px;
      background: rgba(20, 28, 24, 0.97);
      color: #eef5ef;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      font-family: system-ui, sans-serif;
      line-height: 1.5;
    }
    .${PANEL_CLASS} h3 { margin: 0 0 8px; font-size: 15px; }
    .${PANEL_CLASS} .vt-row {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      padding: 6px 0;
      border-bottom: 1px solid rgba(255,255,255,0.08);
      font-size: 13px;
    }
    .${PANEL_CLASS} .vt-dest { color: #9fe6b8; word-break: break-all; }
    .${PANEL_CLASS} .vt-verify { margin-top: 10px; font-size: 13px; }
    .${PANEL_CLASS} .vt-ok { color: #9fe6b8; }
    .${PANEL_CLASS} .vt-bad { color: #ff9b9b; }
    .${PANEL_CLASS} .vt-actions { margin-top: 10px; display: flex; gap: 8px; }
    .${PANEL_CLASS} button {
      border: 1px solid #4f9e6b; background: transparent; color: #9fe6b8;
      border-radius: 8px; padding: 6px 10px; font-size: 13px; cursor: pointer;
    }
  `;
  document.head.appendChild(style);
  styleInjected = true;
}

function renderPanel() {
  if (typeof document === 'undefined') return;
  injectStyle();
  document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
  const entries = readLog();
  const panel = document.createElement('section');
  panel.className = PANEL_CLASS;
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'Transparansi data');
  const rows = entries.length
    ? entries
        .slice()
        .reverse()
        .map(
          (e) => `
        <div class="vt-row">
          <span class="vt-dest">${e.type} → ${e.destination || '-'}</span>
          <span>${new Date(e.ts).toLocaleString('id-ID')}</span>
        </div>`
        )
        .join('')
    : '<p class="vt-verify">Belum ada catatan upload.</p>';
  panel.innerHTML = `
    <h3>Transparansi Data</h3>
    <p class="vt-verify">Catatan upload (kapan, ke mana) · hash-chain + HMAC</p>
    ${rows}
    <div class="vt-verify" data-vt-status>Memeriksa...</div>
    <div class="vt-actions">
      <button type="button" data-vt-verify>Verifikasi</button>
      <button type="button" data-vt-close>Tutup</button>
    </div>
  `;
  panel.querySelector('[data-vt-close]').addEventListener('click', () => {
    panelOpen = false;
    panel.remove();
  });
  panel.querySelector('[data-vt-verify]').addEventListener('click', async () => {
    const status = panel.querySelector('[data-vt-status]');
    const result = await verifyTransparencyLog();
    if (result.ok) {
      status.className = 'vt-verify vt-ok';
      status.textContent = `Terverifikasi · ${result.count} entri · rantai utuh & tanda tangan valid`;
    } else {
      status.className = 'vt-verify vt-bad';
      status.textContent = `TAMPER · entri #${result.brokenAt} tidak cocok (rantai/tanda tangan)`;
    }
  });
  document.body.appendChild(panel);
  panelOpen = true;
  verifyTransparencyLog().then((result) => {
    const status = panel.querySelector('[data-vt-status]');
    if (!status) return;
    if (result.ok) {
      status.className = 'vt-verify vt-ok';
      status.textContent = `Terverifikasi · ${result.count} entri`;
    } else {
      status.className = 'vt-verify vt-bad';
      status.textContent = `TAMPER pada entri #${result.brokenAt}`;
    }
  });
}

export function initTransparencyLog() {
  if (typeof document === 'undefined') return () => {};
  injectStyle();
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = BTN_CLASS;
  btn.textContent = '🔒 Transparansi Data';
  btn.setAttribute('aria-label', 'Buka transparansi data');
  btn.addEventListener('click', () => {
    if (panelOpen) {
      document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
      panelOpen = false;
    } else {
      renderPanel();
    }
  });
  document.body.appendChild(btn);
  recordTransparencyEvent({ type: 'session', destination: 'lokal', detail: 'pembukaan aplikasi' }).catch(() => {});
  return () => {
    btn.remove();
    document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
  };
}