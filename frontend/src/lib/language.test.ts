import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { savedListenLanguage, saveListenLanguage } from "./language";

describe("Listen language", () => {
  const store = new Map<string, string>();

  beforeEach(() => {
    store.clear();
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => { store.set(key, value); },
      },
    });
  });

  afterEach(() => { vi.unstubAllGlobals(); });

  it("defaults to Pidgin when nothing is saved", () => {
    expect(savedListenLanguage()).toBe("pcm");
  });

  it("remembers the language the family chose", () => {
    saveListenLanguage("ha");
    expect(savedListenLanguage()).toBe("ha");
  });

  it("ignores a saved value that is not a supported language", () => {
    store.set("casewatch-listen-language", "fr");
    expect(savedListenLanguage()).toBe("pcm");
  });

  it("does not fail when storage is blocked", () => {
    vi.stubGlobal("window", {
      localStorage: {
        getItem: () => { throw new Error("blocked"); },
        setItem: () => { throw new Error("blocked"); },
      },
    });
    expect(savedListenLanguage()).toBe("pcm");
    expect(() => saveListenLanguage("yo")).not.toThrow();
  });
});
