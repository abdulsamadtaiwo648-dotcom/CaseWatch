// Screen 2: the confirm form. Fields the AI could not find are highlighted. Saving calls POST /cases.
import { useState } from "react";
import { createCase, type NewCase } from "../api";
import Icon from "../components/Icon";
import { StepBar } from "../components/Chrome";
import { ANSWER_LABELS, FIELD_HELP, STEP_NAMES, type Answer, type Details } from "../lib/content";
import { useT } from "../i18n";
import type { Extraction, Relation, SavedCase } from "../types";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665] disabled:opacity-60";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";

const MAIN_FIELDS: { key: keyof Details; name: string; type: string }[] = [
  { key: "arrest", name: "field.arrest", type: "date" },
  { key: "placeOfArrest", name: "field.placeOfArrest", type: "text" },
  { key: "place", name: "field.place", type: "text" },
  { key: "charge", name: "field.charge", type: "text" },
  { key: "remand", name: "field.remand", type: "date" },
  { key: "court", name: "field.court", type: "date" },
];

const DATE_FIELDS: { key: keyof Details; name: string; help: string }[] = [
  { key: "arrestRecorded", name: "date.arrestRecorded", help: "help.arrestRecorded" },
  { key: "policeBailOrCourt", name: "date.policeBailOrCourt", help: "help.policeBailOrCourt" },
  { key: "secondReview", name: "date.secondReview", help: "help.secondReview" },
  { key: "showCause", name: "date.showCause", help: "help.showCause" },
  { key: "arraignment", name: "date.arraignment", help: "help.arraignment" },
  { key: "release", name: "date.release", help: "help.release" },
];

const ANSWER_QUESTIONS: { key: "capital" | "stillOnRemand" | "remandExtended"; name: string; help: string }[] = [
  { key: "capital", name: "q.capital", help: "help.capital" },
  { key: "stillOnRemand", name: "q.stillOnRemand", help: "help.stillOnRemand" },
  { key: "remandExtended", name: "q.remandExtended", help: "help.remandExtended" },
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
  const { t } = useT();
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
      setError(t("confirm.pinError"));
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
          <h1 id="saved-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">{t("saved.title")}</h1>
          <p className="mt-3 text-base">{t("saved.code")} <strong className="text-lg">{saved.case_code}</strong></p>
          <p className="mt-2 text-base">{t("saved.pin")} <strong className="text-lg">{pin}</strong></p>
          <div className="mt-4 rounded-xl border border-[#ead097] bg-[#fff6e2] p-4 text-base">
            {t("saved.warn")}
          </div>
          <button type="button" className={`${primary} mt-5`} onClick={() => onSaved(saved)}>{t("saved.done")}</button>
        </section>
      </>
    );
  }

  return (
    <>
      <StepBar step={2} names={STEP_NAMES} />
      <section className={`${card} p-4 sm:p-7`} aria-labelledby="confirm-title">
        <button type="button" className={`${link} mb-2`} onClick={onBack}><Icon name="back" size={17} /> {t("confirm.back")}</button>
        <h1 id="confirm-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">{t("confirm.title")}</h1>
        <p className="mt-2 text-base leading-relaxed text-muted">{t("confirm.intro")}</p>
        {extraction?.label && <p className="mt-3 rounded-xl bg-[#f4f4f4] p-3 text-base">{extraction.label}</p>}
        {extraction?.warnings.map((w) => <p key={w} className="mt-2 text-base text-muted">{w}</p>)}

        <div className="mt-5 space-y-4">
          {MAIN_FIELDS.map(({ key, name, type }) => {
            if (key === "arrest") {
              // The arrest date and, if the family knows it, the time of arrest.
              const missingDate = notFound.includes(key);
              return (
                <div key={key} className={missingDate ? "rounded-xl border border-[#ead097] bg-[#fff6e2] p-3" : ""}>
                  <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{t(name)}</label>
                  {FIELD_HELP[key] && <p id={`${key}-help`} className="mb-2 text-sm text-muted">{t(FIELD_HELP[key])}</p>}
                  <input id={key} type="date" value={details.arrest} onChange={(e) => set("arrest", e.target.value)}
                    className={`${field} min-w-0 ${missingDate ? "border-[#c99b46]" : ""}`}
                    aria-describedby={missingDate ? `${key}-missing` : `${key}-help`} />
                  {missingDate && (
                    <p id={`${key}-missing`} className="mt-2 flex gap-2 text-base text-[#805000]">
                      <Icon name="info" size={19} />{t("confirm.missing")}
                    </p>
                  )}
                  <label htmlFor="arrestTime" className="mt-3 mb-1.5 block text-base font-semibold">{t("confirm.timeLabel")}</label>
                  <input id="arrestTime" type="time" value={details.arrestTime} onChange={(e) => set("arrestTime", e.target.value)}
                    className={`${field} min-w-0`} />
                </div>
              );
            }
            const missing = notFound.includes(key) || (key === "remand" && !details.remand);
            return (
              <div key={key} className={missing ? "rounded-xl border border-[#ead097] bg-[#fff6e2] p-3" : ""}>
                <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{t(name)}</label>
                {FIELD_HELP[key] && <p id={`${key}-help`} className="mb-2 text-sm text-muted">{t(FIELD_HELP[key])}</p>}
                <input id={key} type={type} value={details[key]} onChange={(e) => set(key, e.target.value)}
                  className={`${field} min-w-0 ${missing ? "border-[#c99b46]" : ""}`}
                  aria-describedby={[FIELD_HELP[key] ? `${key}-help` : "", missing ? `${key}-missing` : ""].filter(Boolean).join(" ") || undefined} />
                {missing && (
                  <p id={`${key}-missing`} className="mt-2 flex gap-2 text-base text-[#805000]">
                    <Icon name="info" size={19} />{t("confirm.missing")}
                  </p>
                )}
              </div>
            );
          })}
        </div>

        <details className="mt-7 rounded-xl border border-line p-4" open>
          <summary className="min-h-11 cursor-pointer text-base font-bold text-[#096c6b]">{t("confirm.moreSummary")}</summary>
          <div className="mt-4 space-y-5">
            {ANSWER_QUESTIONS.map(({ key, name, help }) => (
              <fieldset key={key}>
                <legend className="text-base font-semibold">{t(name)}</legend>
                <p className="mb-2 text-sm text-muted">{t(help)}</p>
                <div className="flex flex-wrap gap-2">
                  {ANSWER_LABELS.map(([value, text]) => (
                    <button key={value} type="button" aria-pressed={details[key] === value} onClick={() => set(key, value)}
                      className={`min-h-11 rounded-full border px-3.5 py-2 text-base font-medium ${details[key] === value ? "border-[#8bbdb4] bg-[#e0f1eb] text-[#125c54]" : "border-[#d7dfe1] bg-white"}`}>
                      {t(text)}
                    </button>
                  ))}
                </div>
              </fieldset>
            ))}
            {DATE_FIELDS.map(({ key, name, help }) => (
              <div key={key}>
                <label htmlFor={key} className="mb-1.5 block text-base font-semibold">{t(name)}</label>
                <p id={`${key}-help`} className="mb-2 text-sm text-muted">{t(help)}</p>
                <input id={key} type="date" value={details[key]} onChange={(e) => set(key, e.target.value)}
                  aria-describedby={`${key}-help`} className={`${field} min-w-0`} />
              </div>
            ))}
          </div>
        </details>

        <div className="mt-6">
          <label htmlFor="case-pin" className="mb-1.5 block text-base font-semibold">{t("confirm.pinLabel")}</label>
          <p id="case-pin-help" className="mb-2 text-sm text-muted">
            {t("confirm.pinHelp")}
          </p>
          <input id="case-pin" type="password" inputMode="numeric" autoComplete="new-password" maxLength={6}
            value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))}
            aria-describedby="case-pin-help" className={`${field} min-w-0`} />
        </div>

        <div className="mt-6 rounded-xl border border-[#c7e1db] bg-[#f1f7f4] p-4 text-base">
          <strong>{t("confirm.demoStrong")}</strong> {t("confirm.demoText")}
        </div>
        <button type="button" className={`${primary} mt-4`} onClick={save} disabled={saving || !pinOk}>
          {t("confirm.save")} <Icon name="arrow" size={19} />
        </button>
        {error && <p role="alert" className="mt-3 font-semibold text-[#af151b]">{error}</p>}
      </section>
    </>
  );
}
