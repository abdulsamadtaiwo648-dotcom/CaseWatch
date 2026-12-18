// Screen 3: the detention clock. Days in custody and the six steps come from GET /cases/{id}/clock,
// through the rule mapping in src/lib/milestones.ts.
import { useState } from "react";
import Icon from "../components/Icon";
import Chip from "../components/Chip";
import ClockArt from "../components/ClockArt";
import { DOT_CLASS, STATUS_HELP, type DesignStatus } from "../lib/status";
import { buildMilestones, summarise } from "../lib/milestones";
import type { Clock, SavedCase } from "../types";

const card = "rounded-xl border border-[#dce2e3] bg-white";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665]";
const secondary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-[#ccd6d8] bg-white px-2.5 py-2 text-center text-base font-semibold text-ink transition hover:bg-[#edf5f3]";
const STATUS_ORDER: DesignStatus[] = ["Passed", "Due soon", "On time", "Not started"];

interface Props {
  kase: SavedCase | null;
  clock: Clock | null;
  error: string;
  onRead: (index: number) => void;
  onAction: () => void;
  onNew: () => void;
}

export default function ClockScreen({ kase, clock, error, onRead, onAction, onNew }: Props) {
  const [expanded, setExpanded] = useState<number | null>(0);

  if (!kase) {
    return (
      <section className={`${card} p-5`} aria-labelledby="clock-title">
        <h1 id="clock-title" className="text-[28px] font-bold tracking-[-.035em]">No case yet</h1>
        <p className="mt-2 text-base text-muted">Start a case to see its detention clock.</p>
        <button type="button" className={`${primary} mt-4`} onClick={onNew}><Icon name="plus" />Start a case</button>
      </section>
    );
  }

  const views = buildMilestones(kase, clock);
  const { passed, overdue } = summarise(views, clock);
  const custody = clock?.days_in_custody ?? null;

  return (
    <>
      <section className="rounded-2xl bg-ink p-5 text-white sm:p-7">
        <div className="flex items-center justify-between gap-2">
          <span className="text-sm font-bold tracking-[.095em] text-[#b3e2d9] uppercase">{kase.case_code}</span>
          <span className="rounded-full bg-[#24354b] px-2.5 py-1 text-xs font-semibold text-[#e0e9f3]">Sample case</span>
        </div>
        <h1 id="clock-title" tabIndex={-1} className="mt-3 text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">
          {custody === null ? "Not in custody" : `Held for ${custody} ${custody === 1 ? "day" : "days"}`}
        </h1>
        <p className="mt-4 flex items-center gap-2 text-[22px] font-semibold text-[#c9f2e9]">
          <Icon name="clock" size={23} />
          {kase.arrest_date ? "Counted from the arrest date" : "Arrest date not confirmed"}
        </p>
        <p className="mt-1 text-sm text-[#c0cddd]">{clock ? `As of ${clock.today}.` : "Loading the clock…"}</p>
      </section>

      {error && <p role="alert" className="mt-4 font-semibold text-[#af151b]">{error}</p>}

      {passed > 0 && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-[#f1c5c5] bg-[#fcebea] px-4 py-3 text-[#af151b]">
          <Icon name="alert" />
          <div>
            <p className="text-base font-bold">{passed} {passed === 1 ? "deadline" : "deadlines"} passed{overdue > 0 && ` — ${overdue} ${overdue === 1 ? "day" : "days"} overdue`}</p>
            <p className="mt-1 text-sm">A passed date is a reason to follow up. It does not mean the person will be released automatically.</p>
          </div>
        </div>
      )}

      <h2 className="mt-6 text-2xl font-bold tracking-tight">Deadline timeline</h2>
      <p className="mt-1 text-base text-muted">Open any step to see what it means and what you could ask legal aid.</p>

      <details className={`${card} mt-3 px-3.5`}>
        <summary className="min-h-11 cursor-pointer py-2.5 text-base font-semibold text-[#096c6b]">What do the status labels mean?</summary>
        <dl className="space-y-2 border-t border-line py-3">
          {STATUS_ORDER.map((status) => (
            <div key={status} className="grid grid-cols-[max-content_1fr] items-start gap-2">
              <dt className="w-[92px]"><Chip status={status} /></dt>
              <dd className="text-sm leading-snug text-muted">{STATUS_HELP[status]}</dd>
            </div>
          ))}
        </dl>
      </details>

      <ol className="mt-4 space-y-3 border-l border-[#cbdad6] pl-4">
        {views.map((view) => {
          const open = expanded === view.index;
          return (
            <li key={view.title} className={`relative ${card} px-3.5 pt-3.5 sm:px-4`}>
              <span aria-hidden="true" className={`absolute top-5 -left-[22px] size-2.5 rounded-full ring-4 ring-paper ${DOT_CLASS[view.status]}`} />
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h3 className="text-base font-bold">
                  {view.title}{view.period && <span className="block font-normal text-muted sm:inline"> ({view.period})</span>}
                </h3>
                <Chip status={view.status} />
              </div>
              <p className="mt-1 text-base text-muted">
                {view.dateLine}
                {view.dateLine && view.detail && <span> · </span>}
                {view.detail}
              </p>
              <button type="button" className={link} aria-expanded={open} aria-controls={`milestone-${view.index}`}
                onClick={() => setExpanded(open ? null : view.index)}>
                What does this mean?
                <span className={open ? "rotate-180" : ""}><Icon name="chevron" size={16} /></span>
              </button>
              <div id={`milestone-${view.index}`} hidden={!open} className="border-t border-line py-3">
                <p className="text-base leading-relaxed text-muted">{view.summary}</p>
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <button type="button" className={secondary} onClick={() => onRead(view.index)}>Read the law</button>
                  <button type="button" className={primary} onClick={onAction}>What can I do?</button>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
      <ClockArt />
    </>
  );
}
