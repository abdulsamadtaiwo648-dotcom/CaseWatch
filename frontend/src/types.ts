// Shapes of the FastAPI responses the frontend reads. They mirror app/main.py and the modules it calls.

export type EngineStatus = "passed" | "due soon" | "upcoming" | "met" | "met late" | "unknown";

export interface ClockDeadline {
  rule_id: string;
  title: string;
  source: string;
  verified: boolean;
  status: EngineStatus;
  deadline_date: string | null;
  completed_on: string | null;
  days_left: number | null;
  days_overdue: number;
  message?: string | null; // what to do when the status is unknown, e.g. "Ask the police station"
}

export interface Clock {
  case_id: number;
  today: string;
  days_in_custody: number | null;
  deadlines: ClockDeadline[];
  notice: string;
}

export interface SavedCase {
  id: number;
  case_code: string;
  custody_status: "custody" | "bail";
  arrest_date: string | null;
  arrest_time: string | null;
  place_of_arrest?: string | null;
  place_held?: string | null;
  court_appearance_date: string | null;
  remand_order_date: string | null;
  remand_review_date: string | null;
  arrest_recorded_date: string | null;
  police_bail_or_court_date: string | null;
  second_review_date: string | null;
  show_cause_hearing_date: string | null;
  arraignment_date: string | null;
  release_date: string | null;
  capital_offence: boolean | null;
  still_on_remand: boolean | null;
  remand_extended: boolean | null;
  is_sample: boolean;
  helper_relation: string | null;
}

export interface Extraction {
  source: "gemini" | "sample";
  label: string | null;
  fields: {
    arrest_date: string | null;
    arrest_time: string | null; // HH:MM
    place_of_arrest: string | null;
    place_held: string | null;
    charge: string | null;
    police_bail_or_court_date: string | null; // the FIRST court appearance, never the next one
    remand_order_date: string | null;
    court_appearance_date: string | null; // the NEXT court date
    still_on_remand: "yes" | "no" | null;
    remand_extended: "yes" | "no" | null;
  };
  warnings: string[];
  notice: string;
}

export interface Transcription {
  transcript: string;
  // English version of the transcript, for the family to check. Null when not available.
  translation: { status: string | null; text: string | null; message: string | null } | null;
  extraction: Extraction | null;
}

export interface Explanation {
  language?: string; // the language of the explanation text; "en" when the translation was not used
  case_id: number;
  today: string;
  rule_id: string;
  title: string;
  source: string;
  verified: boolean;
  status: EngineStatus;
  deadline_date: string | null;
  quote: string | null;
  quote_source: string | null;
  scope_note: string | null;
  warnings: string[];
  notice: string;
  law_text_available: boolean;
  explanation: string | null;
  label: string | null;
  explanation_source: "gemini" | "sample" | null;
  reason: string | null;
}

export type OfficeKey = "legal_aid" | "court" | "human_rights";

export interface Draft {
  case_id: number;
  today: string;
  rule_id: string;
  title: string;
  source: string;
  verified: boolean;
  status: EngineStatus;
  deadline_date: string;
  days_overdue: number;
  scope_note: string | null;
  warnings: string[];
  notice: string;
  law_text_available: boolean;
  office: OfficeKey | null;
  office_name: string | null;
  office_note: string | null;
  office_verified: boolean | null;
  office_options: OfficeKey[];
  draft: string | null;
  placeholders: string[];
  label: string | null;
  draft_source: "gemini" | "sample" | null;
  reason: string | null;
}

export interface SentRecord {
  id: number;
  case_id: number;
  rule_id: string;
  office: OfficeKey;
  draft_text: string;
  sent_at: string;
}

export type Relation =
  | "parent" | "child" | "sibling" | "spouse" | "family" | "friend" | "lawyer" | "ngo" | "myself" | "other";
export type VoiceLanguage = "pcm" | "yo" | "ha" | "ig";
