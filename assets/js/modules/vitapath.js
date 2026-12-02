import { initVitaCheck } from './vitacheck.js';
import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const DAILY_RITUAL_STEPS = [
  { id: 'vitacheck', name: 'VitaCheck', duration: 60 },
  { id: 'insight', name: 'Insight Card', duration: 30 },
  { id: 'commitment', name: 'Micro-Commitment', duration: 30 },
  { id: 'reflection', name: 'Reflection', duration: 15 },
  { id: 'social_bridge', name: 'Social Bridge', duration: 60, optional: true }
];

const INSIGHT_TEMPLATES = {
  tidur: {
    strong: 'Tidur Anda cukup baik. Pertahankan ritmal malam.',
    medium: 'Tidur kadang terganggu. Coba tidur 15 menit lebih awal.',
    low: 'Tidur butuh perhatian. Mulai dari satu malam tidur tepat waktu.'
  },
  air: {
    strong: 'Minum air teratur. Lanjutkan kebiasaan ini.',
    medium: 'Kadang lupa minum. Siapkan botol di dekat aktivitas.',
    low: 'Sering kurang minum. Target: 1 gelas setiap bangun & sebelum makan.'
  },
  makan: {
    strong: 'Pola makan seimbang. Pertahankan kesadaran porsi.',
    medium: 'Kadang telat makan. Rapikan satu waktu makan dulu.',
    low: 'Pola makan tidak teratur. Mulai dari sarapan rutin.'
  },
  gerak: {
    strong: 'Gerak rutin. Lanjutkan konsistensi.',
    medium: 'Kadang bergerak. Tambah jalan kaki 10 menit setelah sholat.',
    low: 'Jarang bergerak. Mulai 5 menit stretching pagi.'
  },
  pencernaan: {
    strong: 'Pencernaan nyaman. Jaga serat & air.',
    medium: 'Kadang tidak nyaman. Perhatikan pemicu makanan.',
    low: 'Sering bermasalah. Catat makanan & konsultasi tenaga kesehatan.'
  },
  energi: {
    strong: 'Energi stabil. Jaga tidur & nutrisi.',
    medium: 'Kadang lelah. Kurangi kafein sore & tambah tidur.',
    low: 'Sering lelah. Cek tidur, air, & beban mental.'
  },
  stres: {
    strong: 'Pikiran tenang. Jaga ruang nafas harian.',
    medium: 'Kadang tekanan. Ambil jeda nafas 3x saat kewalahan.',
    low: 'Sering berat. Cari dukungan & kurangi beban non-esensial.'
  },
  literasi: {
    strong: 'Literasi produk kuat. Terus cek label & klaim.',
    medium: 'Kadang percaya testimoni. Latih cek KLIK sebelum beli.',
    low: 'Sering tergoda klaim instan. Mulai baca label hari ini.'
  }
};

let currentRitualState = null;
let ritualContainer = null;
let authUnsubscribe = null;

function getInsightCardForSharing(payload) {
  const attentionArea = payload.attentionIds?.[0] || payload.focusIds?.[0] || 'tidur';
  const band = payload.resultBand || 'medium';
  const templates = INSIGHT_TEMPLATES[attentionArea] || INSIGHT_TEMPLATES.tidur;
  const insight = templates[band];
  return {
    insight,
    insightType: 'vitacheck',
    attentionArea,
    scoreBand: band,
    timestamp: new Date().toISOString()
  };
}

function buildVitaPathShell(container) {
  container.innerHTML = `
    <div class="vitapath-shell vn-card" data-vp-root>
      <div class="vitapath-header">
        <h2>Ritual Harian VitaPath</h2>
        <p class="vitapath-subtitle">3 menit refleksi. Kebiasaan yang tumbuh.</p>
      </div>
      <div class="vitapath-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
        <div class="vitapath-progress-bar" data-vp-progress></div>
        <span class="vitapath-step-label" data-vp-step>Memulai...</span>
      </div>
      <div class="vitapath-content" data-vp-content></div>
      <div class="vitapath-actions" data-vp-actions hidden>
        <button class="btn outline" type="button" data-vp-prev>Sebelumnya</button>
        <button class="btn primary" type="button" data-vp-next>Lanjut</button>
      </div>
      <div class="vitapath-social-bridge" data-vp-social hidden>
        <h3>Bagikan Insight ke Halaqah</h3>
        <p class="vitapath-insight-preview" data-vp-insight-preview></p>
        <div class="vitapath-share-options">
          <label><input type="checkbox" name="shareToHalaqah" checked> Halaqahku</label>
          <label><input type="checkbox" name="shareAnonymized"> Jama\'ah (anonim)</label>
        </div>
        <div class="vitapath-share-actions">
          <button class="btn outline" type="button" data-vp-skip>Lewati</button>
          <button class="btn primary" type="button" data-vp-share>Bagikan</button>
        </div>
        <p class="note">Insight anoniman. Jawaban detail tidak dibagikan.</p>
      </div>
      <div class="vitapath-complete" data-vp-complete hidden>
        <h3>Ritual Selesai 🌱</h3>
        <p>Tanaman kebiasaanmu tumbuh hari ini.</p>
        <button class="btn primary" type="button" data-vp-done>Selesai</button>
      </div>
    </div>
  `;
  return {
    root: container.querySelector('[data-vp-root]'),
    progress: container.querySelector('[data-vp-progress]'),
    stepLabel: container.querySelector('[data-vp-step]'),
    content: container.querySelector('[data-vp-content]'),
    actions: container.querySelector('[data-vp-actions]'),
    prev: container.querySelector('[data-vp-prev]'),
    next: container.querySelector('[data-vp-next]'),
    socialBridge: container.querySelector('[data-vp-social]'),
    insightPreview: container.querySelector('[data-vp-insight-preview]'),
    skipBtn: container.querySelector('[data-vp-skip]'),
    shareBtn: container.querySelector('[data-vp-share]'),
    complete: container.querySelector('[data-vp-complete]'),
    doneBtn: container.querySelector('[data-vp-done]')
  };
}

function renderStep(shell, stepIndex, payload = null) {
  const step = DAILY_RITUAL_STEPS[stepIndex];
  const progress = ((stepIndex + 1) / DAILY_RITUAL_STEPS.length) * 100;
  shell.progress.style.width = `${progress}%`;
  shell.progress.parentElement.setAttribute('aria-valuenow', Math.round(progress));
  shell.stepLabel.textContent = `Langkah ${stepIndex + 1}: ${step.name}`;

  shell.content.innerHTML = '';
  shell.actions.hidden = step.optional;
  shell.socialBridge.hidden = !step.optional;
  shell.complete.hidden = stepIndex !== DAILY_RITUAL_STEPS.length - 1;

  switch (step.id) {
    case 'vitacheck':
      shell.content.innerHTML = '<div id="vitacheck-form" data-vitacheck-form></div>';
      setTimeout(() => {
        const form = shell.content.querySelector('#vitacheck-form');
        if (form) initVitaCheck({ formSelector: '#vitacheck-form' });
      }, 0);
      break;

    case 'insight':
      if (payload) {
        const insight = getInsightCardForSharing(payload);
        shell.content.innerHTML = `
          <div class="vitapath-insight-card vn-card">
            <h4>Insight Hari Ini</h4>
            <p class="vitapath-insight-text">${insight.insight}</p>
            <p class="note">Berdasarkan area perhatian: ${insight.attentionArea}</p>
          </div>
        `;
      }
      break;

    case 'commitment':
      shell.content.innerHTML = `
        <div class="vitapath-commitment vn-card">
          <h4>Micro-Komitmen Hari Ini</h4>
          <p>"Jika <strong>[situasi]</strong>, maka saya akan <strong>[tindakan]</strong>."</p>
          <div class="vitapath-if-then">
            <select data-vp-if>
              <option value="">Pilih situasi...</option>
              <option value="bangun_pagi">Bangun pagi</option>
              <option value="sebelum_makan">Sebelum makan</option>
              <option value="selesai_sholat">Selesai sholat</option>
              <option value="sebelum_tidur">Sebelum tidur</option>
              <option value="merasa_stres">Merasa stres</option>
              <option value="mau_beli_snack">Mau beli snack</option>
            </select>
            <span>→</span>
            <select data-vp-then>
              <option value="">Pilih tindakan...</option>
              <option value="minum_air">Minum 1 gelas air</option>
              <option value="baca_label">Baca label nutrisi</option>
              <option value="jalan_5menit">Jalan kaki 5 menit</option>
              <option value="nafas_3x">3x nafas dalam</option>
              <option value="istighfar">Istighfar 3x</option>
              <option value="cek_klaim">Cek klaim produk</option>
            </select>
          </div>
          <input type="text" data-vp-custom-then placeholder="Atau tulis sendiri..." aria-label="Tindakan kustom">
          <p class="note">Komitmen disimpan lokal. Tidak dikirim ke server tanpa persetujuan.</p>
        </div>
      `;
      break;

    case 'reflection':
      shell.content.innerHTML = `
        <div class="vitapath-reflection vn-card">
          <h4>Refleksi Singkat</h4>
          <textarea data-vp-reflection placeholder="Apa yang saya pelajari hari ini? (opsional)" rows="3" aria-label="Refleksi pribadi"></textarea>
          <p class="note">Refleksi pribadi. Tidak dibagikan kecuali Anda pilih.</p>
        </div>
      `;
      break;

    case 'social_bridge':
      if (payload) {
        const insight = getInsightCardForSharing(payload);
        shell.insightPreview.textContent = insight.insight;
      }
      break;
  }
}

export function initVitaPath({ containerSelector = '#vitapath-container' } = {}) {
  const container = document.querySelector(containerSelector);
  if (!container) return null;

  const shell = buildVitaPathShell(container);
  const resolvedHalaqahId = container.dataset.halaqahId || '';
  if (resolvedHalaqahId) {
    shell.socialBridge.dataset.halaqahId = resolvedHalaqahId;
  }
  let currentStep = 0;
  let currentPayload = null;
  let user = null;

  authUnsubscribe = subscribeUserAuth((state) => {
    user = state.user;
  });

  const saved = localStorage.getItem('vitapath_daily_payload');
  if (saved) {
    try {
      currentPayload = JSON.parse(saved);
    } catch {}
  }

  renderStep(shell, currentStep, currentPayload);

  shell.next.addEventListener('click', () => {
    if (currentStep === 0) {
      // Wait for VitaCheck to complete - handled by vitacheck module
      // We'll detect completion via storage event
      checkVitaCheckComplete();
      return;
    }
    if (currentStep === 2) {
      saveCommitment();
    }
    if (currentStep === 3) {
      saveReflection();
    }
    nextStep();
  });

  shell.prev.addEventListener('click', () => {
    if (currentStep > 0) {
      currentStep--;
      renderStep(shell, currentStep, currentPayload);
    }
  });

  shell.skipBtn.addEventListener('click', () => {
    finishRitual();
  });

  shell.shareBtn.addEventListener('click', async () => {
    await shareToHalaqah();
    finishRitual();
  });

  shell.doneBtn.addEventListener('click', finishRitual);

  function nextStep() {
    if (currentStep < DAILY_RITUAL_STEPS.length - 1) {
      currentStep++;
      renderStep(shell, currentStep, currentPayload);
    }
  }

  function checkVitaCheckComplete() {
    const checkInterval = setInterval(() => {
      const result = localStorage.getItem('vitacheck_last_result');
      if (result) {
        clearInterval(checkInterval);
        try {
          currentPayload = JSON.parse(result);
          localStorage.setItem('vitapath_daily_payload', JSON.stringify(currentPayload));
          nextStep();
        } catch {}
      }
    }, 500);
    setTimeout(() => clearInterval(checkInterval), 30000);
  }

  function saveCommitment() {
    const ifSelect = shell.content.querySelector('[data-vp-if]');
    const thenSelect = shell.content.querySelector('[data-vp-then]');
    const customInput = shell.content.querySelector('[data-vp-custom-then]');
    const ifValue = ifSelect?.value || '';
    const thenValue = customInput?.value || thenSelect?.value || '';
    if (ifValue && thenValue) {
      currentPayload = currentPayload || {};
      currentPayload.microCommitment = `Jika ${ifSelect.options[ifSelect.selectedIndex].text}, maka saya akan ${thenValue}.`;
      localStorage.setItem('vitapath_daily_payload', JSON.stringify(currentPayload));
    }
  }

  function saveReflection() {
    const textarea = shell.content.querySelector('[data-vp-reflection]');
    if (textarea?.value) {
      currentPayload = currentPayload || {};
      currentPayload.reflection = textarea.value;
      localStorage.setItem('vitapath_daily_payload', JSON.stringify(currentPayload));
    }
  }

  async function shareToHalaqah() {
    if (!currentPayload) return;
    const insight = getInsightCardForSharing(currentPayload);
    const shareToHalaqah = shell.socialBridge.querySelector('[name="shareToHalaqah"]').checked;
    const shareAnonymized = shell.socialBridge.querySelector('[name="shareAnonymized"]').checked;
    const halaqahId = shell.socialBridge.dataset.halaqahId;

    if (user && shareToHalaqah && halaqahId) {
      // Queue for sync
      await multiplayerSync.queueMutation(
        `halaqahs/${halaqahId}/checkIns/${new Date().toISOString().split('T')[0]}`,
        user.uid,
        {
          halaqahId,
          userId: user.uid,
          insight: insight.insight,
          insightType: insight.insightType,
          createdAt: new Date().toISOString()
        },
        'create'
      );
    }
    // Anonymized to jamaah/ummah would go through backend
  }

  function finishRitual() {
    localStorage.removeItem('vitapath_daily_payload');
    shell.root.innerHTML = `
      <div class="vitapath-done vn-card">
        <h3>Ritual Selesai 🌱</h3>
        <p>Tanaman kebiasaanmu tumbuh hari ini.</p>
        <p class="note">Data tersimpan lokal. Buka besok untuk ritual baru.</p>
        <button class="btn primary" type="button" data-vp-restart">Mulai Ritual Besok</button>
      </div>
    `;
    shell.root.querySelector('[data-vp-restart]').addEventListener('click', () => {
      location.reload();
    });
  }

  return {
    destroy() {
      authUnsubscribe?.();
    }
  };
}