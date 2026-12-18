import { useState } from "react";
import { extractStory, createCase, transcribeRecording } from "../api.js";
import Notice from "./Notice.jsx";

const RELATIONS = [
  ["parent", "Parent"],
  ["child", "Child"],
  ["sibling", "Sibling"],
  ["spouse", "Spouse"],
  ["friend", "Friend"],
  ["lawyer", "Lawyer"],
  ["other", "Other"],
];

const FIELD_LABELS = {
  arrest_date: "Arrest date",
  place_held: "Place held",
  charge: "Charge",
  remand_order_date: "Remand order date",
  court_appearance_date: "Next court date",
};

function namesList(text) {
  return text.split(",").map((s) => s.trim()).filter(Boolean);
}

export default function StartScreen({ setCaseId, setSelectedRule, voiceEnabled }) {
  const [relation, setRelation] = useState("");
  const [story, setStory] = useState("");
  const [names, setNames] = useState("");
  const [extraction, setExtraction] = useState(null);
  const [form, setForm] = useState({});
  const [custody, setCustody] = useState("custody");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [recorder, setRecorder] = useState(null);

  function fillForm(result) {
    setExtraction(result);
    setForm({
      arrest_date: result.fields.arrest_date || "",
      court_appearance_date: result.fields.court_appearance_date || "",
      remand_order_date: result.fields.remand_order_date || "",
      place_held: result.fields.place_held || "",
      charge: result.fields.charge || "",
    });
  }

  async function readStory() {
    setError("");
    setBusy(true);
    try {
      fillForm(await extractStory(story, namesList(names)));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function toggleRecording() {
    setError("");
    if (recorder) {
      recorder.stop();
      return;
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      setError("The microphone is not available: " + err.message);
      return;
    }
    const chunks = [];
    const mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      setRecorder(null);
      setBusy(true);
      try {
        const blob = new Blob(chunks, { type: mediaRecorder.mimeType || "audio/webm" });
        const result = await transcribeRecording(blob, namesList(names));
        if (result.transcript) setStory(result.transcript);
        if (result.extraction) fillForm(result.extraction);
        else setError("No speech was heard in the recording.");
      } catch (err) {
        setError(err.message);
      } finally {
        setBusy(false);
      }
    };
    mediaRecorder.start();
    setRecorder(mediaRecorder);
  }

  async function saveCase() {
    setError("");
    if (!relation) {
      setError("Choose who you are to this person.");
      return;
    }
    const empty = (v) => (v ? v : null);
    setBusy(true);
    try {
      const saved = await createCase({
        case_code: `SAMPLE-${Date.now()}`,
        custody_status: custody,
        arrest_date: empty(form.arrest_date),
        court_appearance_date: empty(form.court_appearance_date),
        remand_order_date: empty(form.remand_order_date),
        helper_relation: relation,
        is_sample: true,
      });
      setSelectedRule(null);
      setCaseId(saved.id);
      window.location.hash = "#clock";
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const missing = (key) => extraction && !extraction.fields[key];

  return (
    <section aria-labelledby="start-title">
      <h2 id="start-title">Start a case</h2>

      {!extraction && (
        <>
          <fieldset className="choice">
            <legend>Who are you to this person?</legend>
            {RELATIONS.map(([value, text]) => (
              <label key={value} className="option">
                <input
                  type="radio"
                  name="relation"
                  value={value}
                  checked={relation === value}
                  onChange={() => setRelation(value)}
                />
                {text}
              </label>
            ))}
          </fieldset>

          <label className="field">
            The family's account (English or Pidgin)
            <textarea
              value={story}
              onChange={(e) => setStory(e.target.value)}
              placeholder="Tell us what happened, in your own words."
              rows={7}
            />
          </label>

          <label className="field">
            Names of people in the account (comma separated)
            <input value={names} onChange={(e) => setNames(e.target.value)} placeholder="e.g. Tunde Ayodele" />
          </label>
          <p className="hint">Names are replaced with codes before anything is sent to the AI.</p>

          <button className="primary" type="button" onClick={readStory} disabled={busy || !story.trim()}>
            {busy ? "Reading…" : "Read my story"}
          </button>
          {voiceEnabled && (
            <button type="button" onClick={toggleRecording} disabled={busy}>
              {recorder ? "Stop recording" : "Record"}
            </button>
          )}
        </>
      )}

      {extraction && (
        <>
          {(extraction.label || extraction.warnings.length > 0) && (
            <p className="panel">{[extraction.label, ...extraction.warnings].filter(Boolean).join(" ")}</p>
          )}
          <h3>Check the details</h3>
          <p className="hint">Fields in red are ones the AI could not find. Fill them in or leave them empty.</p>

          {["arrest_date", "court_appearance_date", "remand_order_date"].map((key) => (
            <label key={key} className={`field ${missing(key) ? "missing" : ""}`}>
              {FIELD_LABELS[key]}
              {missing(key) && <span className="missing-note"> Not found in the account</span>}
              <input
                type="date"
                value={form[key] || ""}
                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
              />
            </label>
          ))}

          <label className="field">
            Custody status
            <select value={custody} onChange={(e) => setCustody(e.target.value)}>
              <option value="custody">In custody</option>
              <option value="bail">On bail</option>
            </select>
          </label>

          {["place_held", "charge"].map((key) => (
            <div key={key} className={`field readonly ${missing(key) ? "missing" : ""}`}>
              <span>{FIELD_LABELS[key]}</span>
              <span>{form[key] || "Not found in the account"}</span>
            </div>
          ))}
          <p className="hint">Place and charge are shown but not saved yet.</p>

          <fieldset className="choice">
            <legend>Who are you to this person?</legend>
            {RELATIONS.map(([value, text]) => (
              <label key={value} className="option">
                <input
                  type="radio"
                  name="relation-confirm"
                  value={value}
                  checked={relation === value}
                  onChange={() => setRelation(value)}
                />
                {text}
              </label>
            ))}
          </fieldset>

          <div className="demo">
            <strong>Demo only.</strong> Saving keeps sample cases only. Use made-up details, never a real person's.
          </div>
          <button className="primary" type="button" onClick={saveCase} disabled={busy}>
            Save case and see the clock
          </button>
          <button type="button" onClick={() => setExtraction(null)} disabled={busy}>
            Back
          </button>
        </>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      <Notice />
    </section>
  );
}
