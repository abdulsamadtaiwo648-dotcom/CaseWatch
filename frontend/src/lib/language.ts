// The language the family hears when they press Listen. The choice is kept in this browser only.
import type { VoiceLanguage } from "../types";

export const LISTEN_LANGUAGES: [VoiceLanguage, string][] = [
  ["pcm", "Pidgin"],
  ["yo", "Yorùbá"],
  ["ha", "Hausa"],
  ["ig", "Igbo"],
];

const STORAGE_KEY = "casewatch-listen-language";
const DEFAULT_LANGUAGE: VoiceLanguage = "pcm";

export function savedListenLanguage(): VoiceLanguage {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (LISTEN_LANGUAGES.some(([code]) => code === stored)) return stored as VoiceLanguage;
  } catch {
    // Storage blocked (private window): use the default.
  }
  return DEFAULT_LANGUAGE;
}

export function saveListenLanguage(language: VoiceLanguage): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Storage blocked: the choice lasts only for this visit.
  }
}
