// Only a lawyer or an NGO helper works in a clinic workspace. Other helpers do not see that label.
export function isClinicHelper(relation: string | null | undefined): boolean {
  return relation === "lawyer" || relation === "ngo";
}
