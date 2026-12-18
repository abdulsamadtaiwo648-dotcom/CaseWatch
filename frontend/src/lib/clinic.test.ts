import { describe, it, expect } from "vitest";
import { isClinicHelper } from "./clinic";

describe("isClinicHelper", () => {
  it("is true for a lawyer or an NGO", () => {
    expect(isClinicHelper("lawyer")).toBe(true);
    expect(isClinicHelper("ngo")).toBe(true);
  });

  it("is false for family, friends and everyone else, and when unknown", () => {
    for (const relation of ["family", "friend", "parent", "child", "sibling", "spouse", "myself", "other", null, undefined, ""]) {
      expect(isClinicHelper(relation)).toBe(false);
    }
  });
});
