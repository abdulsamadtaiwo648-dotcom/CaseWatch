import { useEffect, useState } from "react";
import { getClock } from "../api.js";
import { chipFor, deadlineDetail, bannerFor } from "../status.js";
import NoCase from "./NoCase.jsx";
import Notice from "./Notice.jsx";

export default function ClockScreen({ caseId, setSelectedRule }) {
  const [clock, setClock] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    getClock(caseId)
      .then((data) => { if (!cancelled) { setClock(data); setError(""); } })
      .catch((err) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [caseId]);

  if (!caseId) return <NoCase />;

  function openDeadline(ruleId) {
    setSelectedRule(ruleId);
    window.location.hash = "#law";
  }

  return (
    <section aria-labelledby="clock-title">
      <h2 id="clock-title">The clock</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {!clock && !error && <p>Loading…</p>}

      {clock && (
        <>
          <p className="custody">
            {clock.days_in_custody === null
              ? "Not in custody, or the arrest date is not known."
              : <>Days in custody: <strong>{clock.days_in_custody}</strong></>}
          </p>
          <p className={`banner banner-${bannerFor(clock.deadlines).tone}`}>
            {bannerFor(clock.deadlines).text}
          </p>

          <ol className="timeline">
            {clock.deadlines.map((d) => {
              const chip = chipFor(d.status);
              return (
                <li key={d.rule_id} className={`tl-item tone-${chip.tone}`}>
                  <button type="button" className="tl-button" onClick={() => openDeadline(d.rule_id)}>
                    <span className="tl-title">{d.title}</span>
                    <span className={`chip chip-${chip.tone}`}>{chip.label}</span>
                    <span className="tl-detail">{deadlineDetail(d)}</span>
                    {!d.verified && <span className="tl-detail">Not yet checked by a lawyer.</span>}
                  </button>
                </li>
              );
            })}
          </ol>
          {clock.deadlines.length === 0 && <p>No deadlines apply to this case yet.</p>}
        </>
      )}
      <Notice />
    </section>
  );
}
