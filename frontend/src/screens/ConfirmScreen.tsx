// Screen 2: the confirm form. Fields the AI could not find are highlighted. Saving calls POST /cases.
import { useState } from "react";
import { createCase, type NewCase } from "../api";
import Icon from "../components/Icon";
import { StepBar } from "../components/Chrome";
import { ANSWER_LABELS, FIELD_HELP, STEP_NAMES, type Answer, type Details } from "../lib/content";
import type { Extraction, Relation, SavedCase } from "../types";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665] disabled:opacity-60";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";

const MAIN_FIELDS: { key: keyof Details; name: string; type: string }[] = [
  { key: "arrest", name: "Arrest date", type: "date" },
  { key: "placeOfArrest", name: "Place of arrest", type: "text" },
  { key: "place", name: "Place held", type: "text" },
  { key: "charge", name: "Charge", type: "text" },
  { key: "remand", name: "Remand order date", type: "date" },
  { key: "court", name: "Next court date", type: "date" },
];

const DATE_FIELDS: { key: keyof Details; name: string; help: string }[] = [
  { key: "arrestRecorded", name: "Arrest recorded on", help: "The date the arrest was written in the police record, if you have it." },
  { key: "policeBailOrCourt", name: "Police bail or first court date", help: "The date the person was released on police bail or brought to court." },
  { key: "secondReview", name: "Second review date", help: "The date the remand was reviewed again, if it was." },
  { key: "showCause", name: "Show-cause hearing date", help: "The date of a hearing where the court asked why the person should be held." },
  { key: "arraignment", name: "Arraignment date", help: "The date the charge was read in court." },
  { key: "release", name: "Release date", help: "The date the person was released, if they have been." },
];

const ANSWER_QUESTIONS: { key: "capital" | "stillOnRemand" | "remandExtended"; name: string; help: string }[] = [
  { key: "capital", name: "Is the charge punishable by death?", help: "Police bail rules differ for offences punishable by death." },
  { key: "stillOnRemand", name: "Is the person still on remand?", help: "Remand means held by court order while the case is reviewed." },
  { key: "remandExtended", name: "Has the remand been extended?", help: "An extension is a new court order that keeps the person on remand." },
];

interface Props {
  details: Details;
  setDetails: (d: Details) => void;
  notFound: (keyof Details)[];
  extraction: Extraction | null;
  relation: Relation | "";
  onSaved: (saved: SavedCase) => void;
  onBack: () => void;
}

const toIso = (value: string) => (value ? value : null);
const toBool = (answer: Answer): boolean | null => (answer === "yes" ? true : answer === "no" ? false : null);

export default function ConfirmScreen({ details, setDetails, notFound, extraction, relation, onSaved, onBack }: Props) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [pin, setPin] = useState("");
  const [saved, setSaved] = useState<SavedCase | null>(null); // shown once, so the family can write the code and PIN down
  const pinOk = /^\d{4,6}$/.test(pin);

  function set<K extends keyof Details>(key: K, value: Details[K]) {
    setDetails({ ...details, [key]: value });
  }

  async function save() {
    setError("");
    if (!pinOk) {
      setError("Choose a PIN of 4 to 6 digits. You need it to open this case on another phone.");
      return;
    }
    setSaving(true);
    const body: NewCase = {
      pin,
      custody_status: "custody",
      arrest_date: toIso(details.arrest),
      arrest_time: toIso(details.arrestTime),
      place_of_arrest: details.placeOfArrest.trim() || null,
      place_held: details.place.trim() || null,
      court_appearance_date: toIso(details.court),
      remand_order_date: toIso(details.remand),
      arrest_recorded_date: toIso(details.arrestRecorded),
      police_bail_or_court_date: toIso(details.policeBailOrCourt),
      second_review_date: toIso(details.secondReview),
      show_cause_hearing_date: toIso(details.showCause),
      arraignment_date: toIso(details.arraignment),
      release_date: toIso(details.release),
      capital_offence: toBool(details.capital),
      still_on_remand: toBool(details.stillOnRemand),
      remand_extended: toBool(details.remandExtended),
      helper_relation: relation || "other",
      is_sample: true,
    };
    try {
      setSaved(await createCase(body));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  if (saved) {
    return (
      <>
        <StepBar step={2} names={STEP_NAMES} />
        <section className={`${card} p-4 sm:p-7`} aria-labelledby="saved-title">
          <h1 id="saved-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">Write these down</h1>
          <p className="mt-3 text-base">Case code: <strong className="text-lg">{saved.case_code}</strong></p>
          <p className="mt-2 text-base">PIN: <strong className="text-lg">{pin}</strong></p>
          <div className="mt-4 rounded-xl border border-[#ead097] bg-[#fff6e2] p-4 text-base">
            Together, the code and PIN open this case on another phone. The PIN is not stored in a form we can show again, and we cannot recover a lost PIN.
            If you lose both the code and the PIN, this case cannot be opened on a new phone.
          </div>
          <button type="button" className={`${primary} mt-5`} onClick={() => onSaved(saved)}>I have written them down</button>
        </section>
      </>
    );
  }

  return (
    <>
      <StepBar step={2} names={STEP_NAMES} />
      <section className={`${card} p-4 sm:p-7`} aria-labelledby="confirm-title">
        <button type="button" className={`${link} mb-2`} onClick={onBack}><Icon name="back" size={17} /> Back</button>
        <h1 id="confirm-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">Is this correct?</h1>
        <p className="mt-2 text-base leading-relaxed text-muted">Check these details against what you know. The arrest date starts the clock. If you’re unsure about a detail, leave it blank rather than guessing.</p>
        {extraction?.label && <p className="mt-3 rounded-xl bg-[#f4f4f4] p-3 text-base">{extraction.label}</p>}
        {extraction?.warnings.map((w) => <p key={w} className="mt-2 text-base text-muted">{w}</p>)}

        <div className="mt-5 space-y-4">
          {MAIN_FIELDS.map(({ key, name, type }) => {
            if (key === "arrest") {
              // The arrest date and, if the family knows it, the time of arrest.
              const missingDate = notFound.includes(key);
              return (
                <div key={key} className={missingDate ? "rounded-xl border border-[#ead097] bg-[#fff6e2] p-3" : ""}>
                  <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{name}</label>
                  {FIELD_HELP[key] && <p id={`${key}-help`} className="mb-2 text-sm text-muted">{FIELD_HELP[key]}</p>}
                  <input id={key} type="date" value={details.arrest} onChange={(e) => set("arrest", e.target.value)}
                    className={`${field} min-w-0 ${missingDate ? "border-[#c99b46]" : ""}`}
                    aria-describedby={missingDate ? `${key}-missing` : `${key}-help`} />
                  {missingDate && (
                    <p id={`${key}-missing`} className="mt-2 flex gap-2 text-base text-[#805000]">
                      <Icon name="info" size={19} />We couldn’t find this. Add it if you know.
                    </p>
                  )}
                  <label htmlFor="arrestTime" className="mt-3 mb-1.5 block text-base font-semibold">Time of arrest (if you know it)</label>
                  <input id="arrestTime" type="time" value={details.arrestTime} onChange={(e) => set("arrestTime", e.target.value)}
                    className={`${field} min-w-0`} />
                </div>
              );
            }
            const missing = notFound.includes(key) || (key === "remand" && !details.remand);
            return (
              <div key={key} className={missing ? "rounded-xl border border-[#ead097] bg-[#fff6e2] p-3" : ""}>
                <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{name}</label>
                {FIELD_HELP[key] && <p id={`${key}-help`} className="mb-2 text-sm text-muted">{FIELD_HELP[key]}</p>}
                <input id={key} type={type} value={details[key]} onChange={(e) => set(key, e.target.value)}
                  className={`${field} min-w-0 ${missing ? "border-[#c99b46]" : ""}`}
                  aria-describedby={[FIELD_HELP[key] ? `${key}-help` : "", missing ? `${key}-missing` : ""].filter(Boolean).join(" ") || undefined} />
                {missing && (
                  <p id={`${key}-missing`} className="mt-2 flex gap-2 text-base text-[#805000]">
                    <Icon name="info" size={19} />We couldn’t find this. Add it if you know.
                  </p>
                )}
              </div>
            );
          })}
        </div>

        <details className="mt-7 rounded-xl border border-line p-4" open>
          <summary className="min-h-11 cursor-pointer text-base font-bold text-[#096c6b]">More dates and answers, if you know them</summary>
          <div className="mt-4 space-y-5">
            {ANSWER_QUESTIONS.map(({ key, name, help }) => (
              <fieldset key={key}>
                <legend className="text-base font-semibold">{name}</legend>
                <p className="mb-2 text-sm text-muted">{help}</p>
                <div className="flex flex-wrap gap-2">
                  {ANSWER_LABELS.map(([value, text]) => (
                    <button key={value} type="button" aria-pressed={details[key] === value} onClick={() => set(key, value)}
                      className={`min-h-11 rounded-full border px-3.5 py-2 text-base font-medium ${details[key] === value ? "border-[#8bbdb4] bg-[#e0f1eb] text-[#125c54]" : "border-[#d7dfe1] bg-white"}`}>
                      {text}
                    </button>
                  ))}
                </div>
              </fieldset>
            ))}
            {DATE_FIELDS.map(({ key, name, help }) => (
              <div key={key}>
                <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{name}</label>
                <p id={`${key}-help`} className="mb-2 text-sm text-muted">{help}</p>
                <input id={key} type="date" value={details[key]} onChange={(e) => set(key, e.target.value)}
                  aria-describedby={`${key}-help`} className={`${field} min-w-0`} />
              </div>
            ))}
          </div>
        </details>

        <div className="mt-6">
          <label htmlFor="case-pin" className="mb-1.5 block text-base font-semibold">Case PIN (4 to 6 digits)</label>
          <p id="case-pin-help" className="mb-2 text-sm text-muted">
            Choose a PIN. Together with the case code, it opens this case on another phone. Write both down. We cannot show the PIN again.
          </p>
          <input id="case-pin" type="password" inputMode="numeric" autoComplete="new-password" maxLength={6}
            value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))}
            aria-describedby="case-pin-help" className={`${field} min-w-0`} />
        </div>

        <div className="mt-6 rounded-xl border border-[#c7e1db] bg-[#f1f7f4] p-4 text-base">
          <strong>Demo only.</strong> Saving keeps sample cases only. Use made-up details, never a real person’s.
        </div>
        <button type="button" className={`${primary} mt-4`} onClick={save} disabled={saving || !pinOk}>
          This is correct <Icon name="arrow" size={19} />
        </button>
        {error && <p role="alert" className="mt-3 font-semibold text-[#af151b]">{error}</p>}
      </section>
    </>
  );
}
