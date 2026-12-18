import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as api from "./api";

function mockFetch(status: number, body: unknown) {
  return vi.fn(async () => ({ ok: status >= 200 && status < 300, status, json: async () => body }));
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
    expect((globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0]).toBe("/cases/3/deadlines/acja_s296_2_extension/explain");
  });

  it("sends no rule id to draft for the first passed step", async () => {
    globalThis.fetch = mockFetch(200, {}) as unknown as typeof fetch;
    await api.draftRequest(3, null);
    const options = (globalThis.fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][1] as RequestInit;
    expect(JSON.parse(options.body as string)).toEqual({});
  });
});
