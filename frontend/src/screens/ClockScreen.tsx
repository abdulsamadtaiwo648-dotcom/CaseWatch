// Screen 3: the detention clock. Days in custody and the six steps come from GET /cases/{id}/clock,
// through the rule mapping in src/lib/milestones.ts.
import { useEffect, useState } from "react";
import Icon from "../components/Icon";
import Chip from "../components/Chip";
import ClockArt from "../components/ClockArt";
import { DOT_CLASS, type DesignStatus } from "../lib/status";
import { useT } from "../i18n";
import { getComingUp, type ComingUp } from "../api";
import { formatDate } from "../lib/milestones";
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

// "1 day" or "5 days", in the chosen language.
function daysPhrase(n: number, t: (key: string, values?: Record<string, string | number>) => string): string {
  return t(n === 1 ? "unit.day" : "unit.days", { n });
}

function ComingUpAlert({ item, t }: { item: ComingUp; t: (key: string, values?: Record<string, string | number>) => string }) {
  const [copyStatus, setCopyStatus] = useState<string | null>(null);

  async function copyLetter() {
    try {
      await navigator.clipboard.writeText(item.letter.text);
      setCopyStatus(t("coming.copied"));
    } catch {
      setCopyStatus(t("coming.copyFailed"));
    }
  }

  return (
    <section role="alert" aria-label={t("coming.title")} className="mb-4 rounded-2xl border border-[#e7b64d] bg-[#fff6e2] p-4 text-[#5c3b00] sm:p-5">
      <p className="text-sm font-bold tracking-[.095em] uppercase">{t("coming.title")}</p>
      <p className="mt-1 text-lg font-bold">
        {item.what ?? t("coming.endsOn", { title: item.title, date: formatDate(item.deadline_date) })}
      </p>
      <p className="mt-1 text-base">
        {item.hours_left <= 0 ? t("coming.today") : t("coming.hoursLeft", { hours: item.hours_left })} · {formatDate(item.deadline_date)}
      </p>
      <p className="mt-2 text-base">
        <strong>{t("coming.action")}:</strong> {item.action ?? t(item.action_key ?? "coming.genericAction")}
      </p>
      {item.label && <p className="mt-2 text-xs">{item.label}</p>}
      <details className="mt-3">
        <summary className="cursor-pointer text-base font-semibold">{t("coming.letter")}</summary>
        <p className="mt-2 text-xs font-semibold">{item.letter.label}</p>
        <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-white/70 p-3 text-sm text-[#2b1d00]">{item.letter.text}</pre>
        <button type="button" className="mt-2 rounded-full border border-[#b8862a] px-4 py-2 text-sm font-semibold" onClick={copyLetter}>
          {t("coming.copy")}
        </button>
        {copyStatus && <p className="mt-2 text-xs" role="status">{copyStatus}</p>}
      </details>
    </section>
  );
}

export default function ClockScreen({ kase, clock, error, onRead, onAction, onNew }: Props) {
  const [expanded, setExpanded] = useState<number | null>(0);
  const { t, language } = useT();
  const [coming, setComing] = useState<ComingUp[]>([]);

  useEffect(() => {
    setComing([]); // the last case's alerts must not show while this case's are loading
    if (!kase) return;
    let cancelled = false;
    getComingUp(kase.id, language)
      .then((data) => { if (!cancelled) setComing(data.coming_up); })
      .catch(() => { if (!cancelled) setComing([]); }); // the alarm is extra: the clock still works without it
    return () => { cancelled = true; };
  }, [kase, clock, language]);

  if (!kase) {
    return (
      <section className={`${card} p-5`} aria-labelledby="clock-title">
        <h1 id="clock-title" className="text-[28px] font-bold tracking-[-.035em]">{t("clock.noCase")}</h1>
        <p className="mt-2 text-base text-muted">{t("clock.startToSee")}</p>
        <button type="button" className={`${primary} mt-4`} onClick={onNew}><Icon name="plus" />{t("clock.startCase")}</button>
      </section>
    );
  }

  const views = buildMilestones(kase, clock, t);
  const { passed, overdue } = summarise(views, clock);
  const custody = clock?.days_in_custody ?? null;

  return (
    <>
      {coming.map((item) => (
        <ComingUpAlert key={item.rule_id} item={item} t={t} />
      ))}
      <section className="rounded-2xl bg-ink p-5 text-white sm:p-7">
        <div className="flex items-center justify-between gap-2">
          <span className="text-sm font-bold tracking-[.095em] text-[#b3e2d9] uppercase">{kase.case_code}</span>
          <span className="rounded-full bg-[#24354b] px-2.5 py-1 text-xs font-semibold text-[#e0e9f3]">{t("clock.sample")}</span>
        </div>
        <h1 id="clock-title" tabIndex={-1} className="mt-3 text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">
          {custody === null ? t("clock.notInCustody") : t("clock.heldFor", { days: daysPhrase(custody, t) })}
        </h1>
        <p className="mt-4 flex items-center gap-2 text-[22px] font-semibold text-[#c9f2e9]">
          <Icon name="clock" size={23} />
          {kase.arrest_date ? t("clock.countedFrom") : t("clock.arrestNotConfirmed")}
        </p>
        <p className="mt-1 text-sm text-[#c0cddd]">{clock ? t("clock.asOf", { date: clock.today }) : t("clock.loading")}</p>
      </section>

      {error && <p role="alert" className="mt-4 font-semibold text-[#af151b]">{error}</p>}

      {passed > 0 && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-[#f1c5c5] bg-[#fcebea] px-4 py-3 text-[#af151b]">
          <Icon name="alert" />
          <div>
            <p className="text-base font-bold">
              {t("clock.passed", { count: passed, label: t(passed === 1 ? "deadline.one" : "deadline.many") })}
              {overdue > 0 && ` ${t("clock.overdue", { days: daysPhrase(overdue, t) })}`}
            </p>
            <p className="mt-1 text-sm">{t("clock.passedNote")}</p>
          </div>
        </div>
      )}

      <h2 className="mt-6 text-2xl font-bold tracking-tight">{t("clock.timelineTitle")}</h2>
      <p className="mt-1 text-base text-muted">{t("clock.timelineHelp")}</p>

      <details className={`${card} mt-3 px-3.5`}>
        <summary className="min-h-11 cursor-pointer py-2.5 text-base font-semibold text-[#096c6b]">{t("clock.statusSummary")}</summary>
        <dl className="space-y-2 border-t border-line py-3">
          {STATUS_ORDER.map((status) => (
            <div key={status} className="grid grid-cols-[max-content_1fr] items-start gap-2">
              <dt className="w-[92px]"><Chip status={status} /></dt>
              <dd className="text-sm leading-snug text-muted">{t(`statushelp.${status}`)}</dd>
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
                {t("clock.meaning")}
                <span className={open ? "rotate-180" : ""}><Icon name="chevron" size={16} /></span>
              </button>
              <div id={`milestone-${view.index}`} hidden={!open} className="border-t border-line py-3">
                <p className="text-base leading-relaxed text-muted">{view.summary}</p>
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <button type="button" className={secondary} onClick={() => onRead(view.index)}>{t("clock.readLaw")}</button>
                  <button type="button" className={primary} onClick={onAction}>{t("clock.whatCanIDo")}</button>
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
