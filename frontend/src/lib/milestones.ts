// The six steps on the clock, in the design's order. Each step is tied to rules.json rules.
// The screen never works out a date: it reads the deadline and status the server returns.
// Texts are message keys; buildMilestones takes the translator, and English is used when none is given.
import type { Clock, ClockDeadline, SavedCase } from "../types";
import { statusFromEngine, type DesignStatus } from "./status";
import { translate, type SiteLanguage } from "../i18n/core";
import { MESSAGES } from "../i18n/messages";

export type Translator = (key: string, values?: Record<string, string | number>) => string;

// English, used when a caller does not pass its translator (tests and the first render).
export const englishT: Translator = (key, values) => translate(MESSAGES, "en" as SiteLanguage, key, values);

export interface Milestone {
  title: string; // message key
  period: string; // message key, or "" for none
  summary: string; // message key
  ruleIds: string[]; // rules.json ids that can fill this step; the first one present is used
}

export const MILESTONES: Milestone[] = [
  { title: "ms.0.title", period: "ms.0.period", summary: "ms.0.summary", ruleIds: ["acja_s15_2_arrest_recorded"] },
  { title: "ms.1.title", period: "ms.1.period", summary: "ms.1.summary", ruleIds: ["acja_s30_1_police_bail"] },
  { title: "ms.2.title", period: "ms.2.period", summary: "ms.2.summary", ruleIds: ["acja_s296_remand_14_days"] },
  { title: "ms.3.title", period: "", summary: "ms.3.summary", ruleIds: ["acja_s296_2_extension"] },
  { title: "ms.4.title", period: "", summary: "ms.4.summary", ruleIds: ["acja_s296_4_show_cause_after_first_order", "acja_s296_4_show_cause_after_extension"] },
  { title: "ms.5.title", period: "", summary: "ms.5.summary", ruleIds: ["acja_s296_5_final_extension"] },
  { title: "ms.6.title", period: "", summary: "ms.6.summary", ruleIds: ["acja_s296_6_release"] },
];

export interface MilestoneView {
  index: number;
  title: string; // translated
  period: string; // translated
  summary: string; // translated
  status: DesignStatus;
  ruleId: string | null; // the rule behind this step, if the clock has one
  dateLine: string; // translated
  detail: string; // translated
}

// Month abbreviations stay in English in every language, as commonly written on Nigerian papers.
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatDate(iso: string | null | undefined, t: Translator = englishT): string {
  if (!iso) return t("date.notConfirmed");
  const [y, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}

function daysPhrase(n: number, t: Translator): string {
  return t(n === 1 ? "unit.day" : "unit.days", { n });
}

// What to say when the clock has no rule for a step: each reason is the one the family can act on.
function missingReason(index: number, kase: SavedCase, t: Translator): string {
  switch (index) {
    case 0:
      return t("detail.noArrest");
    case 1:
      return kase.capital_offence === true ? t("detail.doesNotApply") : t("detail.notPunishable");
    case 2:
      return t("detail.needRemandDate");
    case 6:
      return kase.still_on_remand === null ? t("detail.needStillOnRemand") : t("detail.noRelease");
    case 3:
      return kase.still_on_remand === null ? t("detail.needStillOnRemand") : t("detail.noExtension");
    default:
      return t("detail.noHearing");
  }
}

export function buildMilestones(kase: SavedCase, clock: Clock | null, t: Translator = englishT): MilestoneView[] {
  const byId = new Map<string, ClockDeadline>();
  clock?.deadlines.forEach((d) => byId.set(d.rule_id, d));

  return MILESTONES.map((step, index) => {
    const title = t(step.title);
    const period = step.period ? t(step.period) : "";
    const summary = t(step.summary);
    const found = step.ruleIds.map((id) => byId.get(id)).find((d): d is ClockDeadline => Boolean(d));
    if (!found) {
      return { index, title, period, summary, status: "Not started", ruleId: null, dateLine: "", detail: missingReason(index, kase, t) };
    }

    // Arrest recorded: with no record date, the engine says "passed". The screen says Unknown instead,
    // because the rules note says the family may simply not know. The engine itself is unchanged.
    if (index === 0 && found.status === "passed" && !kase.arrest_recorded_date) {
      return {
        index, title, period, summary, status: "Unknown", ruleId: found.rule_id,
        dateLine: t("dateline", { date: formatDate(found.deadline_date, t) }),
        detail: t("detail.unknownArrest"),
      };
    }

    const status = statusFromEngine(found.status);
    let detail = "";
    if (found.status === "passed") detail = t("detail.daysOverdue", { days: daysPhrase(found.days_overdue, t) });
    if (found.status === "met late") detail = t("detail.metLate", { date: formatDate(found.completed_on, t) });
    if (found.status === "due soon" || found.status === "upcoming") {
      detail = found.days_left === 0 ? t("detail.today") : t("detail.daysLeft", { days: daysPhrase(found.days_left ?? 0, t) });
    }
    if (found.status === "met") detail = t("detail.met", { date: formatDate(found.completed_on, t) });
    if (found.status === "unknown") detail = t("detail.needsDate");

    return {
      index, title, period, summary, status,
      ruleId: found.rule_id,
      dateLine: t("dateline", { date: formatDate(found.deadline_date, t) }),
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
