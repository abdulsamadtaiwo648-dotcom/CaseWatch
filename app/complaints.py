"""The complaint helper: anyone can describe a complaint, and the AI gives plain steps and names the offices.

Rules this module follows:
- Nothing is saved. No complaint text is written to the database, a file or a log. The page keeps the chat
  and sends the earlier messages back with each new one.
- Names are replaced with codes before anything goes to the AI, and the codes are checked again before sending.
- The AI names only offices from data/complaint_offices.json, by id. It never gives a contact that is not in that file.
- The AI does not name a law, a section or a case: no law text is given to it here.
- The AI never says anything has been sent or filed. A letter is always marked as a draft.
- Every answer ends with "This is guidance, not legal advice."
- Without a GEMINI_API_KEY, the answer is a labelled sample.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from app import ai
from app.explain import SITE_LANGUAGE_NAMES
from app.privacy import make_codes, prepare_request, restore

OFFICES_PATH = Path(__file__).resolve().parent.parent / "data" / "complaint_offices.json"
DRAFT_LABEL = "DRAFT, NOT SENT. Nothing has been filed or sent. Check it, add your details, and send it yourself."
SAMPLE_LABEL = (
    "SAMPLE RESPONSE: no GEMINI_API_KEY is set, so this is a prepared answer. "
    "Nothing was read from the message you sent."
)
# Words that mean the person may be held. The app then offers the detention clock.
CUSTODY_PATTERN = re.compile(
    r"\b(arrest\w*|detain\w*|custody|remand\w*|locked up|in (?:a |the )?cell|carry am|held (?:at|by|in)|took me to|take me to)\b",
    re.IGNORECASE,
)

INSTRUCTIONS = """You help a person in Nigeria who wants to make a complaint. The complaint may be about harassment
by police or officials, being wrongly accused, being mistaken for someone else, or another unlawful act.
Rules:
- Give short, plain steps: what to write down now (dates, places, names or descriptions of officers, witnesses,
  any paper they have), and which office to take it to. Use only the offices listed below, by their id.
- Do not name any law, section or court case. You have no law text here.
- Never say that you have sent, filed or reported anything.
- If the person may be in danger, tell them first to call 112 or go to the nearest police station.
- Set "custody" to true if the person is held by police or in custody. Otherwise false.
- Use [PERSON-n] codes exactly as they appear. Never write a person's name.
- Reply in {language}.
- Keep the reply under 180 words.
- Return only a JSON object: {"reply": "...", "office_ids": ["..."], "custody": true or false}

Offices:
{offices}
"""

LETTER_INSTRUCTIONS = """Write a short, formal complaint letter from the person who sent the message below,
to the office named. Write it in English, because it is filed in English.
- Use [PERSON-n] codes exactly as they appear. Never write a person's name.
- Put [brackets] where the person must add their own name, address, phone number, date or the officer's details.
- State only what the message says. Do not add facts. Do not name any law or section.
- Do not say the letter has been sent or filed.
- Return only a JSON object: {"letter": "..."}
"""


class ComplaintError(RuntimeError):
    """The AI's reply could not be used."""


@lru_cache(maxsize=1)
def load_offices() -> dict[str, Any]:
    with open(OFFICES_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def office_by_id(office_id: str) -> Optional[dict]:
    return next((o for o in load_offices()["offices"] if o["id"] == office_id), None)


def mentions_custody(message: str) -> bool:
    return CUSTODY_PATTERN.search(message) is not None


def _offices_text() -> str:
    return "\n".join(f"- {o['id']}: {o['name']}. Handles: {o['handles']} How: {o['how']}" for o in load_offices()["offices"])


def _history_text(history: list[dict]) -> str:
    lines = []
    for turn in history:
        speaker = "Person" if turn["role"] == "person" else "Assistant"
        lines.append(f"{speaker}: {turn['text']}")
    return "\n".join(lines)


def _check_reply(raw: Any) -> dict:
    if not isinstance(raw, dict) or not isinstance(raw.get("reply"), str):
        raise ComplaintError("model reply was not a JSON object with a reply")
    known = {o["id"] for o in load_offices()["offices"]}
    ids = raw.get("office_ids") if isinstance(raw.get("office_ids"), list) else []
    return {
        "reply": raw["reply"].strip(),
        "office_ids": [i for i in ids if i in known],
        "custody": raw.get("custody") is True,
    }


def _ask_model(prompt_parts: list[str], codes: dict[str, str]) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = ai.gemini_model()
    payload = prepare_request(prompt_parts, codes)

    from google.genai import types

    client = ai._make_client(api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=payload,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except Exception as exc:
        raise ComplaintError(ai.AI_BUSY) from exc
    try:
        return json.loads(response.text or "")
    except json.JSONDecodeError as exc:
        raise ComplaintError("model reply was not valid JSON") from exc


def _sample_chat(message: str) -> dict:
    ids = ["npf_cru", "kwara_police", "pcc"] if re.search(r"police|officer|soldier|official", message, re.I) else ["pcc", "kwara_justice", "lac_kwara"]
    reply = (
        "Write down what happened: the date, the place, what was said, and the names or description of anyone involved. "
        "Keep any paper you have, and note who saw it. Then take your written complaint to one of the offices below. "
        "Ask for a receipt or a copy that shows the date you handed it in."
    )
    return {"reply": reply, "office_ids": ids, "custody": mentions_custody(message), "label": SAMPLE_LABEL}


def chat(message: str, history: list[dict], names: list[str], lang: str) -> dict:
    """One turn of the complaint chat. Nothing is saved."""
    codes = make_codes(names)
    if not os.getenv("GEMINI_API_KEY", "").strip():
        result = _sample_chat(message)
        result["reply"] = f"{result['reply']}\n\n{ai.NOTICE}"
        result["offices"] = None  # filled in by the route
        result["notice"] = ai.NOTICE
        return result

    instructions = INSTRUCTIONS.replace("{language}", SITE_LANGUAGE_NAMES[lang]).replace("{offices}", _offices_text())
    parts = [instructions]
    if history:
        parts.append("Earlier in this chat:\n" + _history_text(history))
    parts.append("The person's message:\n" + message)
    checked = _check_reply(_ask_model(parts, codes))
    reply = restore(checked["reply"], codes)
    if not reply.endswith(ai.NOTICE):
        reply = f"{reply}\n\n{ai.NOTICE}"
    return {
        "reply": reply,
        "office_ids": checked["office_ids"],
        "custody": checked["custody"] or mentions_custody(message),
        "label": None,
        "notice": ai.NOTICE,
    }


def draft_letter(message: str, office_id: str, names: list[str]) -> dict:
    """A letter draft for one office. Always marked as a draft that has not been sent."""
    office = office_by_id(office_id)
    if office is None:
        raise ComplaintError("unknown office")
    codes = make_codes(names)
    header = f"To: {office['name']}\n\n"
    if not os.getenv("GEMINI_API_KEY", "").strip():
        body = (
            "Dear Sir or Madam,\n\n"
            "I am writing to make a complaint. [Describe what happened, with the date and place.]\n\n"
            "I ask that this complaint be looked into. Please reply to me at [your address or phone number].\n\n"
            "Yours faithfully,\n[Your name]"
        )
        label = SAMPLE_LABEL
    else:
        parts = [LETTER_INSTRUCTIONS, f"Office: {office['name']}", "The person's message:\n" + message]
        body = restore(_check_letter(_ask_model(parts, codes)), codes)
        label = None
    letter = f"DRAFT, NOT SENT\n\n{header}{body}"
    label_text = DRAFT_LABEL if label is None else f"{DRAFT_LABEL} {label}"
    return {"letter": letter, "sent": False, "label": label_text, "notice": ai.NOTICE}


def _check_letter(raw: Any) -> str:
    if not isinstance(raw, dict) or not isinstance(raw.get("letter"), str) or not raw["letter"].strip():
        raise ComplaintError("model reply was not a JSON object with a letter")
    return raw["letter"].strip()
