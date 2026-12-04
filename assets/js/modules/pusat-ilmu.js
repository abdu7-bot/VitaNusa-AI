/**
 * Pusat Ilmu Pengetahuan Islam — Topik ayat Al-Qur'an dan hadits terverifikasi.
 * Semua topik dan konten diambil dari backend API /islamic/topik (pusat backend).
 * Constructs all nodes strictly with createElement and textContent.
 */

function normalizeApiOrigin(rawUrl, { stripAsk = false } = {}) {
  let trimmed = String(rawUrl || '').trim();
  if (!trimmed) return '';
  try {
    const parsed = new URL(trimmed);
    if (!['http:', 'https:'].includes(parsed.protocol)) return '';
    if (stripAsk && parsed.pathname.endsWith('/ask')) parsed.pathname = parsed.pathname.slice(0, -4) || '/';
    const cleanPath = parsed.pathname.replace(/\/+$/, '');
    return `${parsed.origin}${cleanPath === '/' ? '' : cleanPath}`;
  } catch { return ''; }
}

export function resolveApiBase(metaContent = '', windowOrigin = '', { envApiBase = '', envAskUrl = '', windowApiBase = '', windowAskUrl = '' } = {}) {
  const candidates = [
    normalizeApiOrigin(windowApiBase),
    normalizeApiOrigin(windowAskUrl, { stripAsk: true }),
    normalizeApiOrigin(metaContent),
    normalizeApiOrigin(envApiBase),
    normalizeApiOrigin(envAskUrl, { stripAsk: true }),
  ];
  for (const candidate of candidates) if (candidate) return candidate;
  try {
    const parsed = new URL(windowOrigin);
    if (['http:', 'https:'].includes(parsed.protocol) && ['localhost', '127.0.0.1'].includes(parsed.hostname)) return '';
  } catch {}
  return null;
}

function createEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined && text !== null) el.textContent = String(text);
  return el;
}

function setStatus(box, message, isError = false) {
  if (!box) return;
  if (!message) { box.hidden = true; box.textContent = ''; box.classList.remove('error'); return; }
  box.hidden = false; box.textContent = message; box.classList.toggle('error', Boolean(isError));
}

async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: 'application/json' } });
  let payload = null;
  try { payload = await response.json(); } catch { payload = null; }
  if (!response.ok) throw new Error((payload && typeof payload.detail === 'string' && payload.detail.trim()) ? payload.detail.trim() : `Permintaan gagal (HTTP ${response.status}).`);
  return payload;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function getApiBase() {
  const metaEl = document.querySelector('meta[name="vitanusa-api-base"]');
  return resolveApiBase(
    metaEl ? (metaEl.getAttribute('content') || '') : '',
    window.location.origin,
    { windowApiBase: window.VITANUSA_ISLAMIC_API_BASE || '', windowAskUrl: window.VITANUSA_BACKEND_ASK_URL || '', envApiBase: import.meta.env?.VITE_ISLAMIC_API_BASE || '', envAskUrl: import.meta.env?.VITE_NUSA_BACKEND_ASK_URL || '' },
  );
}

function topicGridEl() { return document.getElementById('topic-grid'); }
function loadStatusEl() { return document.getElementById('load-status'); }
function detailPanelEl() { return document.getElementById('detail-view'); }
function detailTitleEl() { return document.getElementById('detail-title'); }
function detailContentEl() { return document.getElementById('detail-content'); }

function renderTopicCards(topics) {
  const grid = topicGridEl();
  grid.replaceChildren();
  if (!topics || topics.length === 0) {
    grid.appendChild(createEl('p', 'empty', 'Belum ada topik ilmu yang tersedia.'));
    return;
  }
  const cards = [];
  for (const t of topics) {
    const card = createEl('article', 'topic-card');
    card.tabIndex = 0;
    card.role = 'button';
    card.setAttribute('aria-label', `Buka topik ${t.title}`);
    const head = createEl('div', 'topic-head');
    head.appendChild(createEl('span', 'topic-emoji', t.emoji || '📖'));
    head.appendChild(createEl('h3', 'topic-title', t.title));
    card.appendChild(head);
    card.appendChild(createEl('p', 'topic-summary', t.summary || ''));
    const open = createEl('button', 'topic-open', 'Buka topik');
    open.type = 'button';
    open.dataset.slug = t.slug;
    open.addEventListener('click', () => openTopic(t.slug));
    card.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openTopic(t.slug); } });
    card.appendChild(open);
    cards.push(card);
  }
  grid.replaceChildren(...cards);
}

function renderVerseCard(v) {
  const card = createEl('article', 'item');
  card.appendChild(createEl('h4', 'cite', `QS ${v.surahNameLatin} (${v.surahNumber}:${v.ayahNumber})`));
  const ar = createEl('p', 'arabic-text', v.textUthmani || '');
  ar.setAttribute('dir', 'rtl'); ar.setAttribute('lang', 'ar');
  card.appendChild(ar);
  if (v.translationId) card.appendChild(createEl('p', 'translation', v.translationId));
  return card;
}

function renderHadithCard(h) {
  const card = createEl('article', 'item');
  const head = createEl('div', 'item-head');
  head.appendChild(createEl('span', 'grade-badge', h.grade.toUpperCase()));
  head.appendChild(createEl('span', 'cite', `HR ${h.collection} No. ${h.hadithNumber}`));
  card.appendChild(head);
  const ar = createEl('p', 'arabic-text', h.matanArabic || '');
  ar.setAttribute('dir', 'rtl'); ar.setAttribute('lang', 'ar');
  card.appendChild(ar);
  if (h.translationId) card.appendChild(createEl('p', 'translation', h.translationId));
  card.appendChild(createEl('p', 'meta-line', `Sumber: ${h.graderSource}`));
  return card;
}

async function openTopic(slug) {
  const apiBase = getApiBase();
  if (apiBase === null) { setStatus(loadStatusEl(), 'Konfigurasi backend API belum disetel.', true); return; }
  const btn = topicGridEl().querySelector(`button[data-slug="${slug}"]`);
  if (btn) { btn.disabled = true; btn.textContent = 'Memuat...'; }
  try {
    const data = await fetchJson(`${apiBase}/islamic/topik/${encodeURIComponent(slug)}`);
    detailTitleEl().textContent = data.title || slug;
    const container = detailContentEl();
    container.replaceChildren();
    const items = [];
    for (const v of data.verses || []) items.push(renderVerseCard(v));
    for (const h of data.hadiths || []) items.push(renderHadithCard(h));
    if (items.length === 0) {
      container.appendChild(createEl('p', 'empty', 'Konten topikal tidak tersedia saat ini.'));
    } else {
      container.replaceChildren(...items);
    }
    const panel = detailPanelEl();
    panel.setAttribute('open', 'true');
    panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setStatus(loadStatusEl(), '');
  } catch (err) {
    setStatus(loadStatusEl(), err.message, true);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Buka topik'; }
  }
}

async function loadTopics() {
  const apiBase = getApiBase();
  const grid = topicGridEl();
  const status = loadStatusEl();
  grid.replaceChildren();
  if (apiBase === null) {
    setStatus(status, 'Konfigurasi backend API belum disetel. Atur meta vitanusa-api-base untuk memuat topik ilmu.', true);
    grid.appendChild(createEl('p', 'empty', 'Tidak dapat memuat daftar topik tanpa konfigurasi backend.'));
    return;
  }
  setStatus(status, 'Memuat daftar topik ilmu...');
  try {
    const data = await fetchJson(`${apiBase}/islamic/topik`);
    setStatus(status, '');
    renderTopicCards(data.topics || []);
  } catch (err) {
    setStatus(status, err.message, true);
    grid.appendChild(createEl('p', 'empty', 'Gagal memuat daftar topik. Coba lagi nanti.'));
  }
}

function mount() {
  const panel = detailPanelEl();
  const close = document.getElementById('detail-close');
  close.addEventListener('click', () => panel.removeAttribute('open'));
  loadTopics();
}

if (typeof document !== 'undefined') { mount(); }
