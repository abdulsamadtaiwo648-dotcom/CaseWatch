// Screen 5: take action. The letter comes from POST /cases/{id}/actions/draft, the office is the one the
// server chooses, and "Save as sent" calls POST /cases/{id}/actions/sent. The sent list is GET /cases/{id}/sent.
import { useEffect, useRef, useState } from "react";
import { draftRequest, listContacts, listSent, markSent, type Office } from "../api";
import Icon from "../components/Icon";
import { useT } from "../i18n";
import { AID_URL } from "../components/Chrome";
import { formatDate } from "../lib/milestones";
import { buildMilestones } from "../lib/milestones";
import type { Clock, Draft, OfficeKey, SavedCase, SentRecord } from "../types";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665]";
const secondary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-[#ccd6d8] bg-white px-2.5 py-2 text-center text-base font-semibold text-ink transition hover:bg-[#edf5f3]";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";

// Message keys for the office names.
const OFFICE_KEYS: Record<OfficeKey, string> = {
  legal_aid: "office.legal_aid",
  court: "office.court",
  human_rights: "office.human_rights",
};

function stamp(iso: string, t: (key: string, values?: Record<string, string | number>) => string): string {
  return `${formatDate(iso.slice(0, 10), t)}, ${iso.slice(11, 16)} UTC`;
}

interface Props {
  kase: SavedCase | null;
  clock: Clock | null;
  index: number;
  onBack: () => void;
}

export default function ActionScreen({ kase, clock, index, onBack }: Props) {
  const [draft, setDraft] = useState<Draft | null>(null);
  const [letter, setLetter] = useState("");
  const [office, setOffice] = useState<OfficeKey | "">("");
  const [sent, setSent] = useState<SentRecord[]>([]);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [offices, setOffices] = useState<Office[]>([]);
  const [officeNote, setOfficeNote] = useState("");
  const [loading, setLoading] = useState(false);
  const { t } = useT();
  // The drafting effect below does not re-run when the language changes, so it reads the translator from here.
  const tRef = useRef(t);
  tRef.current = t;

  // The step the family picked on the clock, if it has passed. Otherwise the server picks the first passed step.
  const view = kase ? buildMilestones(kase, clock, t)[index] : undefined;
  const pickedRule = view && view.status === "Passed" ? view.ruleId : null;

  useEffect(() => {
    if (!kase || !clock) return;
    let cancelled = false;
    setDraft(null);
    setError("");
    setStatus("");
    if (!clock.deadlines.some((d) => d.status === "passed")) {
      setError(tRef.current("action.noDeadline"));
      return;
    }
    setLoading(true);
    draftRequest(kase.id, pickedRule)
      .then((data) => {
        if (cancelled) return;
        if (!data.law_text_available) { setError(data.reason ?? tRef.current("action.noLetter")); return; }
        setDraft(data);
        setLetter(data.draft ?? "");
        setOffice(data.office ?? "");
      })
      .catch((err: Error) => { if (!cancelled) setError(err.message); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [kase, clock, pickedRule]);

  useEffect(() => {
    let cancelled = false;
    listContacts()
      .then((data) => { if (!cancelled) { setOffices(data.offices); setOfficeNote(data.note); } })
      .catch(() => { if (!cancelled) setOffices([]); }); // the directory is optional; the action still works without it
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!kase) return;
    let cancelled = false;
    listSent(kase.id).then((r) => { if (!cancelled) setSent(r.sent); }).catch(() => {});
    return () => { cancelled = true; };
  }, [kase]);

  if (!kase) return <section className={`${card} p-5`}><p className="text-base">{t("action.noCase")}</p></section>;

  async function copyLetter() {
    try {
      await navigator.clipboard.writeText(letter);
      setStatus(t("action.copied"));
    } catch {
      setStatus(t("action.copyFailed"));
    }
  }

  async function saveAsSent() {
    if (!draft) return;
    if (!office) { setError(t("action.chooseFirst")); return; }
    setError("");
    try {
      const record = await markSent(kase!.id, { rule_id: draft.rule_id, office, draft_text: letter });
      setSent((prev) => [...prev, record]);
      setStatus(t("action.savedAt", { when: stamp(record.sent_at, t) }));
    } catch (err) {
      setError((err as Error).message);
    }
  }

  const officeName = draft ? draft.office_name ?? (office ? t(OFFICE_KEYS[office]) : null) : null;

  return (
    <section className={`${card} p-4 sm:p-7`} aria-labelledby="action-title">
      <button type="button" className={`${link} mb-2`} onClick={onBack}><Icon name="back" size={17} /> {t("action.back")}</button>
      <h1 id="action-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">{t("action.title")}</h1>

      <div className="mt-4 rounded-xl border border-[#d3e4de] bg-[#f1f7f4] p-4">
        <p className="text-base font-medium text-muted">{t("action.whoToContact")}</p>
        <h2 className="mt-1 text-xl font-bold">{officeName ?? t("action.choose")}</h2>
        {draft?.office_note && <p className="mt-1 text-base text-muted">{draft.office_note}</p>}
        <a href={AID_URL} target="_blank" rel="noreferrer" className={`${link} mt-1`}>{t("action.findAid")} <Icon name="upRight" size={16} /></a>
      </div>

      {error && <p role="alert" className="mt-4 font-semibold text-[#af151b]">{error}</p>}
      {loading && <p role="status" className="mt-4 text-base text-muted">{t("action.drafting")}</p>}

      {draft && (
        <>
          {draft.label && <p className="mt-4 rounded-xl bg-[#f4f4f4] p-3 text-sm">{draft.label}</p>}
          {draft.scope_note && <p className="mt-4 rounded-xl bg-[#fff8e1] p-3 text-sm">{draft.scope_note}</p>}
          {draft.warnings.map((w) => <p key={w} className="mt-2 text-sm text-muted">{w}</p>)}

          {!draft.office && (
            <label className="mt-4 block text-base font-semibold">
              {t("action.officeLabel")}
              <select className={`${field} mt-1.5`} value={office} onChange={(e) => setOffice(e.target.value as OfficeKey | "")}>
                <option value="">{t("action.chooseOffice")}</option>
                {draft.office_options.map((key) => <option key={key} value={key}>{t(OFFICE_KEYS[key])}</option>)}
              </select>
            </label>
          )}

          <div className={`${card} mt-4 p-3`}>
            <label htmlFor="letter" className="block text-base font-semibold">{t("action.letterLabel")}</label>
            <p id="letter-help" className="mt-1 mb-2 text-sm text-muted">{t("action.letterHelp")}</p>
            <textarea id="letter" aria-describedby="letter-help" rows={14} value={letter}
              onChange={(e) => setLetter(e.target.value)} className={`${field} min-h-[235px] resize-y leading-relaxed`} />
            {draft.placeholders.length > 0 && <p className="mt-2 text-sm text-muted">{t("action.fillIn", { list: draft.placeholders.join(", ") })}</p>}
          </div>

          <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
            <a className={`${primary} sm:col-span-2`} href={`https://wa.me/?text=${encodeURIComponent(letter)}`} target="_blank" rel="noreferrer">
              <Icon name="chat" />{t("action.whatsapp")}
            </a>
            <p className="text-sm text-muted sm:col-span-2">{t("action.whatsappHelp")}</p>
            <button type="button" className={secondary} onClick={copyLetter}><Icon name="copy" size={18} /> {t("action.copy")}</button>
            <button type="button" className={secondary} onClick={saveAsSent}><Icon name="check" size={18} />{t("action.saveSent")}</button>
          </div>
          {status && <p role="status" className="mt-3 text-base text-muted">{status}</p>}
        </>
      )}

      {offices.length > 0 && (
        <div className="mt-6">
          <h2 className="text-base font-bold">{t("action.officesTitle")}</h2>
          <p className="mt-1 text-sm text-muted">{officeNote}</p>
          <ul className="mt-2 space-y-3">
            {offices.map((office) => (
              <li key={office.id} className="rounded-xl border border-line p-3 text-base">
                <p className="font-semibold">{office.name}</p>
                {office.address && <p className="mt-1 text-muted">{office.address}</p>}
                <p className="mt-1 text-sm text-muted">{office.address_note}</p>
                <p className="mt-1 text-sm">
                  {office.phone
                    ? <a className={link} href={`tel:${office.phone.replace(/\s/g, "")}`}>{t("action.callPhone", { phone: office.phone })}</a>
                    : <span className="text-muted">{t("action.phoneLabel", { note: office.phone_note })}</span>}
                </p>
                <p className="mt-1 text-xs text-muted">
                  {t("action.source")} <a className={link} href={office.source_url} target="_blank" rel="noreferrer">{new URL(office.source_url).hostname}</a>, {t("action.checked", { date: office.verified_on })}
                </p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {sent.length > 0 && (
        <div className="mt-6">
          <h2 className="text-base font-bold">{t("action.sent")}</h2>
          <ul className="mt-2 space-y-1.5 text-base text-muted">
            {sent.map((s) => <li key={s.id}>{t(OFFICE_KEYS[s.office])}, {stamp(s.sent_at, t)}</li>)}
          </ul>
        </div>
      )}
    </section>
  );
}
