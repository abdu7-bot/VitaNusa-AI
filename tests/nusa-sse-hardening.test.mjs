import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

if (typeof globalThis.window === 'undefined') {
  globalThis.window = { location: { href: 'http://localhost/' } };
}
const { parseSseChunk, validateSseDeltaEvent } = await import('../assets/js/modules/nusa-chat.js');
const chatSource = await readFile(new URL('../assets/js/modules/nusa-chat.js', import.meta.url), 'utf8');

test('parseSseChunk mem-parsing id, event, dan payload JSON SSE dengan benar', () => {
  const raw = 'id: 1\nevent: delta\ndata: {"streamId":"s1","seq":1,"delta":"Halo "}\n\nid: 2\nevent: done\ndata: {"answer":"Halo "}\n\n';
  const parsed = parseSseChunk(raw);
  assert.equal(parsed.rest, '');
  assert.equal(parsed.events.length, 2);
  assert.equal(parsed.events[0].id, '1');
  assert.equal(parsed.events[0].event, 'delta');
  assert.equal(parsed.events[0].data.seq, 1);
  assert.equal(parsed.events[0].data.streamId, 's1');
  assert.equal(parsed.events[1].id, '2');
  assert.equal(parsed.events[1].event, 'done');
});

test('validateSseDeltaEvent menerima delta valid berurutan dan menolak anomali transport', () => {
  const okState = { lastSeq: 0, streamId: 's-1', totalLength: 0 };
  const ok1 = validateSseDeltaEvent(
    { id: '1', event: 'delta', data: { streamId: 's-1', seq: 1, delta: 'Poin:\n- istirahat cukup' } },
    okState,
  );
  assert.equal(ok1.valid, true);
  assert.equal(ok1.nextSeq, 1);

  const gap = validateSseDeltaEvent(
    { id: '3', event: 'delta', data: { streamId: 's-1', seq: 3, delta: 'lompat' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(gap.valid, false);
  assert.equal(gap.reason, 'invalid_sequence');

  const replay = validateSseDeltaEvent(
    { id: '1', event: 'delta', data: { streamId: 's-1', seq: 1, delta: 'ulang' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(replay.valid, false);
  assert.equal(replay.reason, 'invalid_sequence');

  const wrongStream = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-other', seq: 2, delta: 'salah stream' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(wrongStream.valid, false);
  assert.equal(wrongStream.reason, 'stream_id_mismatch');

  const spoofedLine = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-1', seq: 2, delta: 'ok\ndata: hacked' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(spoofedLine.valid, false);
  assert.equal(spoofedLine.reason, 'reserved_sse_field');

  const crPayload = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-1', seq: 2, delta: 'ok\rbad' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(crPayload.valid, false);
  assert.equal(crPayload.reason, 'forbidden_control_char');

  const bidiPayload = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-1', seq: 2, delta: 'ok\u202ehacked' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(bidiPayload.valid, false);
  assert.equal(bidiPayload.reason, 'forbidden_control_char');

  const oversized = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-1', seq: 2, delta: 'a'.repeat(513) } },
    { lastSeq: 1, streamId: 's-1', totalLength: 10 },
  );
  assert.equal(oversized.valid, false);
  assert.equal(oversized.reason, 'delta_too_large');

  const totalExceeded = validateSseDeltaEvent(
    { id: '2', event: 'delta', data: { streamId: 's-1', seq: 2, delta: 'abc' } },
    { lastSeq: 1, streamId: 's-1', totalLength: 23999 },
  );
  assert.equal(totalExceeded.valid, false);
  assert.equal(totalExceeded.reason, 'total_length_exceeded');

  assert.doesNotMatch(chatSource, /\.innerHTML\s*=/);
});
