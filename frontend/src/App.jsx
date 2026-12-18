import { useEffect, useState } from "react";
import { getVoiceStatus } from "./api.js";
import StartScreen from "./screens/Start.jsx";
import ClockScreen from "./screens/Clock.jsx";
import LawScreen from "./screens/Law.jsx";
import ActionScreen from "./screens/Action.jsx";

const SCREENS = [
  { id: "start", label: "Start" },
  { id: "clock", label: "Clock" },
  { id: "law", label: "The law" },
  { id: "action", label: "Take action" },
];

function currentScreen() {
  const name = window.location.hash.replace("#", "");
  return SCREENS.some((s) => s.id === name) ? name : "start";
}

// The case id is kept in this browser only, so a reload stays on the same case.
function readStoredCaseId() {
  try {
    return Number(localStorage.getItem("cw_case_id")) || null;
  } catch {
    return null;
  }
}

export default function App() {
  const [screen, setScreen] = useState(currentScreen);
  const [caseId, setCaseIdState] = useState(readStoredCaseId);
  const [selectedRule, setSelectedRule] = useState(null);
  const [voiceEnabled, setVoiceEnabled] = useState(false);

  useEffect(() => {
    const onHash = () => setScreen(currentScreen());
    window.addEventListener("hashchange", onHash);
    getVoiceStatus()
      .then((s) => setVoiceEnabled(Boolean(s.enabled)))
      .catch(() => setVoiceEnabled(false));
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  function setCaseId(id) {
    setCaseIdState(id);
    try {
      if (id) localStorage.setItem("cw_case_id", String(id));
      else localStorage.removeItem("cw_case_id");
    } catch {
      /* storage blocked: the case still works for this visit */
    }
  }

  const shared = { caseId, setCaseId, selectedRule, setSelectedRule, voiceEnabled };

  return (
    <>
      <header className="app-header">
        <h1>CaseWatch</h1>
      </header>
      <main className="screen">
        {screen === "start" && <StartScreen {...shared} />}
        {screen === "clock" && <ClockScreen {...shared} />}
        {screen === "law" && <LawScreen {...shared} />}
        {screen === "action" && <ActionScreen {...shared} />}
      </main>
      <nav className="tabs" aria-label="Screens">
        {SCREENS.map((s) => (
          <a
            key={s.id}
            href={`#${s.id}`}
            aria-current={screen === s.id ? "page" : undefined}
          >
            {s.label}
          </a>
        ))}
      </nav>
    </>
  );
}
