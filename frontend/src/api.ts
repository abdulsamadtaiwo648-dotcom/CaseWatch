// Every call to the FastAPI backend goes through this file.
// The browser holds no API keys: the server reads them from its own environment.

import type {
  Clock,
  Draft,
  Explanation,
  Extraction,
  OfficeKey,
  Relation,
  SavedCase,
  SentRecord,
  Transcription,
  VoiceLanguage,
} from "./types";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, options);
  const body = (await response.json().catch(() => ({}))) as { detail?: string };
  if (!response.ok) {
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return body as T;
}

function postJson<T>(path: string, data: unknown, signal?: AbortSignal): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(data),
    signal,
  });
}

export const getVoiceStatus = () => request<{ enabled: boolean }>("/voice/status");

export const extractStory = (story: string, names: string[], signal?: AbortSignal) =>
  postJson<Extraction>("/cases/extract", { story, names }, signal);

export function transcribeRecording(blob: Blob, names: string[]) {
  const form = new FormData();
  form.append("file", blob, "recording.webm");
  names.forEach((name) => form.append("names", name));
  return request<Transcription>("/voice/transcribe", { method: "POST", body: form });
}

export interface NewCase {
  case_code?: string; // left out: the server gives the next KW-NNNN code
  custody_status: "custody" | "bail";
  arrest_date: string | null;
  arrest_time: string | null;
  place_of_arrest: string | null;
  court_appearance_date: string | null;
  remand_order_date: string | null;
  arrest_recorded_date: string | null;
  police_bail_or_court_date: string | null;
  second_review_date: string | null;
  show_cause_hearing_date: string | null;
  arraignment_date: string | null;
  release_date: string | null;
  capital_offence: boolean | null;
  still_on_remand: boolean | null;
  remand_extended: boolean | null;
  helper_relation: Relation;
  is_sample: true;
}

export const createCase = (caseBody: NewCase) => postJson<SavedCase>("/cases", caseBody);

export const listCases = () => request<{ cases: SavedCase[] }>("/cases");

export const getClock = (caseId: number, signal?: AbortSignal) =>
  request<Clock>(`/cases/${caseId}/clock`, { signal });

export const getExplanation = (caseId: number, ruleId: string) =>
  request<Explanation>(`/cases/${caseId}/deadlines/${encodeURIComponent(ruleId)}/explain`);

export const draftRequest = (caseId: number, ruleId: string | null) =>
  postJson<Draft>(`/cases/${caseId}/actions/draft`, ruleId ? { rule_id: ruleId } : {});

export const markSent = (caseId: number, sent: { rule_id: string; office: OfficeKey; draft_text: string }) =>
  postJson<SentRecord>(`/cases/${caseId}/actions/sent`, sent);

export const listSent = (caseId: number) =>
  request<{ case_id: number; sent: SentRecord[] }>(`/cases/${caseId}/sent`);

export interface VoiceOption {
  id: string;
  name: string;
  default: boolean;
}

// The voices the family can choose from. The server gets them from YarnGPT, so no key reaches the page.
export const listVoices = () => request<{ voices: VoiceOption[] }>("/voice/voices");

// `voice` is optional: left out, YarnGPT's default voice is used.
export const textToSpeech = (text: string, targetLanguage: VoiceLanguage, voice?: string) =>
  postJson<{ stream_url: string }>("/voice/tts", { text, target_language: targetLanguage, voice: voice || undefined });
