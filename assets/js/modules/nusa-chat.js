import { getNusaReply } from './nusa-knowledge.js?v=20260712-product-claim-v1';
import { getVitaNusaBaseUrl } from './pwa-install.js?v=20260716-android-pwa-v1';
import { createSanitizedContentFragment } from './content-sanitizer.js?v=20260725-content-rendering-security-v1';
import { createVoiceController } from './nusa-voice.js?v=20261204-voice-v1';

const ROUTE_OVERRIDES = Object.freeze({
  '#vitacheck': 'vitacheck.html',
  '#faq': 'faq.html',
  '#kontak': 'contact.html',
});

const SAFE_FALLBACK_TEXT = [
  'Saya belum mempunyai informasi yang cukup untuk menjawab pertanyaan itu secara aman.',
  '',
  'Yang bisa dilakukan:',
  '',
  '- tulis pertanyaan lebih spesifik',
  '- berikan konteks umum tanpa data pribadi sensitif',
  '- pilih topik VitaCheck, artikel, produk amanah, atau kebiasaan sehat',
  '',
  'Untuk keluhan berat atau darurat, segera cari bantuan medis.',
].join('\n');

const SAFE_FALLBACK_REPLY = Object.freeze({
  text: SAFE_FALLBACK_TEXT,
  actions: [],
});

const BACKEND_INTENT_ALIASES = Object.freeze({
  product_claim: 'product-claim',
});

// Ganti ke URL Render nanti lewat window.VITANUSA_BACKEND_ASK_URL, meta,
// atau .env Vite: VITE_NUSA_BACKEND_ASK_URL=https://nama-backend.onrender.com/ask
const DEFAULT_LOCAL_BACKENDS = Object.freeze([
  'http://127.0.0.1:8000/ask',
  'http://localhost:8000/ask',
]);

const ACTIVE_BACKEND_STORAGE_KEY = 'VITANUSA_ACTIVE_BACKEND_ASK_URL';
const CHAT_SESSION_STORAGE_KEY = 'VITANUSA_CHAT_SESSION_ID';
const BACKEND_TIMEOUT_MS = 60000;
const UNORDERED_LIST_PATTERN = /^-\s+(.+)$/;
const ORDERED_LIST_PATTERN = /^\d+\.\s+(.+)$/;
const CHAT_CONTROLLERS = new WeakMap();
const APP_BASE_URL = getVitaNusaBaseUrl(import.meta.url);

function getActionHref(action) {
  const href = String(ROUTE_OVERRIDES[action?.href] || action?.href || '').trim();
  if (!href) return '';
  if (href.startsWith('#')) return href;

  try {
    const url = /^(?:https?:|mailto:)/i.test(href)
      ? new URL(href)
      : new URL(href.replace(/^\/+/, ''), APP_BASE_URL);
    return ['http:', 'https:', 'mailto:'].includes(url.protocol) ? url.href : '';
  } catch {
    return '';
  }
}

function getContextActions(reply) {
  return reply.actions || [];
}

function scrollLogToBottom(log) {
  if (!log) return;

  window.requestAnimationFrame(() => {
    log.scrollTop = log.scrollHeight;
  });
}

function focusInputWithoutPageScroll(input) {
  try {
    input.focus({ preventScroll: true });
  } catch {
    input.focus();
  }
}

function resizeChatInput(input) {
  if (!(input instanceof HTMLTextAreaElement)) return;

  const maxHeight = 144;

  input.style.height = 'auto';

  const nextHeight = Math.min(input.scrollHeight, maxHeight);

  input.style.height = `${nextHeight}px`;
  input.style.overflowY = input.scrollHeight > maxHeight ? 'auto' : 'hidden';
}

function createRouteLink(action) {
  const href = getActionHref(action);
  const link = document.createElement(href ? 'a' : 'span');
  link.className = 'nusa-route-link';
  if (href) link.href = href;
  else link.setAttribute('aria-disabled', 'true');
  link.textContent = String(action?.label || 'Buka tautan');
  return link;
}

function appendPlainText(container, text) {
  const paragraph = document.createElement('p');
  paragraph.textContent = String(text || '');
  container.append(paragraph);
}

function appendParagraph(container, lines) {
  const text = lines.join(' ').trim();
  if (!text) return;

  const paragraph = document.createElement('p');
  paragraph.textContent = text;
  container.append(paragraph);
}

function appendListItem(list, text) {
  const item = document.createElement('li');
  item.textContent = text.trim();
  list.append(item);
}

function appendFormattedText(container, text) {
  const formatted = document.createElement('div');
  formatted.className = 'nusa-formatted-response';

  const lines = String(text || '').split(/\r?\n/);
  let paragraphLines = [];
  let activeList = null;
  let activeListType = '';

  const flushParagraph = () => {
    appendParagraph(formatted, paragraphLines);
    paragraphLines = [];
  };

  const closeList = () => {
    activeList = null;
    activeListType = '';
  };

  for (const line of lines) {
    const trimmed = line.trim();

    if (!trimmed) {
      flushParagraph();
      closeList();
      continue;
    }

    const unorderedMatch = trimmed.match(UNORDERED_LIST_PATTERN);
    const orderedMatch = trimmed.match(ORDERED_LIST_PATTERN);
    const listMatch = unorderedMatch || orderedMatch;

    if (listMatch) {
      const listType = unorderedMatch ? 'ul' : 'ol';
      flushParagraph();

      if (!activeList || activeListType !== listType) {
        activeList = document.createElement(listType);
        activeListType = listType;
        formatted.append(activeList);
      }

      appendListItem(activeList, listMatch[1]);
      continue;
    }

    closeList();
    paragraphLines.push(trimmed);
  }

  flushParagraph();

  if (!formatted.hasChildNodes()) {
    appendPlainText(formatted, '');
  }

  container.append(formatted);
}

function appendKnowledgeDetail(container, html) {
  if (!html) return;

  const detail = document.createElement('div');
  detail.className = 'nusa-knowledge-detail';
  detail.append(createSanitizedContentFragment(html, detail.ownerDocument));
  if (!detail.hasChildNodes()) return;
  container.append(detail);
}

const MAX_CLIENT_SSE_DELTA_LEN = 512;
const MAX_CLIENT_SSE_TOTAL_LEN = 24000;
const SSE_RESERVED_LINE_PATTERN = /(?:^|[\r\n])\s*(?:data:|event:|id:|retry:)/i;
const FORBIDDEN_SSE_CONTROL_PATTERN = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]/;

export function parseSseChunk(rawChunk) {
  const text = String(rawChunk || '').replace(/\r\n/g, '\n');
  const blocks = text.split('\n\n');
  const rest = blocks.pop() ?? '';
  const events = [];

  for (const block of blocks) {
    if (!block.trim()) continue;
    let eventName = 'message';
    let eventId = '';
    const dataLines = [];
    for (const line of block.split('\n')) {
      if (line.startsWith('id:')) {
        eventId = line.slice(3).trim();
      } else if (line.startsWith('event:')) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (!dataLines.length) continue;
    const rawData = dataLines.join('\n');
    try {
      events.push({ event: eventName, id: eventId, data: JSON.parse(rawData) });
    } catch {
      events.push({ event: eventName, id: eventId, data: rawData });
    }
  }

  return { events, rest };
}

export function validateSseDeltaEvent(eventItem, state = {}) {
  const payload = eventItem?.data;
  if (!payload || typeof payload !== 'object' || typeof payload.delta !== 'string' || !payload.delta) {
    return { valid: false, reason: 'invalid_payload' };
  }
  const delta = payload.delta;
  if (delta.length > MAX_CLIENT_SSE_DELTA_LEN) {
    return { valid: false, reason: 'delta_too_large' };
  }
  if (delta.includes('\r') || FORBIDDEN_SSE_CONTROL_PATTERN.test(delta)) {
    return { valid: false, reason: 'forbidden_control_char' };
  }
  if (SSE_RESERVED_LINE_PATTERN.test(delta)) {
    return { valid: false, reason: 'reserved_sse_field' };
  }
  const nextTotalLength = (state.totalLength || 0) + delta.length;
  if (nextTotalLength > MAX_CLIENT_SSE_TOTAL_LEN) {
    return { valid: false, reason: 'total_length_exceeded' };
  }

  const rawSeq = payload.seq !== undefined ? payload.seq : (eventItem?.id ? Number(eventItem.id) : undefined);
  let nextSeq = state.lastSeq || 0;
  if (rawSeq !== undefined && rawSeq !== '') {
    if (!Number.isInteger(rawSeq) || rawSeq < 1 || rawSeq !== nextSeq + 1) {
      return { valid: false, reason: 'invalid_sequence' };
    }
    nextSeq = rawSeq;
  } else {
    nextSeq += 1;
  }

  let nextStreamId = state.streamId || null;
  if (payload.streamId !== undefined && payload.streamId !== null && payload.streamId !== '') {
    const incomingStreamId = String(payload.streamId);
    if (nextStreamId && incomingStreamId !== nextStreamId) {
      return { valid: false, reason: 'stream_id_mismatch' };
    }
    nextStreamId = incomingStreamId;
  }

  return {
    valid: true,
    delta,
    nextSeq,
    streamId: nextStreamId,
    totalLength: nextTotalLength,
  };
}

function createVerificationSummaryElement(summary, doc) {
  if (!summary || !doc) return null;
  const action = String(summary.action || 'release');
  const status = summary.approved === false || action === 'block_and_replace'
    ? 'blocked'
    : action === 'qualify'
      ? 'caution'
      : 'verified';
  const label = status === 'blocked'
    ? 'Diblokir & Diamankan'
    : status === 'caution'
      ? 'Perlu Kehati-hatian'
      : 'Terverifikasi Aman';
  const details = [];
  if (typeof summary.evidenceCount === 'number' && summary.evidenceCount > 0) {
    details.push(`${summary.evidenceCount} rujukan`);
  }
  if (summary.hasPrimaryDalil) {
    details.push('dalil primer');
  }

  const badge = doc.createElement('div');
  badge.className = 'nusa-verification-badge';
  badge.setAttribute('data-status', status);

  const labelEl = doc.createElement('strong');
  labelEl.textContent = label;
  badge.append(labelEl);

  if (details.length) {
    const metaEl = doc.createElement('span');
    metaEl.textContent = ` · ${details.join(' · ')}`;
    badge.append(metaEl);
  }
  return badge;
}

export function createSafeSourceUrl(rawUrl, baseUrl = APP_BASE_URL) {
  const href = String(rawUrl || '').trim();
  if (!href) return '';
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) && !/^https?:/i.test(href)) {
    return '';
  }
  try {
    const url = /^https?:/i.test(href)
      ? new URL(href)
      : new URL(href.replace(/^\/+/, ''), baseUrl);
    return ['http:', 'https:'].includes(url.protocol) ? url.href : '';
  } catch {
    return '';
  }
}

function createIslamicEvidenceElement(evidence, doc) {
  if (!evidence || evidence.status !== 'verified_match' || !doc) return null;
  const verses = Array.isArray(evidence.verses) ? evidence.verses : [];
  const hadiths = Array.isArray(evidence.hadiths) ? evidence.hadiths : [];
  if (!verses.length && !hadiths.length) return null;

  const section = doc.createElement('section');
  section.className = 'nusa-islamic-evidence';
  section.setAttribute('aria-label', 'Dalil terverifikasi dari korpus VitaNusa');

  const heading = doc.createElement('strong');
  heading.className = 'nusa-islamic-heading';
  heading.textContent = 'Dalil Terverifikasi';
  section.append(heading);

  for (const verse of verses) {
    const card = doc.createElement('div');
    card.className = 'nusa-dalil-item';

    const ref = doc.createElement('div');
    ref.className = 'nusa-dalil-ref';
    ref.textContent = `QS ${verse.surahNameLatin || ''} (${verse.surahNumber}:${verse.ayahNumber})`;
    card.append(ref);

    if (verse.textUthmani) {
      const arabic = doc.createElement('p');
      arabic.className = 'nusa-arabic-text';
      arabic.setAttribute('dir', 'rtl');
      arabic.setAttribute('lang', 'ar');
      arabic.textContent = String(verse.textUthmani);
      card.append(arabic);
    }

    if (verse.translationId) {
      const tr = doc.createElement('p');
      tr.className = 'nusa-dalil-translation';
      tr.textContent = String(verse.translationId);
      card.append(tr);
    }
    section.append(card);
  }

  for (const hadith of hadiths) {
    const card = doc.createElement('div');
    card.className = 'nusa-dalil-item';

    const ref = doc.createElement('div');
    ref.className = 'nusa-dalil-ref';
    const grade = hadith.grade ? ` · ${hadith.grade}` : '';
    ref.textContent = `HR ${hadith.collection || ''} No. ${hadith.hadithNumber || ''}${grade}`;
    card.append(ref);

    if (hadith.matanArabic) {
      const arabic = doc.createElement('p');
      arabic.className = 'nusa-arabic-text';
      arabic.setAttribute('dir', 'rtl');
      arabic.setAttribute('lang', 'ar');
      arabic.textContent = String(hadith.matanArabic);
      card.append(arabic);
    }

    if (hadith.translationId) {
      const tr = doc.createElement('p');
      tr.className = 'nusa-dalil-translation';
      tr.textContent = String(hadith.translationId);
      card.append(tr);
    }
    section.append(card);
  }

  if (evidence.boundaryNote) {
    const note = doc.createElement('small');
    note.className = 'nusa-dalil-note';
    note.textContent = String(evidence.boundaryNote);
    section.append(note);
  }

  return section;
}

function createSourcesElement(sources, doc) {
  if (!Array.isArray(sources) || !sources.length || !doc) return null;
  const items = sources.filter((src) => src && String(src.name || '').trim());
  if (!items.length) return null;

  const details = doc.createElement('details');
  details.className = 'nusa-sources-box';

  const summary = doc.createElement('summary');
  summary.textContent = `Rujukan Terverifikasi (${items.length})`;
  details.append(summary);

  const list = doc.createElement('ul');
  list.className = 'nusa-sources-list';
  for (const src of items) {
    const li = doc.createElement('li');
    const safeUrl = createSafeSourceUrl(src.url);
    if (safeUrl) {
      const link = doc.createElement('a');
      link.href = safeUrl;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = String(src.name);
      li.append(link);
    } else {
      const title = doc.createElement('span');
      title.className = 'nusa-source-name';
      title.textContent = String(src.name);
      li.append(title);
    }
    if (src.snippet) {
      const excerpt = doc.createElement('p');
      excerpt.className = 'nusa-source-snippet';
      excerpt.textContent = String(src.snippet);
      li.append(excerpt);
    }
    list.append(li);
  }
  details.append(list);
  return details;
}

function createFollowUpPromptsElement(prompts, doc) {
  if (!Array.isArray(prompts) || !prompts.length || !doc) return null;
  const cleanPrompts = prompts
    .map((p) => String(p || '').trim())
    .filter(Boolean)
    .slice(0, 3);
  if (!cleanPrompts.length) return null;

  const wrapper = doc.createElement('div');
  wrapper.className = 'nusa-followup-list';
  wrapper.setAttribute('role', 'group');
  wrapper.setAttribute('aria-label', 'Pertanyaan lanjutan yang disarankan');

  for (const promptText of cleanPrompts) {
    const chip = doc.createElement('button');
    chip.type = 'button';
    chip.className = 'nusa-followup-chip';
    chip.setAttribute('data-nusa-prompt', promptText);
    chip.textContent = promptText;
    wrapper.append(chip);
  }
  return wrapper;
}

function createSpeakButton(text, doc, voiceController) {
  if (!voiceController?.getCapabilities?.().ttsSupported || !doc || !text) return null;
  const btn = doc.createElement('button');
  btn.type = 'button';
  btn.className = 'nusa-speak-btn';
  btn.setAttribute('data-nusa-speak', 'true');
  btn.setAttribute('aria-label', 'Bacakan jawaban dengan suara lokal');
  btn.textContent = '🔊 Dengarkan';
  btn.addEventListener('click', () => {
    if (voiceController.getCapabilities().speaking) {
      voiceController.stopSpeaking();
      btn.textContent = '🔊 Dengarkan';
      return;
    }
    const started = voiceController.speak(text, {
      onEnd: () => {
        btn.textContent = '🔊 Dengarkan';
      },
    });
    if (started) {
      btn.textContent = '⏹️ Hentikan';
    }
  });
  return btn;
}

function populateAssistantBubble(bubble, reply, voiceController = null) {
  bubble.replaceChildren();
  appendFormattedText(bubble, reply?.text || '');
  appendKnowledgeDetail(bubble, reply?.html || '');

  const evidenceBox = createIslamicEvidenceElement(reply?.islamicEvidence, bubble.ownerDocument);
  if (evidenceBox) {
    bubble.append(evidenceBox);
  }

  const badge = createVerificationSummaryElement(reply?.verificationSummary, bubble.ownerDocument);
  if (badge) {
    bubble.append(badge);
  }

  const sourcesBox = createSourcesElement(reply?.sources, bubble.ownerDocument);
  if (sourcesBox) {
    bubble.append(sourcesBox);
  }

  const actions = Array.isArray(reply?.actions) ? reply.actions : [];
  if (actions.length) {
    const actionRow = document.createElement('div');
    actionRow.className = 'nusa-route-actions';
    actionRow.append(...actions.map(createRouteLink));
    bubble.append(actionRow);
  }

  const followUps = createFollowUpPromptsElement(reply?.followUpPrompts, bubble.ownerDocument);
  if (followUps) {
    bubble.append(followUps);
  }

  const speakBtn = createSpeakButton(reply?.text || '', bubble.ownerDocument, voiceController);
  if (speakBtn) {
    const voiceBar = bubble.ownerDocument.createElement('div');
    voiceBar.className = 'nusa-voice-controls';
    voiceBar.append(speakBtn);
    bubble.append(voiceBar);
  }
}

function appendMessage(log, role, text, actions = [], html = '', verificationSummary = null, voiceController = null, extra = {}) {
  const message = document.createElement('article');
  message.className = `nusa-message ${role}`;

  const bubble = document.createElement('div');
  bubble.className = 'nusa-bubble';

  if (role === 'assistant') {
    populateAssistantBubble(
      bubble,
      {
        text,
        actions,
        html,
        verificationSummary,
        sources: extra?.sources || [],
        islamicEvidence: extra?.islamicEvidence || null,
        followUpPrompts: extra?.followUpPrompts || [],
      },
      voiceController,
    );
  } else {
    appendPlainText(bubble, text);
  }

  message.append(bubble);
  log.append(message);
  log.hidden = false;
  scrollLogToBottom(log);
  return message;
}

function createStreamingAssistantMessage(log, voiceController = null) {
  const message = document.createElement('article');
  message.className = 'nusa-message assistant is-streaming';

  const bubble = document.createElement('div');
  bubble.className = 'nusa-bubble';
  appendPlainText(bubble, 'Menyiapkan jawaban terverifikasi...');

  message.append(bubble);
  log.append(message);
  log.hidden = false;
  scrollLogToBottom(log);

  return {
    message,
    updateStatus(statusText) {
      bubble.replaceChildren();
      appendPlainText(bubble, statusText || 'Memproses...');
      scrollLogToBottom(log);
    },
    updateText(partialText) {
      bubble.replaceChildren();
      appendFormattedText(bubble, partialText || '');
      scrollLogToBottom(log);
    },
    finalize(reply) {
      message.classList.remove('is-streaming');
      populateAssistantBubble(bubble, reply || SAFE_FALLBACK_REPLY, voiceController);
      scrollLogToBottom(log);
    },
    remove() {
      message.remove();
    },
  };
}

function renderReply(log, reply, voiceController = null) {
  appendMessage(
    log,
    'assistant',
    reply.text,
    getContextActions(reply),
    reply.html || '',
    reply.verificationSummary || null,
    voiceController,
    {
      sources: reply.sources || [],
      islamicEvidence: reply.islamicEvidence || null,
      followUpPrompts: reply.followUpPrompts || [],
    },
  );
  scrollLogToBottom(log);
}

function escapeHtml(value) {
  return String(value || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function normalizeAskUrl(value) {
  const raw = String(value || '').trim();
  if (!raw) return '';

  const withoutTrailingSlash = raw.replace(/\/+$/, '');
  if (withoutTrailingSlash.endsWith('/ask')) return withoutTrailingSlash;

  return `${withoutTrailingSlash}/ask`;
}

function pushUniqueUrl(list, value) {
  const normalized = normalizeAskUrl(value);
  if (normalized && !list.includes(normalized)) {
    list.push(normalized);
  }
}

function getBackendAskUrls() {
  const urls = [];

  pushUniqueUrl(urls, window.VITANUSA_BACKEND_ASK_URL);

  const metaUrl = document
    .querySelector('meta[name="vitanusa-backend-ask-url"]')
    ?.getAttribute('content');
  pushUniqueUrl(urls, metaUrl);

  const envUrl = import.meta.env?.VITE_NUSA_BACKEND_ASK_URL;
  pushUniqueUrl(urls, envUrl);

  if (
    typeof window !== 'undefined' &&
    ['http:', 'https:'].includes(window.location?.protocol || '') &&
    window.location?.origin
  ) {
    pushUniqueUrl(urls, `${window.location.origin}/ask`);
  }

  try {
    pushUniqueUrl(urls, window.sessionStorage?.getItem(ACTIVE_BACKEND_STORAGE_KEY));
  } catch {
    // sessionStorage bisa tidak tersedia pada mode privasi tertentu.
  }

  DEFAULT_LOCAL_BACKENDS.forEach((url) => pushUniqueUrl(urls, url));

  return urls;
}

function rememberActiveBackendUrl(url) {
  try {
    window.sessionStorage?.setItem(ACTIVE_BACKEND_STORAGE_KEY, url);
  } catch {
    // Abaikan bila browser membatasi sessionStorage.
  }
}

function createSessionId() {
  try {
    if (window.crypto?.randomUUID) return window.crypto.randomUUID();
  } catch {
    // Lanjut ke fallback di bawah.
  }
  return `nusa-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

// Sesi obrolan (dan konteks percakapan yang diingat backend) dipetakan ke id
// ini, disimpan per-tab lewat sessionStorage supaya percakapan multi-giliran
// tetap nyambung selama tab terbuka, tapi otomatis "lupa" saat tab ditutup
// atau pengguna menekan tombol "Chat Baru" (lihat resetChatSession()).
function getOrCreateChatSessionId() {
  try {
    const existing = window.sessionStorage?.getItem(CHAT_SESSION_STORAGE_KEY);
    if (existing) return existing;
  } catch {
    // sessionStorage bisa tidak tersedia pada mode privasi tertentu.
  }

  const created = createSessionId();
  try {
    window.sessionStorage?.setItem(CHAT_SESSION_STORAGE_KEY, created);
  } catch {
    // Abaikan bila browser membatasi sessionStorage; sesi hanya berlaku di memori.
  }
  return created;
}

function resetChatSession() {
  try {
    window.sessionStorage?.removeItem(CHAT_SESSION_STORAGE_KEY);
  } catch {
    // Abaikan bila browser membatasi sessionStorage.
  }
}

function rememberChatSessionId(sessionId) {
  if (!sessionId) return;
  try {
    window.sessionStorage?.setItem(CHAT_SESSION_STORAGE_KEY, sessionId);
  } catch {
    // Abaikan bila browser membatasi sessionStorage.
  }
}

async function fetchJsonWithTimeout(url, options = {}) {
  const { signal: externalSignal, ...fetchOptions } = options;
  const controller = new AbortController();
  const onExternalAbort = () => controller.abort();
  if (externalSignal?.aborted) {
    controller.abort();
  } else if (externalSignal?.addEventListener) {
    externalSignal.addEventListener('abort', onExternalAbort, { once: true });
  }
  const timeoutId = window.setTimeout(() => controller.abort(), BACKEND_TIMEOUT_MS);

  try {
    const response = await fetch(url, {
      ...fetchOptions,
      signal: controller.signal,
    });
    return response;
  } finally {
    window.clearTimeout(timeoutId);
    externalSignal?.removeEventListener?.('abort', onExternalAbort);
  }
}

function buildBackendReflectionHtml(data) {
  const reflection = data?.quranicReflection;
  if (!reflection?.text) return '';

  const note = reflection.note
    ? `<small>${escapeHtml(reflection.note)}</small>`
    : '';

  return `
    <section class="nusa-knowledge-section">
      <strong>Refleksi Qur'ani</strong>
      <p>${escapeHtml(reflection.text)}</p>
      ${note}
    </section>
  `;
}

function mapBackendAnswer(data) {
  const backendIntent = String(data.intent || 'answer').trim();
  const normalizedIntent = BACKEND_INTENT_ALIASES[backendIntent] || backendIntent || 'answer';
  const rawSources = [
    ...(Array.isArray(data.sources) ? data.sources : []),
    ...(Array.isArray(data.knowledgeCitations) ? data.knowledgeCitations : []),
  ];

  return {
    id: `backend-${normalizedIntent}`,
    text: data.answer || 'Maaf, backend belum memberikan jawaban.',
    html: buildBackendReflectionHtml(data),
    actions: Array.isArray(data.actions) ? data.actions : [],
    verificationSummary: data.verificationSummary || null,
    sources: rawSources,
    islamicEvidence: data.islamicEvidence || null,
    followUpPrompts: Array.isArray(data.followUpPrompts) ? data.followUpPrompts : [],
  };
}

export function initNusaChat({
  rootSelector = '[data-nusa-chat]',
  rootElement = null,
  resetElement = null,
} = {}) {
  const root = rootElement || document.querySelector(rootSelector);
  if (!root) return null;
  if (CHAT_CONTROLLERS.has(root)) return CHAT_CONTROLLERS.get(root);

  const log = root.querySelector('[data-nusa-chat-log]');
  const form = root.querySelector('[data-nusa-chat-form]');
  const input = root.querySelector('[data-nusa-chat-input]');
  const resetButton = resetElement || root.querySelector('[data-nusa-chat-reset]');

  if (!log || !form || !input) return null;

  let activeAbortController = null;
  const state = {
    requestId: 0,
    busy: false,
    hasConversation: false,
    backendState: navigator.onLine === false ? 'offline' : 'unknown',
  };

  let micButton = form.querySelector('[data-nusa-mic]');
  const voiceController = createVoiceController({
    win: root.ownerDocument?.defaultView || globalThis,
    onTranscript(transcript) {
      input.value = transcript;
      resizeChatInput(input);
    },
    onStateChange(voiceState) {
      if (micButton) {
        micButton.setAttribute('aria-pressed', voiceState.listening ? 'true' : 'false');
        micButton.textContent = voiceState.listening ? '🔴' : '🎙️';
      }
    },
  });

  if (!micButton && voiceController.getCapabilities().sttSupported && form.ownerDocument) {
    micButton = form.ownerDocument.createElement('button');
    micButton.type = 'button';
    micButton.className = 'nusa-voice-btn';
    micButton.setAttribute('data-nusa-mic', 'true');
    micButton.setAttribute('aria-label', 'Bicara ke Nusa AI');
    micButton.setAttribute('aria-pressed', 'false');
    micButton.textContent = '🎙️';
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn && submitBtn.parentNode === form) {
      form.insertBefore(micButton, submitBtn);
    } else {
      form.append(micButton);
    }
  }
  micButton?.addEventListener('click', () => {
    voiceController.toggleListening();
  });

  const emitState = () => {
    const EventConstructor = root.ownerDocument?.defaultView?.CustomEvent || CustomEvent;
    root.dispatchEvent(new EventConstructor('nusa-chat-state', {
      detail: {
        busy: state.busy,
        hasConversation: state.hasConversation,
        backendState: state.backendState,
      },
    }));
  };

  log.replaceChildren();
  log.hidden = true;

  input.addEventListener('input', () => {
    resizeChatInput(input);
  });

  input.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter') return;
    if (event.isComposing) return;
    if (event.shiftKey) return;

    event.preventDefault();
    form.requestSubmit();
  });

  resizeChatInput(input);

  function resetChat({ focus = true } = {}) {
    state.requestId += 1;
    activeAbortController?.abort();
    activeAbortController = null;
    state.busy = false;
    state.hasConversation = false;
    log.replaceChildren();
    log.hidden = true;
    input.value = '';
    resizeChatInput(input);
    // "Chat Baru" juga memulai sesi backend yang baru: percakapan lama tidak
    // lagi diingat, konsisten dengan tampilan yang dikosongkan di sini.
    resetChatSession();
    emitState();
    if (focus) {
      focusInputWithoutPageScroll(input);
    }
  }

  function handleQuestion(value) {
    const question = value.trim();
    if (!question) return;

    activeAbortController?.abort();
    const requestController = typeof AbortController === 'function' ? new AbortController() : null;
    activeAbortController = requestController;
    const requestId = ++state.requestId;
    state.busy = true;
    state.hasConversation = true;
    state.backendState = navigator.onLine === false ? 'offline' : 'checking';
    emitState();
    appendMessage(log, 'user', question);
    input.value = '';
    resizeChatInput(input);
    scrollLogToBottom(log);

    setTimeout(async () => {
      if (requestId !== state.requestId || requestController?.signal?.aborted) return;
      let streamBubble = null;
      try {
        let reply;

        if (navigator.onLine === false) {
          state.backendState = 'offline';
          reply = await getNusaReply(question);
        } else {
          try {
            streamBubble = createStreamingAssistantMessage(log, voiceController);
            let accumulated = '';
            reply = await getNusaBackendReplyStream(question, {
              signal: requestController?.signal,
              onStatus(msg) {
                if (requestId === state.requestId && !accumulated) {
                  streamBubble.updateStatus(msg);
                }
              },
              onDelta(chunk) {
                if (requestId === state.requestId) {
                  accumulated += chunk;
                  streamBubble.updateText(accumulated);
                }
              },
            });
            state.backendState = 'online';
          } catch (backendError) {
            streamBubble?.remove();
            streamBubble = null;
            if (requestController?.signal?.aborted || requestId !== state.requestId) {
              return;
            }
            state.backendState = navigator.onLine === false ? 'offline' : 'unavailable';
            console.warn('Backend belum bisa dipakai, pakai jawaban lokal:', backendError);
            reply = await getNusaReply(question);
          }
        }

        if (requestId !== state.requestId) {
          streamBubble?.remove();
          return;
        }
        if (streamBubble) {
          streamBubble.finalize(reply || SAFE_FALLBACK_REPLY);
        } else {
          renderReply(log, reply || SAFE_FALLBACK_REPLY, voiceController);
        }
      } catch (error) {
        streamBubble?.remove();
        if (requestId !== state.requestId) return;
        console.warn('Nusa reply failed:', error);
        renderReply(log, SAFE_FALLBACK_REPLY, voiceController);
      } finally {
        if (requestId === state.requestId) {
          state.busy = false;
          emitState();
        }
      }
    }, 120);
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    handleQuestion(input.value);
  });

  resetButton?.addEventListener('click', () => {
    resetChat();
  });

  root.addEventListener('click', (event) => {
    const button = event.target instanceof Element
      ? event.target.closest('[data-nusa-prompt]')
      : null;

    if (!button || !root.contains(button)) return;

    handleQuestion(button.dataset.nusaPrompt || button.textContent || '');
    focusInputWithoutPageScroll(input);
  });

  const controller = {
    ask: handleQuestion,
    reset: resetChat,
    setDraft(value, { focus = true } = {}) {
      input.value = String(value || '').slice(0, 6000);
      resizeChatInput(input);
      if (focus) focusInputWithoutPageScroll(input);
    },
    getState() {
      return { ...state };
    },
  };
  CHAT_CONTROLLERS.set(root, controller);
  root.setAttribute('data-nusa-chat-ready', 'true');
  emitState();
  return controller;
}

function updateNusaSession(session, question, reply) {
  session.turnCount += 1;
  session.lastUserMessage = question;
  session.lastAssistantReply = reply;
  session.lastIntent = reply?.id || '';
  session.lastActions = reply?.actions || [];

  if (reply?.id?.includes('product') || question.toLowerCase().includes('produk')) {
    session.lastTopic = 'product';
  }

  if (question.toLowerCase().includes('vitacheck')) {
    session.lastTopic = 'vitacheck';
  }

  if (question.toLowerCase().includes('artikel')) {
    session.lastTopic = 'article';
  }

  if (
    question.toLowerCase().includes('prinsip amanah') ||
    question.toLowerCase().includes('produk bukan obat') ||
    question.toLowerCase().includes('testimoni bukan bukti')
  ) {
    session.productEducationSeen = true;
  }
}

async function getNusaBackendReply(question, { signal = undefined } = {}) {
  const urls = getBackendAskUrls();
  const sessionId = getOrCreateChatSessionId();
  let lastError = null;

  for (const url of urls) {
    if (signal?.aborted) {
      throw new DOMException('Request aborted', 'AbortError');
    }
    try {
      const response = await fetchJsonWithTimeout(url, {
        method: 'POST',
        signal,
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question,
          includeQuranicReflection: false,
          sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Backend error ${response.status} dari ${url}`);
      }

      const data = await response.json();
      rememberActiveBackendUrl(url);
      rememberChatSessionId(data.sessionId);
      return mapBackendAnswer(data);
    } catch (error) {
      if (signal?.aborted || error?.name === 'AbortError') {
        throw error;
      }
      lastError = error;
      console.warn('Backend candidate gagal:', url, error);
    }
  }

  throw lastError || new Error('Tidak ada URL backend yang bisa dipakai.');
}

async function getNusaBackendReplyStream(question, { onStatus = () => {}, onDelta = () => {}, signal = undefined } = {}) {
  const urls = getBackendAskUrls();
  const sessionId = getOrCreateChatSessionId();
  let lastError = null;

  for (const url of urls) {
    if (signal?.aborted) {
      throw new DOMException('Request aborted', 'AbortError');
    }
    const streamUrl = url.replace(/\/ask\/?$/, '/ask/stream');
    try {
      const response = await fetchJsonWithTimeout(streamUrl, {
        method: 'POST',
        signal,
        headers: {
          'Content-Type': 'application/json',
          Accept: 'text/event-stream, application/json',
        },
        body: JSON.stringify({
          question,
          includeQuranicReflection: false,
          sessionId,
        }),
      });

      if (!response.ok) {
        if (response.status === 404 || response.status === 405) {
          return await getNusaBackendReply(question, { signal });
        }
        throw new Error(`Backend stream error ${response.status} dari ${streamUrl}`);
      }

      const contentType = String(response.headers?.get?.('content-type') || '');
      if (!contentType.includes('text/event-stream') || !response.body?.getReader) {
        const data = await response.json();
        rememberActiveBackendUrl(url);
        rememberChatSessionId(data.sessionId);
        return mapBackendAnswer(data);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';
      let donePayload = null;
      let streamedText = '';
      const streamGuard = { lastSeq: 0, streamId: null, totalLength: 0 };

      const consumeSseEvents = async (events) => {
        for (const item of events) {
          if (item.event === 'status') {
            if (item.data?.streamId && !streamGuard.streamId) {
              streamGuard.streamId = String(item.data.streamId);
            }
            if (item.data?.message) {
              onStatus(item.data.message);
            }
          } else if (item.event === 'error') {
            await reader.cancel().catch(() => {});
            throw new Error(`Backend SSE error event: ${item.data?.code || 'unknown'}`);
          } else if (item.event === 'delta') {
            const check = validateSseDeltaEvent(item, streamGuard);
            if (!check.valid) {
              await reader.cancel().catch(() => {});
              throw new Error(`Invalid SSE delta: ${check.reason}`);
            }
            streamGuard.lastSeq = check.nextSeq;
            streamGuard.streamId = check.streamId;
            streamGuard.totalLength = check.totalLength;
            streamedText += check.delta;
            onDelta(check.delta);
          } else if (item.event === 'done' && item.data) {
            donePayload = item.data;
          }
        }
      };

      while (true) {
        if (signal?.aborted) {
          await reader.cancel().catch(() => {});
          throw new DOMException('Request aborted', 'AbortError');
        }
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parsed = parseSseChunk(buffer);
        buffer = parsed.rest;
        await consumeSseEvents(parsed.events);
      }

      if (buffer.trim()) {
        const flushed = parseSseChunk(`${buffer}\n\n`);
        await consumeSseEvents(flushed.events);
      }

      const finalData = donePayload || { intent: 'answer', answer: streamedText };
      rememberActiveBackendUrl(url);
      if (finalData.sessionId) {
        rememberChatSessionId(finalData.sessionId);
      }
      return mapBackendAnswer(finalData);
    } catch (error) {
      if (signal?.aborted || error?.name === 'AbortError') {
        throw error;
      }
      lastError = error;
      console.warn('Backend stream candidate gagal:', streamUrl, error);
    }
  }

  return getNusaBackendReply(question, { signal });
}
