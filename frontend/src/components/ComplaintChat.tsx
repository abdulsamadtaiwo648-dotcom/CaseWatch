// The complaint chat. A button opens a panel; the panel keeps the chat only while it is open.
// Nothing is saved on the server: the page sends the chat back with each message.
import { useEffect, useState, type FormEvent } from "react";
import { complaintChat, complaintLetter, complaintOffices, type ComplaintOffice, type ComplaintReply } from "../api";
import Icon from "./Icon";
import { useT } from "../i18n";
import { namesFromText, showClockButton, storyFromMessages } from "../lib/complaints";

const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]";
const primary = "inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665] disabled:opacity-60";
const secondary = "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border border-[#ccd6d8] bg-white px-3 py-2 text-sm font-semibold text-ink hover:bg-[#edf5f3] disabled:opacity-60";

interface Turn {
  role: "person" | "assistant";
  text: string;
  reply?: ComplaintReply;
}

export default function ComplaintChat({ onOpenClock }: { onOpenClock: (story: string, names: string) => void }) {
  const [open, setOpen] = useState(false);
  const { t } = useT();
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}
        className="fixed right-4 bottom-24 z-20 inline-flex min-h-12 items-center gap-2 rounded-full bg-ink px-4 py-2.5 text-sm font-semibold text-white shadow-lg lg:bottom-6">
        <Icon name="chat" size={18} />{t("complaint.open")}
      </button>
      {open && <ComplaintPanel onClose={() => setOpen(false)} onOpenClock={(story, names) => { setOpen(false); onOpenClock(story, names); }} />}
    </>
  );
}

function ComplaintPanel({ onClose, onOpenClock }: { onClose: () => void; onOpenClock: (story: string, names: string) => void }) {
  const { t, language } = useT();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [namesText, setNamesText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [letter, setLetter] = useState<{ office: string; text: string; label: string } | null>(null);
  const [emergency, setEmergency] = useState<string>("");

  useEffect(() => {
    let cancelled = false;
    complaintOffices()
      .then((data) => { if (!cancelled) setEmergency(data.emergency.number); })
      .catch(() => { if (!cancelled) setEmergency(""); });
    return () => { cancelled = true; };
  }, []);

  const personMessages = turns.filter((x) => x.role === "person").map((x) => x.text);
  const lastReply = [...turns].reverse().find((x) => x.role === "assistant")?.reply ?? null;

  async function send(e: FormEvent) {
    e.preventDefault();
    const message = draft.trim();
    if (!message || busy) return;
    setError("");
    setBusy(true);
    const history = turns.map((x) => ({ role: x.role, text: x.text }));
    setTurns((prev) => [...prev, { role: "person", text: message }]);
    setDraft("");
    try {
      const reply = await complaintChat({ message, history, names: namesFromText(namesText), lang: language });
      setTurns((prev) => [...prev, { role: "assistant", text: reply.reply, reply }]);
    } catch {
      setError(t("complaint.failed"));
    } finally {
      setBusy(false);
    }
  }

  async function draftLetter(office: ComplaintOffice) {
    const message = storyFromMessages(personMessages);
    if (!message) return;
    setError("");
    setBusy(true);
    try {
      const result = await complaintLetter({ message, office_id: office.id, names: namesFromText(namesText) });
      setLetter({ office: office.name, text: result.letter, label: result.label });
    } catch {
      setError(t("complaint.failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="complaint-title"
      className="fixed inset-0 z-30 flex items-end justify-center bg-black/40 p-0 sm:items-center sm:p-4">
      <div className="flex max-h-[92vh] w-full max-w-xl flex-col overflow-hidden rounded-t-2xl bg-white sm:rounded-2xl">
        <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
          <h2 id="complaint-title" className="text-lg font-bold">{t("complaint.title")}</h2>
          <button type="button" onClick={onClose} className={secondary}>{t("complaint.close")}</button>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto px-4 py-3">
          <p className="text-sm text-muted">{t("complaint.intro")}</p>
          <p className="rounded-lg bg-[#f1f7f4] p-2 text-sm">{t("complaint.privacy")} {t("footer.guidance")}</p>
          {emergency && <p className="rounded-lg bg-[#fcebea] p-2 text-sm font-semibold text-[#af151b]">{t("complaint.emergency", { number: emergency })}</p>}

          <div>
            <label htmlFor="complaint-names" className="block text-sm font-semibold">{t("complaint.namesLabel")}</label>
            <p className="mb-1 text-xs text-muted">{t("complaint.namesHelp")}</p>
            <input id="complaint-names" value={namesText} onChange={(e) => setNamesText(e.target.value)} className={field} />
          </div>

          {turns.map((turn, i) => (
            <div key={i} className={turn.role === "person" ? "ml-8 rounded-xl bg-[#eef3f3] p-3 text-base" : "mr-4 rounded-xl border border-line p-3 text-base"}>
              <p className="mb-1 text-xs font-bold uppercase text-muted">{turn.role === "person" ? t("complaint.you") : t("complaint.helper")}</p>
              <p className="whitespace-pre-wrap">{turn.text}</p>
              {turn.reply && turn.reply.offices.length > 0 && (
                <ul className="mt-3 space-y-2">
                  {turn.reply.offices.map((office) => (
                    <li key={office.id} className="rounded-lg border border-line p-3 text-sm">
                      <p className="font-semibold">{office.name}</p>
                      <p className="mt-1 text-muted">{office.how}</p>
                      {office.address && <p className="mt-1">{office.address}</p>}
                      {office.email && <p className="mt-1">{t("complaint.email")}: {office.email}</p>}
                      {office.status === "unconfirmed" && (
                        <p className="mt-1 font-semibold text-[#805000]">{t("complaint.unconfirmed")} {office.status_note}</p>
                      )}
                      <p className="mt-1 text-xs text-muted">
                        {t("complaint.source")}: <a className="underline" href={office.source_url} target="_blank" rel="noreferrer">{office.source_url}</a> ({office.checked_on})
                      </p>
                      <button type="button" className={`${secondary} mt-2`} disabled={busy} onClick={() => draftLetter(office)}>
                        {t("complaint.draft")}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}

          {busy && <p role="status" className="text-sm text-muted">{t("complaint.thinking")}</p>}
          {error && <p role="alert" className="text-sm font-semibold text-[#af151b]">{error}</p>}

          {letter && (
            <div className="rounded-xl border border-[#d3e4de] bg-[#f1f7f4] p-3">
              <p className="text-sm font-bold">{t("complaint.letterTitle")}: {letter.office}</p>
              <p className="mt-1 text-sm font-semibold text-[#805000]">{t("complaint.notSent")}</p>
              <p className="mt-1 text-xs text-muted">{letter.label}</p>
              <pre className="mt-2 whitespace-pre-wrap text-sm">{letter.text}</pre>
              <button type="button" className={`${secondary} mt-2`} onClick={() => navigator.clipboard?.writeText(letter.text)}>
                <Icon name="copy" size={16} />{t("complaint.copy")}
              </button>
            </div>
          )}

          {lastReply && showClockButton(lastReply, personMessages) && (
            <button type="button" className={`${primary} w-full`} onClick={() => onOpenClock(storyFromMessages(personMessages), namesText)}>
              {t("complaint.clockButton")} <Icon name="arrow" size={18} />
            </button>
          )}
        </div>

        <form onSubmit={send} className="flex gap-2 border-t border-line p-3">
          <label htmlFor="complaint-text" className="sr-only">{t("complaint.placeholder")}</label>
          <textarea id="complaint-text" rows={2} value={draft} onChange={(e) => setDraft(e.target.value)}
            placeholder={t("complaint.placeholder")} className={`${field} min-h-12 resize-none text-sm`} />
          <button type="submit" className={primary} disabled={busy || !draft.trim()}>{t("complaint.send")}</button>
        </form>
      </div>
    </div>
  );
}
