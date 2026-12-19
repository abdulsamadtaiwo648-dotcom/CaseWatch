// Screen 4: what the law says. The explanation and the quote come from
// GET /cases/{id}/deadlines/{rule}/explain. Listen calls POST /voice/tts (YarnGPT).
import { useEffect, useState } from "react";
import { getExplanation, listVoices, textToSpeech, type VoiceOption } from "../api";
import Icon from "../components/Icon";
import { useT } from "../i18n";
import { buildMilestones } from "../lib/milestones";
import { LISTEN_LANGUAGES, saveListenLanguage, savedListenLanguage } from "../lib/language";
import type { Clock, Explanation, SavedCase, VoiceLanguage } from "../types";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665]";
const secondary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-[#ccd6d8] bg-white px-2.5 py-2 text-center text-base font-semibold text-ink transition hover:bg-[#edf5f3]";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";


interface Props {
  kase: SavedCase | null;
  clock: Clock | null;
  index: number;
  setIndex: (i: number) => void;
  voiceEnabled: boolean;
  onBack: () => void;
  onAction: () => void;
}

export default function LawScreen({ kase, clock, index, setIndex, voiceEnabled, onBack, onAction }: Props) {
  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [error, setError] = useState("");
  const [language, setLanguageState] = useState<VoiceLanguage>(savedListenLanguage);
  function setLanguage(next: VoiceLanguage) {
    setLanguageState(next);
    saveListenLanguage(next);
  }
  const [audioUrl, setAudioUrl] = useState("");
  const [listening, setListening] = useState(false);
  const [voices, setVoices] = useState<VoiceOption[]>([]);
  const [voice, setVoice] = useState(""); // "" means YarnGPT's default voice
  const { t, language: siteLanguage } = useT();

  useEffect(() => {
    if (!voiceEnabled) return;
    let cancelled = false;
    // If the list cannot be loaded, Listen still works with the default voice.
    listVoices()
      .then(({ voices: list }) => { if (!cancelled) setVoices(list); })
      .catch(() => { if (!cancelled) setVoices([]); });
    return () => { cancelled = true; };
  }, [voiceEnabled]);

  const views = kase ? buildMilestones(kase, clock, t) : [];
  const view = views[index];
  const ruleId = view?.ruleId ?? null;

  useEffect(() => {
    setExplanation(null);
    setAudioUrl("");
    setError("");
    if (!kase || !ruleId) return;
    let cancelled = false;
    getExplanation(kase.id, ruleId, siteLanguage)
      .then((data) => { if (!cancelled) setExplanation(data); })
      .catch((err: Error) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [kase, ruleId, siteLanguage]);

  if (!kase) {
    return <section className={`${card} p-5`}><p className="text-base">{t("law.noCase")}</p></section>;
  }

  async function listen() {
    if (!explanation?.explanation) return;
    setError("");
    setListening(true);
    try {
      const body = await textToSpeech(explanation.explanation, language, voice);
      setAudioUrl(body.stream_url);
    } catch {
      // The reason is in the server log. The family sees one clear message.
      setError(t("law.voiceDown"));
    } finally {
      setListening(false);
    }
  }

  const plain = explanation?.explanation ?? null;

  return (
    <section className={`${card} p-4 sm:p-7`} aria-labelledby="law-title">
      <button type="button" className={`${link} mb-2`} onClick={onBack}><Icon name="back" size={17} /> {t("law.back")}</button>
      <h1 id="law-title" tabIndex={-1} className="text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">
        {view?.title ?? t("law.title")}
      </h1>

      <div className="mt-3 flex flex-wrap gap-2">
        {views.map((v) => (
          <button key={v.title} type="button" aria-pressed={v.index === index} onClick={() => setIndex(v.index)}
            className={`min-h-11 rounded-full border px-3 py-1.5 text-sm font-semibold ${v.index === index ? "border-[#8bbdb4] bg-[#e0f1eb] text-[#125c54]" : "border-[#d7dfe1] bg-white"}`}>
            {v.title}
          </button>
        ))}
      </div>

      <h2 className="mt-5 text-base font-bold">{t("law.plain")}</h2>
      {!ruleId && <p className="mt-2 text-base leading-relaxed text-muted">{view?.summary}</p>}
      {ruleId && explanation && !explanation.law_text_available && (
        <p className="mt-2 rounded-xl bg-[#f4f4f4] p-3 text-base leading-relaxed">{explanation.reason}</p>
      )}
      {plain && <div lang={explanation?.language ?? "en"} className="mt-2 whitespace-pre-wrap text-base leading-relaxed text-muted">{plain}</div>}
      {explanation?.label && <p className="mt-2 rounded-xl bg-[#f4f4f4] p-3 text-sm">{explanation.label}</p>}

      {explanation?.quote && (
        <figure className="mt-5 rounded-xl border border-[#d3e4de] bg-[#f1f7f4] p-4">
          <figcaption className="text-base font-bold text-[#255b51]">
            {explanation.quote_source ?? explanation.source} <span className="text-sm font-medium">· {t("law.excerpt")}</span>
          </figcaption>
          <blockquote lang="en" className="mt-2 text-base leading-relaxed">“{explanation.quote}”</blockquote>
        </figure>
      )}
      {explanation?.scope_note && <p className="mt-4 rounded-xl bg-[#fff8e1] p-3 text-sm">{explanation.scope_note}</p>}
      {explanation?.warnings.map((w) => <p key={w} className="mt-2 text-sm text-muted">{w}</p>)}
      {error && <p role="alert" className="mt-3 font-semibold text-[#af151b]">{error}</p>}

      <div className={`mt-5 grid gap-3 sm:items-end ${voices.length > 0 ? "sm:grid-cols-3" : "sm:grid-cols-2"}`}>
        {voiceEnabled && plain && (
          <div>
            <label htmlFor="language" className="mb-1.5 block text-base font-semibold">{t("law.listenIn")}</label>
            <select id="language" className={field} value={language} onChange={(e) => setLanguage(e.target.value as VoiceLanguage)}>
              {LISTEN_LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </div>
        )}
        {voiceEnabled && plain && voices.length > 0 && (
          <div>
            <label htmlFor="voice" className="mb-1.5 block text-base font-semibold">{t("law.voice")}</label>
            <select id="voice" className={field} value={voice} onChange={(e) => setVoice(e.target.value)}>
              <option value="">{t("law.defaultVoice")}</option>
              {voices.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
            </select>
          </div>
        )}
        {voiceEnabled && plain && (
          <button type="button" className={secondary} onClick={listen} disabled={listening}>
            <Icon name="volume" />{listening ? t("law.preparing") : t("law.listen")}
          </button>
        )}
      </div>
      {audioUrl && (
        <audio controls autoPlay src={audioUrl} className="mt-3 w-full"
          onError={() => { setAudioUrl(""); setError(t("law.voiceDown")); }} />
      )}

      <button type="button" className={`${primary} mt-5`} onClick={onAction}>{t("law.next")} <Icon name="arrow" size={19} /></button>
    </section>
  );
}
