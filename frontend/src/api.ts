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

// The device key identifies this browser. It is made here, kept in localStorage, and sent to the
// backend only in the X-Device-Key header. It is never sent to the AI.
const DEVICE_KEY_STORAGE = "casewatch-device-key";
let deviceKeyCache: string | null = null;

function newDeviceKey(): string {
  const bytes = new Uint8Array(24);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

function deviceKey(): string {
  if (deviceKeyCache) return deviceKeyCache;
  try {
    const stored = window.localStorage.getItem(DEVICE_KEY_STORAGE);
    if (stored && stored.length >= 16) {
      deviceKeyCache = stored;
    } else {
      deviceKeyCache = newDeviceKey();
      window.localStorage.setItem(DEVICE_KEY_STORAGE, deviceKeyCache);
    }
  } catch {
    // Storage blocked (private window): the key lasts only for this page load.
    deviceKeyCache = deviceKeyCache ?? newDeviceKey();
  }
  return deviceKeyCache;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("X-Device-Key", deviceKey());
  const response = await fetch(path, { ...options, headers });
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
  pin: string; // 4 to 6 digits; needed to open the case on another device
  custody_status: "custody" | "bail";
  arrest_date: string | null;
  arrest_time: string | null;
  place_of_arrest: string | null;
  place_held: string | null;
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

export interface Office {
  id: string;
  type: "court" | "police" | "correctional";
  name: string;
  address: string | null;
  address_note: string;
  phone: string | null;
  phone_note: string;
  source_url: string;
  verified_on: string;
}

// Courts, the Correctional Service and police. Addresses are from public sources; phones are empty until confirmed.
export const listContacts = () => request<{ note: string; offices: Office[] }>("/contacts");

// Opens a case saved on another device, with its case code and PIN.
export const openCase = (caseCode: string, pin: string) =>
  postJson<SavedCase>("/cases/open", { case_code: caseCode, pin });

export const getClock = (caseId: number, signal?: AbortSignal) =>
  request<Clock>(`/cases/${caseId}/clock`, { signal });

// The explanation in the chosen site language. The law quote is always in English.
export const getExplanation = (caseId: number, ruleId: string, lang: string = "en") =>
  request<Explanation>(`/cases/${caseId}/deadlines/${encodeURIComponent(ruleId)}/explain?lang=${lang}`);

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

// --- complaints: nothing is saved on the server. The page keeps the chat and sends it back each time. ---

export interface ComplaintOffice {
  id: string;
  name: string;
  handles: string;
  how: string;
  address: string | null;
  address_note?: string;
  phone: string | null;
  email?: string;
  status: "confirmed" | "unconfirmed";
  status_note: string;
  source_url: string;
  checked_on: string;
}

export interface ComplaintReply {
  reply: string;
  office_ids: string[];
  offices: ComplaintOffice[];
  custody: boolean;
  label: string | null;
  notice: string;
}

export interface ComplaintLetter {
  letter: string;
  sent: false;
  label: string;
  notice: string;
}

// A deadline that ends within 48 hours, with what it is, the one action to take and a draft letter.
// hours_left counts to 00:00 Lagos time on the deadline date.
export interface ComingUpLetter {
  text: string;
  sent: false;
  label: string;
}

export interface ComingUp {
  rule_id: string;
  title: string;
  deadline_date: string;
  hours_left: number;
  what: string | null;
  action: string | null;
  action_key: string | null; // a message key when the action is the generic one
  source: "gemini" | "sample" | "generic";
  label: string | null;
  language: string;
  notice: string;
  letter: ComingUpLetter;
}

export const getComingUp = (caseId: number, lang: string) =>
  request<{ case_id: number; now: string; coming_up: ComingUp[] }>(`/cases/${caseId}/coming-up?lang=${lang}`);

export const complaintOffices = () =>
  request<{ note: string; emergency: { number: string; note: string; source_url: string }; offices: ComplaintOffice[] }>("/complaints/offices");

export const complaintChat = (body: { message: string; history: { role: "person" | "assistant"; text: string }[]; names: string[]; lang: string }) =>
  postJson<ComplaintReply>("/complaints/chat", body);

export const complaintLetter = (body: { message: string; office_id: string; names: string[] }) =>
  postJson<ComplaintLetter>("/complaints/letter", body);
