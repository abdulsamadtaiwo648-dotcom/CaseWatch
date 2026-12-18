import { useEffect, useState } from "react";
import { draftRequest, getClock, listSent, markSent } from "../api.js";
import NoCase from "./NoCase.jsx";
import Notice from "./Notice.jsx";

const OFFICE_NAMES = {
  legal_aid: "Legal Aid Council of Nigeria",
  court: "The court (write to the registrar)",
  human_rights: "National Human Rights Commission",
};

export default function ActionScreen({ caseId, selectedRule }) {
  const [draft, setDraft] = useState(null);
  const [text, setText] = useState("");
  const [office, setOffice] = useState("");
  const [sent, setSent] = useState([]);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    (async () => {
      try {
        const clock = await getClock(caseId);
        if (!clock.deadlines.some((d) => d.status === "passed")) {
          if (!cancelled) setError("No deadline has passed yet, so there is no request to draft.");
          return;
        }
        const chosen = clock.deadlines.find((d) => d.rule_id === selectedRule);
        const ruleId = chosen && chosen.status === "passed" ? chosen.rule_id : null;
        const data = await draftRequest(caseId, ruleId);
        if (cancelled) return;
        if (!data.law_text_available) {
          setError(data.reason);
          return;
        }
        setDraft(data);
        setText(data.draft);
        setOffice(data.office || "");
        setError("");
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    })();
    listSent(caseId).then((r) => { if (!cancelled) setSent(r.sent); }).catch(() => {});
    return () => { cancelled = true; };
  }, [caseId, selectedRule]);

  if (!caseId) return <NoCase />;

  async function copyDraft() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("Copied. Paste it into your message or letter.");
    } catch {
      setStatus("Could not copy here. Select the text and copy it by hand.");
    }
  }

  async function saveAsSent() {
    setError("");
    if (!office) {
      setError("Choose the office this was sent to.");
      return;
    }
    try {
      const record = await markSent(caseId, {
        rule_id: draft.rule_id,
        office,
        draft_text: text,
      });
      setSent([...sent, record]);
      setStatus(`Saved as sent at ${record.sent_at.replace("T", " ").replace("+00:00", " UTC")}.`);
    } catch (err) {
      setError(err.message);
    }
  }

  const officeNeeded = draft && !draft.office;

  return (
    <section aria-labelledby="action-title">
      <h2 id="action-title">Take action</h2>
      {error && <p className="error" role="alert">{error}</p>}

      {draft && (
        <>
          <p>
            <strong>To:</strong>{" "}
            {draft.office_name || "Choose the office below"}
          </p>
          {draft.office_note && <p className="hint">{draft.office_note}</p>}
          {draft.label && <p className="panel">{draft.label}</p>}
          {draft.warnings.map((w) => <p key={w} className="hint">{w}</p>)}

          {officeNeeded && (
            <label className="field">
              Office this will be sent to
              <select value={office} onChange={(e) => setOffice(e.target.value)}>
                <option value="">Choose an office</option>
                {draft.office_options.map((key) => (
                  <option key={key} value={key}>{OFFICE_NAMES[key]}</option>
                ))}
              </select>
            </label>
          )}

          <label className="field">
            Your request (you can edit it)
            <textarea rows={14} value={text} onChange={(e) => setText(e.target.value)} />
          </label>
          {draft.placeholders.length > 0 && (
            <p className="hint">Fill in before sending: {draft.placeholders.join(", ")}</p>
          )}

          <button className="primary" type="button" onClick={copyDraft}>Copy</button>
          <button type="button" onClick={saveAsSent}>Save as sent</button>
          {status && <p className="hint" role="status">{status}</p>}
        </>
      )}

      {sent.length > 0 && (
        <>
          <h3>Sent</h3>
          <ul className="sent-list">
            {sent.map((s) => (
              <li key={s.id}>
                {OFFICE_NAMES[s.office] || s.office}, {s.sent_at.replace("T", " ").replace("+00:00", " UTC")}
              </li>
            ))}
          </ul>
        </>
      )}
      <Notice />
    </section>
  );
}
