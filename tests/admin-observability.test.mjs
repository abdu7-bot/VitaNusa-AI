import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  formatObservabilityMetrics,
  renderObservabilityPanel,
  loadAdminObservability,
} from '../admin/admin-observability.js';

const obsSource = await readFile(new URL('../admin/admin-observability.js', import.meta.url), 'utf8');
const adminHtml = await readFile(new URL('../admin/index.html', import.meta.url), 'utf8');

function createFakeElement(tagName, ownerDocument) {
  const attrs = new Map();
  const children = [];
  let text = '';
  const listeners = new Map();
  return {
    tagName: String(tagName).toUpperCase(),
    className: '',
    type: '',
    ownerDocument,
    children,
    setAttribute(k, v) { attrs.set(k, String(v)); },
    getAttribute(k) { return attrs.get(k) ?? null; },
    set textContent(v) { text = String(v ?? ''); },
    get textContent() { return text + children.map((c) => c.textContent).join(' '); },
    append(...nodes) { children.push(...nodes); },
    replaceChildren(...nodes) { children.length = 0; children.push(...nodes); text = ''; },
    addEventListener(type, fn) { listeners.set(type, fn); },
    getListener(type) { return listeners.get(type); },
  };
}

test('formatObservabilityMetrics memetakan payload /health/dashboard dengan aman', () => {
  const mapped = formatObservabilityMetrics({
    status: 'healthy',
    islamicCorpus: 'ready',
    knowledgeIndexChunks: 28,
    capabilities: {
      knowledgeEngine: true,
      islamicLayer: true,
      arabicVerification: true,
      answerVerification: true,
      sseStreaming: true,
      curatedWebSearch: true,
    },
    runtime: {
      localLlmMode: 'live',
      localLlmModel: 'gemma3:1b',
    },
    metrics: {
      uptimeSeconds: 120.5,
      totalRequests: 42,
      askRequests: 11,
      emergencyTriggers: 2,
      errorResponses: 0,
      avgLatencyMs: 18.4,
    },
  });
  assert.equal(mapped.status, 'healthy');
  assert.equal(mapped.knowledgeIndexChunks, 28);
  assert.equal(mapped.askRequests, 11);
  assert.equal(mapped.localLlmModel, 'gemma3:1b');
  assert.equal(mapped.capabilities.filter((item) => item.active).length, 6);
});

test('renderObservabilityPanel dan loadAdminObservability bekerja aman tanpa innerHTML', async () => {
  const fakeDoc = {
    createElement(tag) {
      return createFakeElement(tag, fakeDoc);
    },
    querySelector() {
      return panel;
    },
  };
  const panel = createFakeElement('div', fakeDoc);

  await loadAdminObservability({
    doc: fakeDoc,
    fetchImpl: async () => ({
      ok: true,
      json: async () => ({
        status: 'healthy',
        islamicCorpus: 'ready',
        knowledgeIndexChunks: 24,
        capabilities: {
          knowledgeEngine: true,
          islamicLayer: true,
          arabicVerification: true,
          answerVerification: true,
          sseStreaming: true,
          curatedWebSearch: true,
        },
        runtime: { localLlmMode: 'live', localLlmModel: 'gemma3:1b' },
        metrics: { uptimeSeconds: 55, totalRequests: 9, askRequests: 4, emergencyTriggers: 1, errorResponses: 0, avgLatencyMs: 12.2 },
      }),
    }),
  });

  const combinedText = panel.textContent;
  assert.match(combinedText, /SEHAT/);
  assert.match(combinedText, /24/);
  assert.match(combinedText, /4 \/ 9/);
  assert.match(combinedText, /gemma3:1b/);
  assert.match(combinedText, /Streaming SSE/);
  assert.doesNotMatch(obsSource, /\.innerHTML\s*=/);
  assert.match(adminHtml, /data-observability-panel/);
  assert.match(adminHtml, /admin-observability\.js/);
});
