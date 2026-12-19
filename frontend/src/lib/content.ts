// Text and field definitions copied from the design, plus the fields the API needs.
import type { Relation } from "../types";

export const RELATIONS: [Relation, string][] = [
  ["family", "Family"],
  ["friend", "Friend"],
  ["lawyer", "Lawyer / law clinic"],
  ["ngo", "NGO"],
  ["myself", "Myself"],
];

export const STEP_NAMES = ["Tell your story", "Check the details", "Understand the law", "Get help"] as const;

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
  arrest: "When the person was first taken into custody. Only enter a date you know.",
  charge: "What the police say the person is accused of, if they’ve told you.",
  remand: "The date a court ordered the person to be kept in custody.",
  court: "The date the person is expected back in court.",
};

export const ANSWER_LABELS: [Answer, string][] = [["yes", "Yes"], ["no", "No"], ["unknown", "Not sure"]];
