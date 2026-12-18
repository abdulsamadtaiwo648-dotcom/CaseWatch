"""Draft a short request to the right office about a passed deadline.

Rules this module follows:
- Only passed deadlines are drafted for. Other statuses are refused.
- The AI chooses the office, from the fixed list OFFICE_INFO. Its choice is checked
  against that list, and anything else is refused.
- The law section comes from /laws only, using the same check as app/explain.py.
  If the law text is missing or a quote is not found, no draft is made.
- The AI never works out or changes a date. It gets the deadline the rules engine calculated.
- Names are never sent. Only [PERSON-n] codes and placeholders appear in the draft.
- Without a GEMINI_API_KEY, the response is a labelled sample template with no office chosen.
- The notice "This is guidance, not legal advice." is returned with every answer.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from typing import Any, Optional

from app import ai, explain, rules
from app.privacy import make_codes, prepare_request

OFFICE_INFO = {
    "legal_aid": {
        "name": "Legal Aid Council of Nigeria",
        "note": "Free legal aid. Check the nearest office and how to reach it before sending.",
        "verified": True,
    },
    "court": {
        "name": "[court name]",
        "note": "Address the registrar of the court where the case is listed. Fill in the court and case number.",
        "verified": True,
    },
    "human_rights": {
        "name": "National Human Rights Commission",
        "note": "The name has not yet been checked against an official source. Check it before sending.",
        "verified": False,
    },
}

PLACEHOLDER_PATTERN = re.compile(r"\[([^\[\]]+)\]")
INVENTED_CODE = re.compile(r"\[PERSON-\d+\]")
PERSON_CODE_PATTERN = re.compile(r"^PERSON-\d+$")
SAMPLE_LABEL = (
    "SAMPLE RESPONSE: no GEMINI_API_KEY is set, so no office was chosen and no letter was written. "
    "This is a template. The law quote is taken from the law text in /laws."
)

DRAFT_INSTRUCTIONS = """You draft a short, polite request letter for a family in Nigeria.
First choose which office the letter should go to. Choose exactly one key from this list:
{office_list}
The letter asks that office to act on a deadline that has passed.
Use only the law text given below. Do not use any other law and do not add facts.
- Name the section number that is given with the law text.
- Say which deadline was missed, the deadline date and how many days it is overdue, using only the facts given.
- Ask the office to act, in at most 150 words, in plain English.
- Use [PERSON-n] codes exactly as they appear. Never write a person's name.
- Use square-bracket placeholders for anything the family must fill in, such as [your name], [court name] or [case number].
- Do not work out or change any date.
- Return only a JSON object with two keys: {{"office": "<one key from the list>", "draft": "..."}}
"""


class DraftError(RuntimeError):
    """The model's reply could not be used."""


def office_name_for(key: str) -> str:
    return OFFICE_INFO[key]["name"]


def placeholders_in(text: str) -> list[str]:
    """Placeholders the family must fill in, in order of first appearance. Person codes are not placeholders."""
    found: list[str] = []
    for match in PLACEHOLDER_PATTERN.finditer(text):
        name = match.group(1)
        if PERSON_CODE_PATTERN.match(name) or name in found:
            continue
        found.append(name)
    return found


def choose_rule(results: list, rule_id: Optional[str], rule_list: Optional[list] = None) -> Any:
    """The result to draft for. With no rule_id, the first passed deadline whose law text is in /laws.
    Raises ValueError or LookupError."""
    if rule_id is None:
        by_id = {r["id"]: r for r in (rule_list if rule_list is not None else rules.load_rules())}
        passed = [r for r in results if r.status == rules.PASSED]
        if not passed:
            raise ValueError("no deadline has passed for this case, so there is nothing to draft")
        for result in passed:
            file_name, _reason = explain.check_quote(by_id[result.rule_id])
            if file_name is not None:
                return result
        raise ValueError("the passed deadlines have no law text in /laws yet, so there is nothing to draft")
    for result in results:
        if result.rule_id == rule_id:
            if result.status != rules.PASSED:
                raise ValueError(f"this deadline is {result.status}; drafts are only made for passed deadlines")
            return result
    raise LookupError("this deadline does not apply to this case")


def _ask_gemini(rule: dict, result: Any, today: date) -> tuple[str, str]:
    """Returns (office key, draft text)."""
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not model:
        raise ai.AIConfigError("GEMINI_MODEL is not set")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    facts = (
        f"Deadline: {rule['title']}\n"
        f"Status as of {today.isoformat()}: {result.status}\n"
        f"Deadline date: {result.deadline_date.isoformat()}\n"
        f"Days overdue: {rules.days_overdue(result)}"
    )
    law = f"Law text (section {explain.section_number(rule) or 'not stated'}):\n{rule['quote']}"
    office_list = "\n".join(f"- {key}: {info['name']}" for key, info in OFFICE_INFO.items())
    instructions = DRAFT_INSTRUCTIONS.format(office_list=office_list)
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
        raise DraftError(ai.AI_BUSY) from exc
    try:
        raw = json.loads(response.text or "")
    except json.JSONDecodeError as exc:
        raise DraftError("model reply was not valid JSON") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("draft"), str) or not raw["draft"].strip():
        raise DraftError("model reply was not a JSON object with a draft")
    office = raw.get("office")
    if office not in OFFICE_INFO:
        raise DraftError(f"model chose an office that is not on the list: {office!r}")
    # No person codes are sent with the draft request, so a [PERSON-n] in the reply was invented.
    draft = INVENTED_CODE.sub("[name of person held]", raw["draft"].strip())
    number = explain.section_number(rule)
    if number and not re.search(rf"\b{re.escape(number)}\b", draft):
        raise DraftError(f"model reply did not name section {number}")
    return office, draft


def _sample_draft(rule: dict, result: Any) -> str:
    deadline = result.deadline_date.isoformat()
    section = explain.section_number(rule)
    section_text = f"section {section} of the {rule['source'].split(', ')[0]}" if section else rule["source"]
    return (
        "To: [office name]\n\n"
        "Dear Sir or Madam,\n\n"
        f"I write for [your name] about the following. The law says: \"{rule['quote']}\" ({section_text}).\n\n"
        f"The deadline was {deadline} and it has passed. [describe what has happened since]\n\n"
        "I ask you to act on this without delay.\n\n"
        "Yours faithfully,\n[your name]\n[your phone number]"
    )


def scope_note_for(rule: dict) -> Optional[str]:
    """The scope note for the helper, for rules under the ACJA. None for other rules."""
    return explain.ACJA_SCOPE_NOTE if rule["source"].startswith(explain.ACJA_TITLE) else None


def add_scope_note(draft: str, rule: dict) -> str:
    """Put the scope note at the top of the draft, for the helper to delete before sending."""
    note = scope_note_for(rule)
    if note is None:
        return draft
    return f"[Note to you, delete before sending: {note}]\n\n{draft}"


def draft_request(rule: dict, result: Any, today: date) -> dict:
    """Draft a request for one passed deadline. `result` is its DeadlineResult."""
    base = {
        "rule_id": rule["id"],
        "title": rule["title"],
        "source": rule["source"],
        "verified": bool(rule["verified"]),
        "status": result.status,
        "deadline_date": result.deadline_date.isoformat(),
        "days_overdue": rules.days_overdue(result),
        "scope_note": scope_note_for(rule),
        "warnings": [] if rule["verified"] else [explain.UNVERIFIED_NOTE],
        "notice": ai.NOTICE,
    }

    file_name, reason = explain.check_quote(rule)
    if file_name is None:
        return {**base, "law_text_available": False, "office": None, "office_name": None,
                "office_note": None, "office_verified": None, "office_options": list(OFFICE_INFO),
                "draft": None, "placeholders": [], "label": None, "draft_source": None, "reason": reason}

    if not os.getenv("GEMINI_API_KEY", "").strip():
        letter = _sample_draft(rule, result)
        return {**base, "law_text_available": True, "office": None, "office_name": None,
                "office_note": None, "office_verified": None, "office_options": list(OFFICE_INFO),
                "draft": add_scope_note(letter, rule), "placeholders": placeholders_in(letter),
                "label": SAMPLE_LABEL, "draft_source": "sample", "reason": None}

    office, letter = _ask_gemini(rule, result, today)
    info = OFFICE_INFO[office]
    warnings = list(base["warnings"])
    if not info["verified"]:
        warnings.append("The name of this office has not yet been checked against an official source.")
    return {**base, "warnings": warnings, "law_text_available": True, "office": office,
            "office_name": info["name"], "office_note": info["note"], "office_verified": info["verified"],
            "office_options": list(OFFICE_INFO), "draft": add_scope_note(letter, rule),
            "placeholders": placeholders_in(letter), "label": None, "draft_source": "gemini", "reason": None}
