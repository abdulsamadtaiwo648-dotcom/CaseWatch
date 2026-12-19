// My cases: GET /cases lists the saved sample cases. Each case's clock (GET /cases/{id}/clock) gives its label.
import { useEffect, useState, type FormEvent } from "react";
import { useT } from "../i18n";
import { getClock, listCases, openCase } from "../api";
import Icon from "../components/Icon";
import Chip from "../components/Chip";
import { buildMilestones, englishT } from "../lib/milestones";
import { isClinicHelper } from "../lib/clinic";
import { STATUS_ORDER_FOR_CASES } from "../lib/status";
import type { Clock, SavedCase } from "../types";
import type { DesignStatus } from "../lib/status";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665] disabled:opacity-60";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]";

interface Row {
  kase: SavedCase;
  clock: Clock | null;
  worst: DesignStatus;
}

interface Props {
  onOpen: (id: number) => void;
  onStart: () => void;
}

export default function CasesScreen({ onOpen, onStart }: Props) {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  const [openCode, setOpenCode] = useState("");
  const [openPin, setOpenPin] = useState("");
  const [openError, setOpenError] = useState("");
  const [opening, setOpening] = useState(false);
  const { t } = useT();

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const { cases } = await listCases();
        const clocks = await Promise.allSettled(cases.map((c) => getClock(c.id)));
        if (cancelled) return;
        const built = cases.map((kase, i) => {
          const result = clocks[i];
          const clock = result.status === "fulfilled" ? result.value : null;
          const statuses = buildMilestones(kase, clock, englishT).map((v) => v.status);
          const worst = STATUS_ORDER_FOR_CASES.find((s) => statuses.includes(s)) ?? "Not started";
          return { kase, clock, worst };
        });
        built.sort((a, b) => STATUS_ORDER_FOR_CASES.indexOf(a.worst) - STATUS_ORDER_FOR_CASES.indexOf(b.worst));
        setRows(built);
      } catch (err) {
        if (!cancelled) setError((err as Error).message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [reloadKey]);

  async function openOnThisDevice(e: FormEvent) {
    e.preventDefault();
    setOpenError("");
    setOpening(true);
    try {
      await openCase(openCode.trim().toUpperCase(), openPin);
      setOpenCode("");
      setOpenPin("");
      setLoading(true);
      setReloadKey((k) => k + 1);
    } catch (err) {
      // The server gives the same message for a wrong code and a wrong PIN.
      setOpenError((err as Error).message);
    } finally {
      setOpening(false);
    }
  }

  return (
    <section className={`${card} p-4 sm:p-7`} aria-labelledby="cases-title">
      {rows.some((row) => isClinicHelper(row.kase.helper_relation)) && (
        <p className="mb-2 text-sm font-bold tracking-[.095em] text-[#146766] uppercase">{t("cases.clinic")}</p>
      )}
      <h1 id="cases-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">{t("cases.title")}</h1>
      <p className="mt-2 text-base leading-relaxed text-muted">{t("cases.intro")}</p>
      {error && <p role="alert" className="mt-4 font-semibold text-[#af151b]">{error}</p>}
      {loading && <p className="mt-4 text-base text-muted">{t("cases.loading")}</p>}
      {!loading && rows.length === 0 && <p className="mt-4 text-base text-muted">{t("cases.none")}</p>}
      {rows.length > 0 && (
        <div className="mt-5 divide-y divide-line rounded-xl border border-line">
          {rows.map(({ kase, clock, worst }) => (
            <button key={kase.id} type="button" onClick={() => onOpen(kase.id)}
              className="flex min-h-20 w-full flex-wrap items-center justify-between gap-2 rounded-[inherit] px-3 py-3 text-left hover:bg-[#f1f7f4] sm:px-4">
              <span className="min-w-0">
                <span className="block text-sm font-bold text-[#146766]">{kase.case_code} <span className="font-medium text-muted">· {t("cases.sample")}</span></span>
                <span className="block text-base text-muted">
                  {clock?.days_in_custody != null
                    ? t("cases.inCustody", { days: t(clock.days_in_custody === 1 ? "unit.day" : "unit.days", { n: clock.days_in_custody }) })
                    : t("clock.arrestNotConfirmed")}
                </span>
              </span>
              <Chip status={worst} />
            </button>
          ))}
        </div>
      )}
      <form onSubmit={openOnThisDevice} className="mt-6 rounded-xl border border-line p-4" aria-labelledby="open-title">
        <h2 id="open-title" className="text-lg font-bold">{t("cases.openTitle")}</h2>
        <p className="mt-1 text-sm text-muted">{t("cases.openHelp")}</p>
        <p className="mt-2 rounded-lg bg-[#fff6e2] p-3 text-sm">
          <strong>{t("cases.forgotStrong")}</strong> {t("cases.forgotText")}
        </p>
        <label htmlFor="open-code" className="mt-3 mb-1.5 block text-base font-semibold">{t("cases.code")}</label>
        <input id="open-code" value={openCode} onChange={(e) => setOpenCode(e.target.value)} placeholder="KW-XXXX-XX"
          autoComplete="off" className={`${field} min-w-0`} />
        <label htmlFor="open-pin" className="mt-3 mb-1.5 block text-base font-semibold">{t("cases.pin")}</label>
        <input id="open-pin" type="password" inputMode="numeric" autoComplete="off" maxLength={6}
          value={openPin} onChange={(e) => setOpenPin(e.target.value.replace(/\D/g, ""))} className={`${field} min-w-0`} />
        <button type="submit" className={`${primary} mt-4`} disabled={opening || !openCode.trim() || !/^\d{4,6}$/.test(openPin)}>
          {t("cases.openButton")}
        </button>
        {openError && <p role="alert" className="mt-3 font-semibold text-[#af151b]">{openError}</p>}
      </form>

      <button type="button" className={`${primary} mt-5`} onClick={onStart}><Icon name="plus" />{t("cases.start")}</button>
    </section>
  );
}
