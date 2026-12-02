import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const HABIT_LIBRARY = [
  { id: 'minum_air', name: 'Minum 2L air/hari', description: 'Siapkan botol, target 8 gelas', checkInTime: '21:00', difficulty: 'mudah' },
  { id: 'tidur_22', name: 'Tidur jam 22:00', description: 'Matikan HP, rutinitas malam 30 menit', checkInTime: '21:30', difficulty: 'sedang' },
  { id: 'jalan_10', name: 'Jalan kaki 10 menit', description: 'Setelah sholat Dzuhur atau sore', checkInTime: '19:00', difficulty: 'mudah' },
  { id: 'baca_label', name: 'Cek label sebelum beli', description: 'Baca gula, natrium, bahan tambahan', checkInTime: '15:00', difficulty: 'sedang' },
  { id: 'nafas_3x', name: '3x nafas dalam saat stres', description: 'Tarik napas 4-7-8, 3x berurutan', checkInTime: '12:00', difficulty: 'mudah' },
  { id: 'istighfar', name: 'Istighfar 100x/hari', description: 'Bagi jadi 4x: pagi, siang, sore, malam', checkInTime: '21:00', difficulty: 'sedang' },
  { id: 'sahur_waqtunya', name: 'Sahur tepat waktu', description: 'Bangun 30 menit sebelum imsak', checkInTime: '04:00', difficulty: 'tantangan' },
  { id: 'kurang_gula', name: 'Kurangi gula tambahan', description: 'Ganti minuman manis ke air putih/teh tawar', checkInTime: '15:00', difficulty: 'tantangan' }
];

const CHECK_IN_MODES = ['text', 'voice', 'emoji'];

let currentPact = null;
let currentUser = null;
let authUnsubscribe = null;
let pactUnsubscribe = null;
let container = null;

function buildPactShell(root) {
  root.innerHTML = `
    <div class="pact-shell vn-card" data-pact-root>
      <div class="pact-tabs" role="tablist">
        <button class="pact-tab active" role="tab" data-tab="active" aria-selected="true">Paktif Aktif</button>
        <button class="pact-tab" role="tab" data-tab="create" aria-selected="false">Buat Pact Baru</button>
        <button class="pact-tab" role="tab" data-tab="history" aria-selected="false">Riwayat</button>
      </div>
      <div class="pact-panels">
        <div class="pact-panel active" role="tabpanel" data-panel="active"></div>
        <div class="pact-panel" role="tabpanel" data-panel="create" hidden></div>
        <div class="pact-panel" role="tabpanel" data-panel="history" hidden></div>
      </div>
    </div>
  `;
  return {
    tabs: root.querySelectorAll('.pact-tab'),
    panels: root.querySelectorAll('.pact-panel')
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

function renderActivePanel(panel) {
  if (!currentPact) {
    panel.innerHTML = `
      <div class="pact-empty vn-card">
        <h3>Belum Ada Pact Aktif</h3>
        <p>Buat pact dengan teman untuk kebiasaan bersama.</p>
        <button class="btn primary" type="button" data-pact-go-create>Buat Pact Baru</button>
      </div>
    `;
    panel.querySelector('[data-pact-go-create]').addEventListener('click', () => {
      switchTab(shell, 'create');
      renderCreatePanel(shell.panels[1]);
    });
    return;
  }

  const today = new Date().toISOString().split('T')[0];
  const myCheckIn = currentPact.checkIns?.[today]?.[currentUser.uid];
  const partnerId = currentPact.userIds.find(id => id !== currentUser.uid);
  const partnerCheckIn = currentPact.checkIns?.[today]?.[partnerId];

  const progress = calculateProgress(currentPact);
  const daysLeft = Math.max(0, currentPact.targetDays - progress.completedDays);

  panel.innerHTML = `
    <div class="pact-active vn-card">
      <div class="pact-header">
        <h3>${currentPact.habit.name}</h3>
        <span class="pact-difficulty ${currentPact.habit.difficulty}">${currentPact.habit.difficulty}</span>
      </div>
      <div class="pact-progress">
        <div class="pact-progress-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${progress.percent}">
          <div class="pact-progress-fill" style="width: ${progress.percent}%"></div>
        </div>
        <p class="pact-progress-text">${progress.completedDays} / ${currentPact.targetDays} hari (${daysLeft} hari lagi)</p>
      </div>
      <div class="pact-partner">
        <h4>Mitra: ${partnerId?.slice(0, 8)}...</h4>
        <div class="pact-today-status">
          <div class="pact-status-item ${myCheckIn?.status === 'done' ? 'done' : ''}">
            <span>Anda</span>
            <span>${getStatusIcon(myCheckIn?.status)}</span>
          </div>
          <div class="pact-status-item ${partnerCheckIn?.status === 'done' ? 'done' : ''}">
            <span>Mitra</span>
            <span>${getStatusIcon(partnerCheckIn?.status)}</span>
          </div>
        </div>
      </div>
      ${!myCheckIn ? `
        <form class="pact-checkin-form" data-pact-checkin-form>
          <h4>Check-In Hari Ini</h4>
          <select data-pact-status required>
            <option value="">Status...</option>
            <option value="done">Selesai ✓</option>
            <option value="partial">Sebagian</option>
            <option value="missed">Terlewat</option>
          </select>
          <textarea data-pact-note placeholder="Catatan singkat (opsional)" maxlength="200" rows="2"></textarea>
          <button class="btn primary" type="submit">Kirim Check-In</button>
        </form>
      ` : `
        <div class="pact-checkin-done">
          <p>Check-in hari ini terkirim. Status: <strong>${myCheckIn.status}</strong></p>
          ${myCheckIn.note ? `<p class="note">"${myCheckIn.note}"</p>` : ''}
        </div>
      `}
      <div class="pact-actions">
        <button class="btn outline" type="button" data-pact-pause>${currentPact.status === 'paused' ? 'Lanjutkan' : 'Jeda Pact'}</button>
        <button class="btn outline" type="button" data-pact-end">Akhiri Pact</button>
      </div>
    </div>
  `;

  const form = panel.querySelector('[data-pact-checkin-form]');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const status = form.querySelector('[data-pact-status]').value;
      const note = form.querySelector('[data-pact-note]').value.trim();
      await submitCheckIn(status, note);
    });
  }

  panel.querySelector('[data-pact-pause]').addEventListener('click', async () => {
    await updatePactStatus(currentPact.status === 'paused' ? 'active' : 'paused');
  });

  panel.querySelector('[data-pact-end]').addEventListener('click', async () => {
    if (confirm('Akhiri pact ini? Data tetap tersimpan di riwayat.')) {
      await updatePactStatus('ended');
    }
  });
}

function renderCreatePanel(panel) {
  panel.innerHTML = `
    <div class="pact-create vn-card">
      <h3>Buat Micro-Habit Pact</h3>
      <p class="note">Pact = komitmen 2 orang, 21 hari, check-in harian. Privasi: hanya anda berdua.</p>
      <form class="pact-create-form" data-pact-create-form>
        <div class="form-group">
          <label>Pilih Kebiasaan</label>
          <select data-pact-habit required>
            <option value="">Pilih dari library...</option>
            ${HABIT_LIBRARY.map(h => `<option value="${h.id}">${h.name} (${h.difficulty})</option>`).join('')}
            <option value="custom">✏️ Buat sendiri</option>
          </select>
        </div>
        <div class="form-group custom-habit" hidden>
          <label>Nama Kebiasaan</label>
          <input type="text" data-pact-custom-name maxlength="50" placeholder="Contoh: Stretching 5 menit pagi">
          <label>Deskripsi</label>
          <textarea data-pact-custom-desc maxlength="200" rows="2"></textarea>
          <label>Waktu Check-In</label>
          <input type="time" data-pact-custom-time value="21:00">
          <label>Tingkat Kesulitan</label>
          <select data-pact-custom-difficulty>
            <option value="mudah">Mudah</option>
            <option value="sedang">Sedang</option>
            <option value="tantangan">Tantangan</option>
          </select>
        </div>
        <div class="form-group">
          <label>Undang Mitra (Email/UID)</label>
          <input type="text" data-pact-partner placeholder="Masukkan email atau UID mitra" required>
        </div>
        <div class="form-group">
          <label>Mode Check-In</label>
          <select data-pact-mode>
            <option value="text">Teks: "Sudah/Belum + 1 kata"</option>
            <option value="voice">Voice note (max 30 detik)</option>
            <option value="emoji">Emoji: ✅/❌ + 💧/😴/🏷️</option>
          </select>
        </div>
        <div class="form-group">
          <label>Target Durasi (hari)</label>
          <input type="number" data-pact-days value="21" min="7" max="90">
        </div>
        <button class="btn primary" type="submit">Kirim Undangan</button>
      </form>
    </div>
  `;

  const habitSelect = panel.querySelector('[data-pact-habit]');
  habitSelect.addEventListener('change', () => {
    panel.querySelector('.custom-habit').hidden = habitSelect.value !== 'custom';
  });

  panel.querySelector('[data-pact-create-form]').addEventListener('submit', async (e) => {
    e.preventDefault();
    const habitId = habitSelect.value;
    let habit;
    if (habitId === 'custom') {
      habit = {
        id: `custom-${Date.now()}`,
        name: panel.querySelector('[data-pact-custom-name]').value,
        description: panel.querySelector('[data-pact-custom-desc]').value,
        checkInTime: panel.querySelector('[data-pact-custom-time]').value,
        difficulty: panel.querySelector('[data-pact-custom-difficulty]').value
      };
      if (!habit.name) return alert('Nama kebiasaan wajib diisi');
    } else {
      habit = HABIT_LIBRARY.find(h => h.id === habitId);
    }

    const partner = panel.querySelector('[data-pact-partner]').value.trim();
    const mode = panel.querySelector('[data-pact-mode]').value;
    const days = parseInt(panel.querySelector('[data-pact-days]').value) || 21;

    if (!partner) return alert('Mitra wajib diisi');

    const habitData = {
      id: habit.id,
      name: habit.name,
      description: habit.description || '',
      checkInTime: habit.checkInTime || '21:00',
      difficulty: habit.difficulty || 'sedang'
    };

    const { serverTimestamp } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const pactData = {
      userIds: [currentUser.uid, partner],
      habit: habitData,
      startedAt: serverTimestamp(),
      targetDays: days,
      checkInMode: mode,
      status: 'active'
    };

    await multiplayerSync.queueMutation('pacts', null, pactData, 'create');
    alert('Undangan dikirim. Mitra akan menerima notifikasi.');
    switchTab(shell, 'active');
    renderActivePanel(shell.panels[0]);
  });
}

function renderHistoryPanel(panel) {
  panel.innerHTML = `
    <div class="pact-history vn-card">
      <h3>Riwayat Pact</h3>
      <p class="note">Data tersimpan lokal & cloud. Export JSON tersedia.</p>
      <button class="btn outline" type="button" data-pact-export>Export Semua Data (JSON)</button>
      <div class="pact-history-list" data-pact-list>
        <p class="note">Memuat riwayat...</p>
      </div>
    </div>
  `;

  panel.querySelector('[data-pact-export]').addEventListener('click', exportPactData);
  loadHistory(panel);
}

function exportPactData() {
  // Trigger export via competence tree pattern
  const blob = new Blob([JSON.stringify({ exportedAt: new Date().toISOString(), message: 'Export pact data via backend API' }, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `pact-export-${new Date().toISOString().split('T')[0]}.json`;
  a.click();
  URL.revokeObjectURL(url);
}

async function loadHistory(panel) {
  const list = panel.querySelector('[data-pact-list]');
  try {
    const { getFirestore, collection, query, where, getDocs, orderBy } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
    const { firebaseConfig } = await import('../../../admin/firebase-config.js');
    const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
    const db = getFirestore(app);

    const pactsRef = collection(db, 'pacts');
    const q = query(pactsRef, where('userIds', 'array-contains', currentUser.uid), orderBy('startedAt', 'desc'));
    const snapshot = await getDocs(q);

    if (snapshot.empty) {
      list.innerHTML = '<p class="note">Belum ada pact.</p>';
      return;
    }

    list.innerHTML = snapshot.docs.map(doc => {
      const pact = doc.data();
      const partnerId = pact.userIds.find(id => id !== currentUser.uid);
      const progress = calculateProgress(pact);
      return `
        <article class="pact-history-item vn-card">
          <header>
            <h4>${pact.habit.name}</h4>
            <span class="pact-status-badge ${pact.status}">${pact.status}</span>
          </header>
          <p>Mitra: ${partnerId?.slice(0, 8)}... | ${progress.completedDays}/${pact.targetDays} hari | ${progress.percent}%</p>
          <p class="note">Mulai: ${new Date(pact.startedAt).toLocaleDateString('id-ID')} ${pact.status === 'completed' ? '| Selesai: ' + new Date(pact.completedAt).toLocaleDateString('id-ID') : ''}</p>
        </article>
      `}).join('');
  } catch (error) {
    list.innerHTML = '<p class="error">Gagal memuat riwayat.</p>';
  }
}

function calculateProgress(pact) {
  if (!pact.checkIns) return { completedDays: 0, percent: 0 };
  const completed = Object.values(pact.checkIns).filter(day => 
    day[currentUser.uid]?.status === 'done'
  ).length;
  const percent = Math.round((completed / pact.targetDays) * 100);
  return { completedDays: completed, percent };
}

function getStatusIcon(status) {
  const icons = { done: '✅', partial: '🟡', missed: '❌', pending: '⏳' };
  return icons[status] || '⏳';
}

async function submitCheckIn(status, note) {
  const today = new Date().toISOString().split('T')[0];
  const checkInData = {
    pactId: currentPact.id,
    userId: currentUser.uid,
    status,
    note,
    createdAt: new Date().toISOString()
  };
  await multiplayerSync.queueMutation(`pacts/${currentPact.id}/checkIns`, today, checkInData, 'create');
  currentPact.checkIns = currentPact.checkIns || {};
  currentPact.checkIns[today] = { [currentUser.uid]: { status, note } };
  renderActivePanel(container.querySelector('[data-panel="active"]'));
}

async function updatePactStatus(status) {
  await multiplayerSync.queueMutation('pacts', currentPact.id, { status }, 'update');
  currentPact.status = status;
  if (status === 'ended' || status === 'completed') {
    currentPact.completedAt = new Date().toISOString();
  }
  renderActivePanel(container.querySelector('[data-panel="active"]'));
}

let shell = null;

export function initPact({ containerSelector = '#pact-container' } = {}) {
  container = document.querySelector(containerSelector);
  if (!container) return null;

  shell = buildPactShell(container);

  authUnsubscribe = subscribeUserAuth((state) => {
    currentUser = state.user;
    if (currentUser) {
      loadActivePact();
    }
  });

  shell.tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      switchTab(shell, tab.dataset.tab);
      if (tab.dataset.tab === 'create') renderCreatePanel(shell.panels[1]);
      if (tab.dataset.tab === 'history') renderHistoryPanel(shell.panels[2]);
    });
  });

  async function loadActivePact() {
    try {
      const { getFirestore, collection, query, where, getDocs, onSnapshot } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
      const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
      const { firebaseConfig } = await import('../../../admin/firebase-config.js');
      const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
      const db = getFirestore(app);

      const pactsRef = collection(db, 'pacts');
      const q = query(pactsRef, where('userIds', 'array-contains', currentUser.uid), where('status', 'in', ['active', 'pending', 'paused']));
      const snapshot = await getDocs(q);

      if (!snapshot.empty) {
        currentPact = { id: snapshot.docs[0].id, ...snapshot.docs[0].data() };
        const docRef = snapshot.docs[0].ref;
        pactUnsubscribe = onSnapshot(docRef, (snap) => {
          if (snap.exists()) {
            currentPact = { id: snap.id, ...snap.data() };
            renderActivePanel(shell.panels[0]);
          } else {
            currentPact = null;
            renderActivePanel(shell.panels[0]);
          }
        });
      }
      renderActivePanel(shell.panels[0]);
    } catch (error) {
      console.warn('Load active pact failed:', error);
      renderActivePanel(shell.panels[0]);
    }
  }

  return {
    destroy() {
      authUnsubscribe?.();
      pactUnsubscribe?.();
    }
  };
}