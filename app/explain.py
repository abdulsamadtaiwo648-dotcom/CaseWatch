"""Plain-English explanation of one deadline, quoting only law text held in /laws.

Rules this module follows:
- Only text found word for word in /laws is quoted or sent to the AI. If the law
  text for a rule is not in /laws, or a rule's quote is not found there, no
  explanation is given and the reason is said instead.
- The AI never works out or changes a date. It receives the deadline and status
  that app/rules.py has already calculated.
- The section number the AI names must appear in the section it was given.
- The guidance notice is added by the server, so every explanation ends with it.
- Without a GEMINI_API_KEY, the response is a labelled sample that shows the quote only.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from app import ai
from app.privacy import make_codes, prepare_request

LAWS_DIR = Path(__file__).resolve().parent.parent / "laws"
ACJA_OCR_PATH = LAWS_DIR / "acja-2015-ocr.txt"
ACJA_TITLE = "Administration of Criminal Justice Act 2015"
ACJA_SCOPE_NOTE = (
    "The Administration of Criminal Justice Act 2015 applies in federal courts and the FCT. "
    "It does not apply in Kwara state courts, which have their own law (not yet in /laws)."
)
NO_LAW_TEXT = "The text of this law is not in /laws yet, so no explanation is given."
UNVERIFIED_NOTE = "This rule is marked unverified: a lawyer has not yet checked it against the law text."
SAMPLE_LABEL = (
    "SAMPLE RESPONSE: no GEMINI_API_KEY is set, so no explanation was written. "
    "The quote below is taken from the law text in /laws."
)

INSTRUCTIONS = """You explain one legal deadline to a family in Nigeria, in plain English.
Use only the law text given below. Do not use any other law and do not add facts.
- Name the section number that is given with the law text.
- Say what the law requires, in plain words, in at most 120 words.
- Use the deadline and status given. Do not work out or change any date.
- Use [PERSON-n] codes exactly as they appear. Never write a person's name.
- Return only a JSON object with one key: {"explanation": "..."}
"""


# The languages the site can show. The law text itself is never translated.
SITE_LANGUAGE_NAMES = {"en": "English", "ig": "Igbo", "ha": "Hausa", "yo": "Yorùbá"}
TRANSLATION_NOTE = {
    "ig": "A nwalere ntụgharị a n'akụkụ iwu ahụ, ya mere a na-egosi nkọwa Bekee.",
    "ha": "Ba a iya duba fassarar da dokar ba, don haka ana nuna bayanin Turanci.",
    "yo": "A kò lè ṣàyẹ̀wò ìtumọ̀ náà pẹ̀lú òfin, nítorí náà à ń fi àlàyé Gẹ̀ẹ́sì hàn.",
}


class ExplainError(RuntimeError):
    """The model's reply could not be used."""


def _normalise(text: str) -> str:
    return " ".join(text.split())


@lru_cache(maxsize=1)
def _law_index() -> dict[str, str]:
    """Normalised text of each law file in /laws, keyed by file name."""
    index: dict[str, str] = {}
    if ACJA_OCR_PATH.exists():
        index[ACJA_OCR_PATH.name] = _normalise(ACJA_OCR_PATH.read_text(encoding="utf-8"))
    return index


def law_file_for(rule: dict) -> Optional[str]:
    """The file in /laws that holds this rule's law, or None if it is not there yet."""
    if rule["source"].startswith(ACJA_TITLE):
        return ACJA_OCR_PATH.name
    return None


def section_number(rule: dict) -> Optional[str]:
    """The section number named in the rule's quote_source, e.g. "296" from "Section 296(1)"."""
    match = re.search(r"Section (\d+)", rule.get("quote_source", ""))
    return match.group(1) if match else None


def check_quote(rule: dict) -> tuple[Optional[str], Optional[str]]:
    """Returns (law file, None) when the rule's quote is found word for word in /laws.
    Returns (None, reason) otherwise."""
    file_name = law_file_for(rule)
    if file_name is None:
        return None, NO_LAW_TEXT
    quote = rule.get("quote")
    if not quote:
        return None, "This rule has no quoted law text to explain from."
    if _normalise(quote) not in _law_index().get(file_name, ""):
        return None, (
            f"The quote for this rule was not found word for word in /laws/{file_name}, "
            "so it cannot be explained until it is checked."
        )
    return file_name, None


def _check_reply(raw: Any, number: Optional[str]) -> str:
    if not isinstance(raw, dict) or not isinstance(raw.get("explanation"), str):
        raise ExplainError("model reply was not a JSON object with an explanation")
    text = raw["explanation"].strip()
    if number and not re.search(rf"\b{re.escape(number)}\b", text):
        raise ExplainError(f"model reply did not name section {number}")
    return text


def _check_translation(text: str, rule: dict) -> None:
    """Every phrase in double quotes in a translation must be law text found in /laws.

    The translated explanation may quote the law only word for word. Any other quoted phrase is refused,
    so a translation cannot change or invent what the law says."""
    file_name = law_file_for(rule)
    law = _law_index().get(file_name or "", "")
    for phrase in re.findall(r"[\"“]([^\"”]+)[\"”]", text):
        if _normalise(phrase) not in law:
            raise ExplainError("translation quoted words that are not in the law text")


def _ask_gemini(rule: dict, result: Any, today: date, language: str = "en") -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = ai.gemini_model()

    facts = (
        f"Deadline: {rule['title']}\n"
        f"Status as of {today.isoformat()}: {result.status}\n"
        f"Deadline date: {result.deadline_date.isoformat() if result.deadline_date else 'not known'}\n"
        f"Days left (negative means passed): {result.days_left if result.days_left is not None else 'not applicable'}"
    )
    law = f"Law text (section {section_number(rule) or 'not stated'}):\n{rule['quote']}"
    instructions = INSTRUCTIONS
    if language != "en":
        instructions += (
            f"\nWrite the explanation in {SITE_LANGUAGE_NAMES[language]}. Keep the section number as it is. "
            "Put the law text in double quotes exactly as given, in English. Put no other words in double quotes."
        )
    payload = prepare_request([instructions, law, facts], make_codes([]))

    from google.genai import types

    client = ai._make_client(api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=payload,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except Exception as exc:
        raise ExplainError(ai.AI_BUSY) from exc
    try:
        raw = json.loads(response.text or "")
    except json.JSONDecodeError as exc:
        raise ExplainError("model reply was not valid JSON") from exc
    text = _check_reply(raw, section_number(rule))
    if language != "en":
        _check_translation(text, rule)
    return text


def explain_rule(rule: dict, result: Any, today: date, language: str = "en") -> dict:
    """Explain one applicable deadline in the chosen site language.
    `result` is the DeadlineResult from rules.evaluate. The law quote is always in English."""
    base = {
        "rule_id": rule["id"],
        "title": rule["title"],
        "source": rule["source"],
        "verified": bool(rule["verified"]),
        "status": result.status,
        "deadline_date": result.deadline_date.isoformat() if result.deadline_date else None,
        "quote": rule.get("quote"),
        "quote_source": rule.get("quote_source"),
        "scope_note": ACJA_SCOPE_NOTE if rule["source"].startswith(ACJA_TITLE) else None,
        "warnings": [] if rule["verified"] else [UNVERIFIED_NOTE],
        "notice": ai.NOTICE,
    }

    file_name, reason = check_quote(rule)
    if file_name is None:
        return {**base, "law_text_available": False, "explanation": None, "label": None,
                "explanation_source": None, "reason": reason}

    if not os.getenv("GEMINI_API_KEY", "").strip():
        return {**base, "law_text_available": True, "explanation": None, "label": SAMPLE_LABEL,
                "explanation_source": "sample", "reason": None}

    note = None
    served = language
    if language == "en":
        text = _ask_gemini(rule, result, today)
    else:
        try:
            text = _ask_gemini(rule, result, today, language)
        except ExplainError:
            # The translation could not be checked against the law: show the English explanation instead.
            text = _ask_gemini(rule, result, today)
            note = TRANSLATION_NOTE[language]
            served = "en"
    if not text.endswith(ai.NOTICE):
        text = f"{text}\n\n{ai.NOTICE}"
    return {**base, "law_text_available": True, "explanation": text, "label": None,
            "explanation_source": "gemini", "reason": None, "language": served,
            "warnings": base["warnings"] + ([note] if note else [])}
