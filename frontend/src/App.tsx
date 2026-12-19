// The app shell: shared state, routing between the screens, and the calls that load the case.
// Each screen lives in src/screens/ and calls the backend only through src/api.ts.
import { useEffect, useState } from "react";
import { getClock, getVoiceStatus, listCases } from "./api";
import type { Clock, Extraction, Relation, SavedCase } from "./types";
import { AID_URL, BottomNav, Footer, Header, Sidebar, type NavItem } from "./components/Chrome";
import { useT } from "./i18n";
import { EMPTY_DETAILS, SAMPLE_STORY, type Answer, type Details } from "./lib/content";
import StartScreen from "./screens/StartScreen";
import ConfirmScreen from "./screens/ConfirmScreen";
import ClockScreen from "./screens/ClockScreen";
import LawScreen from "./screens/LawScreen";
import ActionScreen from "./screens/ActionScreen";
import CasesScreen from "./screens/CasesScreen";
import ComplaintChat from "./components/ComplaintChat";

export type Screen = "start" | "confirm" | "clock" | "law" | "action" | "cases";

const STEP_OF: Partial<Record<Screen, number>> = { start: 1, confirm: 2, law: 3, action: 4 };
// Message keys for the header title of each screen.
const TITLE_OF: Record<Screen, string> = {
  start: "nav.start", confirm: "nav.start", clock: "nav.clock", law: "nav.clock", action: "nav.clock", cases: "nav.cases",
};

const CASE_ID_KEY = "cw_case_id";

function readStoredCaseId(): number | null {
  try {
    return Number(localStorage.getItem(CASE_ID_KEY)) || null;
  } catch {
    return null;
  }
}

function writeStoredCaseId(id: number | null) {
  try {
    if (id) localStorage.setItem(CASE_ID_KEY, String(id));
    else localStorage.removeItem(CASE_ID_KEY);
  } catch {
    /* storage blocked: the case still works for this visit */
  }
}

const SCREEN_NAMES: Screen[] = ["start", "confirm", "clock", "law", "action", "cases"];

// The screen named in the URL hash, so a reload or a direct link opens the same screen.
function screenFromHash(): Screen {
  const name = window.location.hash.replace("#", "") as Screen;
  return SCREEN_NAMES.includes(name) ? name : "start";
}

export default function App() {
  const { t } = useT();
  const [screen, setScreen] = useState<Screen>(screenFromHash);
  const [prior, setPrior] = useState<Screen>("clock");
  const [voiceEnabled, setVoiceEnabled] = useState(false);

  // Story and details, before a case is saved.
  const [relation, setRelation] = useState<Relation | "">("");
  const [story, setStory] = useState("");
  const [attachment, setAttachment] = useState("");
  const [names, setNames] = useState("");
  const [details, setDetails] = useState<Details>(EMPTY_DETAILS);
  const [notFound, setNotFound] = useState<(keyof Details)[]>([]);
  const [extraction, setExtraction] = useState<Extraction | null>(null);

  // The saved case and its clock.
  const [caseId, setCaseIdState] = useState<number | null>(readStoredCaseId);
  const [kase, setKase] = useState<SavedCase | null>(null);
  const [clock, setClock] = useState<Clock | null>(null);
  const [clockError, setClockError] = useState("");
  const [selectedMilestone, setSelectedMilestone] = useState(0);

  const [notice, setNotice] = useState("");

  function setCaseId(id: number | null) {
    setCaseIdState(id);
    writeStoredCaseId(id);
  }

  // Voice status decides whether Record and Listen are shown.
  useEffect(() => {
    getVoiceStatus().then((s) => setVoiceEnabled(Boolean(s.enabled))).catch(() => setVoiceEnabled(false));
  }, []);

  // Screens follow the URL hash, so the back button and bookmarks work.
  useEffect(() => {
    const onHash = () => setScreen(screenFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Load the saved case from the server whenever the id changes.
  useEffect(() => {
    if (!caseId) { setKase(null); setClock(null); return; }
    let cancelled = false;
    listCases()
      .then(({ cases }) => {
        if (cancelled) return;
        const found = cases.find((c) => c.id === caseId) ?? null;
        // Keep the case we already have (for example, just saved) if the server's list does not show it.
        if (found) setKase(found);
        else setKase((current) => (current && current.id === caseId ? current : null));
        if (!found) setClockError("This case is not on the server any more. Start a case again.");
      })
      .catch((err: Error) => { if (!cancelled) setClockError(err.message); });
    return () => { cancelled = true; };
  }, [caseId]);

  // Load the clock whenever the case is known.
  useEffect(() => {
    if (!kase) return;
    let cancelled = false;
    getClock(kase.id)
      .then((c) => { if (!cancelled) { setClock(c); setClockError(""); } })
      .catch((err: Error) => { if (!cancelled) setClockError(err.message); });
    return () => { cancelled = true; };
  }, [kase]);

  function go(next: Screen) {
    setNotice("");
    setScreen(next);
    window.location.hash = `#${next}`;
    window.scrollTo(0, 0);
  }

  function startNew() {
    setStory("");
    setAttachment("");
    setNames("");
    setRelation("");
    setDetails(EMPTY_DETAILS);
    setExtraction(null);
    setNotFound([]);
    go("start");
  }

  function openCase(id: number) {
    setCaseId(id);
    setSelectedMilestone(0);
    go("clock");
  }

  function openAction(from: Screen) {
    setPrior(from);
    go("action");
  }

  function acceptExtraction(result: Extraction) {
    setExtraction(result);
    setNotFound(
      (Object.entries({
        arrest: result.fields.arrest_date,
        place: result.fields.place_held,
        charge: result.fields.charge,
        remand: result.fields.remand_order_date,
        court: result.fields.court_appearance_date,
      }) as [keyof Details, string | null][])
        .filter(([, value]) => !value)
        .map(([key]) => key),
    );
    // A yes/no answer the story does not give stays "Not sure" (unknown), never a guess.
    const answer = (value: "yes" | "no" | null): Answer => value ?? "unknown";
    setDetails({
      ...EMPTY_DETAILS,
      arrest: result.fields.arrest_date ?? "",
      arrestTime: result.fields.arrest_time ?? "",
      placeOfArrest: result.fields.place_of_arrest ?? "",
      place: result.fields.place_held ?? "",
      charge: result.fields.charge ?? "",
      policeBailOrCourt: result.fields.police_bail_or_court_date ?? "",
      remand: result.fields.remand_order_date ?? "",
      court: result.fields.court_appearance_date ?? "",
      stillOnRemand: answer(result.fields.still_on_remand),
      remandExtended: answer(result.fields.remand_extended),
    });
    go("confirm");
  }

  const nav: NavItem[] = [
    { title: t("nav.start"), icon: "plus", active: screen === "start" || screen === "confirm", action: startNew },
    { title: t("nav.clock"), icon: "clock", active: ["clock", "law", "action"].includes(screen), action: () => kase && go("clock") },
    { title: t("nav.cases"), icon: "folder", active: screen === "cases", action: () => go("cases") },
  ];

  const step = STEP_OF[screen];

  return (
    <div className="mx-auto min-h-screen lg:grid lg:grid-cols-[232px_minmax(0,1fr)] xl:grid-cols-[252px_minmax(0,1fr)]">
      <Sidebar nav={nav} onBrand={startNew} />
      <div className="min-w-0">
        <Header current={t(TITLE_OF[screen])} onBrand={startNew} />
        <div className="mx-auto grid max-w-[1176px] items-start gap-6 px-4 pt-5 pb-8 sm:px-7 lg:grid-cols-[minmax(0,1fr)_240px] lg:gap-6 lg:pt-8 xl:grid-cols-[minmax(0,1fr)_300px] xl:gap-8 xl:px-10">
          <main className="min-w-0" id="main">
            {screen === "start" && (
              <StartScreen
                step={step ?? 1}
                relation={relation}
                setRelation={setRelation}
                story={story}
                setStory={setStory}
                attachment={attachment}
                setAttachment={setAttachment}
                names={names}
                setNames={setNames}
                voiceEnabled={voiceEnabled}
                onExtracted={acceptExtraction}
                notice={notice}
                setNotice={setNotice}
              />
            )}
            {screen === "confirm" && (
              <ConfirmScreen
                details={details}
                setDetails={setDetails}
                notFound={notFound}
                extraction={extraction}
                relation={relation}
                onSaved={(saved) => { setKase(saved); setCaseId(saved.id); setSelectedMilestone(0); go("clock"); }}
                onBack={() => go("start")}
              />
            )}
            {screen === "clock" && (
              <ClockScreen
                kase={kase}
                clock={clock}
                error={clockError}
                onRead={(index) => { setSelectedMilestone(index); go("law"); }}
                onAction={() => openAction("clock")}
                onNew={startNew}
              />
            )}
            {screen === "law" && (
              <LawScreen
                kase={kase}
                clock={clock}
                index={selectedMilestone}
                setIndex={setSelectedMilestone}
                voiceEnabled={voiceEnabled}
                onBack={() => go("clock")}
                onAction={() => openAction("law")}
              />
            )}
            {screen === "action" && (
              <ActionScreen
                kase={kase}
                clock={clock}
                index={selectedMilestone}
                onBack={() => go(prior)}
              />
            )}
            {screen === "cases" && <CasesScreen onOpen={openCase} onStart={startNew} />}
            <Footer />
          </main>
          <aside aria-label={t("app.aboutAria")} className="hidden space-y-4 lg:block">
            <AboutPanel onSample={() => { setCaseId(null); setKase(null); startNew(); setStory(SAMPLE_STORY); }} />
          </aside>
        </div>
        <BottomNav nav={nav} />
      </div>
      <ComplaintChat onOpenClock={(story, typedNames) => { setStory(story); setNames(typedNames); setAttachment(""); go("start"); }} />
    </div>
  );
}

// The design's side panel: how the clock works and the demo note.
function AboutPanel({ onSample }: { onSample: () => void }) {
  const { t } = useT();
  const steps = ["about.s1", "about.s2", "about.s3"];
  return (
    <>
      <section className="overflow-hidden rounded-2xl border border-[#d2e4df] bg-[#eaf4f0] p-5 xl:p-6">
        <div className="text-sm font-bold tracking-[.095em] text-[#236b60] uppercase">{t("about.heading")}</div>
        <h2 className="text-[22px] leading-tight font-bold tracking-[-.025em]">{t("about.title")}</h2>
        <ol className="mt-3 space-y-2.5 text-base text-[#3b5a58]">
          {steps.map((key, i) => (
            <li key={key} className="flex items-start gap-2.5 leading-snug">
              <span className="grid size-6 shrink-0 place-items-center rounded-full bg-[#d9ebe5] text-sm font-bold text-[#225c53]">{i + 1}</span>{t(key)}
            </li>
          ))}
        </ol>
        <button className="mt-2 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-[#096c6b] underline-offset-4 hover:underline" onClick={onSample}>
          {t("about.sample")}
        </button>
      </section>
      <section className="flex items-start gap-3 rounded-2xl border border-line bg-white p-4 xl:p-5">
        <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-[#eef3f3] text-[#3d6765]">i</span>
        <div>
          <h2 className="text-base font-bold">{t("about.demoTitle")}</h2>
          <p className="mt-1 text-base leading-snug text-muted">{t("about.demoText")}</p>
          <a href={AID_URL} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sm font-semibold text-[#096c6b]">{t("legalAid")}</a>
        </div>
      </section>
    </>
  );
}
