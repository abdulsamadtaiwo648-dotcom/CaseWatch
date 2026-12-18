// Status words and colours. The words are always shown, so colour is never the only cue.
// The rules engine's "unknown" (no arrest date yet) is shown as "Not started".

export const STATUS_CHIPS = {
  passed: { label: "Passed", tone: "red" },
  "due soon": { label: "Due soon", tone: "amber" },
  "met late": { label: "Met late", tone: "orange" },
  met: { label: "Met", tone: "green" },
  upcoming: { label: "Upcoming", tone: "blue" },
  unknown: { label: "Not started", tone: "grey" },
};

export function chipFor(status) {
  return STATUS_CHIPS[status] || STATUS_CHIPS.unknown;
}

export function deadlineDetail(d) {
  const days = (n) => `${n} ${n === 1 ? "day" : "days"}`;
  switch (d.status) {
    case "passed":
      return `Deadline ${d.deadline_date}: ${days(d.days_overdue)} overdue`;
    case "due soon":
    case "upcoming":
      return `Deadline ${d.deadline_date}: ${days(d.days_left)} left`;
    case "met":
      return `Met on ${d.completed_on}`;
    case "met late":
      return `Met late on ${d.completed_on}; deadline was ${d.deadline_date}`;
    default:
      return "Needs the arrest date to work out this deadline";
  }
}

// One banner for the whole clock: the most urgent state wins.
export function bannerFor(deadlines) {
  const count = (s) => deadlines.filter((d) => d.status === s).length;
  if (count("passed")) {
    const n = count("passed");
    return { tone: "red", text: `${n} ${n === 1 ? "deadline has" : "deadlines have"} passed. Check the actions.` };
  }
  if (count("due soon")) {
    const n = count("due soon");
    return { tone: "amber", text: `${n} ${n === 1 ? "deadline is" : "deadlines are"} due soon.` };
  }
  return { tone: "green", text: "No deadline has passed yet." };
}
