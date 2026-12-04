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

test('halaman game Jejak Amanah tersedia dan valid HTML', async () => {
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

test('tombol aksi utama tersedia (Mulai Jejak, Adegan Berikutnya, Ulangi)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-start'));
  assert.ok(html.includes('data-next'));
  assert.ok(html.includes('data-reset'));
});

test('mengandung 6 skenario naratif', async () => {
  const html = await readGame();
  const ids = [
    'budi-darurat',
    'siti-produk',
    'andi-obat',
    'lina-artikel',
    'rina-islami',
    'dedi-kebiasaan'
  ];
  for (const id of ids) {
    assert.ok(html.includes(id), `skenario ${id} harus tersedia`);
  }
});

test('setiap skenario memiliki teks skenario dan konsekuensi pilihan', async () => {
  const html = await readGame();
  assert.ok(html.includes('Apa keputusan amanah bagi Budi?'));
  assert.ok(html.includes('Apa keputusan amanah bagi Siti?'));
  assert.ok(html.includes('Apa keputusan amanah bagi Pak Andi?'));
  assert.ok(html.includes('Apa keputusan amanah bagi Lina?'));
  assert.ok(html.includes('Apa keputusan amanah bagi Rina?'));
  assert.ok(html.includes('Apa keputusan amanah bagi Dedi?'));
});

test('tepat satu pilihan amanah per skenario (6 total), dan tiga opsi per skenario', async () => {
  const html = await readGame();
  assert.equal(countOccurrences(html, "value: 'amanah'"), 6);
  assert.equal(countOccurrences(html, "value: 'hati-hati'"), 6);
  assert.equal(countOccurrences(html, "value: 'beresiko'"), 6);
  assert.equal(countOccurrences(html, 'value:'), 18);
});

test('tidak ada sink HTML yang tidak aman untuk konten dinamis', async () => {
  const html = await readGame();
  assert.ok(!html.includes('innerHTML'), 'innerHTML tidak boleh digunakan untuk konten dinamis');
  assert.ok(!html.includes('insertAdjacentHTML'), 'insertAdjacentHTML tidak boleh digunakan');
  assert.ok(!html.includes('document.write'), 'document.write tidak boleh digunakan');
});

test('elemen status dan hasil tersedia (skor, adegan, streak, benar, progres, hasil)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-score'));
  assert.ok(html.includes('data-scene'));
  assert.ok(html.includes('data-streak'));
  assert.ok(html.includes('data-correct'));
  assert.ok(html.includes('data-progress'));
  assert.ok(html.includes('data-result'));
});
