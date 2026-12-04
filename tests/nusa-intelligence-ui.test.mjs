import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

if (typeof globalThis.window === 'undefined') {
  globalThis.window = { location: { href: 'http://localhost/' } };
}
const { createSafeSourceUrl } = await import('../assets/js/modules/nusa-chat.js');

const chatSource = await readFile(new URL('../assets/js/modules/nusa-chat.js', import.meta.url), 'utf8');
const cssSource = await readFile(new URL('../assets/css/nusa-agent.css', import.meta.url), 'utf8');

test('createSafeSourceUrl menolak protokol berbahaya dan mempertahankan URL aman', () => {
  assert.equal(createSafeSourceUrl('javascript:alert(1)'), '');
  assert.equal(createSafeSourceUrl('data:text/html,<script>alert(1)</script>'), '');
  assert.equal(createSafeSourceUrl('vbscript:msgbox(1)'), '');
  assert.equal(createSafeSourceUrl('file:///etc/passwd', 'https://vitanusa.test/'), '');
  assert.equal(createSafeSourceUrl('https://ayosehat.kemkes.go.id/'), 'https://ayosehat.kemkes.go.id/');
  assert.equal(
    createSafeSourceUrl('articles/produk-bukan-jalan-pintas.html', 'https://abdu7-bot.github.io/VitaNusa-AI/'),
    'https://abdu7-bot.github.io/VitaNusa-AI/articles/produk-bukan-jalan-pintas.html',
  );
});

test('nusa-chat memetakan dan merender dalil, sumber rujukan, dan followUpPrompts dengan aman tanpa innerHTML', () => {
  assert.match(chatSource, /islamicEvidence:\s*data\.islamicEvidence\s*\|\|\s*null/);
  assert.match(chatSource, /followUpPrompts:\s*Array\.isArray\(data\.followUpPrompts\)/);
  assert.match(chatSource, /Array\.isArray\(data\.knowledgeCitations\)/);
  assert.match(chatSource, /sources:\s*rawSources/);

  assert.match(chatSource, /function createIslamicEvidenceElement/);
  assert.match(chatSource, /setAttribute\('dir',\s*'rtl'\)/);
  assert.match(chatSource, /setAttribute\('lang',\s*'ar'\)/);

  assert.match(chatSource, /function createSourcesElement/);
  assert.match(chatSource, /rel\s*=\s*'noopener noreferrer'/);

  assert.match(chatSource, /function createFollowUpPromptsElement/);
  assert.match(chatSource, /className\s*=\s*'nusa-followup-chip'/);
  assert.match(chatSource, /setAttribute\('data-nusa-prompt',\s*promptText\)/);

  assert.doesNotMatch(chatSource, /\.innerHTML\s*=/);
});

test('nusa-agent.css menyediakan styling untuk dalil Arab RTL, sumber, dan follow-up chips', () => {
  assert.match(cssSource, /\.nusa-islamic-evidence/);
  assert.match(cssSource, /\.nusa-arabic-text/);
  assert.match(cssSource, /\.nusa-sources-box/);
  assert.match(cssSource, /\.nusa-followup-list/);
  assert.match(cssSource, /\.nusa-followup-chip/);
});
