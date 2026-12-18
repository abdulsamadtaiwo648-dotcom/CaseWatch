import { describe, it, expect } from "vitest";
import { chipFor, deadlineDetail, bannerFor } from "./status.js";

describe("status chips", () => {
  it("gives each engine status a word and a colour", () => {
    expect(chipFor("passed")).toEqual({ label: "Passed", tone: "red" });
    expect(chipFor("due soon")).toEqual({ label: "Due soon", tone: "amber" });
    expect(chipFor("met")).toEqual({ label: "Met", tone: "green" });
    expect(chipFor("met late")).toEqual({ label: "Met late", tone: "orange" });
    expect(chipFor("upcoming")).toEqual({ label: "Upcoming", tone: "blue" });
  });

  it("shows the engine's unknown as Not started in grey", () => {
    expect(chipFor("unknown")).toEqual({ label: "Not started", tone: "grey" });
    expect(chipFor("something new")).toEqual({ label: "Not started", tone: "grey" });
  });
});

describe("deadline detail", () => {
  it("counts days overdue for a passed deadline", () => {
    expect(deadlineDetail({ status: "passed", deadline_date: "2026-03-05", days_overdue: 5 }))
      .toBe("Deadline 2026-03-05: 5 days overdue");
  });

  it("uses the singular for one day", () => {
    expect(deadlineDetail({ status: "passed", deadline_date: "2026-03-05", days_overdue: 1 }))
      .toBe("Deadline 2026-03-05: 1 day overdue");
  });

  it("gives the completion date for met and met late", () => {
    expect(deadlineDetail({ status: "met", completed_on: "2026-03-20" })).toBe("Met on 2026-03-20");
    expect(deadlineDetail({ status: "met late", completed_on: "2026-05-04", deadline_date: "2026-05-03" }))
      .toBe("Met late on 2026-05-04; deadline was 2026-05-03");
  });
});

describe("clock banner", () => {
  it("is red when any deadline has passed", () => {
    const banner = bannerFor([{ status: "met" }, { status: "passed" }, { status: "passed" }]);
    expect(banner.tone).toBe("red");
    expect(banner.text).toBe("2 deadlines have passed. Check the actions.");
  });

  it("is amber when something is due soon and nothing has passed", () => {
    expect(bannerFor([{ status: "due soon" }]).tone).toBe("amber");
  });

  it("is green when nothing has passed or is due soon", () => {
    expect(bannerFor([{ status: "upcoming" }, { status: "met" }]).tone).toBe("green");
  });
});
