import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  isSpeechRecognitionSupported,
  isSpeechSynthesisSupported,
  stripMarkdownForSpeech,
  createVoiceController,
} from '../assets/js/modules/nusa-voice.js';

const chatSource = await readFile(new URL('../assets/js/modules/nusa-chat.js', import.meta.url), 'utf8');
const voiceSource = await readFile(new URL('../assets/js/modules/nusa-voice.js', import.meta.url), 'utf8');
const cssSource = await readFile(new URL('../assets/css/nusa-agent.css', import.meta.url), 'utf8');

test('nusa-voice membersihkan markdown agar nyaman dibacakan TTS', () => {
  const input = '## Panduan Tidur\n- Kurangi **layar** sebelum tidur.\n1. Baca [QS 2:168](https://example.test/quran).';
  const cleaned = stripMarkdownForSpeech(input);
  assert.equal(cleaned, 'Panduan Tidur Kurangi layar sebelum tidur. Baca QS 2:168.');
});

test('nusa-voice aman ketika Web Speech API tidak tersedia', () => {
  const fakeWindow = {};
  assert.equal(isSpeechRecognitionSupported(fakeWindow), false);
  assert.equal(isSpeechSynthesisSupported(fakeWindow), false);
  const controller = createVoiceController({ win: fakeWindow });
  assert.deepEqual(controller.getCapabilities(), {
    sttSupported: false,
    ttsSupported: false,
    listening: false,
    speaking: false,
  });
  assert.equal(controller.startListening(), false);
  assert.equal(controller.speak('Halo VitaNusa'), false);
});

test('nusa-voice memanggil onEnd saat TTS selesai atau dihentikan paksa', () => {
  const spoken = [];
  class FakeUtterance {
    constructor(text) {
      this.text = text;
      this.lang = '';
      this.rate = 1;
      this.onend = null;
      this.onerror = null;
    }
  }
  const fakeWindow = {
    SpeechSynthesisUtterance: FakeUtterance,
    speechSynthesis: {
      speak(u) { spoken.push(u); },
      cancel() {},
    },
  };
  const controller = createVoiceController({ win: fakeWindow });
  let endCalls = 0;
  assert.equal(controller.speak('Halo *VitaNusa*', { onEnd: () => { endCalls += 1; } }), true);
  assert.equal(spoken[0].text, 'Halo VitaNusa');
  spoken[0].onend();
  assert.equal(endCalls, 1);

  assert.equal(controller.speak('Uji stop', { onEnd: () => { endCalls += 1; } }), true);
  controller.stopSpeaking();
  assert.equal(endCalls, 2);
});

test('nusa-chat mengekspor parseSseChunk, mendukung /ask/stream, abort controller, dan bebas innerHTML', () => {
  assert.match(chatSource, /export function parseSseChunk/);
  assert.match(chatSource, /BACKEND_TIMEOUT_MS\s*=\s*60000/);
  assert.match(chatSource, /\/ask\/stream/);
  assert.match(chatSource, /activeAbortController/);
  assert.match(chatSource, /onEnd:/);
  assert.doesNotMatch(chatSource, /\.innerHTML\s*=/);
  assert.doesNotMatch(voiceSource, /\.innerHTML\s*=/);
  assert.match(cssSource, /\.nusa-verification-badge/);
});
