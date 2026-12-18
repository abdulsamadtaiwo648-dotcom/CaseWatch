// The six steps on the clock, in the design's order. Each step is tied to rules.json rules.
// The screen never works out a date: it reads the deadline and status the server returns.
import type { Clock, ClockDeadline, SavedCase } from "../types";
import { statusFromEngine, type DesignStatus } from "./status";

export interface Milestone {
  title: string;
  period: string;
  summary: string;
  ruleIds: string[]; // rules.json ids that can fill this step; the first one present is used
}

export const MILESTONES: Milestone[] = [
  {
    title: "Arrest recorded",
    period: "48 hours",
    summary: "The clock counts from the date and time the person was arrested. Check it with someone who was there or look for it on the arrest paperwork.",
    ruleIds: ["acja_s15_2_arrest_recorded"],
  },
  {
    title: "Police bail considered",
    period: "24 hours",
    summary: "If police cannot take someone arrested without a warrant to court within 24 hours, they may have to release the person on bail. There are exceptions. Legal aid can help check what applies.",
    ruleIds: ["acja_s30_1_police_bail"],
  },
  {
    title: "First remand order",
    period: "14 days",
    summary: "A remand order allows a person to be held while the case is reviewed. Ask for a copy of the order and confirm the next court date with a lawyer.",
    ruleIds: ["acja_s296_remand_14_days"],
  },
  {
    title: "Extension",
    period: "",
    summary: "An extension is not automatic. Ask a lawyer to check whether the court has made a new order.",
    ruleIds: ["acja_s296_2_extension"],
  },
  {
    title: "Show-cause hearing",
    period: "",
    summary: "At a show-cause hearing, the court can ask why the person should still be held.",
    ruleIds: ["acja_s296_4_show_cause_after_first_order", "acja_s296_4_show_cause_after_extension"],
  },
  {
    title: "Final extension",
    period: "",
    summary: "Ask legal aid to check any final extension against the exact dates in the court order.",
    ruleIds: ["acja_s296_5_final_extension"],
  },
  {
    title: "Release",
    period: "",
    summary: "If no good cause is shown, or the person is still on remand after the final extension, the person may have to be released. Ask legal aid to check the dates in the court orders.",
    ruleIds: ["acja_s296_6_release"],
  },
];

export interface MilestoneView {
  index: number;
  title: string;
  period: string;
  summary: string;
  status: DesignStatus;
  ruleId: string | null; // the rule behind this step, if the clock has one
  dateLine: string;
  detail: string;
}

const ENGLISH_DATE = new Intl.DateTimeFormat("en-NG", { day: "numeric", month: "short", year: "numeric" });

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "Date not confirmed";
  const [y, m, d] = iso.split("-").map(Number);
  return ENGLISH_DATE.format(new Date(y, m - 1, d));
}

function daysPhrase(n: number): string {
  return `${n} ${n === 1 ? "day" : "days"}`;
}

// What to say when the clock has no rule for a step: each reason is the one the family can act on.
function missingReason(index: number, kase: SavedCase): string {
  switch (index) {
    case 0:
      return "Arrest date not confirmed";
    case 1:
      return kase.capital_offence === true
        ? "Does not apply: the charge is punishable by death."
        : "Not started: we need to know if the charge is punishable by death.";
    case 2:
      return "Not started: we need the remand order date";
    case 6:
      return kase.still_on_remand === null
        ? "Not started: we need to know if the person is still on remand."
        : "Not started: no release date on the record.";
    case 3:
      return kase.still_on_remand === null
        ? "Not started: we need to know if the person is still on remand."
        : "Not started: no extension on the record.";
    default:
      return "Not started: no hearing date on the record.";
  }
}

export function buildMilestones(kase: SavedCase, clock: Clock | null): MilestoneView[] {
  const byId = new Map<string, ClockDeadline>();
  clock?.deadlines.forEach((d) => byId.set(d.rule_id, d));

  return MILESTONES.map((step, index) => {
    const found = step.ruleIds.map((id) => byId.get(id)).find((d): d is ClockDeadline => Boolean(d));
    if (!found) {
      return {
        index,
        title: step.title,
        period: step.period,
        summary: step.summary,
        status: "Not started",
        ruleId: null,
        dateLine: "",
        detail: missingReason(index, kase),
      };
    }

    // Arrest recorded: with no record date, the engine says "passed". The screen says Unknown instead,
    // because the rules note says the family may simply not know. The engine itself is unchanged.
    if (index === 0 && found.status === "passed" && !kase.arrest_recorded_date) {
      return {
        index,
        title: step.title,
        period: step.period,
        summary: step.summary,
        status: "Unknown",
        ruleId: found.rule_id,
        dateLine: `Deadline: ${formatDate(found.deadline_date)}`,
        detail: "Unknown: ask the police station",
      };
    }

    const status = statusFromEngine(found.status);
    let detail = "";
    if (found.status === "passed") detail = `${daysPhrase(found.days_overdue)} overdue`;
    if (found.status === "met late") detail = `Met late on ${formatDate(found.completed_on)}`;
    if (found.status === "due soon" || found.status === "upcoming") {
      detail = found.days_left === 0 ? "Today" : `${daysPhrase(found.days_left ?? 0)} left`;
    }
    if (found.status === "met") detail = `Met on ${formatDate(found.completed_on)}`;
    if (found.status === "unknown") detail = "Needs a date to work out this step";

    return {
      index,
      title: step.title,
      period: step.period,
      summary: step.summary,
      status,
      ruleId: found.rule_id,
      dateLine: `Deadline: ${formatDate(found.deadline_date)}`,
      detail,
    };
  });
}

// Banner numbers, from the same views so the header and the timeline never disagree.
export function summarise(views: MilestoneView[], clock: Clock | null) {
  const passed = views.filter((v) => v.status === "Passed").length;
  const overdue = clock ? Math.max(0, ...clock.deadlines.map((d) => d.days_overdue)) : 0;
  return { passed, overdue };
}
