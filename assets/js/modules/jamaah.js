import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const JAMAAH_CATEGORIES = [
  { id: 'kondisi', name: 'Berdasarkan Kondisi', examples: ['Diabetes Care', 'Hipertensi', 'Asam Urat', 'Ibu Hamil', 'Lansia'] },
  { id: 'usia', name: 'Berdasarkan Usia', examples: ['Remaja Sehat', 'Dewasa Muda', 'Lansia Aktif'] },
  { id: 'peran', name: 'Berdasarkan Peran', examples: ['Ibu Rumah Tangga', 'Ayah Bekerja', 'Mahasiswa', 'Pekerja Shift'] },
  { id: 'minat', name: 'Berdasarkan Minat', examples: ['Literasi Produk', 'Masak Sehat', 'Olahraga Ringan', 'Manajemen Stres'] },
  { id: 'lokasi', name: 'Berdasarkan Lokasi', examples: ['Jakarta', 'Bandung', 'Surabaya', 'Online Global'] }
];

let currentJamaah = null;
let currentUser = null;
let authUnsubscribe = null;
let jamaahUnsubscribe = null;
let container = null;

function buildJamaahShell(root) {
  root.innerHTML = `
    <div class="jamaah-shell vn-card" data-jm-root>
      <div class="jamaah-tabs" role="tablist">
        <button class="jamaah-tab active" role="tab" data-tab="my" aria-selected="true">Jama'ahku</button>
        <button class="jamaah-tab" role="tab" data-tab="discover" aria-selected="false">Temukan Jama'ah</button>
        <button class="jamaah-tab" role="tab" data-tab="create" aria-selected="false">Buat Jama'ah</button>
        <button class="jamaah-tab" role="tab" data-tab="insights" aria-selected="false">Dinding Wawasan</button>
      </div>
      <div class="jamaah-panels">
        <div class="jamaah-panel active" role="tabpanel" data-panel="my"></div>
        <div class="jamaah-panel" role="tabpanel" data-panel="discover" hidden></div>
        <div class="jamaah-panel" role="tabpanel" data-panel="create" hidden></div>
        <div class="jamaah-panel" role="tabpanel" data-panel="insights" hidden></div>
      </div>
    </div>
  `;
  return {
    tabs: root.querySelectorAll('.jamaah-tab'),
    panels: root.querySelectorAll('.jamaah-panel')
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

function renderMyPanel(panel) {
  if (!currentJamaah) {
    panel.innerHTML = `
      <div class="jamaah-empty vn-card">
        <h3>Belum Bergabung Jama'ah</h3>
        <p>Jama'ah = klaster minat 20-50 orang. Challenge bulanan, dinding wawasan anonim.</p>
        <button class="btn primary" type="button" data-jm-go-discover>Temukan Jama'ah</button>
      </div>
    `;
    panel.querySelector('[data-jm-go-discover]').addEventListener('click', () => {
      switchTab(shell, 'discover');
      renderDiscoverPanel(shell.panels[1]);
    });
    return;
  }

  const challenge = currentJamaah.challenge;
  const progress = challenge ? Math.round((challenge.progress?.current || 0) / challenge.targetCount * 100) : 0;

  panel.innerHTML = `
    <div class="jamaah-my vn-card">
      <div class="jamaah-header">
        <h3>${currentJamaah.name}</h3>
        <span class="jamaah-category">${currentJamaah.category}</span>
      </div>
      <p class="jamaah-desc">${currentJamaah.description || 'Tanpa deskripsi'}</p>
      <p class="note">Anggota: ${currentJamaah.memberCount || 0} orang | Halaqah: ${currentJamaah.halaqahIds?.length || 0}</p>

      ${challenge ? `
        <div class="jamaah-challenge vn-card">
          <h4>Challenge Bulan Ini: ${challenge.title}</h4>
          <p>${challenge.goal}</p>
          <div class="jamaah-challenge-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${progress}">
            <div class="jamaah-progress-fill" style="width: ${progress}%"></div>
          </div>
          <p class="jamaah-challenge-stats">${challenge.progress?.current || 0} / ${challenge.targetCount} (${progress}%)</p>
          <div class="jamaah-milestones">
            ${renderMilestones(challenge)}
          </div>
          ${!challenge.participants?.includes(currentUser.uid) ? `
            <button class="btn primary" type="button" data-jm-join-challenge">Ikuti Challenge</button>
          ` : `
            <button class="btn outline" type="button" data-jm-log-progress">Log Progress</button>
          `}
        </div>
      ` : `
        <div class="jamaah-no-challenge">
          <p class="note">Belum ada challenge bulan ini. Admin jama'ah akan mengumumkan.</p>
        </div>
      `}

      <div class="jamaah-actions">
        <button class="btn outline" type="button" data-jm-leave">Keluar Jama'ah</button>
      </div>
    </div>
  `;

  if (challenge && !challenge.participants?.includes(currentUser.uid)) {
    panel.querySelector('[data-jm-join-challenge]').addEventListener('click', async () => {
      await joinChallenge(challenge);
    });
  }

  if (challenge && challenge.participants?.includes(currentUser.uid)) {
    panel.querySelector('[data-jm-log-progress]').addEventListener('click', () => {
      logProgress(challenge);
    });
  }

  panel.querySelector('[data-jm-leave]').addEventListener('click', async () => {
    if (confirm('Keluar dari jama\'ah ini? Data challenge Anda tetap tersimpan.')) {
      await leaveJamaah();
    }
  });
}

function renderMilestones(challenge) {
  const milestones = [
    { count: Math.ceil(challenge.targetCount * 0.25), reward: 'Panduan Cepat (PDF)' },
    { count: Math.ceil(challenge.targetCount * 0.5), reward: 'Video Edukasi' },
    { count: Math.ceil(challenge.targetCount * 0.75), reward: 'Live Q&A Ahli' },
    { count: challenge.targetCount, reward: 'Sertifikat + Badge' }
  ];
  return milestones.map(m => `
    <div class="jamaah-milestone ${(challenge.progress?.current || 0) >= m.count ? 'achieved' : ''}">
      <span>${m.count}</span>
      <span>${m.reward}</span>
    </div>
  `).join('');
}

function renderDiscoverPanel(panel) {
  panel.innerHTML = `
    <div class="jamaah-discover vn-card">
      <h3>Temukan Jama'ah</h3>
      <p class="note">Jama'ah = klaster minat 20-50 orang. Challenge bulanan, wawasan anonim.</p>
      <div class="jamaah-filters">
        <select data-jm-filter-category>
          <option value="">Semua Kategori</option>
          ${JAMAAH_CATEGORIES.map(c => `<option value="${c.id}">${c.name}</option>`).join('')}
        </select>
        <input type="text" data-jm-search placeholder="Cari nama jama'ah...">
      </div>
      <div class="jamaah-list" data-jm-list>
        <p class="note">Memuat...</p>
      </div>
    </div>
  `;

  loadJamaahList(panel);
  panel.querySelector('[data-jm-filter-category]').addEventListener('change', () => loadJamaahList(panel));
  panel.querySelector('[data-jm-search]').addEventListener('input', debounce(() => loadJamaahList(panel), 300));
}

function renderCreatePanel(panel) {
  panel.innerHTML = `
    <div class="jamaah-create vn-card">
      <h3>Buat Jama'ah Baru</h3>
      <p class="note">Anda jadi founder. Bisa mengundang halaqah lain bergabung. Max 50 orang.</p>
      <form class="jamaah-create-form" data-jm-create-form>
        <div class="form-group">
          <label>Nama Jama'ah</label>
          <input type="text" data-jm-name maxlength="50" placeholder="Contoh: Diabetes Care Indonesia" required>
        </div>
        <div class="form-group">
          <label>Kategori</label>
          <select data-jm-category required>
            ${JAMAAH_CATEGORIES.map(c => `<option value="${c.id}">${c.name}</option>`).join('')}
          </select>
        </div>
        <div class="form-group">
          <label>Deskripsi</label>
          <textarea data-jm-desc maxlength="300" rows="3" placeholder="Tujuan, siapa yang cocok, apa yang dilakukan bersama..."></textarea>
        </div>
        <div class="form-group">
          <label>Publik?</label>
          <label class="checkbox"><input type="checkbox" data-jm-public> Ya, bisa ditemukan orang lain (opt-in)</label>
        </div>
        <div class="form-group">
          <label>Butuh Undangan?</label>
          <label class="checkbox"><input type="checkbox" data-jm-invite> Ya, hanya lewat undangan</label>
        </div>
        <button class="btn primary" type="submit">Buat Jama'ah</button>
      </form>
    </div>
  `;

  panel.querySelector('[data-jm-create-form]').addEventListener('submit', async (e) => {
    e.preventDefault();
    await createJamaah(panel);
  });
}

function renderInsightsPanel(panel) {
  panel.innerHTML = `
    <div class="jamaah-insights vn-card">
      <h3>Dinding Wawasan (Ummah Layer)</h3>
      <p class="note">Wawasan anonim dari seluruh jama'ah. Diacak, tidak ada nama, tidak ada ranking.</p>
      <div class="jamaah-insights-filters">
        <select data-jm-insight-tag>
          <option value="">Semua Tag</option>
          <option value="label">Label Nutrisi</option>
          <option value="klaim">Verifikasi Klaim</option>
          <option value="kebiasaan">Kebiasaan Sehat</option>
          <option value="refleksi">Refleksi</option>
        </select>
      </div>
      <div class="jamaah-insights-wall" data-jm-wall>
        <p class="note">Memuat...</p>
      </div>
    </div>
  `;

  loadInsights(panel);
  panel.querySelector('[data-jm-insight-tag]').addEventListener('change', () => loadInsights(panel));
}

async function loadJamaahList(panel) {
  const list = panel.querySelector('[data-jm-list]');
  const category = panel.querySelector('[data-jm-filter-category]').value;
  const search = panel.querySelector('[data-jm-search]').value.toLowerCase();

  try {
    const { getFirestore, collection, query, where, getDocs, orderBy, limit } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
    const { firebaseConfig } = await import('../../../admin/firebase-config.js');
    const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
    const db = getFirestore(app);

    let q = query(collection(db, 'jamaahs'), where('settings.isPublic', '==', true), orderBy('memberCount', 'desc'), limit(20));
    if (category) q = query(q, where('category', '==', category));

    const snapshot = await getDocs(q);
    let jamaahs = snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));

    if (search) {
      jamaahs = jamaahs.filter(j => j.name.toLowerCase().includes(search) || (j.description||'').toLowerCase().includes(search));
    }

    list.innerHTML = jamaahs.map(j => `
      <article class="jamaah-card vn-card">
        <h4>${j.name}</h4>
        <span class="jamaah-category">${j.category}</span>
        <p>${j.description || 'Tanpa deskripsi'}</p>
        <div class="jamaah-stats">
          <span>👥 ${j.memberCount || 0} anggota</span>
          <span>🕌 ${j.halaqahIds?.length || 0} halaqah</span>
        </div>
        <button class="btn outline" type="button" data-jm-join="${j.id}">Gabung</button>
      </article>
    `).join('') || '<p class="note">Tidak ada jama\'ah cocok.</p>';

    list.querySelectorAll('[data-jm-join]').forEach(btn => {
      btn.addEventListener('click', async () => {
        await joinJamaah(btn.dataset.jmJoin);
      });
    });
  } catch (error) {
    list.innerHTML = '<p class="error">Gagal memuat.</p>';
  }
}

async function loadInsights(panel) {
  const wall = panel.querySelector('[data-jm-wall]');
  const tag = panel.querySelector('[data-jm-insight-tag]').value;

  try {
    const { getFirestore, collection, query, where, getDocs, orderBy, limit } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
    const { firebaseConfig } = await import('../../../admin/firebase-config.js');
    const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
    const db = getFirestore(app);

    let q = query(collection(db, 'insights'), orderBy('timestamp', 'desc'), limit(30));
    if (tag) q = query(q, where('tags', 'array-contains', tag));

    const snapshot = await getDocs(q);
    wall.innerHTML = snapshot.docs.map(doc => {
      const insight = doc.data();
      return `
        <article class="jamaah-insight-card vn-card">
          <p class="jamaah-insight-text">${insight.content}</p>
          <div class="jamaah-insight-meta">
            <span class="jamaah-insight-type">${insight.type}</span>
            <span class="jamaah-insight-count">${insight.halaqahCount} halaqah</span>
            <span class="jamaah-insight-tags">${insight.tags.map(t => `#${t}`).join(' ')}</span>
          </div>
        </article>
      `}).join('') || '<p class="note">Belum ada wawasan.</p>';
  } catch (error) {
    wall.innerHTML = '<p class="error">Gagal memuat.</p>';
  }
}

async function leaveJamaah() {
  await multiplayerSync.queueMutation(`jamaahs/${currentJamaah.id}/members`, currentUser.uid, {}, 'delete');
  currentJamaah = null;
  renderMyPanel(container.querySelector('[data-panel="my"]'));
}

async function createJamaah(panel) {
  const name = panel.querySelector('[data-jm-name]').value.trim();
  const category = panel.querySelector('[data-jm-category]').value;
  const description = panel.querySelector('[data-jm-desc]').value.trim();
  const isPublic = panel.querySelector('[data-jm-public]').checked;
  const requireInvite = panel.querySelector('[data-jm-invite]').checked;

  if (!name || !category) return alert('Nama & kategori wajib diisi');

  const jamaahData = {
    name,
    category,
    description,
    creatorId: currentUser.uid,
    memberIds: [currentUser.uid],
    halaqahIds: [],
    memberCount: 1,
    createdAt: new Date().toISOString(),
    settings: { isPublic, requireInvite, moderatorIds: [currentUser.uid] }
  };

  await multiplayerSync.queueMutation('jamaahs', null, jamaahData, 'create');
  alert('Jama\'ah dibuat! Anda jadi founder.');
  switchTab(shell, 'my');
  loadMyJamaah();
}

async function joinJamaah(jamaahId) {
  const memberData = {
    userId: currentUser.uid,
    displayName: currentUser.displayName || 'Anggota',
    role: 'member',
    joinedAt: new Date().toISOString(),
    preferences: {}
  };
  await multiplayerSync.queueMutation(`jamaahs/${jamaahId}/members`, currentUser.uid, memberData, 'create');
  alert('Bergabung! Jama\'ah akan muncul di tab "Jama\'ahku".');
  loadMyJamaah();
}

async function joinChallenge(challenge) {
  await multiplayerSync.queueMutation(`jamaahs/${currentJamaah.id}/challenges`, challenge.id, { participants: [currentUser.uid] }, 'update');
  challenge.participants = [...(challenge.participants || []), currentUser.uid];
  renderMyPanel(container.querySelector('[data-panel="my"]'));
}

async function logProgress(challenge) {
  const amount = prompt(`Berapa progress yang mau dicatat? (Target: ${challenge.targetCount}, Saat ini: ${challenge.progress?.current || 0})`);
  const num = parseInt(amount);
  if (isNaN(num) || num <= 0) return;
  const newCurrent = (challenge.progress?.current || 0) + num;
  await multiplayerSync.queueMutation(`jamaahs/${currentJamaah.id}/challenges`, challenge.id, { progress: { current: newCurrent } }, 'update');
  renderMyPanel(container.querySelector('[data-panel="my"]'));
}

async function loadMyJamaah() {
  try {
    const { getFirestore, collection, query, where, getDocs, onSnapshot } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
    const { firebaseConfig } = await import('../../../admin/firebase-config.js');
    const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
    const db = getFirestore(app);

    const jamaahsRef = collection(db, 'jamaahs');
    const q = query(jamaahsRef, where('memberIds', 'array-contains', currentUser.uid));
    const snapshot = await getDocs(q);

    if (!snapshot.empty) {
      currentJamaah = { id: snapshot.docs[0].id, ...snapshot.docs[0].data() };
      const docRef = snapshot.docs[0].ref;
      jamaahUnsubscribe = onSnapshot(docRef, (snap) => {
        if (snap.exists()) {
          currentJamaah = { id: snap.id, ...snap.data() };
          renderMyPanel(container.querySelector('[data-panel="my"]'));
        }
      });
    }
    renderMyPanel(container.querySelector('[data-panel="my"]'));
  } catch (error) {
    console.warn('Load jamaah failed:', error);
    renderMyPanel(container.querySelector('[data-panel="my"]'));
  }
}

function debounce(fn, ms) {
  let timeout;
  return (...args) => {
    clearTimeout(timeout);
    timeout = setTimeout(() => fn(...args), ms);
  };
}

let shell = null;

export function initJamaah({ containerSelector = '#jamaah-container' } = {}) {
  container = document.querySelector(containerSelector);
  if (!container) return null;

  shell = buildJamaahShell(container);

  authUnsubscribe = subscribeUserAuth((state) => {
    currentUser = state.user;
    if (currentUser) {
      loadMyJamaah();
    }
  });

  shell.tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      switchTab(shell, tab.dataset.tab);
      if (tab.dataset.tab === 'discover') renderDiscoverPanel(shell.panels[1]);
      if (tab.dataset.tab === 'create') renderCreatePanel(shell.panels[2]);
      if (tab.dataset.tab === 'insights') renderInsightsPanel(shell.panels[3]);
    });
  });

  return {
    destroy() {
      authUnsubscribe?.();
      jamaahUnsubscribe?.();
    }
  };
}