import { initNusaUiShell } from './modules/nusa-ui-shell.js?v=20260716-android-pwa-v1';
import { registerVitaNusaServiceWorker as registerPwaWorker } from './modules/pwa-install.js?v=20260716-android-pwa-v1';
import { initVitaCheck } from './modules/vitacheck.js?v=20260704-vitanusa-master-map-v1';
import { initVitaPath } from './modules/vitapath.js?v=20260704-vitanusa-master-map-v1';
import { initHalaqah } from './modules/halaqah.js?v=20260704-vitanusa-master-map-v1';
import { initPact } from './modules/pact.js?v=20260704-vitanusa-master-map-v1';
import { initMentorship } from './modules/mentorship.js?v=20260704-vitanusa-master-map-v1';
import { initJamaah } from './modules/jamaah.js?v=20260704-vitanusa-master-map-v1';
import { initCompetenceTree } from './modules/competence-tree.js?v=20260704-vitanusa-master-map-v1';
import { initQuranicReflection } from './modules/quranic-reflection.js?v=20260704-vitanusa-master-map-v1';
import { initAwarenessPrompts } from './modules/awareness-engine.js?v=20260704-vitanusa-master-map-v1';
import { initTadabburMalam } from './modules/tadabbur-malam.js?v=20261202-tadabbur-malam-v1';
import { initTransparencyLog } from './modules/transparency-log.js?v=20261203-transparency-log-v1';
import { initCosmicLaws } from './modules/cosmic-laws.js?v=20261203-cosmic-laws-v1';
import { multiplayerSync } from './modules/multiplayer-sync.js?v=20260704-vitanusa-master-map-v1';

const modules = [
  ['VitaNusa UI Shell', initNusaUiShell],
  ['VitaCheck', initVitaCheck],
  ['VitaPath', initVitaPath],
  ['Halaqah', initHalaqah],
  ['Pact', initPact],
  ['Mentorship', initMentorship],
  ['Jamaah', initJamaah],
  ['Competence Tree', initCompetenceTree],
  ['Quranic Reflection', initQuranicReflection],
  ['Awareness Prompts', initAwarenessPrompts],
  ['Tadabbur Malam', initTadabburMalam],
  ['Transparency Log', initTransparencyLog],
  ['Cosmic Laws', initCosmicLaws],
];

export function registerVitaNusaServiceWorker() {
  return registerPwaWorker();
}

function bootVitaNusa() {
  document.documentElement.classList.add('js-ready');

  for (const [name, init] of modules) {
    try {
      init();
    } catch (error) {
      console.warn('VitaNusa module failed:', name, error);
    }
  }

  registerVitaNusaServiceWorker();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', bootVitaNusa, { once: true });
} else {
  bootVitaNusa();
}