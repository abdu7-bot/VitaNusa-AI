import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const HALAQAH_MAX_MEMBERS = 5;
const CHECK_IN_REACTIONS = ['doa', 'manfaat', 'tanya', 'saya_juga'];

let currentHalaqah = null;
let currentCheckIns = {};
let currentUser = null;
let authUnsubscribe = null;
let checkInUnsubscribe = null;
let checkInsUnsubscribe = null;
let container = null;

function buildHalaqahShell(root) {
  root.innerHTML = `
    <div class="halaqah-shell vn-card" data-hq-root>
      <div class="halaqah-tabs" role="tablist">
        <button class="halaqah-tab active" role="tab" data-tab="checkin" aria-selected="true">Check-In Harian</button>
        <button class="halaqah-tab" role="tab" data-tab="weekly" aria-selected="false">Sync Mingguan</button>
        <button class="halaqah-tab" role="tab" data-tab="verify" aria-selected="false">Verifikasi Klaim</button>
        <button class="halaqah-tab" role="tab" data-tab="study" aria-selected="false">Kajian Artikel</button>
        <button class="halaqah-tab" role="tab" data-tab="garden" aria-selected="false">Taman Kolektif</button>
      </div>
      <div class="halaqah-panels">
        <div class="halaqah-panel active" role="tabpanel" data-panel="checkin" aria-labelledby="tab-checkin"></div>
        <div class="halaqah-panel" role="tabpanel" data-panel="weekly" aria-labelledby="tab-weekly" hidden></div>
        <div class="halaqah-panel" role="tabpanel" data-panel="verify" aria-labelledby="tab-verify" hidden></div>
        <div class="halaqah-panel" role="tabpanel" data-panel="study" aria-labelledby="tab-study" hidden></div>
        <div class="halaqah-panel" role="tabpanel" data-panel="garden" aria-labelledby="tab-garden" hidden></div>
      </div>
    </div>
  `;
  return {
    tabs: root.querySelectorAll('.halaqah-tab'),
    panels: root.querySelectorAll('.halaqah-panel')
  };
}

function switchTab(shell, tabName) {
  shell.tabs.forEach(tab => {
    const isActive = tab.dataset.tab === tabName;
    tab.classList.toggle('active', isActive);
    tab.setAttribute('aria-selected', isActive);
  });
  shell.panels.forEach(panel => {
    const isActive = panel.dataset.panel === tabName;
    panel.hidden = !isActive;
    if (isActive) panel.removeAttribute('hidden');
  });
}

function renderCheckInPanel(panel, halaqah) {
  const today = new Date().toISOString().split('T')[0];
  const userCheckIn = currentCheckIns[currentUser?.uid];
  const allCheckIns = currentCheckIns;

  panel.innerHTML = `
    <div class="halaqah-checkin">
      ${!userCheckIn ? `
        <form class="halaqah-checkin-form vn-card" data-hq-checkin-form>
          <h3>Check-In Hari Ini</h3>
          <p class="note">Bagikan satu insight dari ritual VitaPath (maks 280 karakter).</p>
          <textarea data-hq-insight placeholder="Insight hari ini..." maxlength="280" rows="3" required aria-label="Insight harian"></textarea>
          <select data-hq-type required aria-label="Tipe insight">
            <option value="">Pilih tipe...</option>
            <option value="vitacheck">Dari VitaCheck</option>
            <option value="commitment">Komitmen harian</option>
            <option value="learning">Pembelajaran</option>
            <option value="reflection">Refleksi</option>
          </select>
          <button class="btn primary" type="submit">Kirim Check-In</button>
        </form>
      ` : `
        <div class="halaqah-checkin-done vn-card">
          <h3>Check-In Terkirim ✓</h3>
          <p class="halaqah-user-insight">${userCheckIn.insight}</p>
          <p class="note">Tipe: ${userCheckIn.insightType}</p>
        </div>
      `}
      <div class="halaqah-others-checkins">
        <h4>Insight Anggota Lain</h4>
        <div class="halaqah-checkin-list" data-hq-list>
          ${renderCheckInList(allCheckIns, currentUser?.uid)}
        </div>
      </div>
    </div>
  `;

  const form = panel.querySelector('[data-hq-checkin-form]');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const insight = form.querySelector('[data-hq-insight]').value.trim();
      const type = form.querySelector('[data-hq-type]').value;
      if (!insight || !type) return;

      const checkInData = {
        halaqahId: halaqah.id,
        userId: currentUser.uid,
        insight,
        insightType: type,
        reactions: {},
        createdAt: new Date().toISOString()
      };

      await multiplayerSync.queueMutation(
        `halaqahs/${halaqah.id}/checkIns/${today}`,
        currentUser.uid,
        checkInData,
        'create'
      );

      form.innerHTML = '<p class="success">Check-in terkirim! Akan tersinkron saat online.</p>';
      setTimeout(() => location.reload(), 1500);
    });
  }

  attachReactionListeners(panel, halaqah.id, today);
}

function renderCheckInList(allCheckIns, currentUserId) {
  return Object.entries(allCheckIns)
    .filter(([uid]) => uid !== currentUserId)
    .map(([uid, checkIn]) => `
      <article class="halaqah-checkin-card vn-card" data-checkin-user="${uid}">
        <header class="halaqah-checkin-header">
          <span class="halaqah-checkin-type">${checkIn.insightType}</span>
          <span class="halaqah-checkin-name">${checkIn.displayName || 'Anggota'}</span>
        </header>
        <p class="halaqah-checkin-text">${checkIn.insight}</p>
        <div class="halaqah-reactions" data-reactions-user="${uid}">
          ${CHECK_IN_REACTIONS.map(r => `
            <button class="halaqah-reaction-btn ${checkIn.reactions?.[currentUserId] === r ? 'active' : ''}"
                    data-reaction="${r}" data-target-user="${uid}"
                    aria-pressed="${checkIn.reactions?.[currentUserId] === r}">
              <span class="halaqah-reaction-icon">${getReactionIcon(r)}</span>
              <span class="halaqah-reaction-label">${r}</span>
              <span class="halaqah-reaction-count">${Object.values(checkIn.reactions || {}).filter(v => v === r).length}</span>
            </button>
          `).join('')}
        </div>
      </article>
    `).join('') || '<p class="note">Belum ada check-in anggota lain hari ini.</p>';
}

function getReactionIcon(reaction) {
  const icons = { doa: '🤲', manfaat: '💡', tanya: '❓', saya_juga: '🤝' };
  return icons[reaction] || '❤️';
}

function attachReactionListeners(panel, halaqahId, date) {
  panel.querySelectorAll('[data-reaction]').forEach(btn => {
    btn.addEventListener('click', async () => {
      const reaction = btn.dataset.reaction;
      const targetUser = btn.dataset.targetUser;
      // Optimistic update
      const wasActive = btn.classList.contains('active');
      btn.classList.toggle('active');
      btn.setAttribute('aria-pressed', !wasActive);
      const countEl = btn.querySelector('.halaqah-reaction-count');
      countEl.textContent = parseInt(countEl.textContent) + (wasActive ? -1 : 1);

      const revert = () => {
        btn.classList.toggle('active');
        btn.setAttribute('aria-pressed', wasActive);
        countEl.textContent = parseInt(countEl.textContent) + (wasActive ? 1 : -1);
      };

      // Atomic per-user update: write only this user's reaction field-path so the
      // change is race-free (no stale full-map read) and passes isValidCheckInUpdate.
      try {
        const fieldPath = `reactions.${currentUser.uid}`;
        const payload = wasActive
          ? { __deleteFields: [fieldPath] }
          : { [fieldPath]: reaction };
        const id = await multiplayerSync.queueMutation(
          `halaqahs/${halaqahId}/checkIns/${date}`,
          targetUser,
          payload,
          'update'
        );
        // Reconcile: if the queued mutation ultimately fails to sync, revert the UI.
        multiplayerSync.onMutationFailed(id, revert);
      } catch (error) {
        console.warn('Reaction queue failed:', error);
        revert();
      }
    });
  });
}

function renderWeeklyPanel(panel, halaqah) {
  const today = new Date();
  const dayNames = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
  const syncDay = halaqah.settings?.weeklySyncDay || 5;
  const syncTime = halaqah.settings?.weeklySyncTime || '20:00';
  const daysUntil = (syncDay - today.getDay() + 7) % 7;

  panel.innerHTML = `
    <div class="halaqah-weekly vn-card">
      <h3>Sync Mingguan Halaqah</h3>
      <p class="note">Jadwal: ${dayNames[syncDay]} jam ${syncTime} (${daysUntil === 0 ? 'Hari ini' : `${daysUntil} hari lagi`})</p>
      <div class="halaqah-weekly-protocol">
        <h4>Protokol 20 Menit</h4>
        <ol>
          <li><strong>Tazkiyah (2')</strong> — Niat bersama, basmalah, surat pendek</li>
          <li><strong>Tafakkur (5')</strong> — Putar giliran: "Minggu ini..."</li>
          <li><strong>Ta'lim (8')</strong> — Rotasi: Verifikasi Klaim / Kajian Artikel / Showcase Kompetensi</li>
          <li><strong>Tawassul (3')</strong> — Komitmen minggu depan + minta dukungan spesifik</li>
          <li><strong>Taslim (2')</strong> — Hamdalah, salam, tawakkal</li>
        </ol>
      </div>
      <div class="halaqah-weekly-actions">
        <button class="btn primary" type="button" data-hq-start-weekly>Mulai Sync Sekarang</button>
        <button class="btn outline" type="button" data-hq-facilitator>Putar Facilitator</button>
      </div>
      <div class="halaqah-weekly-notes" data-hq-notes hidden>
        <h4>Catatan Sync</h4>
        <textarea placeholder="Tulis hasil diskusi, keputusan, komitmen..." rows="6"></textarea>
        <button class="btn primary" type="button" data-hq-save-notes>Simpan Catatan</button>
      </div>
    </div>
  `;

  panel.querySelector('[data-hq-start-weekly]').addEventListener('click', () => {
    panel.querySelector('[data-hq-notes]').hidden = false;
    panel.querySelector('[data-hq-start-weekly]').hidden = true;
  });

  panel.querySelector('[data-hq-save-notes]').addEventListener('click', async () => {
    const notes = panel.querySelector('textarea').value;
    const sessionData = {
      halaqahId: halaqah.id,
      date: new Date().toISOString().split('T')[0],
      facilitatorId: currentUser.uid,
      notes,
      participants: halaqah.memberIds,
      createdAt: new Date().toISOString()
    };
    await multiplayerSync.queueMutation(
      `halaqahs/${halaqah.id}/studyCircles`,
      `weekly-${Date.now()}`,
      sessionData,
      'create'
    );
    panel.querySelector('[data-hq-notes]').hidden = true;
    panel.querySelector('[data-hq-start-weekly]').hidden = false;
  });
}

function renderVerifyPanel(panel, halaqah) {
  panel.innerHTML = `
    <div class="halaqah-verify vn-card">
      <h3>Claim Verification Jam</h3>
      <p class="note">Kolaboratif fact-check 3 klaim. Konsensus + minoritas dicatat.</p>
      <div class="halaqah-verify-steps" data-hq-verify-steps>
        <div class="halaqah-verify-step active" data-step="claim">
          <h4>Langkah 1: Klaim</h4>
          <textarea data-hq-claim placeholder="Masukkan klaim yang akan diverifikasi..." rows="3" maxlength="500"></textarea>
          <button class="btn primary" type="button" data-hq-next-step>Lanjut: Klasifikasi Individu</button>
        </div>
        <div class="halaqah-verify-step" data-step="classify" hidden>
          <h4>Langkah 2: Klasifikasi Individu</h4>
          <p>Setiap anggota pilih secara independen:</p>
          <div class="halaqah-classify-options">
            <button class="halaqah-classify-btn" data-classify="fact" type="button">
              <strong>Fakta</strong><span>Eduksi umum, aman, tidak berlebihan</span>
            </button>
            <button class="halaqah-classify-btn" data-classify="check" type="button">
              <strong>Perlu Dicek</strong><span>Butuh label resmi, sumber tepercaya, tenaga profesional</span>
            </button>
            <button class="halaqah-classify-btn" data-classify="claim" type="button">
              <strong>Klaim Berlebihan</strong><span>Janji mutlak: pasti sembuh, 100% aman, instan</span>
            </button>
          </div>
          <p class="note">Pilih lalu klik "Selesai Klasifikasi". Hasil anoniman.</p>
          <button class="btn primary" type="button" data-hq-submit-classify disabled>Selesai Klasifikasi</button>
        </div>
        <div class="halaqah-verify-step" data-step="reveal" hidden>
          <h4>Langkah 3: Reveal Anonim</h4>
          <div class="halaqah-verify-distribution" data-hq-distribution></div>
          <button class="btn primary" type="button" data-hq-next-step>Lanjut: Diskusi (Steel-Man)</button>
        </div>
        <div class="halaqah-verify-step" data-step="discuss" hidden>
          <h4>Langkah 4: Diskusi Terstruktur</h4>
          <p><strong>Steel-Man wajib:</strong> "Argumen terkuat untuk sisi berlawanan?"</p>
          <textarea data-hq-steelman placeholder="Tulis argumen steel-man di sini..." rows="4"></textarea>
          <button class="btn primary" type="button" data-hq-next-step>Lanjut: Konsensus</button>
        </div>
        <div class="halaqah-verify-step" data-step="consensus" hidden>
          <h4>Langkah 5: Konsensus</h4>
          <div class="halaqah-consensus-vote">
            <button class="halaqah-vote-btn" data-vote="fact" type="button">Fakta</button>
            <button class="halaqah-vote-btn" data-vote="check" type="button">Perlu Dicek</button>
            <button class="halaqah-vote-btn" data-vote="claim" type="button">Klaim Berlebihan</button>
            <button class="halaqah-vote-btn" data-vote="no_consensus" type="button">Tidak Konsensus</button>
          </div>
          <p class="note">Minoritas akan dicatat otomatis.</p>
          <button class="btn primary" type="button" data-hq-finalize">Finalisasi & Simpan Artifact</button>
        </div>
        <div class="halaqah-verify-step" data-step="artifact" hidden>
          <h4>Artifact Tersimpan ✓</h4>
          <pre class="halaqah-artifact-preview" data-hq-artifact></pre>
        </div>
      </div>
    </div>
  `;

  let currentStep = 'claim';
  let claimText = '';
  let userClassification = null;
  let allClassifications = {};
  let steelMan = '';

  const steps = panel.querySelector('[data-hq-verify-steps]');

  function showStep(step) {
    currentStep = step;
    steps.querySelectorAll('[data-step]').forEach(el => {
      el.hidden = el.dataset.step !== step;
      el.classList.toggle('active', el.dataset.step === step);
    });
  }

  panel.querySelectorAll('[data-hq-next-step]').forEach((btn) => btn.addEventListener('click', () => {
    const order = ['claim', 'classify', 'reveal', 'discuss', 'consensus', 'artifact'];
    const idx = order.indexOf(currentStep);
    if (idx < order.length - 1) showStep(order[idx + 1]);
  }));

  panel.querySelector('[data-hq-claim]').addEventListener('input', (e) => {
    claimText = e.target.value;
  });

  panel.querySelectorAll('[data-classify]').forEach(btn => {
    btn.addEventListener('click', () => {
      panel.querySelectorAll('[data-classify]').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      userClassification = btn.dataset.classify;
      panel.querySelector('[data-hq-submit-classify]').disabled = false;
    });
  });

  panel.querySelector('[data-hq-submit-classify]').addEventListener('click', async () => {
    if (!userClassification) return;
    // Store locally, reveal when all members submitted
    showStep('reveal');
    // Simulate distribution for demo
    renderDistribution(panel);
  });

  panel.querySelector('[data-hq-steelman]').addEventListener('input', (e) => {
    steelMan = e.target.value;
  });

  panel.querySelectorAll('[data-vote]').forEach(btn => {
    btn.addEventListener('click', () => {
      panel.querySelectorAll('[data-vote]').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
    });
  });

  panel.querySelector('[data-hq-finalize]').addEventListener('click', async () => {
    const voteBtn = panel.querySelector('[data-vote].selected');
    const consensus = voteBtn?.dataset.vote || 'no_consensus';
    const artifact = {
      halaqahId: halaqah.id,
      claim: claimText,
      classifications: allClassifications,
      consensus,
      minorityNotes: [steelMan].filter(Boolean),
      evidenceLinks: [],
      participants: halaqah.memberIds,
      createdAt: new Date().toISOString()
    };
    await multiplayerSync.queueMutation(
      `halaqahs/${halaqah.id}/verificationJams`,
      `jam-${Date.now()}`,
      artifact,
      'create'
    );
    showStep('artifact');
    panel.querySelector('[data-hq-artifact]').textContent = JSON.stringify(artifact, null, 2);
  });

  function renderDistribution(panel) {
    // In real app, wait for all members. Here simulate.
    const dist = { fact: 2, check: 1, claim: 1 };
    panel.querySelector('[data-hq-distribution]').innerHTML = `
      <p>Distribusi anonim (${halaqah.memberIds.length} anggota):</p>
      <ul>
        <li>Fakta: ${dist.fact}</li>
        <li>Perlu Dicek: ${dist.check}</li>
        <li>Klaim Berlebihan: ${dist.claim}</li>
      </ul>
    `;
  }
}

function renderStudyPanel(panel, halaqah) {
  panel.innerHTML = `
    <div class="halaqah-study vn-card">
      <h3>Article Study Circle</h3>
      <p class="note">Baca artikel sama → diskusi aplikasi → komitmen bersama.</p>
      <div class="halaqah-study-form">
        <input type="text" data-hq-article-slug placeholder="Slug artikel (contoh: kebiasaan-sehat-7-hari)" maxlength="120">
        <button class="btn primary" type="button" data-hq-start-study">Mulai Kajian</button>
      </div>
      <div class="halaqah-study-session" data-hq-session hidden>
        <h4>Sesi Kajian Aktif</h4>
        <textarea data-hq-commitment placeholder="Komitmen saya dari artikel ini..." rows="3"></textarea>
        <button class="btn primary" type="button" data-hq-save-commitment">Simpan Komitmen Kolektif</button>
      </div>
    </div>
  `;

  panel.querySelector('[data-hq-start-study]').addEventListener('click', () => {
    const slug = panel.querySelector('[data-hq-article-slug]').value.trim();
    if (!slug) return;
    panel.querySelector('[data-hq-session]').hidden = false;
    panel.querySelector('[data-hq-start-study]').hidden = true;
  });

  panel.querySelector('[data-hq-save-commitment]').addEventListener('click', async () => {
    const commitment = panel.querySelector('[data-hq-commitment]').value.trim();
    if (!commitment) return;
    const circleData = {
      halaqahId: halaqah.id,
      articleSlug: panel.querySelector('[data-hq-article-slug]').value,
      participants: { [currentUser.uid]: commitment },
      createdAt: new Date().toISOString()
    };
    await multiplayerSync.queueMutation(
      `halaqahs/${halaqah.id}/studyCircles`,
      `circle-${Date.now()}`,
      circleData,
      'create'
    );
    panel.querySelector('[data-hq-commitment]').value = '';
    panel.querySelector('[data-hq-session]').hidden = true;
    panel.querySelector('[data-hq-start-study]').hidden = false;
  });
}

function renderGardenPanel(panel, halaqah) {
  const garden = halaqah.collectiveGarden || { collective: { stage: 'seed', wateredAt: null } };
  const stages = ['seed', 'sprout', 'growing', 'tree', 'forest'];
  const currentStage = garden.collective?.stage || 'seed';
  const stageIndex = stages.indexOf(currentStage);

  panel.innerHTML = `
    <div class="halaqah-garden vn-card">
      <h3>Taman Kolektif Halaqah</h3>
      <div class="halaqah-garden-visual" data-stage="${currentStage}">
        ${renderGardenVisual(currentStage)}
      </div>
      <p class="halaqah-garden-status">
        ${getGardenStatusText(currentStage, halaqah.memberIds.length)}
      </p>
      <div class="halaqah-garden-members">
        <h4>Anggota</h4>
        <ul>
          ${halaqah.memberIds.map(uid => `
            <li>${uid === currentUser.uid ? 'Anda' : 'Anggota'} ${garden.personal?.[uid]?.wateredToday ? '🌱' : '💧'}</li>
          `).join('')}
        </ul>
      </div>
      <button class="btn primary" type="button" data-hq-water ${garden.personal?.[currentUser.uid]?.wateredToday ? 'disabled' : ''}>Siram Taman (Check-In Harian)</button>
      <p class="note">Taman tumbuh saat semua anggota check-in harian. Tidak ada yang "kalah" — tanaman butuh air bersama.</p>
    </div>
  `;

  panel.querySelector('[data-hq-water]').addEventListener('click', async () => {
    const update = {
      collective: { ...garden.collective, stage: stages[Math.min(stageIndex + 1, stages.length - 1)] },
      personal: { ...garden.personal, [currentUser.uid]: { wateredToday: true, wateredAt: new Date().toISOString() } }
    };
    await multiplayerSync.queueMutation(
      `halaqahs/${halaqah.id}`,
      halaqah.id,
      { collectiveGarden: update },
      'update'
    );
    panel.querySelector('[data-hq-water]').disabled = true;
  });
}

function renderGardenVisual(stage) {
  const visuals = {
    seed: '🌱',
    sprout: '🌱🌱',
    growing: '🌱🌿🌱',
    tree: '🌳',
    forest: '🌳🌳🌳'
  };
  return visuals[stage] || '🌱';
}

function getGardenStatusText(stage, memberCount) {
  const texts = {
    seed: `Benih baru ditanam. ${memberCount} penjaga.`,
    sprout: `Tunas keluar. Butuh air harian dari ${memberCount} penjaga.`,
    growing: `Tumbuh kuat. Konsistensi ${memberCount} penjaga membayar.`,
    tree: `Pohon tegak. Buah kebiasaan dikumpulkan bersama.`,
    forest: `Hutan kecil. Halaqah lain terinspirasi.`
  };
  return texts[stage] || texts.seed;
}

export function initHalaqah({ containerSelector = '#halaqah-container', halaqahId } = {}) {
  container = document.querySelector(containerSelector);
  if (!container) return null;

  const shell = buildHalaqahShell(container);

  authUnsubscribe = subscribeUserAuth((state) => {
    currentUser = state.user;
    if (currentUser && halaqahId) {
      loadHalaqah(halaqahId);
    }
  });

  shell.tabs.forEach(tab => {
    tab.addEventListener('click', () => switchTab(shell, tab.dataset.tab));
  });

  async function loadHalaqah(id) {
    const { getFirestore, doc, getDoc, onSnapshot, collection } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const { getPublicFirebaseApp } = await import('./user-auth.js');
    const app = await getPublicFirebaseApp();
    const db = getFirestore(app);

    const halaqahRef = doc(db, 'halaqahs', id);
    const unsub = onSnapshot(halaqahRef, (snapshot) => {
      if (snapshot.exists()) {
        currentHalaqah = { id: snapshot.id, ...snapshot.data() };
        renderAllPanels();
      }
    });
    checkInUnsubscribe = unsub;

    // Subscribe to today's check-ins subcollection (one doc per user per date).
    const today = new Date().toISOString().split('T')[0];
    const checkInsRef = collection(db, 'halaqahs', id, 'checkIns', today);
    checkInsUnsubscribe = onSnapshot(checkInsRef, (snap) => {
      currentCheckIns = {};
      snap.docs.forEach((d) => {
        const data = d.data();
        currentCheckIns[data.userId] = { id: d.id, ...data };
      });
      renderAllPanels();
    }, (error) => {
      console.warn('Check-ins subscription failed:', error);
    });
  }

  function renderAllPanels() {
    if (!currentHalaqah) return;
    const panels = container.querySelectorAll('.halaqah-panel');
    renderCheckInPanel(panels[0], currentHalaqah);
    renderWeeklyPanel(panels[1], currentHalaqah);
    renderVerifyPanel(panels[2], currentHalaqah);
    renderStudyPanel(panels[3], currentHalaqah);
    renderGardenPanel(panels[4], currentHalaqah);
  }

  return {
    destroy() {
      authUnsubscribe?.();
      checkInUnsubscribe?.();
      checkInsUnsubscribe?.();
    }
  };
}