import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const MENTORSHIP_WEEKS = [
  { week: 1, title: 'Orientasi & Pohon Kompetensi', focus: 'Walkthrough pohon kompetensi, identifikasi target node' },
  { week: 2, title: 'Dasar Tabayyun', focus: 'Mentor model verifikasi klaim, mentee praktik dengan bimbingan' },
  { week: 3, title: 'Verifikasi Klaim Kolaboratif', focus: 'Co-verify 3 klaim bersama, bandingkan metodologi' },
  { week: 4, title: 'Perbandingan Produk', focus: 'Co-compare 2 produk, dokumentasikan evidence' },
  { week: 5, title: 'Refleksi Ayat Kontekstual', focus: 'Co-reflect 2 ayat, sintesa makna praktis' },
  { week: 6, title: 'Mentor Mentee Showcase', focus: 'Mentee demo 2 node mastery, mentor feedback' },
  { week: 7, title: 'Reciprocity: Mentee Mengajar', focus: 'Mentee ajarkan 1 skill ke mentor (balik peran)' },
  { week: 8, title: 'Graduation & Surat Amanah', focus: 'Penutupan, surat amanah, mentee siap jadi mentor' }
];

const NODE_DOMAINS = ['health_literacy', 'product_literacy', 'islamic_reflection'];

let currentMentorship = null;
let currentRole = null;
let currentUser = null;
let authUnsubscribe = null;
let mentorshipUnsubscribe = null;
let container = null;

function buildMentorshipShell(root) {
  root.innerHTML = `
    <div class="mentorship-shell vn-card" data-ms-root>
      <div class="mentorship-tabs" role="tablist">
        <button class="mentorship-tab active" role="tab" data-tab="active" aria-selected="true">Mentorship Aktif</button>
        <button class="mentorship-tab" role="tab" data-tab="find" aria-selected="false">Cari Mentor/Mentee</button>
        <button class="mentorship-tab" role="tab" data-tab="graduates" aria-selected="false">Alumni</button>
      </div>
      <div class="mentorship-panels">
        <div class="mentorship-panel active" role="tabpanel" data-panel="active"></div>
        <div class="mentorship-panel" role="tabpanel" data-panel="find" hidden></div>
        <div class="mentorship-panel" role="tabpanel" data-panel="graduates" hidden></div>
      </div>
    </div>
  `;
  return {
    tabs: root.querySelectorAll('.mentorship-tab'),
    panels: root.querySelectorAll('.mentorship-panel')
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
  if (!currentMentorship) {
    panel.innerHTML = `
      <div class="mentorship-empty vn-card">
        <h3>Belum Ada Mentorship Aktif</h3>
        <p>Mulai perjalanan 8 minggu sebagai mentor atau mentee.</p>
        <button class="btn primary" type="button" data-ms-go-find>Cari Pasangan</button>
      </div>
    `;
    panel.querySelector('[data-ms-go-find]').addEventListener('click', () => {
      switchTab(shell, 'find');
      renderFindPanel(shell.panels[1]);
    });
    return;
  }

  const isMentor = currentRole === 'mentor';
  const currentWeek = currentMentorship.currentWeek || 1;
  const weekData = MENTORSHIP_WEEKS[currentWeek - 1];
  const progress = Math.round((currentWeek / 8) * 100);

  panel.innerHTML = `
    <div class="mentorship-active vn-card">
      <div class="mentorship-header">
        <h3>${isMentor ? 'Membimbing' : 'Dibimbing'} — Minggu ${currentWeek}/8</h3>
        <div class="mentorship-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${progress}">
          <div class="mentorship-progress-fill" style="width: ${progress}%"></div>
        </div>
      </div>
      <div class="mentorship-week" data-week="${currentWeek}">
        <h4>${weekData.title}</h4>
        <p class="mentorship-focus">${weekData.focus}</p>
        <div class="mentorship-session">
          <h5>Sesi Minggu Ini</h5>
          <textarea data-ms-notes placeholder="Catatan sesi: diskusi, insight, action items..." rows="4"></textarea>
          <div class="mentorship-artifacts">
            <h6>Artifact (Verifikasi/Perbandingan/Refleksi)</h6>
            <input type="url" data-ms-artifact-url placeholder="Link artifact (opsional)">
            <button class="btn outline" type="button" data-ms-add-artifact>Tambah Artifact</button>
            <ul class="mentorship-artifact-list" data-ms-artifacts></ul>
          </div>
          <div class="mentorship-session-actions">
            ${currentWeek < 8 ? `
              <button class="btn primary" type="button" data-ms-complete-week">Selesaikan Minggu ${currentWeek}</button>
            ` : `
              <button class="btn primary" type="button" data-ms-graduate">Graduation</button>
            `}
            <button class="btn outline" type="button" data-ms-end-early">Akhiri Lebih Awal</button>
          </div>
        </div>
      </div>
      <div class="mentorship-schedule">
        <h5>Jadwal Sesi</h5>
        <input type="datetime-local" data-ms-next-session>
        <button class="btn outline" type="button" data-ms-set-schedule">Set Jadwal</button>
      </div>
    </div>
  `;

  loadArtifacts(panel);
  attachListeners(panel);
}

function renderFindPanel(panel) {
  panel.innerHTML = `
    <div class="mentorship-find vn-card">
      <h3>Cari Mentor / Mentee</h3>
      <p class="note">Matching berbasis: node kompetensi target, jadwal, minat. Max 2 mentee per mentor.</p>
      <div class="mentorship-find-options">
        <button class="mentorship-role-btn ${currentUser?.mentorEligible ? '' : 'disabled'}" type="button" data-role="mentor" ${!currentUser?.mentorEligible ? 'disabled' : ''}>
          <strong>Menjadi Mentor</strong>
          <span>Saya punya ≥5 node mastered, siap bimbing</span>
        </button>
        <button class="mentorship-role-btn" type="button" data-role="apprentice">
          <strong>Menjadi Mentee</strong>
          <span>Saya ingin dibimbing mastering node tertentu</span>
        </button>
      </div>
      <div class="mentorship-preferences" hidden>
        <h4>Preferensi Matching</h4>
        <div class="form-group">
          <label>Node Target (pilih 1-3)</label>
          <div class="node-checkboxes" data-ms-nodes></div>
        </div>
        <div class="form-group">
          <label>Waktu Preferensi</label>
          <select data-ms-time>
            <option value="pagi">Pagi (06-10)</option>
            <option value="siang">Siang (10-15)</option>
            <option value="sore">Sore (15-19)</option>
            <option value="malam">Malam (19-22)</option>
          </select>
        </div>
        <div class="form-group">
          <label>Frekuensi</label>
          <select data-ms-freq>
            <option value="mingguan">Mingguan (30 menit)</option>
            <option value="2minggu">2 Mingguan (45 menit)</option>
          </select>
        </div>
        <button class="btn primary" type="button" data-ms-submit-prefs>Kirim Permintaan Matching</button>
      </div>
      <div class="mentorship-pending" hidden>
        <h4>Permintaan Tertunggu</h4>
        <p class="note">Matching dilakukan otomatis. Notifikasi datang lewat email/app.</p>
      </div>
    </div>
  `;

  panel.querySelectorAll('[data-role]').forEach(btn => {
    btn.addEventListener('click', () => {
      currentRole = btn.dataset.role;
      panel.querySelectorAll('[data-role]').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      panel.querySelector('.mentorship-preferences').hidden = false;
      renderNodeCheckboxes(panel);
    });
  });

  panel.querySelector('[data-ms-submit-prefs]').addEventListener('click', async () => {
    await submitMatchingRequest(panel);
  });
}

function renderGraduatesPanel(panel) {
  panel.innerHTML = `
    <div class="mentorship-graduates vn-card">
      <h3>Alumni Mentorship</h3>
      <p class="note">Yang telah lulus 8 minggu & siap jadi mentor.</p>
      <div class="mentorship-graduate-list" data-ms-grads>
        <p class="note">Memuat...</p>
      </div>
    </div>
  `;
  loadGraduates(panel);
}

function renderNodeCheckboxes(panel) {
  const container = panel.querySelector('[data-ms-nodes]');
  const nodes = [
    { id: 'literasi.label_nutrisi', domain: 'health_literacy', title: 'Baca Label Nutrisi' },
    { id: 'literasi.cekklaim_kolaboratif', domain: 'health_literacy', title: 'Verifikasi Klaim Kolaboratif' },
    { id: 'produk.cek_klaim_berlebihan', domain: 'product_literacy', title: 'Deteksi Klaim Berlebihan' },
    { id: 'produk.bandingkan_kolaboratif', domain: 'product_literacy', title: 'Bandingkan Produk Kolaboratif' },
    { id: 'refleksi.ayat_kontekstual', domain: 'islamic_reflection', title: 'Refleksi Ayat Kontekstual' },
    { id: 'refleksi.konteks_ayat_kolaboratif', domain: 'islamic_reflection', title: 'Konteks Ayat Kolaboratif' }
  ];
  container.innerHTML = nodes.map(n => `
    <label><input type="checkbox" value="${n.id}" data-domain="${n.domain}"> ${n.title}</label>
  `).join('');
}

async function submitMatchingRequest(panel) {
  const nodes = Array.from(panel.querySelectorAll('[data-ms-nodes] input:checked')).map(cb => cb.value);
  const time = panel.querySelector('[data-ms-time]').value;
  const freq = panel.querySelector('[data-ms-freq]').value;

  if (nodes.length === 0) return alert('Pilih minimal 1 node target');

  const requestData = {
    userId: currentUser.uid,
    role: currentRole,
    targetNodes: nodes,
    preferredTime: time,
    frequency: freq,
    status: 'pending',
    createdAt: new Date().toISOString()
  };

  await multiplayerSync.queueMutation('mentorship_requests', null, requestData, 'create');
  panel.querySelector('.mentorship-preferences').hidden = true;
  panel.querySelector('.mentorship-pending').hidden = false;
}

async function loadArtifacts(panel) {
  // Load from currentMentorship.artifacts
  const list = panel.querySelector('[data-ms-artifacts]');
  if (currentMentorship.artifacts?.length) {
    list.innerHTML = currentMentorship.artifacts.map(a => `
      <li><a href="${a.url}" target="_blank">${a.title || a.url}</a> <span class="note">(${a.week})</span></li>
    `).join('');
  }
}

function attachListeners(panel) {
  panel.querySelector('[data-ms-add-artifact]')?.addEventListener('click', () => {
    const url = panel.querySelector('[data-ms-artifact-url]').value.trim();
    if (!url) return;
    const artifact = { url, week: currentMentorship.currentWeek, addedAt: new Date().toISOString() };
    currentMentorship.artifacts = currentMentorship.artifacts || [];
    currentMentorship.artifacts.push(artifact);
    updateMentorship({ artifacts: currentMentorship.artifacts });
    panel.querySelector('[data-ms-artifact-url]').value = '';
    loadArtifacts(panel);
  });

  panel.querySelector('[data-ms-complete-week]')?.addEventListener('click', async () => {
    const nextWeek = currentMentorship.currentWeek + 1;
    await updateMentorship({ currentWeek: nextWeek });
    currentMentorship.currentWeek = nextWeek;
    renderActivePanel(panel);
  });

  panel.querySelector('[data-ms-graduate]')?.addEventListener('click', async () => {
    if (confirm('Graduation? Anda akan menerima Surat Amanah dan badge Pembimbing/Pelajar Amanah.')) {
      await updateMentorship({ status: 'completed', completedAt: new Date().toISOString() });
      currentMentorship = null;
      renderActivePanel(panel);
    }
  });

  panel.querySelector('[data-ms-end-early]')?.addEventListener('click', async () => {
    if (confirm('Akhiri mentorship lebih awal? Tidak ada penalti, feedback akan dikumpulkan.')) {
      await updateMentorship({ status: 'ended', endedAt: new Date().toISOString() });
      currentMentorship = null;
      renderActivePanel(panel);
    }
  });

  panel.querySelector('[data-ms-set-schedule]')?.addEventListener('click', async () => {
    const dateTime = panel.querySelector('[data-ms-next-session]').value;
    if (!dateTime) return;
    await updateMentorship({ nextSessionAt: dateTime });
    alert('Jadwal disetel.');
  });
}

async function updateMentorship(updates) {
  await multiplayerSync.queueMutation('mentorships', currentMentorship.id, updates, 'update');
  Object.assign(currentMentorship, updates);
}

async function loadGraduates(panel) {
  const list = panel.querySelector('[data-ms-grads]');
  // In real app, query mentorships with status='completed'
  list.innerHTML = '<p class="note">Data alumni akan tampil di sini.</p>';
}

let shell = null;

export function initMentorship({ containerSelector = '#mentorship-container' } = {}) {
  container = document.querySelector(containerSelector);
  if (!container) return null;

  shell = buildMentorshipShell(container);

  authUnsubscribe = subscribeUserAuth((state) => {
    currentUser = state.user;
    if (currentUser) {
      // Check mentor eligibility (≥5 nodes mastered)
      currentUser.mentorEligible = true; // Would check competence tree in real app
      loadActiveMentorship();
    }
  });

  shell.tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      switchTab(shell, tab.dataset.tab);
      if (tab.dataset.tab === 'find') renderFindPanel(shell.panels[1]);
      if (tab.dataset.tab === 'graduates') renderGraduatesPanel(shell.panels[2]);
    });
  });

  async function loadActiveMentorship() {
    try {
      const { getFirestore, collection, query, where, getDocs, onSnapshot } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
      const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
      const { firebaseConfig } = await import('../../../admin/firebase-config.js');
      const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
      const db = getFirestore(app);

      const mentorshipsRef = collection(db, 'mentorships');
      const q = query(mentorshipsRef, where('userIds', 'array-contains', currentUser.uid), where('status', 'in', ['active']));
      const snapshot = await getDocs(q);

      if (!snapshot.empty) {
        currentMentorship = { id: snapshot.docs[0].id, ...snapshot.docs[0].data() };
        currentRole = currentMentorship.mentorId === currentUser.uid ? 'mentor' : 'apprentice';
        currentMentorship.currentWeek = currentMentorship.currentWeek || 1;
        const docRef = snapshot.docs[0].ref;
        mentorshipUnsubscribe = onSnapshot(docRef, (snap) => {
          if (snap.exists()) {
            currentMentorship = { id: snap.id, ...snap.data() };
            renderActivePanel(shell.panels[0]);
          } else {
            currentMentorship = null;
            renderActivePanel(shell.panels[0]);
          }
        });
      }
      renderActivePanel(shell.panels[0]);
    } catch (error) {
      console.warn('Load mentorship failed:', error);
      renderActivePanel(shell.panels[0]);
    }
  }

  return {
    destroy() {
      authUnsubscribe?.();
      mentorshipUnsubscribe?.();
    }
  };
}