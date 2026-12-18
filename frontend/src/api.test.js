import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as api from "./api.js";

function mockFetch(status, body) {
  return vi.fn(async () => ({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }));
}

describe("api", () => {
  let original;
  beforeEach(() => { original = globalThis.fetch; });
  afterEach(() => { globalThis.fetch = original; });

  it("posts the story and names to the extract route", async () => {
    globalThis.fetch = mockFetch(200, { source: "sample", fields: {} });
    await api.extractStory("A story", ["Tunde"]);
    const [url, options] = globalThis.fetch.mock.calls[0];
    expect(url).toBe("/cases/extract");
    expect(options.method).toBe("POST");
    expect(JSON.parse(options.body)).toEqual({ story: "A story", names: ["Tunde"] });
  });

  it("uses the server's detail message when a call fails", async () => {
    globalThis.fetch = mockFetch(422, { detail: "no deadline has passed" });
    await expect(api.draftRequest(1)).rejects.toThrow("no deadline has passed");
  });

  it("encodes the rule id in the explain route", async () => {
    globalThis.fetch = mockFetch(200, {});
    await api.getExplanation(3, "acja_s296_2_extension");
    expect(globalThis.fetch.mock.calls[0][0]).toBe("/cases/3/deadlines/acja_s296_2_extension/explain");
  });

  it("sends no rule id when drafting for the first passed deadline", async () => {
    globalThis.fetch = mockFetch(200, {});
    await api.draftRequest(3);
    expect(JSON.parse(globalThis.fetch.mock.calls[0][1].body)).toEqual({});
  });

  it("calls the voice status route with GET", async () => {
    globalThis.fetch = mockFetch(200, { enabled: false });
    expect(await api.getVoiceStatus()).toEqual({ enabled: false });
    expect(globalThis.fetch.mock.calls[0][0]).toBe("/voice/status");
  });
});
