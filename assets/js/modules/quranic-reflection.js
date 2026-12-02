const AYAT_REFLECTIONS = [
  {
    id: 'tidur_amanah',
    triggers: ['tidur', 'lelah', 'energi', 'begadang'],
    ayat: { surah: 39, ayah: 42, text: 'Allahu yatawaffa al-anfusa hin mawtaha wa allati lam tamut fi manamiha...', translation: 'Allah memegang jiwa (manusia) ketika mati dan jiwa yang belum mati dalam tidurnya...' },
    principle: 'amanah_tubuh',
    prompt: 'Tidur sebagai amanah menjaga tubuh. Bagaimana Anda menghormati amanah ini malam ini?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'makan_tabayyun',
    triggers: ['makan', 'pola makan', 'serat', 'gizi', 'label'],
    ayat: { surah: 7, ayah: 31, text: 'Ya bani adama khudhu zinatakum kulla masjidin wa kul wa shrab wa la tusrifu...', translation: 'Wahai anak cucu Adam, perindahlah dirimu di setiap masjid, dan makanlah dan minumlah, janganlah kamu berlebihan...' },
    principle: 'tabayyun_klaim',
    prompt: 'Makan dengan sadar, bukan sekadar mengisi. Apa yang ayat ini ajarkan soal porsi & pilihan makanan?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'gerak_ikhtiar',
    triggers: ['gerak', 'aktivitas', 'jalan kaki', 'olahraga', 'malas'],
    ayat: { surah: 95, ayah: 4, text: 'Laqad khalaqna al-insana fi ahsani taqwim', translation: 'Sesungguhnya Kami telah menciptakan manusia dalam bentuk yang paling sempurna' },
    principle: 'ikhtiar',
    prompt: 'Tubuh diciptakan sempurna untuk bergerak. Gerakan apa yang jadi ikhtiar Anda hari ini?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'stres_tawakkal',
    triggers: ['stres', 'tekanan', 'kewalahan', 'cemas', 'beban'],
    ayat: { surah: 13, ayah: 28, text: 'Alladhina amanu wa tatmainnu qulubuhum bi-dhikri Allahi ala bi-dhikri Allahi tatmainnu al-qulub', translation: '(Yaitu) orang-orang yang beriman dan hati mereka menjadi tenteram dengan mengingat Allah. Ingatlah, dengan mengingat Allah hati menjadi tenteram.' },
    principle: 'tawakkal',
    prompt: 'Beban diteruskan ke Allah setelah berusaha. Apa "dhikr" praktis Anda saat pikiran berat?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'literasi_tabayyun',
    triggers: ['klaim', 'testimoni', 'produk', 'beli', 'percaya'],
    ayat: { surah: 49, ayah: 6, text: 'Ya ayyuha alladhina amanu in jaakum fasiqun bi-nabin fata bayyanu...', translation: 'Wahai orang-orang yang beriman, jika datang kepada orang fasik membawa berita, maka telitilah...' },
    principle: 'tabayyun',
    prompt: 'Tabayyun sebelum percaya klaim. Kapan terakhir Anda verifikasi info sebelum share/beli?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'air_syukur',
    triggers: ['air', 'minum', 'haus', 'dehidrasi'],
    ayat: { surah: 56, ayah: 68-70, text: 'Afa ra aytum al-ma a alladhina tashrabun a antum anzaltumuhu mina al-muzni am nahnu al-munzilun', translation: 'Maka bagaimana pendapatmu tentang air yang kamu minum? Apakah kamulah yang menurunkannya dari awan, atau Kami yang menurunkannya?' },
    principle: 'syukur',
    prompt: 'Air = nikmat yang sering dilupakan. Syukur praktis: minum sadar, jangan buang-buang.',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  },
  {
    id: 'pencernaan_amanah',
    triggers: ['cerna', 'pencernaan', 'perut', 'mual', 'sembelit'],
    ayat: { surah: 23, ayah: 12-14, text: 'Wa laqad khalaqna al-insana min sulalatin min tin...', translation: 'Dan sesungguhnya Kami telah menciptakan manusia dari saripati tanah...' },
    principle: 'amanah_tubuh',
    prompt: 'Pencernaan = amanah memproses nikmat makanan. Apa yang Anda makan hari ini layak diproses tubuh?',
    disclaimer: 'Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama.'
  }
];

let reflectionContainer = null;
let currentReflection = null;

function buildReflectionShell(root, options = {}) {
  const { showAyat = true, showPrompt = true, showDisclaimer = true, allowSave = true, allowShare = false } = options;
  
  root.innerHTML = `
    <div class="quranic-reflection vn-card" data-qr-root>
      ${showAyat ? `
        <div class="qr-ayat" data-qr-ayat>
          <span class="qr-ayat-badge">Ayat untuk Refleksi</span>
          <blockquote class="qr-ayat-arabic" data-qr-arabic></blockquote>
          <p class="qr-ayat-translation" data-qr-translation></p>
          <p class="qr-ayat-ref"><span data-qr-surah></span>:<span data-qr-ayah></span></p>
        </div>
      ` : ''}
      ${showPrompt ? `
        <div class="qr-prompt" data-qr-prompt>
          <h4>Refleksi Anda</h4>
          <p class="qr-prompt-text" data-qr-prompt-text></p>
          <textarea data-qr-input placeholder="Tulis refleksi Anda di sini (pribadi, tidak disimpan ke server)..." rows="4" aria-label="Refleksi pribadi"></textarea>
          <div class="qr-actions">
            ${allowSave ? '<button class="btn outline" type="button" data-qr-save-local">Simpan ke Catatan Lokal</button>' : ''}
            ${allowShare ? '<button class="btn primary" type="button" data-qr-share">Bagikan ke Halaqah (Anonim)</button>' : ''}
            <button class="btn outline" type="button" data-qr-new">Ayat Lain</button>
          </div>
        </div>
      ` : ''}
      ${showDisclaimer ? `
        <p class="qr-disclaimer note" data-qr-disclaimer>⚠️ Ini refleksi pribadi berbasis ayat Al-Qur'an, bukan tafsir atau fatwa. Untuk pemahaman rinci hukum/tafsir, silakan konsultasikan kepada ustadz/ulama yang kompeten.</p>
      ` : ''}
    </div>
  `;

  return {
    root: root.querySelector('[data-qr-root]'),
    arabic: root.querySelector('[data-qr-arabic]'),
    translation: root.querySelector('[data-qr-translation]'),
    surah: root.querySelector('[data-qr-surah]'),
    ayah: root.querySelector('[data-qr-ayah]'),
    promptText: root.querySelector('[data-qr-prompt-text]'),
    input: root.querySelector('[data-qr-input]'),
    saveBtn: root.querySelector('[data-qr-save-local]'),
    shareBtn: root.querySelector('[data-qr-share]'),
    newBtn: root.querySelector('[data-qr-new]'),
    disclaimer: root.querySelector('[data-qr-disclaimer]')
  };
}

function selectReflection(context) {
  const triggers = context?.triggers || [];
  const timeBased = context?.timeBased || false;
  
  let candidates = AYAT_REFLECTIONS.filter(r => 
    r.triggers.some(t => triggers.includes(t))
  );

  if (candidates.length === 0) {
    candidates = AYAT_REFLECTIONS;
  }

  if (timeBased) {
    const hour = new Date().getHours();
    if (hour >= 5 && hour < 10) {
      candidates = candidates.filter(r => ['tidur_amanah', 'makan_tabayyun', 'air_syukur'].includes(r.id));
    } else if (hour >= 10 && hour < 15) {
      candidates = candidates.filter(r => ['gerak_ikhtiar', 'literasi_tabayyun'].includes(r.id));
    } else if (hour >= 15 && hour < 22) {
      candidates = candidates.filter(r => ['stres_tawakkal', 'pencernaan_amanah'].includes(r.id));
    }
  }

  return candidates[Math.floor(Math.random() * candidates.length)];
}

function renderReflection(shell, reflection) {
  currentReflection = reflection;
  if (shell.arabic) shell.arabic.textContent = reflection.ayat.text;
  if (shell.translation) shell.translation.textContent = reflection.ayat.translation;
  if (shell.surah) shell.surah.textContent = reflection.ayat.surah;
  if (shell.ayah) shell.ayah.textContent = reflection.ayat.ayah;
  if (shell.promptText) shell.promptText.textContent = reflection.prompt;
  if (shell.input) shell.input.value = '';
}

export function initQuranicReflection({ 
  containerSelector = '#quranic-reflection', 
  context = {}, 
  options = {} 
} = {}) {
  const container = document.querySelector(containerSelector);
  if (!container) return null;

  reflectionContainer = container;
  const shell = buildReflectionShell(container, options);
  const reflection = selectReflection(context);
  renderReflection(shell, reflection);

  shell.newBtn?.addEventListener('click', () => {
    const next = selectReflection({ ...context, exclude: [currentReflection?.id] });
    renderReflection(shell, next);
  });

  shell.saveBtn?.addEventListener('click', () => {
    const text = shell.input?.value.trim();
    if (!text) return alert('Tulis refleksi dulu');
    const entry = {
      id: `qr-${Date.now()}`,
      ayatId: currentReflection.id,
      surah: currentReflection.ayat.surah,
      ayah: currentReflection.ayat.ayah,
      reflection: text,
      timestamp: new Date().toISOString()
    };
    const stored = JSON.parse(localStorage.getItem('quranic_reflections') || '[]');
    stored.unshift(entry);
    localStorage.setItem('quranic_reflections', JSON.stringify(stored.slice(0, 100)));
    alert('Tersimpan ke catatan lokal.');
  });

  shell.shareBtn?.addEventListener('click', async () => {
    const text = shell.input?.value.trim();
    if (!text) return alert('Tulis refleksi dulu');
    // Would integrate with halaqah check-in
    alert('Fitur bagikan ke halaqah: integrasi dengan halaqah.js');
  });

  return {
    getCurrentReflection: () => currentReflection,
    setContext: (ctx) => {
      const reflection = selectReflection(ctx);
      renderReflection(shell, reflection);
    },
    destroy() {}
  };
}

export function getReflectionForContext(triggers) {
  return selectReflection({ triggers });
}

export function getAllReflections() {
  return AYAT_REFLECTIONS;
}