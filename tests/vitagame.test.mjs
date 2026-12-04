import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const root = new URL('../', import.meta.url);

async function readGame() {
  return readFile(new URL('vitagame.html', root), 'utf8');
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

test('halaman VitaGame Mitos vs Fakta tersedia dan valid HTML', async () => {
  const html = await readGame();
  assert.ok(html.includes('<title>VitaGame: Mitos vs Fakta | VitaNusa AI</title>'));
  assert.ok(html.includes('<main id="main">'));
  assert.ok(html.includes('id="gameArea"'));
});

test('memuat elemen aksesibilitas dan tautan lewati ke konten', async () => {
  const html = await readGame();
  assert.ok(html.includes('<a class="skip" href="#main">Lewati ke konten</a>'));
  assert.ok(html.includes('aria-label="Area permainan VitaGame"'));
  assert.ok(html.includes('role="group"'));
  assert.ok(html.includes('aria-live="polite"'));
});

test('tombol aksi utama tersedia (Mulai Game, Kartu Berikutnya, Ulangi)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-start'));
  assert.ok(html.includes('data-next'));
  assert.ok(html.includes('data-reset'));
});

test('tiga opsi jawaban per kartu: fact, check, claim', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-answer="fact"'));
  assert.ok(html.includes('data-answer="check"'));
  assert.ok(html.includes('data-answer="claim"'));
});

test('mengandung 12 kartu dengan kategori, pertanyaan, jawaban, dan penjelasan', async () => {
  const html = await readGame();
  const categories = [
    'Klaim Produk',
    'Kebiasaan Sehat',
    'Cek KLIK',
    'Informasi Kesehatan',
    'Literasi',
    'VitaCheck',
    'Refleksi Islami',
    'Produk'
  ];
  for (const cat of categories) {
    assert.ok(html.includes(cat), `kategori ${cat} harus tersedia`);
  }
  assert.equal(countOccurrences(html, "answer: "), 12);
  assert.equal(countOccurrences(html, "explain: "), 12);
});

test('setiap ronde memilih tepat 10 kartu dari 12 kartu yang tersedia', async () => {
  const html = await readGame();
  assert.ok(html.includes('shuffle(cards).slice(0, 10)'), 'ronde harus mengambil 10 dari 12 kartu');
});

test('tidak ada sink HTML yang tidak aman untuk konten dinamis', async () => {
  const html = await readGame();
  assert.ok(!html.includes('innerHTML'), 'innerHTML tidak boleh digunakan untuk konten dinamis');
  assert.ok(!html.includes('insertAdjacentHTML'), 'insertAdjacentHTML tidak boleh digunakan');
  assert.ok(!html.includes('document.write'), 'document.write tidak boleh digunakan');
});

test('elemen status dan hasil tersedia (skor, ronde, streak, benar, progres, hasil)', async () => {
  const html = await readGame();
  assert.ok(html.includes('data-score'));
  assert.ok(html.includes('data-round'));
  assert.ok(html.includes('data-streak'));
  assert.ok(html.includes('data-correct'));
  assert.ok(html.includes('data-progress'));
  assert.ok(html.includes('data-result'));
});

test('acak menggunakan Fisher-Yates (deterministik, bukan sort acak)', async () => {
  const html = await readGame();
  assert.ok(!html.includes('sort(() => Math.random() - 0.5)'), 'sort acak tidak boleh digunakan');
  assert.ok(html.includes('for (let i = out.length - 1; i > 0; i -= 1)'), 'Fisher-Yates harus digunakan');
});

test('acak Fisher-Yates deterministik dengan Math.random terkontrol', () => {
  // Re-implementasi mirrors logic yang ada di vitagame.html untuk diuji secara terisolasi.
  function shuffle(items) {
    const out = [...items];
    for (let i = out.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }
  const cards = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
  const originalRandom = Math.random;
  let callIndex = 0;
  const values = [0.9, 0.1, 0.5, 0.2, 0.8, 0.3, 0.7, 0.4];
  Math.random = () => values[callIndex++];
  try {
    const result = shuffle(cards);
    assert.notDeepEqual(result, cards, 'acak harus mengubah urutan');
    // Panggil lagi dengan nilai yang sama harus menghasilkan hasil yang sama.
    callIndex = 0;
    const result2 = shuffle(cards);
    assert.deepEqual(result, result2, 'Math.random yang sama harus menghasilkan urutan sama');
  } finally {
    Math.random = originalRandom;
  }
});

test('skor dan streak bertambah saat jawaban benar, streak reset saat salah', () => {
  // Mirrors logika vitagame.html: benar => streak+1, correct+1, score+10+min(streak*2,10); salah => streak=0.
  function simulate(choices, answers) {
    let score = 0, streak = 0, correct = 0;
    for (let i = 0; i < choices.length; i += 1) {
      const isCorrect = choices[i] === answers[i];
      if (isCorrect) {
        streak += 1;
        correct += 1;
        score += 10 + Math.min(streak * 2, 10);
      } else {
        streak = 0;
      }
    }
    return { score, streak, correct };
  }
  const r1 = simulate(['fact', 'claim', 'fact'], ['fact', 'claim', 'fact']);
  assert.deepEqual(r1, { score: 42, streak: 3, correct: 3 });
  const r2 = simulate(['fact', 'fact', 'claim'], ['fact', 'claim', 'claim']);
  assert.deepEqual(r2, { score: 24, streak: 1, correct: 2 });
});
