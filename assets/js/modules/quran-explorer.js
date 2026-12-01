/**
 * Safe DOM-only controller and pure helpers for VitaNusa AI Qur'an & Dalil Explorer (M5).
 * Constructs all nodes strictly with createElement and textContent.
 */

const HADITH_COLLECTION_TITLES = Object.freeze({
  bukhari: 'Shahih al-Bukhari',
  muslim: 'Shahih Muslim',
  abudawud: 'Sunan Abi Dawud',
  tirmidhi: "Jami' at-Tirmidzi",
  nasai: "Sunan an-Nasa'i",
  ibnmajah: 'Sunan Ibnu Majah',
});

function normalizeApiOrigin(rawUrl, { stripAsk = false } = {}) {
  let trimmed = String(rawUrl || '').trim();
  if (!trimmed) return '';
  try {
    const parsed = new URL(trimmed);
    if (!['http:', 'https:'].includes(parsed.protocol)) {
      return '';
    }
    if (stripAsk && parsed.pathname.endsWith('/ask')) {
      parsed.pathname = parsed.pathname.slice(0, -4) || '/';
    }
    const cleanPath = parsed.pathname.replace(/\/+$/, '');
    return `${parsed.origin}${cleanPath === '/' ? '' : cleanPath}`;
  } catch {
    return '';
  }
}

function isLocalDevOrigin(origin) {
  if (!origin) return false;
  try {
    const parsed = new URL(origin);
    return (
      ['http:', 'https:'].includes(parsed.protocol) &&
      ['localhost', '127.0.0.1'].includes(parsed.hostname)
    );
  } catch {
    return false;
  }
}

export function resolveApiBase(
  metaContent = '',
  windowOrigin = '',
  { envApiBase = '', envAskUrl = '', windowApiBase = '', windowAskUrl = '' } = {},
) {
  const candidates = [
    normalizeApiOrigin(windowApiBase),
    normalizeApiOrigin(windowAskUrl, { stripAsk: true }),
    normalizeApiOrigin(metaContent),
    normalizeApiOrigin(envApiBase),
    normalizeApiOrigin(envAskUrl, { stripAsk: true }),
  ];
  for (const candidate of candidates) {
    if (candidate) return candidate;
  }
  if (isLocalDevOrigin(windowOrigin)) {
    return '';
  }
  return null;
}

export function buildSurahsUrl(baseUrl = '') {
  return `${baseUrl}/islamic/surahs`;
}

export function buildSourcesUrl(baseUrl = '') {
  return `${baseUrl}/islamic/sources`;
}

export function buildQuranVerseUrl(baseUrl = '', surahNumber = 1, ayahNumber = 1) {
  const surah = Number.parseInt(String(surahNumber), 10);
  const ayah = Number.parseInt(String(ayahNumber), 10);
  if (!Number.isInteger(surah) || surah < 1 || surah > 114) {
    throw new RangeError('Nomor surah harus antara 1 sampai 114.');
  }
  if (!Number.isInteger(ayah) || ayah < 1 || ayah > 286) {
    throw new RangeError('Nomor ayat harus antara 1 sampai 286.');
  }
  return `${baseUrl}/islamic/quran/${surah}/${ayah}`;
}

export function buildQuranSearchUrl(baseUrl = '', query = '', limit = 15) {
  const cleaned = String(query || '').trim();
  if (cleaned.length < 2) {
    throw new RangeError('Kata kunci pencarian ayat minimal 2 karakter.');
  }
  const params = new URLSearchParams({ q: cleaned, limit: String(limit) });
  return `${baseUrl}/islamic/quran/search?${params.toString()}`;
}

export function buildRootSearchUrl(baseUrl = '', rootArabic = '', limit = 30) {
  const cleaned = String(rootArabic || '').trim();
  if (!cleaned) {
    throw new RangeError('Akar kata Arab tidak boleh kosong.');
  }
  const params = new URLSearchParams({ limit: String(limit) });
  return `${baseUrl}/islamic/quran/root/${encodeURIComponent(cleaned)}?${params.toString()}`;
}

export function buildHadithDetailUrl(baseUrl = '', collection = 'bukhari', hadithNumber = '1') {
  const col = String(collection || '').trim().toLowerCase();
  const num = String(hadithNumber || '').trim();
  if (!col || !num) {
    throw new RangeError('Kitab dan nomor hadits wajib diisi.');
  }
  return `${baseUrl}/islamic/hadith/${encodeURIComponent(col)}/${encodeURIComponent(num)}`;
}

export function buildHadithNumberLookupUrl(baseUrl = '', hadithNumber = '1', collection = '') {
  const col = String(collection || '').trim().toLowerCase();
  const num = String(hadithNumber || '').trim();
  if (!num) {
    throw new RangeError('Nomor hadits wajib diisi.');
  }
  if (col) {
    return buildHadithDetailUrl(baseUrl, col, num);
  }
  return `${baseUrl}/islamic/hadith/number/${encodeURIComponent(num)}`;
}

export function buildHadithSearchUrl(baseUrl = '', query = '', collection = '', limit = 15) {
  const cleaned = String(query || '').trim();
  if (cleaned.length < 2) {
    throw new RangeError('Kata kunci pencarian hadits minimal 2 karakter.');
  }
  const params = new URLSearchParams({ q: cleaned, limit: String(limit) });
  const col = String(collection || '').trim().toLowerCase();
  if (col) params.set('collection', col);
  return `${baseUrl}/islamic/hadith/search?${params.toString()}`;
}

export function formatVerseCitation(verse) {
  return `QS ${verse.surahNameLatin} (${verse.surahNumber}:${verse.ayahNumber})`;
}

export function formatHadithHeader(hadith) {
  const colKey = String(hadith.collection || '').trim().toLowerCase();
  const colTitle = HADITH_COLLECTION_TITLES[colKey] || (colKey ? `HR ${colKey}` : 'Hadits');
  return `${colTitle} No. ${hadith.hadithNumber} (Derajat: ${hadith.grade})`;
}

export function formatMorphologySummary(word) {
  const parts = [`POS: ${word.posTag || '-'}`];
  if (word.rootArabic) parts.push(`Akar (Judhur): ${word.rootArabic}`);
  if (word.lemma) parts.push(`Lemma: ${word.lemma}`);
  if (word.syntaxRole) parts.push(`I'rab/Peran: ${word.syntaxRole}`);
  return parts.join(' | ');
}

export function extractApiErrorMessage(status, payload) {
  if (payload && typeof payload.detail === 'string' && payload.detail.trim()) {
    return payload.detail.trim();
  }
  if (status === 503) {
    return 'Korpus lokal terverifikasi belum tersedia atau gagal verifikasi integritas.';
  }
  if (status === 404) {
    return 'Rujukan tidak ditemukan pada korpus terverifikasi.';
  }
  if (status === 429) {
    return 'Terlalu banyak permintaan. Tunggu sebentar lalu coba lagi.';
  }
  return `Permintaan gagal (HTTP ${status}).`;
}

function createEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined && text !== null) el.textContent = String(text);
  return el;
}

function setStatus(box, message, isError = false) {
  if (!box) return;
  if (!message) {
    box.hidden = true;
    box.textContent = '';
    box.classList.remove('error');
    return;
  }
  box.hidden = false;
  box.textContent = message;
  box.classList.toggle('error', Boolean(isError));
}

async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: 'application/json' } });
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    throw new Error(extractApiErrorMessage(response.status, payload));
  }
  return payload;
}

function mountExplorer() {
  const metaEl = document.querySelector('meta[name="vitanusa-api-base"]');
  const askMetaEl = document.querySelector('meta[name="vitanusa-backend-ask-url"]');
  const apiBase = resolveApiBase(
    metaEl ? metaEl.getAttribute('content') || '' : '',
    window.location.origin,
    {
      windowApiBase: window.VITANUSA_ISLAMIC_API_BASE || '',
      windowAskUrl: window.VITANUSA_BACKEND_ASK_URL || '',
      envApiBase: import.meta.env?.VITE_ISLAMIC_API_BASE || '',
      envAskUrl:
        (askMetaEl ? askMetaEl.getAttribute('content') || '' : '') ||
        import.meta.env?.VITE_NUSA_BACKEND_ASK_URL ||
        '',
    },
  );
  const MISSING_CONFIG_ERROR =
    'Konfigurasi backend API belum disetel untuk hosting statis. Atur meta vitanusa-api-base atau VITE_ISLAMIC_API_BASE.';

  function ensureConfigured(statusBox) {
    if (apiBase !== null) return true;
    setStatus(statusBox, MISSING_CONFIG_ERROR, true);
    return false;
  }

  const tabButtons = Array.from(document.querySelectorAll('.tab-btn'));
  const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

  function activateTab(selectedId) {
    for (const btn of tabButtons) {
      const isSelected = btn.id === selectedId;
      btn.setAttribute('aria-selected', String(isSelected));
    }
    for (const panel of panels) {
      const owns = panel.getAttribute('aria-labelledby') === selectedId;
      panel.hidden = !owns;
    }
  }

  for (const btn of tabButtons) {
    btn.addEventListener('click', () => activateTab(btn.id));
  }

  const surahSelect = document.getElementById('surah-select');
  const ayahInput = document.getElementById('ayah-input');
  const quranForm = document.getElementById('quran-lookup-form');
  const quranStatus = document.getElementById('quran-status');
  const quranResult = document.getElementById('quran-result');
  const wordInspector = document.getElementById('word-inspector');
  const rootOccurrences = document.getElementById('root-occurrences');

  const searchForm = document.getElementById('quran-search-form');
  const searchInput = document.getElementById('quran-search-input');
  const searchStatus = document.getElementById('search-status');
  const searchResults = document.getElementById('search-results');

  const hadithForm = document.getElementById('hadith-search-form');
  const hadithCollection = document.getElementById('hadith-collection');
  const hadithQueryInput = document.getElementById('hadith-query-input');
  const hadithStatus = document.getElementById('hadith-status');
  const hadithResults = document.getElementById('hadith-results');
  const sourcesSummary = document.getElementById('sources-manifest-summary');

  function renderWordInspector(word) {
    wordInspector.hidden = false;
    const title = createEl('h3', '', `Kata #${word.wordPosition}: ${word.surfaceArabic}`);
    const summary = createEl('p', '', formatMorphologySummary(word));
    const segList = createEl('ul');
    for (const seg of word.segments || []) {
      const feats = Array.isArray(seg.features) ? seg.features.join(', ') : '';
      const li = createEl(
        'li',
        '',
        `Segmen ${seg.segment}: ${seg.form_arabic || ''} [${seg.tag || ''}] — ${feats}`,
      );
      segList.appendChild(li);
    }
    const items = [title, summary, segList];
    if (word.rootArabic) {
      const rootBtn = createEl('button', 'primary', `Cari ayat dengan akar "${word.rootArabic}"`);
      rootBtn.type = 'button';
      rootBtn.addEventListener('click', () => loadRootOccurrences(word.rootArabic));
      items.push(rootBtn);
    }
    wordInspector.replaceChildren(...items);
  }

  async function loadRootOccurrences(rootArabic) {
    setStatus(quranStatus, `Mencari kemunculan akar kata ${rootArabic}...`);
    rootOccurrences.replaceChildren();
    try {
      const data = await fetchJson(buildRootSearchUrl(apiBase, rootArabic, 30));
      setStatus(quranStatus, '');
      const card = createEl('div', 'result-card');
      card.appendChild(
        createEl('h3', '', `Kemunculan Akar "${data.rootArabic}" (${data.count} hasil ditampilkan)`),
      );
      const list = createEl('ul');
      for (const occ of data.occurrences || []) {
        const li = createEl('li');
        const linkBtn = createEl(
          'button',
          'tab-btn',
          `QS ${occ.surahNumber}:${occ.ayahNumber} (kata #${occ.wordPosition}): ${occ.surfaceArabic} [${occ.posTag}]`,
        );
        linkBtn.type = 'button';
        linkBtn.addEventListener('click', () => {
          surahSelect.value = String(occ.surahNumber);
          ayahInput.value = String(occ.ayahNumber);
          loadVerse(occ.surahNumber, occ.ayahNumber);
        });
        li.appendChild(linkBtn);
        list.appendChild(li);
      }
      card.appendChild(list);
      rootOccurrences.replaceChildren(card);
    } catch (err) {
      setStatus(quranStatus, err.message, true);
    }
  }

  function renderVerseDetail(data) {
    const { verse, words, tafsir } = data;
    const card = createEl('article', 'verse-card');
    card.appendChild(createEl('h2', '', formatVerseCitation(verse)));
    const ar = createEl('p', 'arabic-text', verse.textUthmani);
    ar.setAttribute('dir', 'rtl');
    ar.setAttribute('lang', 'ar');
    card.appendChild(ar);

    if (verse.translationId) {
      card.appendChild(createEl('p', '', verse.translationId));
    }
    card.appendChild(createEl('p', 'meta-line', `Sumber terpisah: ${verse.sourceRef}`));

    if (Array.isArray(words) && words.length > 0) {
      card.appendChild(createEl('h3', '', 'Analisa Kata per Kata (klik kata untuk akar & sharf/nahwu)'));
      const chipsWrap = createEl('div', 'word-chips');
      for (const word of words) {
        const btn = createEl('button', 'word-chip');
        btn.type = 'button';
        btn.appendChild(createEl('span', 'ar', word.surfaceArabic));
        btn.appendChild(createEl('span', 'pos', word.posTag));
        btn.addEventListener('click', () => {
          for (const other of chipsWrap.querySelectorAll('.word-chip')) {
            other.classList.remove('active');
          }
          btn.classList.add('active');
          renderWordInspector(word);
        });
        chipsWrap.appendChild(btn);
      }
      card.appendChild(chipsWrap);
    }

    if (Array.isArray(tafsir) && tafsir.length > 0) {
      const tafsirHeading = createEl('h3', '', 'Catatan Tafsir / Asbabun Nuzul Terkurasi');
      card.appendChild(tafsirHeading);
      for (const note of tafsir) {
        card.appendChild(
          createEl('p', '', `${note.title} (${note.scholarName}): ${note.summary}`),
        );
      }
    }

    quranResult.replaceChildren(card);
  }

  async function loadVerse(surah, ayah) {
    if (!ensureConfigured(quranStatus)) return;
    wordInspector.hidden = true;
    wordInspector.replaceChildren();
    rootOccurrences.replaceChildren();
    setStatus(quranStatus, 'Memuat ayat terverifikasi...');
    try {
      const url = buildQuranVerseUrl(apiBase, surah, ayah);
      const data = await fetchJson(url);
      setStatus(quranStatus, '');
      renderVerseDetail(data);
    } catch (err) {
      quranResult.replaceChildren();
      setStatus(quranStatus, err.message, true);
    }
  }

  quranForm.addEventListener('submit', (event) => {
    event.preventDefault();
    loadVerse(surahSelect.value, ayahInput.value);
  });

  searchForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    searchResults.replaceChildren();
    if (!ensureConfigured(searchStatus)) return;
    setStatus(searchStatus, 'Mencari ayat terverifikasi...');
    try {
      const data = await fetchJson(buildQuranSearchUrl(apiBase, searchInput.value, 15));
      setStatus(searchStatus, `Ditemukan ${data.count} ayat untuk "${data.query}".`);
      const cards = [];
      for (const verse of data.verses || []) {
        const card = createEl('article', 'result-card');
        card.appendChild(createEl('h3', '', formatVerseCitation(verse)));
        const ar = createEl('p', 'arabic-text', verse.textUthmani);
        ar.setAttribute('dir', 'rtl');
        ar.setAttribute('lang', 'ar');
        card.appendChild(ar);
        if (verse.translationId) card.appendChild(createEl('p', '', verse.translationId));
        const openBtn = createEl('button', 'primary', 'Analisa Kata & Ayat');
        openBtn.type = 'button';
        openBtn.addEventListener('click', () => {
          activateTab('tab-quran');
          surahSelect.value = String(verse.surahNumber);
          ayahInput.value = String(verse.ayahNumber);
          loadVerse(verse.surahNumber, verse.ayahNumber);
        });
        card.appendChild(openBtn);
        cards.push(card);
      }
      searchResults.replaceChildren(...cards);
    } catch (err) {
      setStatus(searchStatus, err.message, true);
    }
  });

  function renderHadithCards(hadiths) {
    const cards = [];
    for (const h of hadiths) {
      const card = createEl('article', 'hadith-card');
      const header = createEl('h3');
      header.appendChild(createEl('span', 'badge', h.grade.toUpperCase()));
      header.appendChild(document.createTextNode(formatHadithHeader(h)));
      card.appendChild(header);
      const ar = createEl('p', 'arabic-text', h.matanArabic);
      ar.setAttribute('dir', 'rtl');
      ar.setAttribute('lang', 'ar');
      card.appendChild(ar);
      card.appendChild(createEl('p', '', h.translationId));
      card.appendChild(createEl('p', 'meta-line', `Sumber: ${h.graderSource} (${h.sourceRef})`));
      cards.push(card);
    }
    hadithResults.replaceChildren(...cards);
  }

  hadithForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    hadithResults.replaceChildren();
    if (!ensureConfigured(hadithStatus)) return;
    const rawQuery = hadithQueryInput.value.trim();
    const col = hadithCollection.value;
    setStatus(hadithStatus, 'Mencari hadits shahih terverifikasi...');
    try {
      if (/^\d+$/.test(rawQuery)) {
        if (!col) {
          const data = await fetchJson(buildHadithNumberLookupUrl(apiBase, rawQuery, ''));
          setStatus(
            hadithStatus,
            `Ditemukan ${data.count} hadits terverifikasi untuk nomor ${rawQuery} lintas Kutubus Sittah.`,
          );
          renderHadithCards(data.hadiths || []);
        } else {
          const item = await fetchJson(buildHadithDetailUrl(apiBase, col, rawQuery));
          setStatus(hadithStatus, `Menampilkan ${formatHadithHeader(item)}.`);
          renderHadithCards([item]);
        }
      } else {
        const data = await fetchJson(buildHadithSearchUrl(apiBase, rawQuery, col, 15));
        setStatus(hadithStatus, `Ditemukan ${data.count} hadits terverifikasi untuk "${data.query}".`);
        renderHadithCards(data.hadiths || []);
      }
    } catch (err) {
      setStatus(hadithStatus, err.message, true);
    }
  });

  async function init() {
    if (apiBase === null) {
      setStatus(quranStatus, MISSING_CONFIG_ERROR, true);
      setStatus(searchStatus, MISSING_CONFIG_ERROR, true);
      setStatus(hadithStatus, MISSING_CONFIG_ERROR, true);
      return;
    }

    try {
      const surahData = await fetchJson(buildSurahsUrl(apiBase));
      const options = [];
      for (const s of surahData.surahs || []) {
        const opt = createEl('option');
        opt.value = String(s.surahNumber);
        opt.textContent = `${s.surahNumber}. ${s.nameLatin} (${s.ayahCount} ayat)`;
        options.push(opt);
      }
      if (options.length > 0) {
        surahSelect.replaceChildren(...options);
        await loadVerse(surahData.surahs[0].surahNumber, 1);
      }
    } catch (err) {
      setStatus(quranStatus, err.message, true);
    }

    try {
      const srcData = await fetchJson(buildSourcesUrl(apiBase));
      const p = createEl(
        'p',
        'meta-line',
        `Manifes aktif korpus lokal: ${(srcData.sources || []).map((s) => `${s.sourceId} (${s.license})`).join(' | ')}`,
      );
      sourcesSummary.replaceChildren(p);
    } catch {
      // Footer already displays static source attributions safely.
    }
  }

  init();
}

if (typeof document !== 'undefined') {
  mountExplorer();
}
