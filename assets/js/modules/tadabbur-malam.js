const NIGHT_START_HOUR = 18;
const NIGHT_END_HOUR = 6;
const RECHECK_MS = 60 * 1000;
const STYLE_ID = 'tadabbur-malam-style';
const CARD_CLASS = 'tadabbur-malam-card';

const REFLECTIONS = [
  {
    surah: 'Al-Isra',
    ayah: '17:79',
    text: 'Wa mina al-layli fatahajjad bihi nafilatan laka...',
    translation: 'Dan pada sebagian malam, lakukanlah salat tahajud sebagai (ibadah) tambahan bagimu; mudah-mudahan Tuhanmu mengangkatmu ke tempat yang terpuji.',
    prompt: 'Malam adalah ruang untuk naik secara batin. Satu hal apa yang ingin kamu perbaiki esok?',
    principle: 'permulaan_sunyi'
  },
  {
    surah: 'Az-Zumar',
    ayah: '39:42',
    text: 'Allahu yatawaffa al-anfusa hina mawtiha wa allati lam tamut fi manamiha...',
    translation: 'Allah memegang jiwa (manusia) ketika mati, dan jiwa yang belum mati dalam tidurnya...',
    prompt: 'Tidur adalah amanah. Bagaimana kamu menghormati tubuh malam ini: tidur cukup, jauh dari layar?',
    principle: 'amanah_tubuh'
  },
  {
    surah: 'Al-Insyirah',
    ayah: '94:5-6',
    text: 'Fa inna ma\'a al-\'usri yusran. Inna ma\'a al-\'usri yusran.',
    translation: 'Maka sesungguhnya bersama kesulitan ada kemudahan. Sesungguhnya bersama kesulitan ada kemudahan.',
    prompt: 'Beban malam ini akan ada jalan keluar. Apa satu langkah kecil yang bisa kamu lakukan sekarang?',
    principle: 'harapan'
  },
  {
    surah: 'Al-Baqarah',
    ayah: '2:286',
    text: 'La yukallifu Allahu nafsan illa wusa\'aha...',
    translation: 'Allah tidak membebani seseorang melainkan sesuai kesanggupannya...',
    prompt: 'Kamu tidak dibebani melampaui kemampuan. Apa yang perlu kamu lepaskan malam ini?',
    principle: 'keterbatasan'
  }
];

const DISCLAIMER = 'Refleksi edukatif, bukan fatwa. Rujuk tafsir ulama untuk kajian rinci.';

let timerId = null;
let styleInjected = false;

function isNightNow(date) {
  const hour = date.getHours();
  return hour >= NIGHT_START_HOUR || hour < NIGHT_END_HOUR;
}

function dayOfYear(date) {
  const start = new Date(date.getFullYear(), 0, 0);
  return Math.floor((date - start) / 86400000);
}

function pickReflection(date) {
  return REFLECTIONS[dayOfYear(date) % REFLECTIONS.length];
}

function dismissedKey(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `tadabbur_malam_dismissed_${y}-${m}-${d}`;
}

function isDismissedTonight(date) {
  try {
    return localStorage.getItem(dismissedKey(date)) === '1';
  } catch {
    return false;
  }
}

function dismissTonight(date) {
  try {
    localStorage.setItem(dismissedKey(date), '1');
  } catch {}
}

function injectStyle() {
  if (styleInjected || typeof document === 'undefined') return;
  const style = document.createElement('style');
  style.id = STYLE_ID;
  style.textContent = `
    .${CARD_CLASS} {
      position: fixed;
      right: 16px;
      bottom: 16px;
      z-index: 9999;
      width: min(360px, calc(100vw - 32px));
      max-height: calc(100vh - 32px);
      overflow: auto;
      box-sizing: border-box;
      padding: 16px 18px;
      border-radius: 16px;
      background: rgba(20, 28, 24, 0.96);
      color: #eef5ef;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      line-height: 1.5;
    }
    .${CARD_CLASS} .tadabbur-malam-close {
      position: absolute;
      top: 8px;
      right: 10px;
      border: 0;
      background: transparent;
      color: #b7c7bc;
      font-size: 20px;
      cursor: pointer;
      padding: 4px 8px;
    }
    .${CARD_CLASS} .tadabbur-malam-eyebrow {
      margin: 0 0 6px;
      font-size: 12px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: #8fd6a8;
    }
    .${CARD_CLASS} .tadabbur-malam-text {
      margin: 0 0 8px;
      font-style: italic;
      color: #dfe9e2;
    }
    .${CARD_CLASS} .tadabbur-malam-translation {
      margin: 0 0 8px;
      font-size: 14px;
    }
    .${CARD_CLASS} .tadabbur-malam-prompt {
      margin: 0 0 8px;
      font-size: 14px;
      color: #cfe3d6;
    }
    .${CARD_CLASS} .tadabbur-malam-disclaimer {
      margin: 0;
      font-size: 12px;
      color: #93a49a;
    }
    @media (prefers-reduced-motion: no-preference) {
      .${CARD_CLASS} { transition: opacity 0.2s ease; }
    }
  `;
  document.head.appendChild(style);
  styleInjected = true;
}

function clearCard() {
  if (typeof document === 'undefined') return;
  document.querySelectorAll(`.${CARD_CLASS}`).forEach((el) => el.remove());
}

function renderCard(date) {
  if (typeof document === 'undefined') return;
  injectStyle();
  clearCard();
  const reflection = pickReflection(date);
  const card = document.createElement('aside');
  card.className = CARD_CLASS;
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-label', 'Tadabbur malam');
  card.innerHTML = `
    <button class="tadabbur-malam-close" type="button" aria-label="Tutup">×</button>
    <p class="tadabbur-malam-eyebrow">Tadabbur Malam · QS. ${reflection.surah} ${reflection.ayah}</p>
    <p class="tadabbur-malam-text">"${reflection.text}"</p>
    <p class="tadabbur-malam-translation">${reflection.translation}</p>
    <p class="tadabbur-malam-prompt">${reflection.prompt}</p>
    <p class="tadabbur-malam-disclaimer">${DISCLAIMER}</p>
  `;
  card.querySelector('.tadabbur-malam-close').addEventListener('click', () => {
    dismissTonight(date);
    clearCard();
  });
  document.body.appendChild(card);
}

function tick() {
  const now = new Date();
  if (isNightNow(now) && !isDismissedTonight(now)) {
    renderCard(now);
  } else {
    clearCard();
  }
}

export function initTadabburMalam() {
  if (typeof window === 'undefined') return () => {};
  tick();
  timerId = window.setInterval(tick, RECHECK_MS);
  document.addEventListener('visibilitychange', tick);
  return () => {
    if (timerId) window.clearInterval(timerId);
    timerId = null;
    document.removeEventListener('visibilitychange', tick);
    clearCard();
  };
}