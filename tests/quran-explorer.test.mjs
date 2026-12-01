import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

import {
  buildHadithDetailUrl,
  buildHadithNumberLookupUrl,
  buildHadithSearchUrl,
  buildQuranSearchUrl,
  buildQuranVerseUrl,
  buildRootSearchUrl,
  extractApiErrorMessage,
  formatHadithHeader,
  formatMorphologySummary,
  formatVerseCitation,
  resolveApiBase,
} from '../assets/js/modules/quran-explorer.js';

test('URL builders enforce bounds and encode query parameters safely', () => {
  assert.equal(resolveApiBase('', 'http://localhost:5173'), '');
  assert.equal(resolveApiBase('', 'http://127.0.0.1:4173'), '');
  assert.equal(resolveApiBase('', 'https://abdu7-bot.github.io'), null);
  assert.equal(resolveApiBase('', 'file://'), null);
  assert.equal(
    resolveApiBase('https://api.example.org/', 'https://abdu7-bot.github.io'),
    'https://api.example.org',
  );
  assert.equal(
    resolveApiBase('', 'https://abdu7-bot.github.io', {
      envAskUrl: 'https://vitanusa-ai-backend.onrender.com/ask',
    }),
    'https://vitanusa-ai-backend.onrender.com',
  );
  assert.equal(resolveApiBase('javascript:alert(1)', 'https://abdu7-bot.github.io'), null);
  assert.equal(buildQuranVerseUrl('', 2, 168), '/islamic/quran/2/168');
  assert.throws(() => buildQuranVerseUrl('', 0, 1), RangeError);
  assert.throws(() => buildQuranVerseUrl('', 115, 1), RangeError);
  assert.throws(() => buildQuranVerseUrl('', 2, 287), RangeError);

  assert.equal(buildQuranSearchUrl('', 'halal dan baik', 10), '/islamic/quran/search?q=halal+dan+baik&limit=10');
  assert.throws(() => buildQuranSearchUrl('', 'a'), RangeError);

  const rootUrl = buildRootSearchUrl('', 'رحم', 20);
  assert.match(rootUrl, /^\/islamic\/quran\/root\/%D8%B1%D8%AD%D9%85\?limit=20$/);

  assert.equal(buildHadithDetailUrl('', 'Bukhari', '1'), '/islamic/hadith/bukhari/1');
  assert.equal(buildHadithNumberLookupUrl('', '1', ''), '/islamic/hadith/number/1');
  assert.equal(buildHadithNumberLookupUrl('', '1', 'abudawud'), '/islamic/hadith/abudawud/1');
  assert.equal(
    buildHadithSearchUrl('', 'niat amal', 'muslim', 5),
    '/islamic/hadith/search?q=niat+amal&limit=5&collection=muslim',
  );
});

test('formatters and error extraction produce clear safe Indonesian messages', () => {
  assert.equal(
    formatVerseCitation({ surahNameLatin: 'Al-Baqara', surahNumber: 2, ayahNumber: 168 }),
    'QS Al-Baqara (2:168)',
  );
  assert.equal(
    formatHadithHeader({ collection: 'bukhari', hadithNumber: '1', grade: 'shahih' }),
    'Shahih al-Bukhari No. 1 (Derajat: shahih)',
  );
  assert.equal(
    formatHadithHeader({ collection: 'abudawud', hadithNumber: '10', grade: 'hasan' }),
    'Sunan Abi Dawud No. 10 (Derajat: hasan)',
  );
  assert.equal(
    formatMorphologySummary({ posTag: 'ADJ', rootArabic: 'رحم', lemma: 'رَحِيم', syntaxRole: 'GEN' }),
    "POS: ADJ | Akar (Judhur): رحم | Lemma: رَحِيم | I'rab/Peran: GEN",
  );
  assert.match(extractApiErrorMessage(503, null), /Korpus lokal/);
  assert.equal(extractApiErrorMessage(404, { detail: 'Ayat tidak ditemukan.' }), 'Ayat tidak ditemukan.');
});

test('quran.html and quran-explorer.js never use unsafe HTML injection sinks', async () => {
  const html = await readFile(new URL('../quran.html', import.meta.url), 'utf8');
  const js = await readFile(new URL('../assets/js/modules/quran-explorer.js', import.meta.url), 'utf8');

  for (const source of [html, js]) {
    assert.equal(/\binnerHTML\b|\bouterHTML\b|\binsertAdjacentHTML\b|\bdocument\.write\b/i.test(source), false);
  }
  assert.match(html, /tanzil\.net/);
  assert.match(html, /corpus\.quran\.com/);
});
