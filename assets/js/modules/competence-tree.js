import { subscribeUserAuth, getCurrentPublicUser } from './user-auth.js';
import { multiplayerSync } from './multiplayer-sync.js';

const COMPETENCE_TREE = {
  root: {
    id: 'penjaga_amanah',
    title: 'Penjaga Amanah',
    description: 'Identitas inti: menjaga tubuh, ilmu, ucapan, dan bisnis dengan amanah',
    domain: 'identity',
    children: ['tabayyun', 'ikhtiar', 'amanah']
  },
  domains: {
    tabayyun: {
      id: 'tabayyun',
      title: 'Tabayyun (Verifikasi)',
      description: 'Menyaring informasi, verifikasi klaim, cek sumber sebelum percaya',
      icon: '🔍',
      color: '#1e7d32',
      nodes: [
        { id: 'tabayyun.cekklaim', title: 'Cek Klaim Mandiri', description: 'Klasifikasi klaim: Fakta / Perlu Dicek / Klaim Berlebihan', domain: 'health_literacy', requires: 3, spaced: true },
        { id: 'tabayyun.cekklaim_kolaboratif', title: 'Verifikasi Kolaboratif 🤝', description: 'Co-verify dengan 2 orang, konsensus + minoritas dicatat', domain: 'health_literacy', requires: 2, collaborative: true },
        { id: 'tabayyun.cekklaim_berlebihan', title: 'Deteksi Klaim Berlebihan', description: 'Identifikasi janji mutlak: pasti sembuh, 100% aman, instan', domain: 'health_literacy', requires: 5, spaced: true }
      ]
    },
    ikhtiar: {
      id: 'ikhtiar',
      title: 'Ikhtiar (Usaha Nyata)',
      description: 'Niat harian, micro-commitment, konsistensi kecil yang realistis',
      icon: '🌱',
      color: '#2e7d32',
      nodes: [
        { id: 'ikhtiar.niat_harian', title: 'Niat Harian (If-Then)', description: 'Tulis "Jika [situasi], maka [tindakan]" 7/7 hari', domain: 'habit', requires: 7, spaced: false },
        { id: 'ikhtiar.microhabit_21', title: 'Micro-Habit 21 Hari', description: 'Selesaikan 1 kebiasaan kecil 21/30 hari (tidak harus beruntun)', domain: 'habit', requires: 21, spaced: false },
        { id: 'ikhtiar.pact_mitra', title: 'Pact dengan Mitra 🤝', description: 'Selesaikan pact 21 hari dengan partner', domain: 'habit', requires: 1, collaborative: true }
      ]
    },
    amanah: {
      id: 'amanah',
      title: 'Amanah (Ketertiban & Kejujuran)',
      description: 'Data pribadi, bisnis jujur, tidak berlebihan, tidak menipu',
      icon: '🤲',
      color: '#388e3c',
      nodes: [
        { id: 'amanah.data_pribadi', title: 'Kedaulatan Data', description: 'Export data sendiri, hapus akun, verifikasi kelengkapan', domain: 'privacy', requires: 1 },
        { id: 'amanah.bisnis_jujur', title: 'Reseller Amanah', description: 'Bandingkan 3 produk, dokumentasikan evidence, tulis batasan', domain: 'commercial', requires: 3 },
        { id: 'amanah.refleksi_ayat', title: 'Refleksi Ayat Kontekstual', description: 'Tulis 3 refleksi ayat → kebiasaan praktis', domain: 'islamic_reflection', requires: 3, spaced: true },
        { id: 'amanah.konteks_ayat_kolaboratif', title: 'Konteks Ayat Kolaboratif 🤝', description: 'Co-reflect 2 ayat dengan mitra, sintesa bersama', domain: 'islamic_reflection', requires: 1, collaborative: true }
      ]
    }
  }
};

const SPACED_INTERVALS = [1, 7, 30]; // days

let currentTree = null;
let currentUser = null;
let authUnsubscribe = null;
let container = null;

function buildTreeShell(root) {
  root.innerHTML = `
    <div class="competence-tree-shell vn-card" data-ct-root>
      <div class="ct-header">
        <h2>Pohon Kompetensi Amanah</h2>
        <p class="note">Node = kemampuan terverifikasi. 🤝 = butuh kolaborasi. Kunci = terkunci. ✓ = mastered.</p>
      </div>
      <div class="ct-tree" data-ct-tree></div>
      <div class="ct-detail" data-ct-detail hidden>
        <button class="ct-detail-close" type="button" aria-label="Tutup">&times;</button>
        <h3 data-ct-detail-title></h3>
        <p data-ct-detail-desc></p>
        <div class="ct-detail-progress" data-ct-detail-progress></div>
        <div class="ct-detail-evidence" data-ct-detail-evidence></div>
        <div class="ct-detail-actions" data-ct-detail-actions></div>
      </div>
      <div class="ct-export">
        <button class="btn outline" type="button" data-ct-export>Export Portfolio (JSON)</button>
        <button class="btn outline" type="button" data-ct-import>Import Portfolio</button>
        <input type="file" accept=".json" hidden data-ct-import-file>
      </div>
    </div>
  `;
  return {
    tree: root.querySelector('[data-ct-tree]'),
    detail: root.querySelector('[data-ct-detail]'),
    detailTitle: root.querySelector('[data-ct-detail-title]'),
    detailDesc: root.querySelector('[data-ct-detail-desc]'),
    detailProgress: root.querySelector('[data-ct-detail-progress]'),
    detailEvidence: root.querySelector('[data-ct-detail-evidence]'),
    detailActions: root.querySelector('[data-ct-detail-actions]'),
    exportBtn: root.querySelector('[data-ct-export]'),
    importBtn: root.querySelector('[data-ct-import]'),
    importFile: root.querySelector('[data-ct-import-file]')
  };
}

function renderTree(shell) {
  const tree = COMPETENCE_TREE;
  let html = '<div class="ct-root-node">';
  html += renderNode(tree.root, 0, true);
  html += '</div>';
  shell.tree.innerHTML = html;

  shell.tree.querySelectorAll('.ct-node').forEach(el => {
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      const nodeId = el.dataset.nodeId;
      showDetail(shell, nodeId);
    });
  });
}

function renderNode(node, depth, isRoot = false) {
  const userNode = currentTree?.nodes?.[node.id];
  const status = userNode?.status || 'locked';
  const isCollaborative = node.collaborative;
  const progress = userNode ? Math.min(100, Math.round((userNode.practiceCount / node.requires) * 100)) : 0;
  
  let icon = '🔒';
  let className = 'ct-node locked';
  if (status === 'practicing') { icon = '🔄'; className = 'ct-node practicing'; }
  if (status === 'mastered') { icon = '✓'; className = 'ct-node mastered'; }
  if (isCollaborative) className += ' collaborative';

  const domain = tree.domains[node.domain] || {};
  const domainColor = domain.color || '#1e7d32';

  let html = `<div class="${className}" data-node-id="${node.id}" style="--domain-color: ${domainColor};">
    <div class="ct-node-icon">${icon}</div>
    <div class="ct-node-info">
      <span class="ct-node-title">${node.title}${isCollaborative ? ' 🤝' : ''}</span>
      <span class="ct-node-desc">${node.description}</span>
      ${status === 'practicing' ? `<div class="ct-mini-progress"><div class="ct-mini-bar" style="width: ${progress}%"></div></div>` : ''}
    </div>
  </div>`;

  if (node.children) {
    html += '<div class="ct-children">';
    node.children.forEach(childId => {
      const childNode = findNodeById(tree, childId);
      if (childNode) html += renderNode(childNode, depth + 1);
    });
    html += '</div>';
  }

  return html;
}

function findNodeById(tree, id) {
  if (tree.root.id === id) return tree.root;
  for (const domainKey in tree.domains) {
    const domain = tree.domains[domainKey];
    const found = domain.nodes.find(n => n.id === id);
    if (found) return found;
  }
  return null;
}

function showDetail(shell, nodeId) {
  const node = findNodeById(COMPETENCE_TREE, nodeId);
  if (!node) return;

  const userNode = currentTree?.nodes?.[nodeId] || { status: 'locked', practiceCount: 0, evidence: [], masteredAt: null };
  const isCollaborative = node.collaborative;

  shell.detailTitle.textContent = node.title + (isCollaborative ? ' 🤝' : '');
  shell.detailDesc.textContent = node.description;
  shell.detail.hidden = false;
  shell.detail.removeAttribute('hidden');

  shell.detailProgress.innerHTML = `
    <div class="ct-progress-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.min(100, Math.round((userNode.practiceCount / node.requires) * 100))}">
      <div class="ct-progress-fill" style="width: ${Math.min(100, Math.round((userNode.practiceCount / node.requires) * 100))}%"></div>
    </div>
    <p>Progress: ${userNode.practiceCount} / ${node.requires} ${node.spaced ? '(spaced repetition)' : ''} ${isCollaborative ? '🤝 Kolaboratif' : ''}</p>
    <p class="note">Status: ${statusText(userNode.status)}</p>
  `;

  shell.detailEvidence.innerHTML = userNode.evidence?.length ? `
    <h5>Bukti (Evidence)</h5>
    <ul>
      ${userNode.evidence.map(e => `<li>${e.type}: ${e.summary} <span class="note">(${new Date(e.timestamp).toLocaleDateString('id-ID')})</span></li>`).join('')}
    </ul>
  ` : '<p class="note">Belum ada bukti. Lakukan praktik untuk mengumpulkan evidence.</p>';

  shell.detailActions.innerHTML = '';
  if (userNode.status === 'locked') {
    const btn = document.createElement('button');
    btn.className = 'btn primary';
    btn.textContent = isCollaborative ? 'Mulai Kolaborasi' : 'Mulai Praktik';
    btn.addEventListener('click', () => startPractice(nodeId, isCollaborative));
    shell.detailActions.appendChild(btn);
  } else if (userNode.status === 'practicing') {
    const btn = document.createElement('button');
    btn.className = 'btn primary';
    btn.textContent = 'Catat Praktik (Evidence)';
    btn.addEventListener('click', () => recordEvidence(nodeId));
    shell.detailActions.appendChild(btn);

    if (userNode.practiceCount >= node.requires) {
      const completeBtn = document.createElement('button');
      completeBtn.className = 'btn outline';
      completeBtn.textContent = 'Tandai Mastered';
      completeBtn.addEventListener('click', () => markMastered(nodeId));
      shell.detailActions.appendChild(completeBtn);
    }
  } else if (userNode.status === 'mastered') {
    shell.detailActions.innerHTML = '<p class="success">✓ Mastered pada ' + (userNode.masteredAt ? new Date(userNode.masteredAt).toLocaleDateString('id-ID') : '-') + '</p>';
    const exportBtn = document.createElement('button');
    exportBtn.className = 'btn outline';
    exportBtn.textContent = 'Export Node Saja';
    exportBtn.addEventListener('click', () => exportNode(nodeId));
    shell.detailActions.appendChild(exportBtn);
  }
}

function statusText(status) {
  const texts = { locked: 'Terkunci', practicing: 'Sedang Praktik', mastered: 'Mastered' };
  return texts[status] || status;
}

async function startPractice(nodeId, isCollaborative) {
  if (isCollaborative) {
    // Would open halaqah/pact/mentorship selection
    alert('Kolaboratif: pilih mitra di Halaqah/Pact/Mentorship');
    return;
  }
  currentTree.nodes = currentTree.nodes || {};
  currentTree.nodes[nodeId] = { status: 'practicing', practiceCount: 0, evidence: [] };
  await saveTree();
  shell.detail.hidden = true;
  renderTree(shell);
}

async function recordEvidence(nodeId) {
  const node = findNodeById(COMPETENCE_TREE, nodeId);
  const type = prompt('Jenis evidence:', node.domain === 'islamic_reflection' ? 'refleksi_ayat' : 'praktik_verifikasi');
  if (!type) return;
  const summary = prompt('Ringkasan bukti (1-2 kalimat):');
  if (!summary) return;

  const evidence = { type, summary, timestamp: new Date().toISOString() };
  currentTree.nodes[nodeId].evidence.push(evidence);
  currentTree.nodes[nodeId].practiceCount++;
  await saveTree();
  showDetail(shell, nodeId);
}

async function markMastered(nodeId) {
  currentTree.nodes[nodeId].status = 'mastered';
  currentTree.nodes[nodeId].masteredAt = new Date().toISOString();
  await saveTree();
  renderTree(shell);
  showDetail(shell, nodeId);
}

async function exportNode(nodeId) {
  const node = findNodeById(COMPETENCE_TREE, nodeId);
  const userNode = currentTree.nodes[nodeId];
  const exportData = { node, userNode, exportedAt: new Date().toISOString() };
  downloadJSON(exportData, `competence-${nodeId}.json`);
}

async function exportPortfolio() {
  const portfolio = {
    version: 1,
    userId: currentUser.uid,
    exportedAt: new Date().toISOString(),
    tree: currentTree,
    identity: { root: 'penjaga_amanah', masteredCount: Object.values(currentTree.nodes||{}).filter(n => n.status === 'mastered').length }
  };
  downloadJSON(portfolio, `vitanusa-portfolio-${currentUser.uid}.json`);
}

async function importPortfolio(file) {
  const text = await file.text();
  try {
    const data = JSON.parse(text);
    if (data.tree) {
      currentTree = data.tree;
      await saveTree();
      renderTree(shell);
      alert('Portfolio diimpor!');
    }
  } catch (e) {
    alert('File tidak valid');
  }
}

function downloadJSON(data, filename) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

let shell = null;

export function initCompetenceTree({ containerSelector = '#competence-tree-container' } = {}) {
  container = document.querySelector(containerSelector);
  if (!container) return null;

  shell = buildTreeShell(container);

  authUnsubscribe = subscribeUserAuth((state) => {
    currentUser = state.user;
    if (currentUser) {
      loadTree();
    }
  });

  shell.exportBtn.addEventListener('click', exportPortfolio);
  shell.importBtn.addEventListener('click', () => shell.importFile.click());
  shell.importFile.addEventListener('change', (e) => {
    if (e.target.files[0]) importPortfolio(e.target.files[0]);
  });

  shell.detail.querySelector('.ct-detail-close').addEventListener('click', () => {
    shell.detail.hidden = true;
    shell.detail.setAttribute('hidden', '');
  });

  async function loadTree() {
    try {
      const { getFirestore, doc, getDoc } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
      const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
      const { firebaseConfig } = await import('../../../admin/firebase-config.js');
      const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
      const db = getFirestore(app);

      const treeDoc = await getDoc(doc(db, 'users', currentUser.uid, 'competenceTree', 'profile'));
      if (treeDoc.exists()) {
        currentTree = treeDoc.data();
      } else {
        currentTree = { nodes: {}, createdAt: new Date().toISOString() };
      }
      renderTree(shell);
    } catch (error) {
      console.warn('Load tree failed:', error);
      currentTree = { nodes: {} };
      renderTree(shell);
    }
  }

  async function saveTree() {
    try {
      const { getFirestore, doc, setDoc } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
      const { getApp, getApps } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js');
      const { firebaseConfig } = await import('../../../admin/firebase-config.js');
      const app = getApps().length ? getApp() : (await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-app.js')).initializeApp(firebaseConfig);
      const db = getFirestore(app);

      await setDoc(doc(db, 'users', currentUser.uid, 'competenceTree', 'profile'), {
        ...currentTree,
        updatedAt: new Date().toISOString()
      });
    } catch (error) {
      console.warn('Save tree failed:', error);
    }
  }

  return {
    destroy() {
      authUnsubscribe?.();
    }
  };
}