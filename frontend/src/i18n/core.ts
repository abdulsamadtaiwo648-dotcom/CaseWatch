// Site language: English is the source; Igbo, Hausa and Yorùbá are drafts that a native speaker must review.
// A missing translation falls back to English, so a new text never shows as a blank or a key.
export type SiteLanguage = "en" | "ig" | "ha" | "yo";

export const SITE_LANGUAGES: [SiteLanguage, string][] = [
  ["en", "English"],
  ["ig", "Igbo"],
  ["ha", "Hausa"],
  ["yo", "Yorùbá"],
];

const STORAGE_KEY = "casewatch-site-language";

export function savedSiteLanguage(): SiteLanguage {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (SITE_LANGUAGES.some(([code]) => code === stored)) return stored as SiteLanguage;
  } catch {
    // Storage blocked (private window): use English.
  }
  return "en";
}

export function saveSiteLanguage(language: SiteLanguage): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Storage blocked: the choice lasts only for this visit.
  }
}

// Each message key maps to its text in each language. `{name}` is filled in from the values given.
export type Messages = Record<string, string>;

export function translate(messages: Record<SiteLanguage, Messages>, language: SiteLanguage, key: string,
  values?: Record<string, string | number>): string {
  const text = messages[language]?.[key] ?? messages.en[key] ?? key;
  if (!values) return text;
  return text.replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? `{${name}}`));
}
