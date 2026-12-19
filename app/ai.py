"""Gemini calls. This module reads a family's story into case fields.

Rules this module follows:
- Names are replaced with codes (app/privacy.py) before any text leaves the machine.
- Without a GEMINI_API_KEY, the response is a clearly labelled sample. Nothing is sent.
- The AI only reads dates from the story. Dates are checked here, never calculated.
- Every answer carries the guidance notice.
"""

from __future__ import annotations

import json
import os
from datetime import date
from typing import Any, Optional

from dotenv import load_dotenv

from app import rules
from app.privacy import make_codes, prepare_request, restore

load_dotenv()

NOTICE = "This is guidance, not legal advice."
AI_BUSY = "The AI service did not answer. It may be busy. Wait a minute and try again."
FIELDS = ("arrest_date", "place_of_arrest", "place_held", "charge", "remand_order_date", "court_appearance_date")
DATE_FIELDS = ("arrest_date", "remand_order_date", "court_appearance_date")
SAMPLE_STORIES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sample_stories.json")

INSTRUCTIONS = """You read a family's account of an arrest in Nigeria. The account may be in English or Pidgin.
Return only a JSON object with exactly these keys:
- "arrest_date": the date of arrest, as YYYY-MM-DD, or null
- "place_of_arrest": the place where the person was arrested (a street, area or town), or null
- "place_held": only the police station or custodial centre where the person is held now, or null. Not the place of arrest.
- "charge": the offence the person is charged with, in the words of the account, or null
- "remand_order_date": the date the magistrate or court remanded the person in custody, as YYYY-MM-DD, or null
- "court_appearance_date": the next court date, as YYYY-MM-DD, or null

Rules:
- Use only what the account says. If it does not say, use null. Do not guess.
- Use [PERSON-n] codes exactly as they appear. Never write a person's name.
- A date the account states: copy it as YYYY-MM-DD.
- A day phrase with no calendar date (for example "yesterday", "last week Monday" or "Monday night"): use null. Do not work out the date; the app does that from the phrase.
- Otherwise use null.
- Output JSON only, with no other text.

The account:
"""


class ExtractionError(RuntimeError):
    """The model's reply could not be used."""


# Used when GEMINI_MODEL is not set (for example, when the host does not pass the variable through).
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def gemini_model() -> str:
    """The model name: GEMINI_MODEL if set, otherwise the default above."""
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL


class AIConfigError(RuntimeError):
    """The AI is configured with a key but not a model."""


def _load_samples() -> list[dict]:
    with open(SAMPLE_STORIES_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def _normalise(text: str) -> str:
    return " ".join(text.split())


def _sample_for(story: str) -> Optional[dict]:
    wanted = _normalise(story)
    for sample in _load_samples():
        if _normalise(sample["story"]) == wanted:
            return sample
    return None


def _empty_fields() -> dict:
    return {name: None for name in FIELDS}


def _check_fields(raw: Any) -> tuple[dict, list[str]]:
    """Keep only the known fields. Dates that are not valid ISO dates become null, with a warning."""
    if not isinstance(raw, dict):
        raise ExtractionError("model reply was not a JSON object")
    fields = _empty_fields()
    warnings: list[str] = []
    for name in FIELDS:
        value = raw.get(name)
        if value in ("", None):
            continue
        if name in DATE_FIELDS:
            try:
                fields[name] = date.fromisoformat(str(value)).isoformat()
            except ValueError:
                warnings.append(f"{name} was not a valid date and was left empty")
        else:
            fields[name] = str(value)
    return fields, warnings


def _make_client(api_key: str):
    from google import genai

    return genai.Client(api_key=api_key)


def _sample_response(story: str) -> dict:
    sample = _sample_for(story)
    if sample is not None:
        label = (
            "SAMPLE RESPONSE: no GEMINI_API_KEY is set. This is a prepared answer for a sample story. "
            "Nothing was read from the text you sent."
        )
        fields = {name: sample["sample_extraction"].get(name) for name in FIELDS}
    else:
        label = (
            "SAMPLE RESPONSE: no GEMINI_API_KEY is set, and this story is not one of the sample stories. "
            "No fields were read from it."
        )
        fields = _empty_fields()
    return {"source": "sample", "label": label, "fields": fields, "warnings": [], "notice": NOTICE}


def _fill_arrest_date(story: str, result: dict, today: date) -> dict:
    """If the model gave no arrest date, work it out from a day phrase in the story (in code)."""
    fields, warnings = result["fields"], result["warnings"]
    if fields.get("arrest_date") is None:
        found = rules.find_arrest_day(story, today)
        if found is not None:
            phrase, day = found
            fields["arrest_date"] = day.isoformat()
            warnings.append(f"The arrest date was worked out from \"{phrase}\" as {day.isoformat()}. Check it.")
    return result


def extract_case_fields(story: str, names: list[str] | None = None, today: date | None = None) -> dict:
    """Read a family's story into case fields.

    `names` are the people named in the story. They are replaced with codes before
    anything is sent, and the codes are restored in the returned fields.
    `today` (Africa/Lagos by default) is used only to turn day phrases into dates, in code.
    """
    today = today or rules.lagos_today()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fill_arrest_date(story, _sample_response(story), today)

    model = gemini_model()

    codes = make_codes(names or [])
    payload = prepare_request([INSTRUCTIONS, story], codes)

    from google.genai import types

    client = _make_client(api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=payload,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except Exception as exc:  # the service can be busy or unreachable; say so instead of a server error
        raise ExtractionError(AI_BUSY) from exc
    try:
        raw = json.loads(response.text or "")
    except json.JSONDecodeError as exc:
        raise ExtractionError("model reply was not valid JSON") from exc

    fields, warnings = _check_fields(raw)
    fields = {k: (restore(v, codes) if isinstance(v, str) else v) for k, v in fields.items()}
    result = {"source": "gemini", "label": None, "fields": fields, "warnings": warnings, "notice": NOTICE}
    return _fill_arrest_date(story, result, today)
