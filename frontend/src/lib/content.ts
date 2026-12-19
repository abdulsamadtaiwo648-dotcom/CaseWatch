// Text and field definitions copied from the design, plus the fields the API needs.
import type { Relation } from "../types";

// Labels are message keys (see src/i18n), translated where they are shown.
export const RELATIONS: [Relation, string][] = [
  ["family", "relation.family"],
  ["friend", "relation.friend"],
  ["lawyer", "relation.lawyer"],
  ["ngo", "relation.ngo"],
  ["myself", "relation.myself"],
];

export const STEP_NAMES = ["step.1", "step.2", "step.3", "step.4"] as const; // message keys, translated on screen

// Made-up sample story from the design. The backend has a matching sample answer for it.
export const SAMPLE_STORY = "Police arrest my brother Monday night for Tanke. Dem never carry am go court.";

// The design's answer choices for the yes/no facts. "unknown" is stored as no answer.
export type Answer = "yes" | "no" | "unknown";

export interface Details {
  arrest: string;
  arrestTime: string;
  placeOfArrest: string;
  place: string;
  charge: string;
  remand: string;
  court: string;
  capital: Answer;
  stillOnRemand: Answer;
  remandExtended: Answer;
  arrestRecorded: string;
  policeBailOrCourt: string;
  secondReview: string;
  showCause: string;
  arraignment: string;
  release: string;
}

export const EMPTY_DETAILS: Details = {
  arrest: "", arrestTime: "", placeOfArrest: "", place: "", charge: "", remand: "", court: "",
  capital: "unknown", stillOnRemand: "unknown", remandExtended: "unknown",
  arrestRecorded: "", policeBailOrCourt: "", secondReview: "", showCause: "", arraignment: "", release: "",
};

export const FIELD_HELP: Partial<Record<keyof Details, string>> = {
  arrest: "help.arrest",
  charge: "help.charge",
  remand: "help.remand",
  court: "help.court",
};

export const ANSWER_LABELS: [Answer, string][] = [["yes", "answer.yes"], ["no", "answer.no"], ["unknown", "answer.unknown"]];
