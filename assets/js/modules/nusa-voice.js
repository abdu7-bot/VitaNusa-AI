/**
 * 100% Local Browser Voice AI Controller (Web Speech API STT & TTS).
 * Falls back cleanly in browsers or test environments without Speech APIs.
 */

export function isSpeechRecognitionSupported(win = globalThis) {
  if (!win) return false;
  return Boolean(win.SpeechRecognition || win.webkitSpeechRecognition);
}

export function isSpeechSynthesisSupported(win = globalThis) {
  if (!win) return false;
  return Boolean(win.speechSynthesis && typeof win.SpeechSynthesisUtterance === 'function');
}

export function stripMarkdownForSpeech(text) {
  return String(text || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/^[-*+]\s+/gm, '')
    .replace(/^\d+\.\s+/gm, '')
    .replace(/[*_~>]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

export function stopSpeaking(win = globalThis) {
  try {
    win?.speechSynthesis?.cancel();
  } catch {
    // Abaikan jika browser membatasi Web Speech synthesis.
  }
}

export function speakText(text, { lang = 'id-ID', rate = 1.0, win = globalThis } = {}) {
  if (!isSpeechSynthesisSupported(win)) return false;
  const cleanText = stripMarkdownForSpeech(text);
  if (!cleanText) return false;

  try {
    stopSpeaking(win);
    const Utterance = win.SpeechSynthesisUtterance;
    const utterance = new Utterance(cleanText);
    utterance.lang = lang;
    utterance.rate = rate;
    win.speechSynthesis.speak(utterance);
    return true;
  } catch {
    return false;
  }
}

export function createVoiceController({
  lang = 'id-ID',
  win = globalThis,
  onTranscript = () => {},
  onStateChange = () => {},
  onError = () => {},
} = {}) {
  let recognition = null;
  let listening = false;
  let speaking = false;
  let activeOnEnd = null;

  const fireOnEnd = () => {
    const callback = activeOnEnd;
    activeOnEnd = null;
    if (typeof callback === 'function') {
      try {
        callback();
      } catch {
        // Abaikan error callback UI agar state suara tetap konsisten.
      }
    }
  };

  const notify = () => {
    onStateChange({
      listening,
      speaking,
      sttSupported: isSpeechRecognitionSupported(win),
      ttsSupported: isSpeechSynthesisSupported(win),
    });
  };

  function stopListening() {
    if (recognition && listening) {
      try {
        recognition.stop();
      } catch {
        // Ignore stop error if recognition already closed.
      }
    }
    listening = false;
    notify();
  }

  function startListening() {
    const RecognitionCtor = win?.SpeechRecognition || win?.webkitSpeechRecognition;
    if (!RecognitionCtor) {
      return false;
    }

    if (listening) {
      stopListening();
      return false;
    }

    stopSpeaking(win);
    recognition = new RecognitionCtor();
    recognition.lang = lang;
    recognition.interimResults = true;
    recognition.continuous = false;

    recognition.onstart = () => {
      listening = true;
      notify();
    };

    recognition.onresult = (event) => {
      const results = Array.from(event.results || []);
      const transcript = results
        .map((result) => result?.[0]?.transcript || '')
        .join(' ')
        .trim();
      const isFinal = Boolean(results.at(-1)?.isFinal);
      if (transcript) {
        onTranscript(transcript, { isFinal });
      }
    };

    recognition.onerror = (event) => {
      listening = false;
      onError(String(event?.error || 'speech-error'));
      notify();
    };

    recognition.onend = () => {
      listening = false;
      notify();
    };

    try {
      recognition.start();
      return true;
    } catch (error) {
      listening = false;
      onError(String(error?.message || 'speech-start-failed'));
      notify();
      return false;
    }
  }

  function toggleListening() {
    if (listening) {
      stopListening();
      return false;
    }
    return startListening();
  }

  function speak(text, { onEnd = null } = {}) {
    if (!isSpeechSynthesisSupported(win)) return false;
    const cleanText = stripMarkdownForSpeech(text);
    if (!cleanText) return false;

    try {
      fireOnEnd();
      stopSpeaking(win);
      const Utterance = win.SpeechSynthesisUtterance;
      const utterance = new Utterance(cleanText);
      utterance.lang = lang;
      utterance.rate = 1.0;
      activeOnEnd = typeof onEnd === 'function' ? onEnd : null;
      speaking = true;
      notify();
      utterance.onend = () => {
        speaking = false;
        fireOnEnd();
        notify();
      };
      utterance.onerror = () => {
        speaking = false;
        fireOnEnd();
        notify();
      };
      win.speechSynthesis.speak(utterance);
      return true;
    } catch {
      speaking = false;
      fireOnEnd();
      notify();
      return false;
    }
  }

  function stopAllSpeech() {
    stopSpeaking(win);
    speaking = false;
    fireOnEnd();
    notify();
  }

  return {
    startListening,
    stopListening,
    toggleListening,
    speak,
    stopSpeaking: stopAllSpeech,
    getCapabilities() {
      return {
        sttSupported: isSpeechRecognitionSupported(win),
        ttsSupported: isSpeechSynthesisSupported(win),
        listening,
        speaking,
      };
    },
  };
}
