import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GameEngine, STORAGE_VERSION, DIFFICULTY } from '../assets/js/modules/jejak-game-engine.js';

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

test('mengandung 6 bab dan 16 skenario naratif', async () => {
  const html = await readGame();
  const chapterIds = ['bab1', 'bab2', 'bab3', 'bab4', 'bab5', 'bab6'];
  for (const id of chapterIds) {
    assert.ok(html.includes(id), `bab ${id} harus tersedia`);
  }
  const sceneIds = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11', 's12', 's13', 's14', 's15', 's16'];
  for (const id of sceneIds) {
    assert.ok(html.includes(id), `skenario ${id} harus tersedia`);
  }
});

test('tepat satu pilihan amanah per skenario (16 total), dan tiga opsi per skenario', async () => {
  const html = await readGame();
  assert.equal(countOccurrences(html, "value: 'amanah'"), 16);
  assert.equal(countOccurrences(html, "value: 'hati-hati'"), 16);
  assert.equal(countOccurrences(html, "value: 'beresiko'"), 16);
  assert.equal(countOccurrences(html, 'value:'), 48);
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

test('bab terbuka secara berurutan (bab2..bab6 terkunci awal)', async () => {
  const html = await readGame();
  assert.ok(html.includes('is-locked'), 'status terkunci harus tersedia untuk bab yang belum dibuka');
});

test('tombol ekspor dan impor progres tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-export-progress'), 'tombol ekspor progres harus tersedia');
  assert.ok(html.includes('data-import-progress'), 'input impor progres harus tersedia');
});

test('engine tersedia sebagai modul terpisah (foundation reusable)', () => {
  assert.ok(GameEngine, 'GameEngine harus diekspor dari modul engine');
});

test('engine versi penyimpanan tetap konstan', () => {
  assert.equal(STORAGE_VERSION, 2);
});

test('engine difficulty memiliki tiga level dengan multiplier yang berbeda', () => {
  assert.ok(DIFFICULTY.easy);
  assert.ok(DIFFICULTY.medium);
  assert.ok(DIFFICULTY.hard);
  assert.notEqual(DIFFICULTY.easy.multiplier, DIFFICULTY.medium.multiplier);
  assert.notEqual(DIFFICULTY.medium.multiplier, DIFFICULTY.hard.multiplier);
});

test('engine menyimpan dan memuat state dengan versi skema', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  engine.state.chaptersUnlocked = 3;
  engine.state.score = 42;
  engine.state.correctTotal = 7;
  engine.saveState();

  const engine2 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  const ok = engine2.loadState();
  assert.ok(ok, 'memuat state harus berhasil');
  assert.equal(engine2.state.chaptersUnlocked, 3);
  assert.equal(engine2.state.score, 42);
  assert.equal(engine2.state.correctTotal, 7);
});

test('engine menolak state dengan versi skema yang tidak cocok', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  localStorage.setItem('vitanusa:jejak:test:v2', JSON.stringify({ version: 99, chaptersUnlocked: 1, score: 0, correctTotal: 0, maxStreak: 0, chapterScores: {}, chapterTotal: {}, soundOn: true, difficulty: 'medium', achievementsDone: [] }));
  const ok = engine.loadState();
  assert.ok(!ok, 'state dengan versi yang tidak cocok harus ditolak');
});

test('engine ekspor dan impor progres', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  engine.state.chaptersUnlocked = 2;
  engine.state.score = 100;
  engine.saveState();

  const json = engine.exportProgress();
  const parsed = JSON.parse(json);
  assert.equal(parsed.version, STORAGE_VERSION);
  assert.equal(parsed.chaptersUnlocked, 2);
  assert.equal(parsed.score, 100);

  const engine2 = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  const ok = engine2.importProgress(json);
  assert.ok(ok, 'impor progres harus berhasil');
  assert.equal(engine2.state.chaptersUnlocked, 2);
  assert.equal(engine2.state.score, 100);
});

test('engine importState menyinkronkan state eksternal', () => {
  const engine = new GameEngine({ chapters: [], storageKey: 'vitanusa:jejak:test:v2' });
  engine.importState({ score: 999, streak: 5, chaptersUnlocked: 4 });
  assert.equal(engine.state.score, 999);
  assert.equal(engine.state.streak, 5);
  assert.equal(engine.state.chaptersUnlocked, 4);
  assert.equal(engine.state.version, STORAGE_VERSION);
});
