import { useEffect, useRef, useState } from "react";
import { getClock, getExplanation, textToSpeech } from "../api.js";
import { chipFor } from "../status.js";
import NoCase from "./NoCase.jsx";
import Notice from "./Notice.jsx";

const LANGUAGES = [
  ["pcm", "Pidgin"],
  ["yo", "Yoruba"],
  ["ha", "Hausa"],
  ["ig", "Igbo"],
];

export default function LawScreen({ caseId, selectedRule, setSelectedRule, voiceEnabled }) {
  const [deadlines, setDeadlines] = useState([]);
  const [explain, setExplain] = useState(null);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("pcm");
  const [audioUrl, setAudioUrl] = useState("");
  const audioRef = useRef(null);

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    getClock(caseId)
      .then((data) => {
        if (cancelled) return;
        setDeadlines(data.deadlines);
        if (!selectedRule && data.deadlines.length) setSelectedRule(data.deadlines[0].rule_id);
      })
      .catch((err) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [caseId]);

  useEffect(() => {
    if (!caseId || !selectedRule) return;
    let cancelled = false;
    setExplain(null);
    setAudioUrl("");
    getExplanation(caseId, selectedRule)
      .then((data) => { if (!cancelled) { setExplain(data); setError(""); } })
      .catch((err) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [caseId, selectedRule]);

  if (!caseId) return <NoCase />;

  async function listen() {
    setError("");
    try {
      const body = await textToSpeech(explain.explanation, language);
      setAudioUrl(body.stream_url);
      setTimeout(() => audioRef.current && audioRef.current.play().catch(() => {}), 0);
    } catch (err) {
      setError(err.message);
    }
  }

  const chip = explain ? chipFor(explain.status) : null;

  return (
    <section aria-labelledby="law-title">
      <h2 id="law-title">What the law says</h2>

      <label className="field">
        Deadline
        <select value={selectedRule || ""} onChange={(e) => setSelectedRule(e.target.value)}>
          {deadlines.map((d) => (
            <option key={d.rule_id} value={d.rule_id}>{d.title}</option>
          ))}
        </select>
      </label>

      {error && <p className="error" role="alert">{error}</p>}

      {explain && (
        <>
          <h3>{explain.title}</h3>
          <p><span className={`chip chip-${chip.tone}`}>{chip.label}</span>
            {explain.deadline_date && <> Deadline {explain.deadline_date}</>}</p>

          {!explain.law_text_available && <p className="panel">{explain.reason}</p>}

          {explain.law_text_available && (
            <>
              {explain.label && <p className="panel">{explain.label}</p>}
              {explain.quote && (
                <blockquote className="quote">
                  {explain.quote}
                  <cite>{explain.quote_source || explain.source}</cite>
                </blockquote>
              )}
              {explain.explanation && <div className="explanation">{explain.explanation}</div>}
            </>
          )}

          {explain.scope_note && <p className="panel">{explain.scope_note}</p>}
          {explain.warnings.map((w) => <p key={w} className="hint">{w}</p>)}

          {voiceEnabled && explain.explanation && (
            <div className="listen">
              <label className="field">
                Listen in
                <select value={language} onChange={(e) => setLanguage(e.target.value)}>
                  {LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
                </select>
              </label>
              <button type="button" onClick={listen}>Listen</button>
              {audioUrl && <audio ref={audioRef} controls src={audioUrl} />}
            </div>
          )}
        </>
      )}
      <Notice />
    </section>
  );
}
