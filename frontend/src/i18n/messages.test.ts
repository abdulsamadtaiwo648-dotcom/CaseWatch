import { describe, it, expect } from "vitest";
import { MESSAGES } from "./messages";
import { SITE_LANGUAGES, translate, type SiteLanguage } from "./core";

const LANGS = SITE_LANGUAGES.map(([code]) => code) as SiteLanguage[];
const englishKeys = Object.keys(MESSAGES.en);
const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe("site translations", () => {
  for (const lang of LANGS.filter((l) => l !== "en")) {
    it(`${lang} has every English text`, () => {
      const missing = englishKeys.filter((key) => !(key in MESSAGES[lang]));
      expect(missing).toEqual([]);
    });

    it(`${lang} keeps the same {placeholders} as English`, () => {
      const wrong = englishKeys.filter((key) => {
        const text = MESSAGES[lang][key];
        return text !== undefined && JSON.stringify(placeholders(text)) !== JSON.stringify(placeholders(MESSAGES.en[key]));
      });
      expect(wrong).toEqual([]);
    });

    it(`${lang} has no text that is empty`, () => {
      const empty = Object.entries(MESSAGES[lang]).filter(([, text]) => text.trim() === "").map(([key]) => key);
      expect(empty).toEqual([]);
    });
  }

  it("keeps the law quotes out of the translations: no quoted section text is in the messages", () => {
    for (const lang of LANGS) {
      for (const text of Object.values(MESSAGES[lang])) {
        expect(text).not.toMatch(/Section \d+ of the Administration/);
      }
    }
  });
});

describe("translate", () => {
  it("returns the text for the chosen language", () => {
    expect(translate(MESSAGES, "ig", "nav.cases")).toBe("Ikpe m");
  });

  it("falls back to English when a text is missing", () => {
    expect(translate(MESSAGES, "ha", "not.a.key")).toBe("not.a.key");
  });

  it("fills in the values", () => {
    expect(translate(MESSAGES, "en", "step.of", { step: 2 })).toBe("Step 2 of 4");
    expect(translate(MESSAGES, "yo", "step.of", { step: 2 })).toBe("Igbesẹ̀ 2 nínú 4");
  });
});
