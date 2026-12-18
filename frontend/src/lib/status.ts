// The design's four status labels, plus "Unknown" for the arrest-recorded step.
// The rules engine's six statuses map onto them here, so colour and words always agree.
import type { EngineStatus } from "../types";

export type DesignStatus = "Passed" | "Due soon" | "On time" | "Not started" | "Unknown";

export function statusFromEngine(status: EngineStatus): DesignStatus {
  switch (status) {
    case "passed":
    case "met late": // a missed date: shown as Passed, with the words "Met late" in the detail
      return "Passed";
    case "due soon":
      return "Due soon";
    case "met":
    case "upcoming":
      return "On time";
    default:
      return "Not started";
  }
}

// Tailwind classes from the design: the chip background and text, and the dot colour.
export const CHIP_CLASS: Record<DesignStatus, string> = {
  Passed: "bg-[#fcebea] text-[#af151b]",
  "Due soon": "bg-[#fff2d9] text-[#875100]",
  "On time": "bg-[#e5f4e9] text-[#136937]",
  "Not started": "bg-[#edf0f3] text-[#505969]",
  Unknown: "bg-[#edf0f3] text-[#505969]",
};

export const DOT_CLASS: Record<DesignStatus, string> = {
  Passed: "bg-[#C4161C]",
  "Due soon": "bg-[#B26B00]",
  "On time": "bg-[#137A3A]",
  "Not started": "bg-[#6B7280]",
  Unknown: "bg-[#6B7280]",
};

export const STATUS_HELP: Record<DesignStatus, string> = {
  Passed: "The date has gone by. Ask legal aid what to check next.",
  "Due soon": "The date is in the next few days.",
  "On time": "The step was recorded on time or its date is not close yet.",
  "Not started": "There’s no confirmed deadline to track for this step.",
  Unknown: "The record date is missing. Ask the police station for it.",
};

// Order used to sort My cases: most urgent first.
export const STATUS_ORDER_FOR_CASES: DesignStatus[] = ["Passed", "Due soon", "On time", "Not started"];
