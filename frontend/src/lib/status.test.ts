import { describe, it, expect } from "vitest";
import { statusFromEngine } from "./status";

describe("engine statuses map to the design's labels", () => {
  it("maps each engine status", () => {
    expect(statusFromEngine("passed")).toBe("Passed");
    expect(statusFromEngine("met late")).toBe("Passed");
    expect(statusFromEngine("due soon")).toBe("Due soon");
    expect(statusFromEngine("met")).toBe("On time");
    expect(statusFromEngine("upcoming")).toBe("On time");
    expect(statusFromEngine("unknown")).toBe("Not started");
  });
});
