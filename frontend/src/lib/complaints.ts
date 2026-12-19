// The complaint chat: the rules the page follows, kept in one place so they can be tested.
import type { ComplaintReply } from "../api";

// The detention-clock button shows only when the person may be held, and only with a story to start from.
export function showClockButton(reply: Pick<ComplaintReply, "custody">, personMessages: string[]): boolean {
  return reply.custody === true && personMessages.some((m) => m.trim().length > 0);
}

// The story sent to a new case: the person's own messages, in order.
export function storyFromMessages(personMessages: string[]): string {
  return personMessages.map((m) => m.trim()).filter(Boolean).join("\n");
}

// Names typed by the person: split on commas and trimmed, as the case flow does.
export function namesFromText(text: string): string[] {
  return text.split(",").map((s) => s.trim()).filter(Boolean);
}
