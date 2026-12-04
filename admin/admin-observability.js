/**
 * Admin Dashboard Live Observability Panel (T086).
 * Uses strict DOM createElement + textContent APIs (zero innerHTML).
 */

const CAPABILITY_LABELS = Object.freeze({
  knowledgeEngine: 'Knowledge Engine',
  islamicLayer: 'Korpus Al-Qur’an & Hadits',
  arabicVerification: 'Verifikasi Arab (P5)',
  answerVerification: 'Safety Gate Jawaban (P6)',
  sseStreaming: 'Streaming SSE (/ask/stream)',
  curatedWebSearch: 'Pencarian Web Terkurasi',
});

export function formatObservabilityMetrics(data) {
  const safe = data && typeof data === 'object' ? data : {};
  const metrics = safe.metrics && typeof safe.metrics === 'object' ? safe.metrics : {};
  const caps = safe.capabilities && typeof safe.capabilities === 'object' ? safe.capabilities : {};
  const runtime = safe.runtime && typeof safe.runtime === 'object' ? safe.runtime : {};

  return {
    status: String(safe.status || 'unavailable'),
    islamicCorpus: String(safe.islamicCorpus || 'unknown'),
    knowledgeIndexChunks: Number(safe.knowledgeIndexChunks || 0),
    uptimeSeconds: Number(metrics.uptimeSeconds || 0),
    totalRequests: Number(metrics.totalRequests || 0),
    askRequests: Number(metrics.askRequests || 0),
    emergencyTriggers: Number(metrics.emergencyTriggers || 0),
    errorResponses: Number(metrics.errorResponses || 0),
    avgLatencyMs: Number(metrics.avgLatencyMs || 0),
    localLlmMode: String(runtime.localLlmMode || 'unknown'),
    localLlmModel: String(runtime.localLlmModel || '-'),
    capabilities: Object.entries(CAPABILITY_LABELS).map(([key, label]) => ({
      key,
      label,
      active: Boolean(caps[key]),
    })),
  };
}

function appendMetricCard(grid, doc, label, valueText, description) {
  const card = doc.createElement('article');
  card.className = 'admin-card';

  const labelEl = doc.createElement('span');
  labelEl.className = 'admin-card-label';
  labelEl.textContent = label;

  const valueEl = doc.createElement('strong');
  valueEl.textContent = valueText;

  const descEl = doc.createElement('p');
  descEl.textContent = description;

  card.append(labelEl, valueEl, descEl);
  grid.append(card);
}

export function renderObservabilityPanel(container, dashboardData, { onRefresh = null } = {}) {
  if (!container) return;
  const doc = container.ownerDocument;
  if (!doc) return;

  const summary = formatObservabilityMetrics(dashboardData);
  container.replaceChildren();

  const header = doc.createElement('div');
  header.className = 'admin-observability-header';

  const title = doc.createElement('h3');
  title.textContent = 'Observabilitas Backend Live';
  header.append(title);

  if (typeof onRefresh === 'function') {
    const refreshBtn = doc.createElement('button');
    refreshBtn.type = 'button';
    refreshBtn.className = 'admin-action';
    refreshBtn.setAttribute('data-observability-refresh', 'true');
    refreshBtn.textContent = 'Muat Ulang Metrik';
    refreshBtn.addEventListener('click', onRefresh);
    header.append(refreshBtn);
  }
  container.append(header);

  const grid = doc.createElement('div');
  grid.className = 'admin-card-grid';

  appendMetricCard(
    grid,
    doc,
    'Status Backend',
    summary.status === 'healthy' ? 'SEHAT' : summary.status.toUpperCase(),
    `Korpus Islami: ${summary.islamicCorpus} · LLM ${summary.localLlmModel} (${summary.localLlmMode}) · Uptime ${summary.uptimeSeconds.toFixed(1)} dtk`,
  );
  appendMetricCard(
    grid,
    doc,
    'Chunk Knowledge Index',
    String(summary.knowledgeIndexChunks),
    'Unit pengetahuan terindeks lokal (BM25 + TF-IDF + vector cache).',
  );
  appendMetricCard(
    grid,
    doc,
    'Total Permintaan /ask',
    `${summary.askRequests} / ${summary.totalRequests}`,
    `Rata-rata latensi ${summary.avgLatencyMs.toFixed(1)} ms · Darurat ${summary.emergencyTriggers} · Error ${summary.errorResponses}`,
  );

  const activeCaps = summary.capabilities
    .filter((item) => item.active)
    .map((item) => item.label)
    .join(', ');
  appendMetricCard(
    grid,
    doc,
    'Subsistem Aktif',
    `${summary.capabilities.filter((item) => item.active).length}/${summary.capabilities.length}`,
    activeCaps || 'Menunggu koneksi ke backend API.',
  );

  container.append(grid);
}

export function renderObservabilityError(container, message, { onRefresh = null } = {}) {
  if (!container) return;
  const doc = container.ownerDocument;
  if (!doc) return;

  container.replaceChildren();
  const note = doc.createElement('p');
  note.className = 'admin-note';
  note.textContent = message || 'Metrik backend live belum terhubung di sesi browser ini.';
  container.append(note);

  if (typeof onRefresh === 'function') {
    const retryBtn = doc.createElement('button');
    retryBtn.type = 'button';
    retryBtn.className = 'admin-action';
    retryBtn.setAttribute('data-observability-refresh', 'true');
    retryBtn.textContent = 'Coba Hubungkan Ulang';
    retryBtn.addEventListener('click', onRefresh);
    container.append(retryBtn);
  }
}

export async function loadAdminObservability({
  panelSelector = '[data-observability-panel]',
  dashboardUrl = '/health/dashboard',
  fetchImpl = globalThis.fetch,
  doc = typeof document !== 'undefined' ? document : null,
} = {}) {
  const container = doc?.querySelector?.(panelSelector);
  if (!container) return null;

  const refresh = () => loadAdminObservability({ panelSelector, dashboardUrl, fetchImpl, doc });

  if (typeof fetchImpl !== 'function') {
    renderObservabilityError(container, 'Fetch API tidak tersedia pada runtime ini.', { onRefresh: refresh });
    return null;
  }

  try {
    const response = await fetchImpl(dashboardUrl, {
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const payload = await response.json();
    renderObservabilityPanel(container, payload, { onRefresh: refresh });
    return payload;
  } catch (error) {
    renderObservabilityError(
      container,
      `Backend observabilitas (${dashboardUrl}) tidak dapat dijangkau: ${error?.message || 'offline'}.`,
      { onRefresh: refresh },
    );
    return null;
  }
}

if (typeof document !== 'undefined') {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      loadAdminObservability();
    });
  } else {
    loadAdminObservability();
  }
}
