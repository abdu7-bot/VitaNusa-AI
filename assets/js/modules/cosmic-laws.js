const PANEL_CLASS = 'vitanusa-cosmic-panel';
const BTN_CLASS = 'vitanusa-cosmic-btn';

const LAWS = [
  {
    id: 'ratq_fataq', surah: 'Al-Anbiya', ayah: '21:30',
    claim: 'Langit dan bumi menyatu lalu dipisahkan (ratq/fataq).',
    status: 'interpretasi',
    tech: 'Kosmologi komputasional, analisis CMB, survei redshift.'
  },
  {
    id: 'expansion', surah: 'Adz-Dzariyat', ayah: '51:47',
    claim: 'Kami mengembangkan (perluasan terus-menerus).',
    status: 'selaras_sebagian',
    tech: 'Kosmologi presisi, riset energi gelap, kalibrasi jarak.'
  },
  {
    id: 'living_from_water', surah: 'Al-Anbiya', ayah: '21:30',
    claim: 'Segala yang hidup diciptakan dari air.',
    status: 'selaras_kuat',
    tech: 'Desalinasi, pemurnian air, hidrologi, life support.'
  },
  {
    id: 'orbits', surah: 'Yasin', ayah: '36:38',
    claim: 'Benda langit beredar di orbit masing-masing.',
    status: 'selaras_kuat',
    tech: 'Mekanika orbit, GPS, konstelasi satelit.'
  },
  {
    id: 'smoky_staged', surah: 'Fussilat', ayah: '41:11',
    claim: 'Langit dari asap lalu tujuh lapis (penciptaan bertahap).',
    status: 'interpretasi',
    tech: 'Model pembentukan tata surya, simulasi cakram akresi.'
  },
  {
    id: 'water_measure', surah: 'Al-Mu\'minun', ayah: '23:18',
    claim: 'Air diturunkan dengan ukuran tertentu.',
    status: 'selaras_sebagian',
    tech: 'Model iklim, pengukuran presipitasi, pertanian presisi.'
  },
  {
    id: 'roll_up', surah: 'Al-Anbiya', ayah: '21:104',
    claim: 'Jagat dilipat seperti gulungan lalu diciptakan ulang.',
    status: 'interpretasi',
    tech: 'Termodinamika/entropi, ekonomi sirkular, rekayasa reset.'
  }
];

const DISCLAIMER = 'Ayat = fakta tekstual. "Selaras sains" = interpretasi yang dapat diuji, bukan bukti. Ini bukan fatwa.';

let panelOpen = false;
let styleInjected = false;

function statusClass(status) {
  if (status === 'selaras_kuat') return 'vt-ok';
  if (status === 'selaras_sebagian') return 'vt-mid';
  return 'vt-interp';
}

function injectStyle() {
  if (styleInjected || typeof document === 'undefined') return;
  const style = document.createElement('style');
  style.id = 'vitanusa-cosmic-style';
  style.textContent = `
    .${BTN_CLASS} {
      position: fixed;
      right: 16px;
      top: 16px;
      z-index: 9997;
      border: 1px solid #6b8f9e;
      background: rgba(20, 28, 34, 0.9);
      color: #bfe0ea;
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 13px;
      cursor: pointer;
      font-family: system-ui, sans-serif;
    }
    .${PANEL_CLASS} {
      position: fixed;
      right: 16px;
      top: 60px;
      z-index: 9997;
      width: min(440px, calc(100vw - 32px));
      max-height: calc(100vh - 90px);
      overflow: auto;
      box-sizing: border-box;
      padding: 16px 18px;
      border-radius: 16px;
      background: rgba(18, 26, 32, 0.97);
      color: #eef5f7;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      font-family: system-ui, sans-serif;
      line-height: 1.5;
    }
    .${PANEL_CLASS} h3 { margin: 0 0 4px; font-size: 15px; }
    .${PANEL_CLASS} .vc-sub { margin: 0 0 10px; font-size: 12px; color: #9fb4bd; }
    .${PANEL_CLASS} .vc-item {
      padding: 10px 0;
      border-bottom: 1px solid rgba(255,255,255,0.08);
    }
    .${PANEL_CLASS} .vc-ayat { margin: 0 0 2px; font-size: 13px; color: #bfe0ea; }
    .${PANEL_CLASS} .vc-claim { margin: 0 0 4px; font-size: 13px; }
    .${PANEL_CLASS} .vc-tech { margin: 0 0 4px; font-size: 12px; color: #cfe3d6; }
    .${PANEL_CLASS} .vc-status { font-size: 12px; font-weight: 600; }
    .${PANEL_CLASS} .vt-ok { color: #9fe6b8; }
    .${PANEL_CLASS} .vt-mid { color: #e6d59f; }
    .${PANEL_CLASS} .vt-interp { color: #c9b8e6; }
    .${PANEL_CLASS} .vc-disc { margin: 10px 0 0; font-size: 12px; color: #93a49a; }
    .${PANEL_CLASS} .vc-close {
      border: 1px solid #6b8f9e; background: transparent; color: #bfe0ea;
      border-radius: 8px; padding: 6px 10px; font-size: 13px; cursor: pointer; margin-top: 10px;
    }
  `;
  document.head.appendChild(style);
  styleInjected = true;
}

function renderPanel() {
  if (typeof document === 'undefined') return;
  injectStyle();
  document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
  const panel = document.createElement('section');
  panel.className = PANEL_CLASS;
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'Hukum alam dan pola');
  const items = LAWS.map(
    (l) => `
    <div class="vc-item">
      <p class="vc-ayat">QS. ${l.surah} ${l.ayah}</p>
      <p class="vc-claim">${l.claim}</p>
      <p class="vc-tech">Teknologi terkait: ${l.tech}</p>
      <p class="vc-status ${statusClass(l.status)}">Status: ${l.status}</p>
    </div>`
  ).join('');
  panel.innerHTML = `
    <h3>Hukum Alam & Pola (Sunnatullah)</h3>
    <p class="vc-sub">7 pola kosmik yang dapat diamati & diuji.</p>
    ${items}
    <p class="vc-disc">${DISCLAIMER}</p>
    <button class="vc-close" type="button">Tutup</button>
  `;
  panel.querySelector('.vc-close').addEventListener('click', () => {
    panelOpen = false;
    panel.remove();
  });
  document.body.appendChild(panel);
  panelOpen = true;
}

export function initCosmicLaws() {
  if (typeof document === 'undefined') return () => {};
  injectStyle();
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = BTN_CLASS;
  btn.textContent = '🌌 Hukum Alam';
  btn.setAttribute('aria-label', 'Buka hukum alam dan pola');
  btn.addEventListener('click', () => {
    if (panelOpen) {
      document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
      panelOpen = false;
    } else {
      renderPanel();
    }
  });
  document.body.appendChild(btn);
  return () => {
    btn.remove();
    document.querySelectorAll(`.${PANEL_CLASS}`).forEach((el) => el.remove());
  };
}