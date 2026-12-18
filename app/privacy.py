"""Names to codes: names are replaced before any text reaches the AI, and put back afterwards.

Flow for any AI request:
    codes = make_codes(["Name One", "Name Two"])      # kept locally, never sent
    payload = prepare_request([story, question], codes)  # raises if a name would leave
    ...send payload to the AI...
    answer = restore(ai_answer, codes)                   # codes back to names, locally

Codes look like [PERSON-1]. Only the codes travel to the AI; the name-to-code
map stays on this machine.
"""

from __future__ import annotations

import re
from typing import Iterable

PERSON_CODE = "[PERSON-{n}]"


class PrivacyError(ValueError):
    """Raised when a name would be sent to the AI."""


def make_codes(names: Iterable[str]) -> dict[str, str]:
    """Give each distinct name a code. Returns {code: name}. Same name, same code."""
    codes: dict[str, str] = {}
    seen: dict[str, str] = {}
    for name in names:
        clean = " ".join(name.split())
        if not clean or clean.lower() in seen:
            continue
        code = PERSON_CODE.format(n=len(codes) + 1)
        seen[clean.lower()] = code
        codes[code] = clean
    return codes


def _name_terms(name: str) -> list[str]:
    """The full name, then each word of it (for 3+ letters), longest first."""
    terms = [name] + [part for part in name.split() if len(part) >= 3]
    return sorted(set(terms), key=len, reverse=True)


def _pattern(term: str) -> re.Pattern:
    return re.compile(r"(?<![\w])" + re.escape(term) + r"(?![\w])", re.IGNORECASE)


def redact(text: str, codes: dict[str, str]) -> str:
    """Replace every name (full name or a name word) with its code.

    All full names go first, then single name words. Otherwise a shared surname
    would be replaced inside another person's full name, and that name would
    only be partly redacted (e.g. "Grace Eze" would be replaced before
    "Chidi Eze" was matched).
    """
    full_names = sorted(codes.items(), key=lambda item: len(item[1]), reverse=True)
    for code, name in full_names:
        text = _pattern(name).sub(code, text)
    words = sorted(
        {(part, code) for code, name in codes.items() for part in name.split() if len(part) >= 3},
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for word, code in words:
        text = _pattern(word).sub(code, text)
    return text


def restore(text: str, codes: dict[str, str]) -> str:
    """Put names back in place of codes. Used only on this machine, after the AI answers."""
    for code, name in codes.items():
        text = text.replace(code, name)
    return text


def find_names(text: str, codes: dict[str, str]) -> list[str]:
    """Names (or name words) still present in text."""
    found = []
    for name in codes.values():
        for term in _name_terms(name):
            if _pattern(term).search(text):
                found.append(term)
    return found


def prepare_request(parts: Iterable[str], codes: dict[str, str]) -> str:
    """Redact the parts and join them into the text that will be sent to the AI.

    Raises PrivacyError if any name is still present after redaction.
    """
    payload = "\n\n".join(redact(part, codes) for part in parts)
    leaked = find_names(payload, codes)
    if leaked:
        raise PrivacyError(f"name still present in AI payload: {leaked}")
    return payload
