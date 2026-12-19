import { describe, it, expect } from "vitest";
import { namesFromText, showClockButton, storyFromMessages } from "./complaints";

describe("complaint chat rules", () => {
  it("shows the detention clock button only when the person may be held", () => {
    expect(showClockButton({ custody: true }, ["my brother was arrested"])).toBe(true);
    expect(showClockButton({ custody: false }, ["a police officer shouted at me"])).toBe(false);
  });

  it("does not show the clock button with no story to start from", () => {
    expect(showClockButton({ custody: true }, ["   "])).toBe(false);
    expect(showClockButton({ custody: true }, [])).toBe(false);
  });

  it("builds the story from the person's own messages, in order", () => {
    expect(storyFromMessages(["They took him.", "  ", "He is at the station."])).toBe("They took him.\nHe is at the station.");
  });

  it("splits typed names on commas", () => {
    expect(namesFromText("Tunde Ayodele,  Grace Eze, ")).toEqual(["Tunde Ayodele", "Grace Eze"]);
  });
});
