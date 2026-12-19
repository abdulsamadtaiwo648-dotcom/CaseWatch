// The language context: App holds the chosen language, and every screen reads it with useT().
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { MESSAGES } from "./messages";
import { savedSiteLanguage, saveSiteLanguage, translate, type SiteLanguage } from "./core";

interface LanguageValue {
  language: SiteLanguage;
  setLanguage: (language: SiteLanguage) => void;
  t: (key: string, values?: Record<string, string | number>) => string;
}

const LanguageContext = createContext<LanguageValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<SiteLanguage>(savedSiteLanguage);
  const setLanguage = useCallback((next: SiteLanguage) => {
    setLanguageState(next);
    saveSiteLanguage(next);
    document.documentElement.lang = next === "en" ? "en" : next;
  }, []);
  const value = useMemo<LanguageValue>(() => ({
    language,
    setLanguage,
    t: (key, values) => translate(MESSAGES, language, key, values),
  }), [language, setLanguage]);
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

// Returns the text for a key in the chosen language. Used by every screen and component.
export function useT(): LanguageValue {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useT must be used inside LanguageProvider");
  return value;
}
