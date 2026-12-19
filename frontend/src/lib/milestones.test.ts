import { describe, it, expect } from "vitest";
import { buildMilestones } from "./milestones";
import type { Clock, ClockDeadline, SavedCase } from "../types";

function kase(overrides: Partial<SavedCase> = {}): SavedCase {
  return {
    id: 1, case_code: "SAMPLE-T-1", custody_status: "custody",
    arrest_date: "2026-03-03", arrest_time: null, court_appearance_date: null, remand_order_date: null, remand_review_date: null,
    arrest_recorded_date: null, police_bail_or_court_date: null, second_review_date: null,
    show_cause_hearing_date: null, arraignment_date: null, release_date: null,
    capital_offence: null, still_on_remand: null, remand_extended: null,
    is_sample: true, helper_relation: "family", ...overrides,
  };
}

function deadline(rule_id: string, overrides: Partial<ClockDeadline> = {}): ClockDeadline {
  return {
    rule_id, title: rule_id, source: "s", verified: false, status: "upcoming",
    deadline_date: "2026-05-03", completed_on: null, days_left: 20, days_overdue: 0, ...overrides,
  };
}

function clock(deadlines: ClockDeadline[]): Clock {
  return { case_id: 1, today: "2026-03-10", days_in_custody: 7, deadlines, notice: "n" };
}

describe("step 6: arrest recorded", () => {
  it("shows Unknown: ask the police station when the engine says unknown with that message", () => {
    const views = buildMilestones(kase(), clock([
      deadline("acja_s15_2_arrest_recorded", { status: "unknown", deadline_date: "2026-03-05", message: "Ask the police station" }),
    ]));
    expect(views[0].status).toBe("Unknown");
    expect(views[0].detail).toBe("Unknown: ask the police station");
  });

  it("shows the engine's result once a record date is entered", () => {
    const views = buildMilestones(kase({ arrest_recorded_date: "2026-03-04" }), clock([
      deadline("acja_s15_2_arrest_recorded", { status: "met", completed_on: "2026-03-04" }),
    ]));
    expect(views[0].status).toBe("On time");
    expect(views[0].detail).toBe("Met on 4 Mar 2026");
  });
});

describe("step 7: first remand order", () => {
  it("says Not started until the remand order date is given", () => {
    const views = buildMilestones(kase(), clock([]));
    expect(views[2].status).toBe("Not started");
    expect(views[2].detail).toBe("Not started: we need the remand order date");
  });

  it("counts from the remand order date once the server has the 14-day rule", () => {
    const views = buildMilestones(kase({ remand_order_date: "2026-03-06" }), clock([
      deadline("acja_s296_remand_14_days", { status: "upcoming", deadline_date: "2026-03-20", days_left: 10 }),
    ]));
    expect(views[2].status).toBe("On time");
    expect(views[2].dateLine).toBe("Deadline: 20 Mar 2026");
    expect(views[2].detail).toBe("10 days left");
  });
});

describe("the other steps", () => {
  it("keeps the police bail step off until the capital-offence answer is known", () => {
    expect(buildMilestones(kase(), clock([]))[1].detail).toMatch(/punishable by death/);
    expect(buildMilestones(kase({ capital_offence: true }), clock([]))[1].detail)
      .toBe("Does not apply: the charge is punishable by death.");
  });

  it("maps a missed date to Passed, with the days overdue in words", () => {
    const views = buildMilestones(kase({ arrest_recorded_date: "2026-03-09" }), clock([
      deadline("acja_s30_1_police_bail", { status: "passed", deadline_date: "2026-03-04", days_overdue: 6 }),
    ]));
    expect(views[1].status).toBe("Passed");
    expect(views[1].detail).toBe("6 days overdue");
  });

  it("shows the show-cause step from whichever show-cause rule the server returns", () => {
    const views = buildMilestones(kase(), clock([
      deadline("acja_s296_4_show_cause_after_extension", { status: "due soon", days_left: 2 }),
    ]));
    expect(views[4].status).toBe("Due soon");
    expect(views[4].detail).toBe("2 days left");
  });
});

describe("step 8: release", () => {
  it("is a seventh step, drawn from the release rule", () => {
    const views = buildMilestones(kase(), clock([deadline("acja_s296_6_release", { status: "upcoming", days_left: 30 })]));
    expect(views).toHaveLength(7);
    expect(views[6].title).toBe("Release");
    expect(views[6].ruleId).toBe("acja_s296_6_release");
  });

  it("says why it is not started when the release rule does not apply", () => {
    const views = buildMilestones(kase({ still_on_remand: true }), clock([]));
    expect(views[6].status).toBe("Not started");
    expect(views[6].detail).toBe("Not started: no release date on the record.");
  });
});
