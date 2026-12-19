"""FastAPI app and routes."""

import hmac
import json
import os
from datetime import date, datetime, timedelta, timezone
from typing import Literal, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import access, ai, complaints, coming_up, drafting, explain, models, privacy, ratelimit, rules, seed, voice

# How many calls a client may make in ten minutes to the routes that spend Gemini or YarnGPT money.
EXTRACT_LIMIT = ratelimit.RateLimiter(20, 600)
TTS_LIMIT = ratelimit.RateLimiter(30, 600)
TRANSCRIBE_LIMIT = ratelimit.RateLimiter(10, 600)
COMPLAINT_CHAT_LIMIT = ratelimit.RateLimiter(30, 600)
COMPLAINT_LETTER_LIMIT = ratelimit.RateLimiter(10, 600)

app = FastAPI(title="CaseWatch")

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # a short clip; the YarnGPT limit is 64 MiB and 600 seconds


class ExtractRequest(BaseModel):
    story: str = Field(min_length=1, max_length=8000, description="The family's account, in English or Pidgin")
    names: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Names of people in the story. They are replaced with codes before anything is sent to the AI.",
    )


class ListenRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    target_language: Literal["yo", "ha", "ig", "pcm"]
    voice: Optional[str] = Field(default=None, max_length=64)  # a voice id from GET /voice/voices; blank = default


@app.post("/cases/extract", dependencies=[Depends(EXTRACT_LIMIT.check)])
def extract_case(body: ExtractRequest) -> dict:
    """Turn a family's story into case fields: arrest date, place held, charge, remand and court dates."""
    try:
        return ai.extract_case_fields(body.story, body.names)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- cases: save a confirmed case and read its clock ------------------------
# Only made-up sample cases may be stored during the hackathon (CLAUDE.md).

class CaseIn(BaseModel):
    pin: str = Field(pattern=access.PIN_PATTERN, description="4 to 6 digits; opens the case on another device")
    case_code: Optional[str] = Field(default=None, min_length=1, max_length=40,
                                     description="Left empty, the server gives the next KW-NNNN code")
    custody_status: Literal["custody", "bail"]
    arrest_date: Optional[date] = None
    court_appearance_date: Optional[date] = None
    remand_order_date: Optional[date] = None
    remand_review_date: Optional[date] = None
    arrest_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$", description="Time of arrest, HH:MM")
    place_of_arrest: Optional[str] = Field(default=None, max_length=200, description="Where the person was arrested")
    place_held: Optional[str] = Field(default=None, max_length=200, description="Where the person is held now")
    arrest_recorded_date: Optional[date] = None
    police_bail_or_court_date: Optional[date] = None
    second_review_date: Optional[date] = None
    show_cause_hearing_date: Optional[date] = None
    arraignment_date: Optional[date] = None
    release_date: Optional[date] = None
    capital_offence: Optional[bool] = Field(default=None, description="Is the offence punishable by death? None if not known")
    still_on_remand: Optional[bool] = None
    remand_extended: Optional[bool] = None
    is_sample: Literal[True] = Field(default=True, description="Must be true: only sample cases are stored")
    helper_relation: Optional[Literal["parent", "child", "sibling", "spouse", "family", "friend", "lawyer", "ngo", "myself", "other"]] = Field(
        default=None, description="Who the helper is to the person detained"
    )


DATE_RESPONSE_FIELDS = models.DATE_FIELDS
BOOL_RESPONSE_FIELDS = models.BOOL_FIELDS


def _case_json(case: models.Case) -> dict:
    return {
        "id": case.id,
        "case_code": case.case_code,
        "custody_status": case.custody_status,
        **{name: getattr(case, name).isoformat() if getattr(case, name) else None
           for name in DATE_RESPONSE_FIELDS},
        **{name: getattr(case, name) for name in BOOL_RESPONSE_FIELDS},
        "arrest_time": case.arrest_time,
        "place_of_arrest": case.place_of_arrest,
        "place_held": case.place_held,
        "is_sample": case.is_sample,
        "helper_relation": case.helper_relation,
    }


def require_device(x_device_key: Optional[str] = Header(default=None, alias=access.DEVICE_HEADER)) -> str:
    """The device's key, as a hash. Without a key, the device has no access to any saved case."""
    if not x_device_key or len(x_device_key) < 16:
        raise HTTPException(status_code=401, detail="this browser has no device key yet; open the app here first")
    return access.device_hash(x_device_key)


def _accessible_case(conn, case_id: int, device: str):
    """The case if this device may see it. Otherwise 404, the same as for a case that does not exist."""
    case = models.get_case_by_id(conn, case_id)
    if case is None or not models.device_can_access(conn, case, device):
        raise HTTPException(status_code=404, detail="case not found")
    return case


def _open_db():
    conn = models.connect(models.DB_PATH)
    models.init_db(conn)
    return conn


@app.get("/cases")
def list_saved_cases(device: str = Depends(require_device)) -> dict:
    """The sample cases, plus the cases this device created or was given access to. Never every case."""
    conn = _open_db()
    try:
        seed.seed(models.DB_PATH)  # idempotent: existing sample codes are skipped
        return {"cases": [_case_json(case) for case in models.list_cases_for_device(conn, device)]}
    finally:
        conn.close()


@app.post("/cases", status_code=201)
def create_case(body: CaseIn, device: str = Depends(require_device)) -> dict:
    """Save a confirmed sample case, owned by this device. 409 if its case_code is already stored."""
    conn = _open_db()
    try:
        values = body.model_dump()
        pin = values.pop("pin")
        values["case_code"] = values["case_code"] or models.next_case_code(conn)
        values["owner_hash"] = device
        values["pin_hash"] = access.hash_pin(pin)
        case = models.Case(**values)
        if not models.insert_case(conn, case):
            raise HTTPException(status_code=409, detail="a case with this case_code already exists")
        saved = models.get_case(conn, case.case_code)
        models.grant_access(conn, saved.id, device, datetime.now(timezone.utc).isoformat(timespec="seconds"))
        return _case_json(saved)
    finally:
        conn.close()


class OpenCaseIn(BaseModel):
    case_code: str = Field(min_length=1, max_length=40)
    pin: str = Field(pattern=access.PIN_PATTERN)


@app.post("/cases/open")
def open_case(body: OpenCaseIn, device: str = Depends(require_device)) -> dict:
    """Open a saved case on this device, with its code and PIN. The device is then given access.
    A wrong code or PIN gets the same 404, so codes cannot be checked one by one."""
    conn = _open_db()
    try:
        case = models.get_case(conn, body.case_code)
        now = datetime.now(timezone.utc)
        if case is not None and case.locked_until and now >= datetime.fromisoformat(case.locked_until):
            # The lock has run out: start again with a fresh set of tries.
            models.clear_pin_failures(conn, case.id)
            case = models.get_case(conn, body.case_code)
        if case is not None and case.locked_until and now < datetime.fromisoformat(case.locked_until):
            # Locked: the PIN is not even checked, so a locked case gives nothing away.
            wait = max(1, int((datetime.fromisoformat(case.locked_until) - now).total_seconds() // 60) + 1)
            raise HTTPException(status_code=423, detail=f"too many wrong PIN tries; try again in {wait} minutes")
        if case is None:
            raise HTTPException(status_code=404, detail="no case with that code and PIN")
        if not access.check_pin(body.pin, case.pin_hash):
            failures = case.failed_pin_attempts + 1
            locked = None
            if failures >= access.PIN_MAX_FAILURES:
                locked = (now + timedelta(minutes=access.PIN_LOCK_MINUTES)).isoformat(timespec="seconds")
            models.record_pin_failure(conn, case.id, locked)
            raise HTTPException(status_code=404, detail="no case with that code and PIN")
        models.clear_pin_failures(conn, case.id)
        models.grant_access(conn, case.id, device, now.isoformat(timespec="seconds"))
        return _case_json(case)
    finally:
        conn.close()


@app.get("/cases/{case_id}/clock")
def case_clock(case_id: int, today: Optional[date] = None, device: str = Depends(require_device)) -> dict:
    """Each deadline from the rules engine for this case, with status and days overdue.
    `today` defaults to the server's date; pass ?today=YYYY-MM-DD to fix it."""
    conn = _open_db()
    try:
        case = _accessible_case(conn, case_id, device)
    finally:
        conn.close()
    check_day = today or rules.lagos_today()
    try:
        results = rules.evaluate(case.facts(), check_day)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "case_id": case.id,
        "today": check_day.isoformat(),
        "days_in_custody": rules.days_in_custody(case.arrest_date, case.custody_status, check_day),
        "deadlines": [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "source": r.source,
                "verified": r.verified,
                "status": r.status,
                "deadline_date": r.deadline_date.isoformat() if r.deadline_date else None,
                "completed_on": r.completed_on.isoformat() if r.completed_on else None,
                "days_left": r.days_left,
                "days_overdue": rules.days_overdue(r),
                "message": r.message,
            }
            for r in results
        ],
        "notice": "This is guidance, not legal advice.",
    }


def _now_param(now: Optional[str]) -> datetime:
    """`now` as an ISO time (for tests and for the SMS check); the real time in Lagos if not given."""
    if now is None:
        return datetime.now(rules.NIGERIA)
    try:
        moment = datetime.fromisoformat(now)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="now must be an ISO time, for example 2026-12-19T10:00:00+01:00") from exc
    return moment if moment.tzinfo else moment.replace(tzinfo=rules.NIGERIA)


@app.get("/cases/{case_id}/coming-up")
def coming_up_alarms(case_id: int, now: Optional[str] = None, lang: str = "en",
                     device: str = Depends(require_device)) -> dict:
    """Every deadline of this case that is not yet reached and falls within 48 hours of `now`, soonest first.
    Each has what it is, the one action, and a draft request letter. Empty when none is coming up."""
    if lang not in explain.SITE_LANGUAGE_NAMES:
        raise HTTPException(status_code=422, detail=f"lang must be one of {', '.join(explain.SITE_LANGUAGE_NAMES)}")
    moment = _now_param(now)
    conn = _open_db()
    try:
        case = _accessible_case(conn, case_id, device)
    finally:
        conn.close()
    try:
        results = rules.evaluate(case.facts(), moment.astimezone(rules.NIGERIA).date())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    rule_list = {r["id"]: r for r in rules.load_rules()}
    alarms = []
    for result, hours in rules.coming_up(results, moment):
        try:
            alarms.append(coming_up.alarm(rule_list[result.rule_id], result, hours, lang))
        except ai.AIConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"case_id": case.id, "now": moment.isoformat(timespec="minutes"), "coming_up": alarms}


ALARM_TOKEN_HEADER = "X-Alarm-Token"


@app.get("/alarms/check")
def alarms_check(now: Optional[str] = None, x_alarm_token: Optional[str] = Header(default=None, alias=ALARM_TOKEN_HEADER)) -> dict:
    """Every case with a deadline coming up within 48 hours: case id, rule and time. For the future SMS step.
    Needs the secret in ALARM_CHECK_TOKEN (sent in the X-Alarm-Token header). No names, codes, letters or AI."""
    expected = os.getenv("ALARM_CHECK_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="the alarm check is not set up on this server")
    if not x_alarm_token or not hmac.compare_digest(x_alarm_token, expected):
        raise HTTPException(status_code=401, detail="a valid alarm token is needed")
    moment = _now_param(now)
    conn = _open_db()
    try:
        cases = models.list_cases(conn)
    finally:
        conn.close()
    due = []
    for case in cases:
        try:
            results = rules.evaluate(case.facts(), moment.astimezone(rules.NIGERIA).date())
        except ValueError:
            continue
        hits = rules.coming_up(results, moment)
        if hits:
            due.append({
                "case_id": case.id,
                "deadlines": [{"rule_id": r.rule_id, "deadline_date": r.deadline_date.isoformat(),
                               "hours_left": int(h)} for r, h in hits],
            })
    return {"now": moment.isoformat(timespec="minutes"), "cases": due, "checked": len(cases)}


@app.get("/cases/{case_id}/deadlines/{rule_id}/explain")
def explain_deadline(case_id: int, rule_id: str, today: Optional[date] = None, lang: str = "en",
                     device: str = Depends(require_device)) -> dict:
    """Plain-English explanation of one deadline, quoting only text from /laws.
    If the law text is not in /laws, say so instead of answering."""
    conn = _open_db()
    try:
        case = _accessible_case(conn, case_id, device)
    finally:
        conn.close()

    rule = next((r for r in rules.load_rules() if r["id"] == rule_id), None)
    check_day = today or rules.lagos_today()
    try:
        results = rules.evaluate(case.facts(), check_day)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result = next((r for r in results if r.rule_id == rule_id), None)
    if rule is None or result is None:
        raise HTTPException(status_code=404, detail="this deadline does not apply to this case")

    if lang not in explain.SITE_LANGUAGE_NAMES:
        raise HTTPException(status_code=422, detail=f"lang must be one of {', '.join(explain.SITE_LANGUAGE_NAMES)}")
    try:
        body = explain.explain_rule(rule, result, check_day, lang)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except explain.ExplainError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"case_id": case.id, "today": check_day.isoformat(), **body}


class DraftIn(BaseModel):
    rule_id: Optional[str] = Field(default=None, description="The deadline to draft for. Omit for the first passed deadline.")


@app.post("/cases/{case_id}/actions/draft")
def draft_deadline_request(case_id: int, body: Optional[DraftIn] = None, today: Optional[date] = None, device: str = Depends(require_device)) -> dict:
    """Draft a short request to the right office for a passed deadline.
    The office comes from rules.json. Only passed deadlines are drafted for."""
    conn = _open_db()
    try:
        case = _accessible_case(conn, case_id, device)
    finally:
        conn.close()

    check_day = today or rules.lagos_today()
    try:
        results = rules.evaluate(case.facts(), check_day)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        result = drafting.choose_rule(results, body.rule_id if body else None, rules.load_rules())
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    rule = next(r for r in rules.load_rules() if r["id"] == result.rule_id)
    try:
        payload = drafting.draft_request(rule, result, check_day)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except drafting.DraftError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"case_id": case.id, "today": check_day.isoformat(), **payload}


class SentIn(BaseModel):
    rule_id: str = Field(min_length=1, max_length=80)
    office: Literal["legal_aid", "court", "human_rights"]
    draft_text: str = Field(min_length=1, max_length=8000)


@app.post("/cases/{case_id}/actions/sent", status_code=201)
def mark_request_sent(case_id: int, body: SentIn, device: str = Depends(require_device)) -> dict:
    """Keep a record that the helper has sent this request: office, final text and the time."""
    conn = _open_db()
    try:
        _accessible_case(conn, case_id, device)
        sent_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        new_id = models.insert_sent(conn, case_id, body.rule_id, body.office, body.draft_text, sent_at)
        return {"id": new_id, "case_id": case_id, "rule_id": body.rule_id, "office": body.office,
                "draft_text": body.draft_text, "sent_at": sent_at}
    finally:
        conn.close()


@app.get("/cases/{case_id}/sent")
def list_sent_requests(case_id: int, device: str = Depends(require_device)) -> dict:
    conn = _open_db()
    try:
        _accessible_case(conn, case_id, device)
        return {"case_id": case_id, "sent": models.list_sent(conn, case_id)}
    finally:
        conn.close()


# --- voice (YarnGPT). The key never leaves the server. ---------------------

@app.get("/voice/status")
def voice_status() -> dict:
    """Tells the page whether to show the voice buttons. Returns no key and no key details."""
    return {"enabled": voice.voice_enabled()}


CONTACTS_PATH = Path(__file__).resolve().parent.parent / "data" / "contacts.json"


@app.get("/contacts")
def list_contacts() -> dict:
    """Courts, the Correctional Service and police offices, from data/contacts.json. Public: no key needed."""
    with open(CONTACTS_PATH, encoding="utf-8") as handle:
        data = json.load(handle)
    return {"note": data["note"], "offices": data["offices"]}


# --- complaints: anyone can describe a complaint. Nothing is saved on the server. ---

COMPLAINT_LANGUAGES = tuple(explain.SITE_LANGUAGE_NAMES)


class ComplaintTurn(BaseModel):
    role: Literal["person", "assistant"]
    text: str = Field(min_length=1, max_length=4000)


class ComplaintChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    history: list[ComplaintTurn] = Field(default_factory=list, max_length=20)
    names: list[str] = Field(default_factory=list, max_length=20, description="Names in the message. Replaced with codes before the AI sees them.")
    lang: str = Field(default="en", max_length=4)


class ComplaintLetterIn(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    office_id: str = Field(min_length=1, max_length=40)
    names: list[str] = Field(default_factory=list, max_length=20)


def _complaint_call(fn, *args):
    """Run a complaint call and turn its failures into readable HTTP errors."""
    try:
        return fn(*args)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except complaints.ComplaintError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except privacy.PrivacyError as exc:
        # A name was still in the text after replacement. Nothing is sent in that case.
        raise HTTPException(status_code=500, detail="the message could not be prepared safely; nothing was sent") from exc


@app.get("/complaints/offices")
def complaint_offices() -> dict:
    """Where to take a complaint, with the source of each contact. Public: no key needed."""
    data = complaints.load_offices()
    return {"note": data["note"], "emergency": data["emergency"], "offices": data["offices"]}


@app.post("/complaints/chat", dependencies=[Depends(COMPLAINT_CHAT_LIMIT.check)])
def complaint_chat(body: ComplaintChatIn) -> dict:
    """One turn of the complaint chat. The chat history is sent by the page each time; the server keeps nothing."""
    if body.lang not in COMPLAINT_LANGUAGES:
        raise HTTPException(status_code=422, detail=f"lang must be one of {', '.join(COMPLAINT_LANGUAGES)}")
    history = [{"role": t.role, "text": t.text} for t in body.history]
    result = _complaint_call(complaints.chat, body.message, history, body.names, body.lang)
    result["offices"] = [complaints.office_by_id(i) for i in result["office_ids"]]
    return result


@app.post("/complaints/letter", dependencies=[Depends(COMPLAINT_LETTER_LIMIT.check)])
def complaint_letter(body: ComplaintLetterIn) -> dict:
    """A draft letter for one office. It is always marked as not sent."""
    if complaints.office_by_id(body.office_id) is None:
        raise HTTPException(status_code=422, detail="office_id is not one of the offices listed")
    return _complaint_call(complaints.draft_letter, body.message, body.office_id, body.names)


@app.get("/voice/voices")
def voice_voices() -> dict:
    """The voices the family can choose for Listen. Returns no key."""
    if not voice.voice_enabled():
        raise HTTPException(status_code=503, detail="voice is not set up on this server")
    try:
        return {"voices": voice.list_voices()}
    except voice.VoiceError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@app.post("/voice/tts", dependencies=[Depends(TTS_LIMIT.check)])
def voice_tts(body: ListenRequest, device: str = Depends(require_device)) -> dict:
    """Listen: mint a stream ticket for the text. The page plays stream_url."""
    if not voice.voice_enabled():
        raise HTTPException(status_code=503, detail="voice is not set up on this server")
    try:
        return voice.prepare_tts(body.text, body.target_language, body.voice)
    except voice.VoiceError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


VOICE_TRANSLATION_LANGUAGE = "en"  # the English version shown beside the transcript


@app.post("/voice/transcribe", dependencies=[Depends(TRANSCRIBE_LIMIT.check)])
def voice_transcribe(file: UploadFile = File(...), names: list[str] = Form(default=[]),
                     device: str = Depends(require_device)) -> dict:
    """Record: transcribe the clip, then read the transcript into case fields (names removed first)."""
    if not voice.voice_enabled():
        raise HTTPException(status_code=503, detail="voice is not set up on this server")
    audio = file.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="recording is too large; keep it under 10 MB")
    if not audio:
        raise HTTPException(status_code=422, detail="the recording is empty")
    try:
        result = voice.transcribe(audio, file.filename or "recording.webm", file.content_type or "audio/webm",
                                  target_language=VOICE_TRANSLATION_LANGUAGE)
    except voice.VoiceError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
    transcript = result["transcript"]
    try:
        extraction = ai.extract_case_fields(transcript, names[:20]) if transcript.strip() else None
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "transcript": transcript,
        "translation": result["translation"],  # English version for the family to check; None if unavailable
        "extraction": extraction,
        "credits_charged": result["credits_charged"],
    }


# The page itself. Mounted last so the API routes above take priority.
# Serve the React build when it exists (run `npm run build` in frontend/).
# Otherwise serve the older plain page in static/.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
REACT_BUILD = PROJECT_ROOT / "frontend" / "dist"
SITE_DIR = REACT_BUILD if (REACT_BUILD / "index.html").exists() else PROJECT_ROOT / "static"
app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
