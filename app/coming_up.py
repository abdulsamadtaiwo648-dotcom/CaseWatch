"""The 'Coming up' alarm: the one deadline that ends within 48 hours, and the one action to take.

- The deadline and the date come from app/rules.py. The AI never works out a date.
- Gemini writes two short sentences in the chosen language, using only the law text in /laws
  for the rule. Any phrase it puts in double quotes must match that law text word for word.
- If the law text for the rule is not in /laws, or the reply cannot be checked, no AI text is used:
  the alarm shows the date and a generic action instead.
- Without a GEMINI_API_KEY, the alarm is labelled as a sample and uses the generic action.
"""

from __future__ import annotations

import json
import os
import re
import math
from datetime import date
from typing import Any

from app import ai, explain
from app.privacy import make_codes, prepare_request

GENERIC_ACTION_KEY = "coming.genericAction"  # the page translates this text
SAMPLE_LABEL = "SAMPLE RESPONSE: no GEMINI_API_KEY is set, so only the date and a general action are shown."

INSTRUCTIONS = """You warn a family in Nigeria about one legal deadline that ends very soon.
Use only the law text given below. Do not use any other law, and do not add facts.
Return only a JSON object with two keys:
- "what": one short sentence saying what ends, in plain words.
- "action": one short sentence saying the one thing to do now.
Rules:
- Use the deadline date exactly as given. Do not work out or change any date.
- Put any words from the law text in double quotes, exactly as they appear in the law text. Put no other words in double quotes.
- Write in {language}. Do not name any person.
- Output JSON only, with no other text.
"""


class ComingUpError(RuntimeError):
    """The model's reply could not be used."""


def _check_reply(raw: Any, rule: dict) -> dict:
    if not isinstance(raw, dict) or not isinstance(raw.get("what"), str) or not isinstance(raw.get("action"), str):
        raise ComingUpError("model reply was not a JSON object with what and action")
    what, action = raw["what"].strip(), raw["action"].strip()
    if not what or not action:
        raise ComingUpError("model reply left a part empty")
    law = explain._law_index().get(explain.law_file_for(rule) or "", "")
    for text in (what, action):
        for phrase in re.findall(r"[\"“]([^\"”]+)[\"”]", text):
            if explain._normalise(phrase) not in law:
                raise ComingUpError("reply quoted words that are not in the law text")
    return {"what": what, "action": action}


def _ask_gemini(rule: dict, deadline_date: date, hours_left: int, language: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = ai.gemini_model()
    law = f"Law text (section {explain.section_number(rule) or 'not stated'}):\n{rule['quote']}"
    facts = (
        f"Deadline: {rule['title']}\n"
        f"Deadline date: {deadline_date.isoformat()}\n"
        f"Hours left until the deadline (counted from 00:00 on the deadline date, Lagos time): {hours_left}"
    )
    payload = prepare_request(
        [INSTRUCTIONS.replace("{language}", explain.SITE_LANGUAGE_NAMES[language]), law, facts],
        make_codes([]),
    )

    from google.genai import types

    client = ai._make_client(api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=payload,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except Exception as exc:
        raise ComingUpError(ai.AI_BUSY) from exc
    try:
        raw = json.loads(response.text or "")
    except json.JSONDecodeError as exc:
        raise ComingUpError("model reply was not valid JSON") from exc
    return _check_reply(raw, rule)


def alarm(rule: dict, result: Any, hours_left: float, language: str) -> dict:
    """The alarm for one deadline. `result` is its DeadlineResult; `hours_left` counts to 00:00 of its date."""
    hours = max(0, math.ceil(hours_left))  # whole hours, rounded up; 0 on the deadline day itself
    base = {
        "rule_id": rule["id"],
        "title": rule["title"],
        "deadline_date": result.deadline_date.isoformat(),
        "hours_left": hours,
        "what": None,
        "action": None,
        "action_key": GENERIC_ACTION_KEY,
        "source": "generic",
        "label": None,
        "language": language,
        "notice": ai.NOTICE,
    }
    base["letter"] = letter(rule, result)
    file_name, _reason = explain.check_quote(rule)
    if file_name is None:
        return base  # no law text in /laws: the date, the generic action and the draft letter only
    if not os.getenv("GEMINI_API_KEY", "").strip():
        return {**base, "label": SAMPLE_LABEL, "source": "sample"}
    try:
        text = _ask_gemini(rule, result.deadline_date, hours, language)
    except ComingUpError:
        return {**base, "language": "en", "label": "The warning could not be checked against the law, so only the date and a general action are shown."}
    return {**base, "what": text["what"], "action": text["action"], "action_key": None, "source": "gemini"}


# The request each deadline asks for, in English (letters go to a court or agency in English).
# Deadlines not listed here get the general request below.
REQUEST_FOR_RULE = {
    "acja_s296_remand_14_days": "Application for arraignment before the 14-day remand limit expires",
}
GENERAL_REQUEST = "Request for action before the deadline for {title} expires"


def letter(rule: dict, result: Any) -> dict:
    """A draft request letter for this deadline. It is always a draft: it is never sent by the app,
    and it has placeholders the family must fill in."""
    request = REQUEST_FOR_RULE.get(rule["id"], GENERAL_REQUEST.format(title=rule["title"]))
    date_text = result.deadline_date.isoformat()
    subject = f"{request} on {date_text}."
    body = (
        f"{subject}\n\n"
        "I am writing on behalf of [name of person held], held at [place of custody], with case reference "
        f"[case code]. The deadline {date_text} is approaching. Please take the step needed before that date, "
        "and confirm in writing what will be done.\n\n"
        "Yours faithfully,\n[your name]\n[your phone number]\n[date]"
    )
    return {"text": body, "sent": False, "label": "DRAFT, NOT SENT. Check it, fill in the brackets, and send it yourself."}
