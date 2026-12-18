// My cases: GET /cases lists the saved sample cases. Each case's clock (GET /cases/{id}/clock) gives its label.
import { useEffect, useState } from "react";
import { getClock, listCases } from "../api";
import Icon from "../components/Icon";
import Chip from "../components/Chip";
import { buildMilestones } from "../lib/milestones";
import { STATUS_ORDER_FOR_CASES } from "../lib/status";
import type { Clock, SavedCase } from "../types";
import type { DesignStatus } from "../lib/status";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665]";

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
          const statuses = buildMilestones(kase, clock).map((v) => v.status);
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
  }, []);

  return (
    <section className={`${card} p-4 sm:p-7`} aria-labelledby="cases-title">
      <p className="mb-2 text-sm font-bold tracking-[.095em] text-[#146766] uppercase">Clinic workspace</p>
      <h1 id="cases-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">My cases</h1>
      <p className="mt-2 text-base leading-relaxed text-muted">The most urgent cases are listed first. Each label shows that case’s most urgent step. Select a case to open its clock.</p>
      {error && <p role="alert" className="mt-4 font-semibold text-[#af151b]">{error}</p>}
      {loading && <p className="mt-4 text-base text-muted">Loading cases…</p>}
      {!loading && rows.length === 0 && <p className="mt-4 text-base text-muted">No saved cases yet.</p>}
      {rows.length > 0 && (
        <div className="mt-5 divide-y divide-line rounded-xl border border-line">
          {rows.map(({ kase, clock, worst }) => (
            <button key={kase.id} type="button" onClick={() => onOpen(kase.id)}
              className="flex min-h-20 w-full flex-wrap items-center justify-between gap-2 rounded-[inherit] px-3 py-3 text-left hover:bg-[#f1f7f4] sm:px-4">
              <span className="min-w-0">
                <span className="block text-sm font-bold text-[#146766]">{kase.case_code} <span className="font-medium text-muted">· Sample</span></span>
                <span className="block text-base text-muted">
                  {clock?.days_in_custody != null ? `${clock.days_in_custody} days in custody` : "Arrest date not confirmed"}
                </span>
              </span>
              <Chip status={worst} />
            </button>
          ))}
        </div>
      )}
      <button type="button" className={`${primary} mt-5`} onClick={onStart}><Icon name="plus" />Start a case</button>
    </section>
  );
}
