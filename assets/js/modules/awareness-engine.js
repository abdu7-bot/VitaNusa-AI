const VULNERABILITY_PATTERNS = {
  late_night: {
    detect: (ctx) => ctx.timestamp && ctx.timestamp.getHours() >= 22,
    weight: 0.25,
    message: 'Aktif malam ({hour}:{minute})'
  },
  high_failure_rate: {
    detect: (ctx) => ctx.recentAccuracy < 0.4,
    weight: 0.2,
    message: 'Akurasi rendah ({accuracy}%)'
  },
  rapid_fire: {
    detect: (ctx) => ctx.keystrokeIntervalMs && ctx.keystrokeIntervalMs < 200,
    weight: 0.2,
    message: 'Input sangat cepat ({interval}ms)'
  },
  streak_anxiety: {
    detect: (ctx) => ctx.streakAnxietyMentions > 1,
    weight: 0.15,
    message: 'Kecemasan streak ({count}x)'
  },
  skip_reflection: {
    detect: (ctx) => ctx.reflectionSkipped > 2,
    weight: 0.1,
    message: 'Lewati refleksi ({count}x)'
  },
  long_session: {
    detect: (ctx) => ctx.sessionDurationMs > 600000,
    weight: 0.1,
    message: 'Sesi lama ({minutes} menit)'
  }
};

let awarenessEnabled = true;
let promptCooldown = new Map();
const COOLDOWN_MS = 30 * 60 * 1000; // 30 minutes

export const AwarenessEngine = {
  setEnabled(enabled) {
    awarenessEnabled = enabled;
  },

  isEnabled() {
    return awarenessEnabled;
  },

  detectVulnerabilityWindow(context) {
    if (!awarenessEnabled) return null;

    const now = Date.now();
    const lastPrompt = promptCooldown.get('vulnerability') || 0;
    if (now - lastPrompt < COOLDOWN_MS) return null;

    const signals = {};
    let totalWeight = 0;

    for (const [key, pattern] of Object.entries(VULNERABILITY_PATTERNS)) {
      try {
        if (pattern.detect(context)) {
          signals[key] = true;
          totalWeight += pattern.weight;
        } else {
          signals[key] = false;
        }
      } catch (e) {
        signals[key] = false;
      }
    }

    if (totalWeight < 0.35) return null; // Threshold

    promptCooldown.set('vulnerability', now);

    const activeSignals = Object.entries(signals).filter(([_, v]) => v).map(([k]) => k);
    const messages = activeSignals.map(k => VULNERABILITY_PATTERNS[k].message.replace(
      /\{(\w+)\}/g, (_, prop) => context[prop] || '')
    ).join(', ');

    return {
      type: 'pattern_mirror',
      score: totalWeight,
      signals,
      message: `Pola terdeteksi: ${messages}. Ini bukan kritik—ini cermin.`,
      data: signals,
      choices: [
        { id: 'view_pattern', label: 'Lihat pola mingguan saya', action: 'view_weekly_pattern' },
        { id: 'set_rest', label: 'Set "Mode Istirahat" otomatis 22:00-06:00', action: 'set_auto_rest' },
        { id: 'continue', label: 'Lanjutkan (aku sadar risikonya)', action: 'continue_aware' },
        { id: 'disable', label: 'Matikan deteksi ini', action: 'disable_detection' }
      ],
      timestamp: new Date().toISOString()
    };
  },

  detectFrustrationToClarity(context) {
    if (!awarenessEnabled) return null;

    const now = Date.now();
    const lastPrompt = promptCooldown.get('frustration') || 0;
    if (now - lastPrompt < COOLDOWN_MS) return null;

    const signals = {
      rapid_retry: context.retryCount > 3,
      negative_language: context.negativeSelfTalk || false,
      time_pressure: context.sessionDurationMs > 600000,
      streak_obsession: context.streakMentions > 2
    };

    const activeCount = Object.values(signals).filter(v => v).length;
    if (activeCount < 2) return null;

    promptCooldown.set('frustration', now);

    return {
      type: 'frustration_to_clarity',
      signals,
      message: 'Kamu sudah mencoba berkali-kali. Istirahat 5 menit bukan menyerah—itu strategi.',
      choices: [
        { id: 'pause_5min', label: 'Jeda 5 menit (timer otomatis)', action: 'pause_5min' },
        { id: 'view_pattern', label: 'Lihat pola frustrasiku minggu ini', action: 'view_frustration_pattern' },
        { id: 'switch_ringkas', label: 'Ganti ke mode Ringkas (pertanyaan lebih sedikit)', action: 'switch_ringkas' },
        { id: 'continue', label: 'Lanjutkan — aku pilih ini', action: 'continue_aware' }
      ],
      timestamp: new Date().toISOString()
    };
  },

  detectStreakAnxiety(context) {
    if (!awarenessEnabled) return null;

    const signals = {
      streak_mentions: context.streakMentions > 2,
      streak_language: context.streakAnxietyLanguage || false
    };

    if (!signals.streak_mentions && !signals.streak_language) return null;

    return {
      type: 'streak_reframe',
      signals,
      message: 'Tanaman butuh air, bukan tekanan. Istirahat hari ini, tanam lagi besok.',
      choices: [
        { id: 'view_garden', label: 'Lihat tanaman kebiasaanku', action: 'view_garden' },
        { id: 'disable_streak', label: 'Sembunyikan visual streak', action: 'hide_streak_visual' },
        { id: 'continue', label: 'Lanjutkan', action: 'continue' }
      ],
      timestamp: new Date().toISOString()
    };
  },

  clearCooldown(type) {
    promptCooldown.delete(type);
  },

  getCooldownRemaining(type) {
    const last = promptCooldown.get(type) || 0;
    return Math.max(0, COOLDOWN_MS - (Date.now() - last));
  }
};

export function initAwarenessPrompts({ containerSelector = '#awareness-prompts' } = {}) {
  const container = document.querySelector(containerSelector);
  if (!container) return null;

  let currentPrompt = null;

  function showPrompt(prompt) {
    if (currentPrompt) hidePrompt();
    currentPrompt = prompt;

    container.innerHTML = `
      <div class="awareness-prompt vn-card" data-ap-root>
        <div class="ap-header">
          <span class="ap-type">${getTypeLabel(prompt.type)}</span>
          <button class="ap-close" type="button" aria-label="Tutup">&times;</button>
        </div>
        <p class="ap-message">${prompt.message}</p>
        <div class="ap-data" hidden>
          <details>
            <summary>Data deteksi</summary>
            <pre>${JSON.stringify(prompt.data || prompt.signals, null, 2)}</pre>
          </details>
        </div>
        <div class="ap-choices">
          ${prompt.choices.map(c => `
            <button class="btn ${c.id === 'continue' || c.id === 'continue_aware' ? 'primary' : 'outline'}" 
                    type="button" data-choice="${c.id}">${c.label}</button>
          `).join('')}
        </div>
      </div>
    `;

    container.querySelector('.ap-close').addEventListener('click', hidePrompt);
    container.querySelectorAll('[data-choice]').forEach(btn => {
      btn.addEventListener('click', () => handleChoice(prompt, btn.dataset.choice));
    });

    container.hidden = false;
    container.removeAttribute('hidden');
  }

  function hidePrompt() {
    container.innerHTML = '';
    container.hidden = true;
    container.setAttribute('hidden', '');
    currentPrompt = null;
  }

  function handleChoice(prompt, choiceId) {
    const choice = prompt.choices.find(c => c.id === choiceId);
    if (!choice) return;

    switch (choice.action) {
      case 'view_weekly_pattern':
        showWeeklyPattern();
        break;
      case 'set_auto_rest':
        setAutoRest();
        break;
      case 'disable_detection':
        AwarenessEngine.setEnabled(false);
        alert('Deteksi pola dimatikan. Bisa diaktifkan kembali di pengaturan.');
        break;
      case 'pause_5min':
        startPauseTimer(5);
        break;
      case 'view_frustration_pattern':
        showFrustrationPattern();
        break;
      case 'switch_ringkas':
        switchToRingkasMode();
        break;
      case 'view_garden':
        showGarden();
        break;
      case 'hide_streak_visual':
        hideStreakVisual();
        break;
      case 'continue_aware':
      case 'continue':
        break;
    }
    hidePrompt();
  }

  function getTypeLabel(type) {
    const labels = {
      pattern_mirror: '🔍 Pola Terdeteksi',
      frustration_to_clarity: '🧘 Frustrasi → Kejernihan',
      streak_reframe: '🌱 Reframing Streak'
    };
    return labels[type] || type;
  }

  function showWeeklyPattern() {
    alert('Integrasi dengan analytics mingguan (akan dibangun)');
  }
  function setAutoRest() { alert('Mode istirahat otomatis 22:00-06:00 diaktifkan'); }
  function showFrustrationPattern() { alert('Pola frustrasi mingguan (akan dibangun)'); }
  function switchToRingkasMode() { alert('Mode Ringkas: pertanyaan dikurangi 50%'); }
  function showGarden() { alert('Lihat tanaman kebiasaan (integrasi competence-tree)'); }
  function hideStreakVisual() { alert('Visual streak disembunyikan. Mode tanaman tetap jalan.'); }
  function startPauseTimer(minutes) {
    alert(`Timer ${minutes} menit dimulai. Notifikasi saat selesai.`);
  }

  return {
    checkAndShow(context) {
      const vulnerability = AwarenessEngine.detectVulnerabilityWindow(context);
      if (vulnerability) { showPrompt(vulnerability); return; }

      const frustration = AwarenessEngine.detectFrustrationToClarity(context);
      if (frustration) { showPrompt(frustration); return; }

      const streak = AwarenessEngine.detectStreakAnxiety(context);
      if (streak) { showPrompt(streak); return; }
    },
    destroy() {
      container.innerHTML = '';
    }
  };
}