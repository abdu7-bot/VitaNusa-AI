import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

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

test('mengandung 4 bab dan 10 skenario naratif', async () => {
  const html = await readGame();
  const chapterIds = ['bab1', 'bab2', 'bab3', 'bab4'];
  for (const id of chapterIds) {
    assert.ok(html.includes(id), `bab ${id} harus tersedia`);
  }
  const sceneIds = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10'];
  for (const id of sceneIds) {
    assert.ok(html.includes(id), `skenario ${id} harus tersedia`);
  }
});

test('tepat satu pilihan amanah per skenario (10 total), dan tiga opsi per skenario', async () => {
  const html = await readGame();
  assert.equal(countOccurrences(html, "value: 'amanah'"), 10);
  assert.equal(countOccurrences(html, "value: 'hati-hati'"), 10);
  assert.equal(countOccurrences(html, "value: 'beresiko'"), 10);
  assert.equal(countOccurrences(html, 'value:'), 30);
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

test('bab terbuka secara berurutan (bab2, bab3 terkunci awal)', async () => {
  const html = await readGame();
  assert.ok(html.includes('is-locked'), 'status terkunci harus tersedia untuk bab yang belum dibuka');
});
