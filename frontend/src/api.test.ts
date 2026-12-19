import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as api from "./api";

function mockFetch(status: number, body: unknown) {
  return vi.fn(async (_input?: unknown, _init?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => body }));
}

describe("api", () => {
  let original: typeof fetch;
  beforeEach(() => { original = globalThis.fetch; });
  afterEach(() => { globalThis.fetch = original; });

  it("posts the story to the extract route", async () => {
    globalThis.fetch = mockFetch(200, {}) as unknown as typeof fetch;
    await api.extractStory("A story", ["Tunde"]);
    const [url, options] = (globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/cases/extract");
    expect(JSON.parse(options.body as string)).toEqual({ story: "A story", names: ["Tunde"] });
  });

  it("shows the server's detail message when a call fails", async () => {
    globalThis.fetch = mockFetch(422, { detail: "no passed deadline" }) as unknown as typeof fetch;
    await expect(api.draftRequest(1, null)).rejects.toThrow("no passed deadline");
  });

  it("encodes the rule id in the explain route", async () => {
    globalThis.fetch = mockFetch(200, {}) as unknown as typeof fetch;
    await api.getExplanation(3, "acja_s296_2_extension");
    expect((globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0]).toBe("/cases/3/deadlines/acja_s296_2_extension/explain?lang=en");
  });

  it("asks for the explanation in the chosen site language", async () => {
    globalThis.fetch = mockFetch(200, {}) as unknown as typeof fetch;
    await api.getExplanation(3, "acja_s15_2_arrest_recorded", "ig");
    expect((globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0]).toBe("/cases/3/deadlines/acja_s15_2_arrest_recorded/explain?lang=ig");
  });

  it("sends no rule id to draft for the first passed step", async () => {
    globalThis.fetch = mockFetch(200, {}) as unknown as typeof fetch;
    await api.draftRequest(3, null);
    const options = (globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][1] as RequestInit;
    expect(JSON.parse(options.body as string)).toEqual({});
  });
});

describe("device key", () => {
  let original: typeof fetch;
  beforeEach(() => { original = globalThis.fetch; });
  afterEach(() => { globalThis.fetch = original; });

  it("lists the voices from the server", async () => {
    const fetchMock = mockFetch(200, { voices: [{ id: "umar", name: "Umar", default: true }] });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    const body = await api.listVoices();
    expect(fetchMock.mock.calls[0][0]).toBe("/voice/voices");
    expect(body.voices[0].id).toBe("umar");
  });

  it("sends the chosen voice with Listen", async () => {
    const fetchMock = mockFetch(200, { stream_url: "https://example.invalid/x" });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    await api.textToSpeech("Your case has a court date.", "pcm", "idera");
    const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(JSON.parse(String(init.body))).toEqual({ text: "Your case has a court date.", target_language: "pcm", voice: "idera" });
  });

  it("leaves the voice out when none is chosen, so the default is used", async () => {
    const fetchMock = mockFetch(200, { stream_url: "https://example.invalid/x" });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    await api.textToSpeech("Hello.", "pcm", "");
    const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(JSON.parse(String(init.body))).not.toHaveProperty("voice");
  });

  it("sends the same X-Device-Key header on every backend call", async () => {
    const fetchMock = mockFetch(200, { cases: [] });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    await api.listCases();
    await api.listCases();
    const keys = fetchMock.mock.calls.map(([, init]) => new Headers((init as RequestInit | undefined)?.headers).get("X-Device-Key"));
    expect(keys[0]).toMatch(/^[0-9a-f]{48}$/);
    expect(keys[1]).toBe(keys[0]);
  });

  it("opens a case by posting its code and PIN to /cases/open, without any device key in the body", async () => {
    const fetchMock = mockFetch(200, { id: 7, case_code: "KW-0007" });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    await api.openCase("KW-0007", "4821");
    const [path, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(path).toBe("/cases/open");
    expect(init.method).toBe("POST");
    expect(JSON.parse(String(init.body))).toEqual({ case_code: "KW-0007", pin: "4821" });
  });
});
