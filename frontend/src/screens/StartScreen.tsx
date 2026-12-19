// Screen 1: who the person is to the family, the story (typed, recorded or from a text file),
// and "Read my story", which calls POST /cases/extract. Record calls POST /voice/transcribe.
import { useRef, useState } from "react";
import { extractStory, transcribeRecording } from "../api";
import Icon from "../components/Icon";
import { StepBar } from "../components/Chrome";
import { RELATIONS, SAMPLE_STORY, STEP_NAMES } from "../lib/content";
import type { Extraction, Relation } from "../types";

const card = "rounded-2xl border border-[#dce2e3] bg-white";
const field = "w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]";
const primary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-base font-semibold text-white transition hover:bg-[#0a6665] disabled:opacity-60";
const secondary = "inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-[#ccd6d8] bg-white px-2.5 py-2 text-center text-base font-semibold text-ink transition hover:bg-[#edf5f3] disabled:opacity-60";
const link = "inline-flex min-h-11 items-center gap-1.5 text-base font-semibold text-[#096c6b] underline-offset-4 hover:underline";

interface Props {
  step: number;
  relation: Relation | "";
  setRelation: (r: Relation) => void;
  story: string;
  setStory: (s: string) => void;
  attachment: string;
  setAttachment: (name: string) => void;
  names: string;
  setNames: (text: string) => void;
  voiceEnabled: boolean;
  onExtracted: (result: Extraction) => void;
  notice: string;
  setNotice: (text: string) => void;
}

function namesList(text: string): string[] {
  return text.split(",").map((s) => s.trim()).filter(Boolean);
}

const READING_STEPS = ["Finding the arrest date", "Finding where they are held", "Checking the charge"];

export default function StartScreen(props: Props) {
  const { step, relation, setRelation, story, setStory, attachment, setAttachment, names, setNames, voiceEnabled, onExtracted, notice, setNotice } = props;
  const [englishVersion, setEnglishVersion] = useState("");
  const [reading, setReading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const storyBox = useRef<HTMLTextAreaElement>(null);
  const file = useRef<HTMLInputElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const abort = useRef<AbortController | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);

  async function readStory() {
    if (!story.trim() && !attachment) {
      setNotice("Tell us what happened or attach a paper to continue.");
      storyBox.current?.focus();
      return;
    }
    setNotice("");
    setReading(true);
    setProgress(1);
    const controller = new AbortController();
    abort.current = controller;
    try {
      const result = await extractStory(story, namesList(names), controller.signal);
      if (controller.signal.aborted) return;
      setProgress(2);
      onExtracted(result);
    } catch (err) {
      if (!controller.signal.aborted) setNotice((err as Error).message);
    } finally {
      if (!controller.signal.aborted) setReading(false);
    }
  }

  function cancelReading() {
    abort.current?.abort();
    setReading(false);
    setProgress(0);
  }

  async function toggleRecording() {
    if (recorder.current) {
      recorder.current.stop();
      return;
    }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      setNotice(`The microphone is not available: ${(err as Error).message}`);
      return;
    }
    const chunks: Blob[] = [];
    const mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      recorder.current = null;
      setRecording(false);
      setBusy(true);
      try {
        const blob = new Blob(chunks, { type: mediaRecorder.mimeType || "audio/webm" });
        const result = await transcribeRecording(blob, namesList(names));
        if (result.transcript) setStory(result.transcript);
        setEnglishVersion(result.translation?.text ?? ""); // shown only when there is a translation
        if (result.extraction) onExtracted(result.extraction);
        else setNotice("No speech was heard in the recording.");
      } catch (err) {
        setNotice((err as Error).message);
      } finally {
        setBusy(false);
      }
    };
    mediaRecorder.start();
    recorder.current = mediaRecorder;
    setRecording(true);
    setNotice("Recording… tap Stop when you are done.");
  }

  function attachFile(selected: File | undefined) {
    if (!selected) return;
    setAttachment(selected.name);
    if (selected.type === "text/plain" || selected.name.endsWith(".txt")) {
      void selected.slice(0, 20000).text()
        .then((body) => setStory(story ? `${story}\n${body}` : body))
        .catch(() => setNotice("Could not read the file. You can type the details instead."));
      setNotice("");
    } else {
      setNotice("Paper attached for this session. This demo cannot read scanned documents.");
    }
    if (file.current) file.current.value = "";
  }

  return (
    <>
      <StepBar step={step} names={STEP_NAMES} />
      <section className={`${card} px-4 py-5 sm:px-6 lg:p-7`} aria-labelledby="start-title">
        <div className="mb-3 hidden size-12 place-items-center rounded-xl bg-[#e8f4f0] text-teal lg:grid"><Icon name="file" size={24} /></div>
        <h1 id="start-title" ref={heading} tabIndex={-1} className="max-w-[490px] text-[28px] leading-[1.22] font-bold tracking-[-.035em] outline-none lg:text-[32px]">
          Has someone been arrested? Tell us what happened.
        </h1>
        <p className="mt-2 max-w-[52ch] text-base leading-relaxed text-muted">Start with what you know. You can check the details before opening the detention clock.</p>
        <div className="my-5 border-t border-line" />

        <fieldset disabled={reading}>
          <legend className="mb-2 text-base font-semibold">Who are you to this person?</legend>
          <div className="flex flex-wrap gap-2">
            {RELATIONS.map(([value, text]) => (
              <button key={value} type="button" onClick={() => setRelation(value)} aria-pressed={relation === value}
                className={`min-h-11 rounded-full border px-3.5 py-2 text-base font-medium transition ${relation === value ? "border-[#8bbdb4] bg-[#e0f1eb] text-[#125c54]" : "border-[#d7dfe1] bg-white hover:bg-[#f0f5f4]"}`}>
                {relation === value && <span className="mr-1.5 inline-flex align-[-2px]"><Icon name="check" size={15} /></span>}
                {text}
              </button>
            ))}
          </div>
        </fieldset>

        <div className="mt-5">
          <div className="flex flex-wrap items-center justify-between gap-x-2">
            <label htmlFor="story" className="text-base font-semibold">What happened?</label>
            <button type="button" disabled={reading} className={`${link} text-sm`}
              onClick={() => { setStory(SAMPLE_STORY); if (!relation) setRelation("family"); setNotice(""); storyBox.current?.focus(); }}>
              Use a sample story
            </button>
          </div>
          <p id="story-help" className="mb-2 text-base leading-snug text-muted">If you know, include when they were arrested, where they are now, and whether they’ve been to court.</p>
          <textarea ref={storyBox} id="story" aria-describedby="story-help" disabled={reading} value={story}
            onChange={(e) => { setStory(e.target.value); setNotice(""); }}
            placeholder={`Example: ${SAMPLE_STORY}`}
            className={`${field} min-h-[108px] resize-y bg-[#fafbf9] leading-relaxed`} />
          {englishVersion && (
            <p className="mt-2 rounded-xl bg-[#f4f4f4] p-3 text-sm">
              <strong>English version, to check:</strong> {englishVersion}
            </p>
          )}
        </div>

        <div className="mt-5">
          <label htmlFor="names" className="text-base font-semibold">Names of people in the account</label>
          <p id="names-help" className="mb-2 text-base leading-snug text-muted">Write each name, separated by commas. Names are replaced with codes before anything is sent to the AI. Names you do not list are not removed.</p>
          <input id="names" aria-describedby="names-help" value={names} onChange={(e) => setNames(e.target.value)} placeholder="e.g. Tunde Ayodele, Grace Eze"
            className="w-full rounded-xl border border-[#cbd5d7] bg-white px-4 py-3 text-base text-ink placeholder:text-[#566476]" />
        </div>

        <div className="mt-2 grid grid-cols-2 gap-2.5">
          {voiceEnabled && (
            <button type="button" className={secondary} onClick={toggleRecording} disabled={busy || reading}>
              <span className="text-teal"><Icon name="mic" size={18} /></span>{recording ? "Stop recording" : "Record voice"}
            </button>
          )}
          <button type="button" className={secondary} onClick={() => file.current?.click()} disabled={reading}>
            <span className="text-teal"><Icon name="file" size={18} /></span>Upload a paper
          </button>
          <input ref={file} type="file" accept="image/*,application/pdf,.txt" hidden onChange={(e) => attachFile(e.currentTarget.files?.[0])} />
        </div>
        {attachment && (
          <div className="mt-2 flex items-center justify-between gap-2 rounded-lg bg-[#edf5f3] px-3 text-sm">
            <span className="min-w-0 truncate">{attachment}</span>
            <button type="button" className={`${link} shrink-0 text-sm`} onClick={() => setAttachment("")} disabled={reading}>Remove</button>
          </div>
        )}

        {reading ? (
          <div className="mt-5 rounded-xl border border-[#c7e1db] bg-[#eef7f4] px-4 py-3" role="status">
            <p className="font-semibold">Reading your story</p>
            <p className="mt-1 mb-2 text-sm text-muted">You’ll review what we find before it goes on the clock.</p>
            {READING_STEPS.slice(0, progress + 1).map((text, i) => (
              <div key={text} className="flex min-h-8 items-center gap-2 text-base">
                <span className="text-teal"><Icon name={i < progress ? "check" : "clock"} size={17} /></span>
                {text}{i < progress ? " ✓" : "…"}
              </div>
            ))}
            <button type="button" className={link} onClick={cancelReading}>Cancel</button>
          </div>
        ) : (
          <>
            <button type="button" className={`${primary} mt-5`} onClick={readStory} disabled={busy}>
              Read my story <Icon name="arrow" size={19} />
            </button>
            <p className="mt-2.5 flex items-start gap-2 text-sm leading-snug text-muted lg:hidden">
              <Icon name="lock" size={17} />Use made-up details. Cases are saved as samples only.
            </p>
          </>
        )}
        {notice && <p role="status" className="mt-3 text-base text-muted">{notice}</p>}
      </section>
    </>
  );
}
