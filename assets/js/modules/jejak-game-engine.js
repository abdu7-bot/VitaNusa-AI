/**
 * VitaGame Jejak Amanah — Game Engine (foundation layer)
 *
 * Self-contained, dependency-free ES module. Handles state, scoring,
 * streak, achievements, timer, persistence with schema versioning,
 * export/import of progress, and sound (Web Audio API, no external files).
 * Emits custom DOM events so any UI layer (HTML page, component, etc.)
 * can drive it without touching internal logic.
 */

const STORAGE_KEY = 'vitanusa:jejak-amanah:v3';
const STORAGE_VERSION = 3;
const SAVE_SLOTS = 3;

const DIFFICULTY = {
  easy:   { label: 'Mudah',   timeLimit: 9999, multiplier: 1.0,   streakBonus: 2 },
  medium: { label: 'Sedang',  timeLimit: 20,   multiplier: 1.2,   streakBonus: 3 },
  hard:   { label: 'Sulit',   timeLimit: 12,   multiplier: 1.5,   streakBonus: 5 },
};

const TYPE_LABELS = {
  amanah: 'Keputusan Amanah',
  'hati-hati': 'Hati-hati / Tabayyun',
  beresiko: 'Beresiko',
};

function clamp(n, lo, hi) {
  if (lo > hi) return lo;
  return Math.min(Math.max(n, lo), hi);
}

function shallowClone(obj) {
  if (obj === null || typeof obj !== 'object') return obj;
  if (Array.isArray(obj)) return obj.map(shallowClone);
  const out = {};
  for (const k of Object.keys(obj)) out[k] = shallowClone(obj[k]);
  return out;
}

/* ---------- Sound (Web Audio API, no external files) ---------- */
const AudioCtx = typeof window !== 'undefined' ? (window.AudioContext || window.webkitAudioContext) : null;
let audioCtx = null;
let soundOn = true;

function ensureAudio() {
  if (!audioCtx && AudioCtx) {
    try { audioCtx = new AudioCtx(); } catch (e) { audioCtx = null; }
  }
  return audioCtx;
}

function playTone(type, freq, dur, vol = 0.06) {
  if (!soundOn || !ensureAudio()) return;
  const t = audioCtx.currentTime;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  gain.gain.setValueAtTime(vol, t);
  gain.gain.exponentialRampToValueAtTime(0.001, t + dur);
  osc.connect(gain); gain.connect(audioCtx.destination);
  osc.start(t); osc.stop(t + dur);
}

const sfx = {
  click: () => playTone('square', 660, .06, .04),
  correct: () => { playTone('sine', 880, .12, .07); playTone('sine', 1046, .12, .06); },
  wrong: () => playTone('sawtooth', 220, .25, .05),
  neutral: () => playTone('sine', 520, .1, .05),
  level: () => { playTone('sine', 660, .1, .06); playTone('sine', 990, .12, .06); },
  confetti: () => { for (let i = 0; i < 4; i++) setTimeout(() => playTone('sine', 700 + i * 120, .08, .05), i * 60); },
  button: () => playTone('square', 500, .05, .03),
};

class GameEngine {
  constructor({ chapters = [], storageKey = STORAGE_KEY, saveSlot = 1, onEvent } = {}) {
    this.chapters = chapters;
    this.storageKey = `${storageKey}:slot${clamp(saveSlot, 1, SAVE_SLOTS)}`;
    this.saveSlot = clamp(saveSlot, 1, SAVE_SLOTS);
    this.onEvent = onEvent || (() => {});

    this.state = this._initialState();
    this._timerId = null;
    this._boundAutoWrong = null;

    // Bind methods so UI can pass them directly as handlers.
    this.startGame = this.startGame.bind(this);
    this.resetAll = this.resetAll.bind(this);
    this.selectChapter = this.selectChapter.bind(this);
    this.loadScene = this.loadScene.bind(this);
    this.nextScene = this.nextScene.bind(this);
    this.answer = this.answer.bind(this);
    this.exportProgress = this.exportProgress.bind(this);
    this.importProgress = this.importProgress.bind(this);
    this.importState = this.importState.bind(this);
    this.setDifficulty = this.setDifficulty.bind(this);
    this.setSound = this.setSound.bind(this);
    this.setSave = this.setSave.bind(this);
    this.setSaveSlot = this.setSaveSlot.bind(this);
    this.getState = this.getState.bind(this);
    this.playSfx = this.playSfx.bind(this);
    this.getSaveSlots = this.getSaveSlots.bind(this);
  }

  /* ---------- State ---------- */
  _initialState() {
    return {
      version: STORAGE_VERSION,
      started: false,
      chapterIndex: 0,
      sceneIndex: 0,
      score: 0,
      streak: 0,
      maxStreak: 0,
      correct: 0,
      correctTotal: 0,
      answered: false,
      chapterScores: {},
      chapterTotal: {},
      chaptersUnlocked: 1,
      difficulty: 'medium',
      soundOn: true,
      saveOn: true,
      timerOn: false,
      timeLeft: 0,
      startTime: null,
      totalTime: 0,
      emergencyCorrect: 0,
      finished: false,
      achievementsDone: [],
      sessions: 0,
      lastPlayedAt: null,
    };
  }

  _emit(type, detail = {}) {
    this.onEvent({ type, ...detail });
    try {
      window.dispatchEvent(new CustomEvent(`jejak:${type}`, { detail }));
    } catch (e) { /* DOM may not be available in tests */ }
  }

  /* ---------- Sound control ---------- */
  setSound(on) {
    soundOn = Boolean(on);
    this.state.soundOn = soundOn;
    this.saveState();
    this._emit('sound-changed', { soundOn: this.state.soundOn });
  }

  playSfx(name) {
    if (sfx[name]) sfx[name]();
  }

  /* ---------- Save slots ---------- */
  setSaveSlot(slot) {
    const s = clamp(slot, 1, SAVE_SLOTS);
    if (s === this.saveSlot) return false;
    this.saveSlot = s;
    this.storageKey = `${STORAGE_KEY.split(':slot')[0]}:slot${s}`;
    this.loadState();
    this._emit('save-slot-changed', { saveSlot: this.saveSlot });
    return true;
  }

  getSaveSlots() {
    const slots = [];
    for (let i = 1; i <= SAVE_SLOTS; i += 1) {
      const key = `${STORAGE_KEY.split(':slot')[0]}:slot${i}`;
      try {
        const raw = localStorage.getItem(key);
        slots.push({ slot: i, hasSave: !!raw, version: raw ? JSON.parse(raw).version : null });
      } catch (e) {
        slots.push({ slot: i, hasSave: false, version: null });
      }
    }
    return slots;
  }

  /* ---------- Persistence (versioned + schema-safe) ---------- */
  _defaultPersistable() {
    return {
      version: STORAGE_VERSION,
      chaptersUnlocked: this.state.chaptersUnlocked,
      score: this.state.score,
      correctTotal: this.state.correctTotal,
      maxStreak: this.state.maxStreak,
      chapterScores: this.state.chapterScores,
      chapterTotal: this.state.chapterTotal,
      soundOn: this.state.soundOn,
      difficulty: this.state.difficulty,
      achievementsDone: this.state.achievementsDone || [],
      sessions: this.state.sessions,
      lastPlayedAt: this.state.lastPlayedAt,
    };
  }

  saveState() {
    if (!this.state.saveOn) return;
    try {
      localStorage.setItem(this.storageKey, JSON.stringify(this._defaultPersistable()));
    } catch (e) { /* ignore storage errors */ }
  }

  loadState() {
    try {
      const raw = localStorage.getItem(this.storageKey);
      if (!raw) return false;
      const parsed = JSON.parse(raw);
      if (!parsed || parsed.version !== STORAGE_VERSION) return false;
      this.state.chaptersUnlocked = this.chapters.length > 0
        ? clamp(parsed.chaptersUnlocked || 1, 1, this.chapters.length)
        : (parsed.chaptersUnlocked || 1);
      this.state.score = Number.isFinite(parsed.score) ? parsed.score : 0;
      this.state.correctTotal = Number.isFinite(parsed.correctTotal) ? parsed.correctTotal : 0;
      this.state.maxStreak = Number.isFinite(parsed.maxStreak) ? parsed.maxStreak : 0;
      this.state.chapterScores = typeof parsed.chapterScores === 'object' ? parsed.chapterScores : {};
      this.state.chapterTotal = typeof parsed.chapterTotal === 'object' ? parsed.chapterTotal : {};
      this.state.soundOn = parsed.soundOn !== false;
      this.state.difficulty = DIFFICULTY[parsed.difficulty] ? parsed.difficulty : 'medium';
      this.state.achievementsDone = Array.isArray(parsed.achievementsDone) ? parsed.achievementsDone : [];
      this.state.sessions = Number.isFinite(parsed.sessions) ? parsed.sessions : 0;
      this.state.lastPlayedAt = parsed.lastPlayedAt || null;
      return true;
    } catch (e) { return false; }
  }

  exportProgress() {
    return JSON.stringify(this._defaultPersistable());
  }

  importProgress(json) {
    try {
      const parsed = JSON.parse(json);
      if (!parsed || parsed.version !== STORAGE_VERSION) return false;
      Object.assign(this.state, {
        chaptersUnlocked: this.chapters.length > 0
          ? clamp(parsed.chaptersUnlocked || 1, 1, this.chapters.length)
          : (parsed.chaptersUnlocked || 1),
        score: Number.isFinite(parsed.score) ? parsed.score : 0,
        correctTotal: Number.isFinite(parsed.correctTotal) ? parsed.correctTotal : 0,
        maxStreak: Number.isFinite(parsed.maxStreak) ? parsed.maxStreak : 0,
        chapterScores: typeof parsed.chapterScores === 'object' ? parsed.chapterScores : {},
        chapterTotal: typeof parsed.chapterTotal === 'object' ? parsed.chapterTotal : {},
        soundOn: parsed.soundOn !== false,
        difficulty: DIFFICULTY[parsed.difficulty] ? parsed.difficulty : 'medium',
        achievementsDone: Array.isArray(parsed.achievementsDone) ? parsed.achievementsDone : [],
        sessions: Number.isFinite(parsed.sessions) ? parsed.sessions : 0,
        lastPlayedAt: parsed.lastPlayedAt || null,
      });
      this.saveState();
      this._emit('progress-imported');
      return true;
    } catch (e) { return false; }
  }

  /** Terima state dari luar (mis. UI layer) dan persistenkan dengan versi skema. */
  importState(externalState) {
    Object.assign(this.state, externalState, { version: STORAGE_VERSION });
    this.saveState();
    this._emit('state-synced');
  }

  resetProgress() {
    this.state.chaptersUnlocked = 1;
    this.state.score = 0;
    this.state.correctTotal = 0;
    this.state.maxStreak = 0;
    this.state.chapterScores = {};
    this.state.chapterTotal = {};
    this.state.achievementsDone = [];
    this.saveState();
    this._emit('progress-reset');
  }

  /* ---------- Game flow ---------- */
  startGame() {
    if (this.state.finished && this.sceneIndex >= this._currentChapter().scenes.length) {
      this.state = this._initialState();
      this.state.started = true;
      this.state.startTime = Date.now();
      this.saveState();
    } else {
      this.state.started = true;
      this.state.startTime = Date.now();
    }
    this.state.sessions = (this.state.sessions || 0) + 1;
    this.state.lastPlayedAt = Date.now();
    this.saveState();
    this._emit('game-started', { chapterIndex: this.state.chapterIndex });
    return this.getState();
  }

  resetAll() {
    this._clearTimer();
    this.state = this._initialState();
    this.state.started = true;
    this.state.startTime = Date.now();
    this.saveState();
    this._emit('game-reset');
    return this.getState();
  }

  selectChapter(index) {
    if (index >= this.state.chaptersUnlocked) return false;
    this.state.chapterIndex = index;
    this.state.sceneIndex = 0;
    this.state.answered = false;
    this.state.timerOn = false;
    this._clearTimer();
    this._emit('chapter-selected', { chapterIndex: index });
    this.loadScene();
    return true;
  }

  loadScene() {
    const chap = this._currentChapter();
    const scene = chap.scenes[this.state.sceneIndex];
    if (!scene) { this.finishChapter(); return this.getState(); }
    this.state.answered = false;
    this.state.timerOn = true;
    this._startTimer();
    this._emit('scene-loaded', { chapterIndex: this.state.chapterIndex, sceneIndex: this.state.sceneIndex, scene });
    return this.getState();
  }

  nextScene() {
    if (!this.state.started || !this.state.answered) return false;
    this.state.sceneIndex += 1;
    const chap = this._currentChapter();
    if (this.state.sceneIndex >= chap.scenes.length) {
      this.finishChapter();
      return this.getState();
    }
    this.state.answered = false;
    this.loadScene();
    return true;
  }

  answer(choice) {
    if (!this.state.started || this.state.answered) return null;
    const chap = this._currentChapter();
    const scene = chap.scenes[this.state.sceneIndex];
    const picked = scene.choices.find((c) => c.value === choice);
    const isCorrect = choice === 'amanah';
    const base = picked ? picked.points : 0;
    const mult = DIFFICULTY[this.state.difficulty].multiplier;
    const streakBonus = isCorrect ? DIFFICULTY[this.state.difficulty].streakBonus * (this.state.streak + 1) : 0;
    const points = Math.round((base + streakBonus) * mult);

    if (isCorrect) {
      this.state.streak += 1;
      if (this.state.streak > this.state.maxStreak) this.state.maxStreak = this.state.streak;
      this.state.correct += 1;
      this.state.correctTotal += 1;
      this.state.score += points;
      if (chap.id === 'bab1') this.state.emergencyCorrect += 1;
    } else {
      this.state.streak = 0;
      this.state.score += Math.round(points * 0.3);
    }

    this.state.answered = true;
    this.state.chapterTotal[chap.id] = (this.state.chapterTotal[chap.id] || 0) + 1;
    if (isCorrect) this.state.chapterScores[chap.id] = (this.state.chapterScores[chap.id] || 0) + 1;

    this._clearTimer();
    this.saveState();
    this._checkAchievements();
    this._emit('answer-submitted', {
      choice,
      isCorrect,
      picked,
      points,
      streak: this.state.streak,
      score: this.state.score,
    });
    return this.getState();
  }

  finishChapter() {
    this.state.started = false;
    this._clearTimer();
    const chap = this._currentChapter();
    const total = chap.scenes.length;
    const done = this.state.chapterTotal[chap.id] || 0;
    const score = this.state.chapterScores[chap.id] || 0;

    if (this.state.chapterIndex + 1 < this.chapters.length && this.state.chaptersUnlocked <= this.state.chapterIndex + 1) {
      this.state.chaptersUnlocked = this.state.chapterIndex + 1;
      this.saveState();
      this._emit('chapter-unlocked', { nextChapter: this.state.chapterIndex + 1 });
    }

    this._emit('chapter-finished', {
      chapter: chap,
      score: this.state.score,
      correct: score,
      total,
      grade: this.getGrade(),
    });
    return this.getState();
  }

  getGrade() {
    const pct = this.state.correctTotal > 0 ? (this.state.correct / Math.max(this.state.correctTotal, 1)) : 0;
    if (pct >= 0.85) return { letter: 'A', key: 'a' };
    if (pct >= 0.65) return { letter: 'B', key: 'b' };
    if (pct >= 0.45) return { letter: 'C', key: 'c' };
    return { letter: 'D', key: 'd' };
  }

  /* ---------- Settings ---------- */
  setDifficulty(difficulty) {
    if (!DIFFICULTY[difficulty]) return false;
    this.state.difficulty = difficulty;
    this.saveState();
    this._emit('difficulty-changed', { difficulty });
    return true;
  }

  setSave(on) {
    this.state.saveOn = Boolean(on);
    this.saveState();
    this._emit('save-changed', { saveOn: this.state.saveOn });
  }

  /* ---------- Timer ---------- */
  _startTimer() {
    this._clearTimer();
    if (!this.state.timerOn) return;
    const limit = DIFFICULTY[this.state.difficulty].timeLimit;
    this.state.timeLeft = limit;
    this._boundAutoWrong = () => this._autoWrong();
    this._timerId = setInterval(() => {
      this.state.timeLeft -= 1;
      this._emit('timer-tick', { timeLeft: this.state.timeLeft });
      if (this.state.timeLeft <= 0) {
        this._clearTimer();
        this._autoWrong();
      }
    }, 1000);
  }

  _clearTimer() {
    if (this._timerId) { clearInterval(this._timerId); this._timerId = null; }
    this._boundAutoWrong = null;
  }

  _autoWrong() {
    if (this.state.answered || !this.state.started) return;
    const chap = this._currentChapter();
    const scene = chap.scenes[this.state.sceneIndex];
    const picked = scene.choices.find((c) => c.value === 'beresiko');
    this.state.answered = true;
    this.state.streak = 0;
    this.state.chapterTotal[chap.id] = (this.state.chapterTotal[chap.id] || 0) + 1;
    this.saveState();
    this._clearTimer();
    this._emit('answer-submitted', {
      choice: 'beresiko',
      isCorrect: false,
      picked,
      points: 0,
      streak: 0,
      score: this.state.score,
      reason: 'waktu-habis',
    });
  }

  pauseTimer() { this._clearTimer(); }
  resumeTimer() { this._startTimer(); }

  /* ---------- Achievements ---------- */
  _checkAchievements() {
    const newly = [];
    for (const a of this._achievements()) {
      if (this.state.achievementsDone.includes(a.id)) continue;
      if (a.test(this.state)) {
        this.state.achievementsDone.push(a.id);
        newly.push(a);
      }
    }
    if (newly.length) {
      this.saveState();
      this._emit('achievements-unlocked', { achievements: newly });
    }
    return newly;
  }

  _achievements() {
    return [
      { id: 'first',   test: (g) => g.correctTotal >= 1 },
      { id: 'streak3', test: (g) => g.maxStreak >= 3 },
      { id: 'perfect1', test: (g) => (g.chapterScores['bab1']||0) === (g.chapterTotal['bab1']||0) && (g.chapterTotal['bab1']||0) > 0 },
      { id: 'all',     test: (g) => g.chaptersUnlocked >= this.chapters.length },
      { id: 'survivor',test: (g) => g.emergencyCorrect >= 2 },
      { id: 'master5', test: (g) => (g.chapterScores['bab5']||0) === (g.chapterTotal['bab5']||0) && (g.chapterTotal['bab5']||0) > 0 },
      { id: 'master6', test: (g) => (g.chapterScores['bab6']||0) === (g.chapterTotal['bab6']||0) && (g.chapterTotal['bab6']||0) > 0 },
      { id: 'master7', test: (g) => (g.chapterScores['bab7']||0) === (g.chapterTotal['bab7']||0) && (g.chapterTotal['bab7']||0) > 0 },
      { id: 'master8', test: (g) => (g.chapterScores['bab8']||0) === (g.chapterTotal['bab8']||0) && (g.chapterTotal['bab8']||0) > 0 },
    ];
  }

  getState() {
    return shallowClone(this.state);
  }

  _currentChapter() {
    return this.chapters[this.state.chapterIndex];
  }
}

if (typeof window !== 'undefined') {
  window.VitaGameJekakAmanahEngine = GameEngine;
}

export { GameEngine, DIFFICULTY, TYPE_LABELS, STORAGE_KEY, STORAGE_VERSION, SAVE_SLOTS };
