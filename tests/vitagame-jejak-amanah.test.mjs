import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GameEngine, STORAGE_VERSION, DIFFICULTY, SAVE_SLOTS } from '../assets/js/modules/jejak-game-engine.js';

/* ---------- Mock localStorage untuk lingkungan Node.js ---------- */
const localStorageStore = new Map();
globalThis.localStorage = {
  getItem: (k) => localStorageStore.get(k) || null,
  setItem: (k, v) => { localStorageStore.set(k, v); },
  removeItem: (k) => { localStorageStore.delete(k); },
  clear: () => { localStorageStore.clear(); },
};

const root = new URL('../', import.meta.url);

async function readGame() {
  return readFile(new URL('vitagame-jejak-amanah.html', root), 'utf8');
}

function countOccurrences(html, needle) {
  let count = 0;
  let idx = html.indexOf(needle);
  while (idx !== -1) {
    count += 1;
    idx = html.indexOf(needle, idx + needle.length);
  }
  return count;
}

test('halaman game Jejak Amanah (upgrade) tersedia dan valid HTML', async () => {
  const html = await readGame();
  assert.ok(html.includes('<title>VitaGame: Jejak Amanah | VitaNusa AI</title>'));
  assert.ok(html.includes('<main id="main">'));
  assert.ok(html.includes('id="gameArea"'));
});

test('memuat elemen aksesibilitas dan tautan lewati ke konten', async () => {
  const html = await readGame();
  assert.ok(html.includes('<a class="skip" href="#main">Lewati ke konten</a>'));
  assert.ok(html.includes('aria-label="Area permainan VitaGame Jejak Amanah"'));
  assert.ok(html.includes('role="group"'));
  assert.ok(html.includes('aria-live="polite"'));
});

test('tombol aksi utama tersedia (Mulai Jejak, Skenario Berikutnya, Ulangi Semua, Jeda)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-start'));
  assert.ok(html.includes('data-next'));
  assert.ok(html.includes('data-reset'));
  assert.ok(html.includes('data-pause'));
});

test('tiga opsi keputusan per skenario: amanah, hati-hati, beresiko', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-choice="amanah"'));
  assert.ok(html.includes('data-choice="hati-hati"'));
  assert.ok(html.includes('data-choice="beresiko"'));
});

test('mengandung 8 bab dan 24 skenario naratif', async () => {
  const html = await readGame();
  const chapterIds = ['bab1', 'bab2', 'bab3', 'bab4', 'bab5', 'bab6', 'bab7', 'bab8'];
  for (const id of chapterIds) {
    assert.ok(html.includes(id), `bab ${id} harus tersedia`);
  }
  const sceneIds = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11', 's12', 's13', 's14', 's15', 's16', 's17', 's18', 's19', 's20', 's21', 's22', 's23', 's24'];
  for (const id of sceneIds) {
    assert.ok(html.includes(id), `skenario ${id} harus tersedia`);
  }
});

test('tepat satu pilihan amanah per skenario (24 total), dan tiga opsi per skenario', async () => {
  const html = await readGame();
  assert.equal(countOccurrences(html, "value: 'amanah'"), 24);
  assert.equal(countOccurrences(html, "value: 'hati-hati'"), 24);
  assert.equal(countOccurrences(html, "value: 'beresiko'"), 24);
  assert.equal(countOccurrences(html, 'value:'), 72);
});

test('tidak ada sink HTML yang tidak aman untuk konten dinamis', async () => {
  const html = await readGame();
  assert.ok(!html.includes('innerHTML'), 'innerHTML tidak boleh digunakan untuk konten dinamis');
  assert.ok(!html.includes('insertAdjacentHTML'), 'insertAdjacentHTML tidak boleh digunakan');
  assert.ok(!html.includes('document.write'), 'document.write tidak boleh digunakan');
});

test('elemen status dan hasil tersedia (skor, skenario, streak, benar, progres, hasil, grade)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-score'));
  assert.ok(html.includes('data-scenario'));
  assert.ok(html.includes('data-streak'));
  assert.ok(html.includes('data-correct'));
  assert.ok(html.includes('data-progress'));
  assert.ok(html.includes('data-result'));
  assert.ok(html.includes('data-grade'));
});

test('sistem simpanan progres (localStorage) dan tingkat kesulitan tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('localStorage'), 'simpanan progres harus tersedia');
  assert.ok(html.includes('data-setting-difficulty'), 'pengaturan kesulitan harus tersedia');
  assert.ok(html.includes('data-setting-sound'), 'pengaturan suara harus tersedia');
  assert.ok(html.includes('easy'), 'tingkat mudah harus tersedia');
  assert.ok(html.includes('medium'), 'tingkat sedang harus tersedia');
  assert.ok(html.includes('hard'), 'tingkat sulit harus tersedia');
});

test('pencapaian (achievements) tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-achievements'), 'kontainer pencapaian harus tersedia');
  assert.ok(html.includes('Pencapaian'), 'judul pencapaian harus tersedia');
});

test('modal pengaturan dan jeda tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-modal'), 'modal harus tersedia');
  assert.ok(html.includes('role="dialog"'), 'modal harus memiliki role dialog');
  assert.ok(html.includes('data-modal-close'), 'tombol tutup modal harus tersedia');
});

test('dukungan keyboard dan panah arah tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('ArrowLeft') || html.includes('keydown'), 'navigasi keyboard harus tersedia');
  assert.ok(html.includes('Enter') || html.includes('" "'), 'pilihan via Enter/Spasi harus tersedia');
});

test('test hook __jejak diekspos untuk pengujian', async () => {
  const html = await readGame();
  assert.ok(html.includes('window.__jejak'), 'test hook __jejak harus diekspos');
});

test('bab terbuka secara berurutan (bab2..bab8 terkunci awal)', async () => {
  const html = await readGame();
  assert.ok(html.includes('is-locked'), 'status terkunci harus tersedia untuk bab yang belum dibuka');
});

test('tombol ekspor dan impor progres tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-export-progress'), 'tombol ekspor progres harus tersedia');
  assert.ok(html.includes('data-import-progress'), 'input impor progres harus tersedia');
});

test('selector slot penyimpanan tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-setting-slot'), 'selector slot penyimpanan harus tersedia');
});

test('engine tersedia sebagai modul terpisah (foundation reusable)', () => {
  assert.ok(GameEngine, 'GameEngine harus diekspor dari modul engine');
});

test('engine versi penyimpanan tetap konstan (v3)', () => {
  assert.equal(STORAGE_VERSION, 3);
});

test('engine save slots konstan (3 slot)', () => {
  assert.equal(SAVE_SLOTS, 3);
});

test('engine difficulty memiliki tiga level dengan multiplier yang berbeda', () => {
  assert.ok(DIFFICULTY.easy);
  assert.ok(DIFFICULTY.medium);
  assert.ok(DIFFICULTY.hard);
  assert.notEqual(DIFFICULTY.easy.multiplier, DIFFICULTY.medium.multiplier);
  assert.notEqual(DIFFICULTY.medium.multiplier, DIFFICULTY.hard.multiplier);
});

test('engine menyimpan dan memuat state dengan versi skema', () => {
  localStorageStore.clear();
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  engine.state.chaptersUnlocked = 3;
  engine.state.score = 42;
  engine.state.correctTotal = 7;
  engine.saveState();

  const engine2 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  const ok = engine2.loadState();
  assert.ok(ok, 'memuat state harus berhasil');
  assert.equal(engine2.state.chaptersUnlocked, 3);
  assert.equal(engine2.state.score, 42);
  assert.equal(engine2.state.correctTotal, 7);
});

test('engine menolak state dengan versi skema yang tidak cocok', () => {
  localStorageStore.clear();
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  localStorage.setItem('vitanusa:jejak:test:v3:slot1', JSON.stringify({ version: 99, chaptersUnlocked: 1, score: 0, correctTotal: 0, maxStreak: 0, chapterScores: {}, chapterTotal: {}, soundOn: true, difficulty: 'medium', achievementsDone: [] }));
  const ok = engine.loadState();
  assert.ok(!ok, 'state dengan versi yang tidak cocok harus ditolak');
});

test('engine ekspor dan impor progres', () => {
  localStorageStore.clear();
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  engine.state.chaptersUnlocked = 2;
  engine.state.score = 100;
  engine.saveState();

  const json = engine.exportProgress();
  const parsed = JSON.parse(json);
  assert.equal(parsed.version, STORAGE_VERSION);
  assert.equal(parsed.chaptersUnlocked, 2);
  assert.equal(parsed.score, 100);

  const engine2 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  const ok = engine2.importProgress(json);
  assert.ok(ok, 'impor progres harus berhasil');
  assert.equal(engine2.state.chaptersUnlocked, 2);
  assert.equal(engine2.state.score, 100);
});

test('engine importState menyinkronkan state eksternal', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  engine.importState({ score: 999, streak: 5, chaptersUnlocked: 4 });
  assert.equal(engine.state.score, 999);
  assert.equal(engine.state.streak, 5);
  assert.equal(engine.state.chaptersUnlocked, 4);
  assert.equal(engine.state.version, STORAGE_VERSION);
});

test('engine save slot berfungsi dengan benar', () => {
  const engine1 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:slot:test:v3', saveSlot: 1 });
  engine1.state.score = 50;
  engine1.saveState();

  const engine2 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:slot:test:v3', saveSlot: 2 });
  engine2.state.score = 999;
  engine2.saveState();

  // Slot 1 harus tetap 50, tidak tertimpa slot 2
  const engine3 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:slot:test:v3', saveSlot: 1 });
  const ok = engine3.loadState();
  assert.ok(ok);
  assert.equal(engine3.state.score, 50, 'slot 1 harus mempertahankan skor sendiri');

  const engine4 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:slot:test:v3', saveSlot: 2 });
  const ok2 = engine4.loadState();
  assert.ok(ok2);
  assert.equal(engine4.state.score, 999, 'slot 2 harus mempertahankan skor sendiri');
});

test('engine getSaveSlots mengembalikan daftar slot', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:slot:test:v3', saveSlot: 1 });
  const slots = engine.getSaveSlots();
  assert.equal(slots.length, SAVE_SLOTS);
  assert.ok(slots.every((s) => s.slot >= 1 && s.slot <= SAVE_SLOTS));
});

test('engine setSound dan getState soundOn', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  engine.setSound(false);
  assert.equal(engine.getState().soundOn, false);
  engine.setSound(true);
  assert.equal(engine.getState().soundOn, true);
});

test('engine achievement mencakup bab7 dan bab8', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v3' });
  const ach = engine._achievements();
  const ids = ach.map((a) => a.id);
  assert.ok(ids.includes('master7'), 'achievement master7 harus tersedia');
  assert.ok(ids.includes('master8'), 'achievement master8 harus tersedia');
});
