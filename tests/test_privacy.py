"""Tests for names-to-codes. Every name here is made up. Nothing reads the real clock."""

import json

import pytest

from app.privacy import (
    PrivacyError,
    find_names,
    make_codes,
    prepare_request,
    redact,
    restore,
)
from app.seed import SAMPLE_PATH, load_sample_cases

# Made-up names only. Each case's story uses these people.
NAMES = ["Zara Quillfeather", "Tobi Marrowbone"]

STORY = (
    "Zara Quillfeather was picked up on 1 September. Her brother Tobi Marrowbone "
    "went to the station the next day. Zara has not been seen by a judge yet, and "
    "Tobi asked for zara's bail papers."
)


@pytest.fixture
def codes():
    return make_codes(NAMES)


def test_make_codes_gives_each_distinct_name_one_code():
    codes = make_codes(["Zara Quillfeather", "zara quillfeather", "Tobi Marrowbone"])
    assert codes == {"[PERSON-1]": "Zara Quillfeather", "[PERSON-2]": "Tobi Marrowbone"}


def test_redact_replaces_full_names_and_name_words(codes):
    out = redact(STORY, codes)
    assert "Zara Quillfeather" not in out
    assert "Tobi Marrowbone" not in out
    assert "Zara" not in out
    assert "Tobi" not in out
    assert "[PERSON-1]" in out and "[PERSON-2]" in out


def test_redact_is_case_insensitive(codes):
    assert "[PERSON-1]" in redact("ZARA QUILLFEATHER and zara", codes)
    assert "zara" not in redact("zara's papers", codes)


def test_two_people_sharing_a_surname_are_both_fully_redacted():
    # Regression: replacing the shared surname first left "Chidi [PERSON-1]" behind.
    codes = make_codes(["Grace Eze", "Chidi Eze"])
    out = redact("Mrs Grace Eze says her son Chidi Eze was held.", codes)
    assert "Eze" not in out
    assert "Chidi" not in out
    assert "Grace" not in out
    assert out == "Mrs [PERSON-1] says her son [PERSON-2] was held."


def test_redact_does_not_touch_longer_words(codes):
    # "Tobias" contains "Tobi" but is a different word, so it stays.
    assert redact("Tobias called", codes) == "Tobias called"


def test_restore_puts_full_names_back_and_leaves_no_codes(codes):
    restored = restore(redact(STORY, codes), codes)
    assert "Zara Quillfeather" in restored
    assert "Tobi Marrowbone" in restored
    assert "[PERSON-" not in restored


def test_restore_round_trip_for_full_names(codes):
    text = "Zara Quillfeather and Tobi Marrowbone."
    assert restore(redact(text, codes), codes) == text


def test_find_names_reports_leftovers(codes):
    assert find_names("[PERSON-1] was arrested", codes) == []
    assert "Tobi" in find_names("Tobi was arrested", codes)


def test_prepare_request_passes_a_clean_payload(codes):
    payload = prepare_request(["Zara Quillfeather arrived."], codes)
    assert payload == "[PERSON-1] arrived."


def test_guard_refuses_when_redaction_fails(codes, monkeypatch):
    # Break redaction on purpose. The guard must still stop the request.
    import app.privacy as privacy

    monkeypatch.setattr(privacy, "redact", lambda text, codes: text)
    with pytest.raises(PrivacyError):
        prepare_request(["Zara Quillfeather arrived."], codes)


def test_guard_only_knows_registered_names():
    # Limit of the guard: a name that was never registered is not caught here.
    # The extraction step must register every name before prepare_request is called.
    payload = prepare_request(["Unregistered Person arrived."], {})
    assert "Unregistered Person" in payload


# --- the AI request must contain no name from the sample cases ------------

# Stories for the three sample cases, with made-up names added so the test has
# something to check. The sample file itself holds codes only.
SAMPLE_STORIES = {
    "SAMPLE-001": "Zara Quillfeather was arrested in September. Tobi Marrowbone brought her papers.",
    "SAMPLE-002": "Tobi Marrowbone was held after 20 October. Zara Quillfeather asked the police for a lawyer.",
    "SAMPLE-003": "Zara Quillfeather was released on bail in June. Tobi Marrowbone is her surety.",
}


def test_sample_file_contains_no_names():
    text = SAMPLE_PATH.read_text(encoding="utf-8")
    for name in NAMES:
        for part in [name, *name.split()]:
            assert part.lower() not in text.lower()
    # Every sample case is keyed by a code, not a name.
    assert all(c.case_code.startswith("SAMPLE-") for c in load_sample_cases(SAMPLE_PATH))


@pytest.mark.parametrize("case_code", sorted(SAMPLE_STORIES))
def test_no_name_from_a_sample_case_reaches_the_ai_request(case_code, codes):
    story = SAMPLE_STORIES[case_code]
    question = "Summarise the arrest date and what the law says about the next step."
    payload = prepare_request([story, question], codes)
    for name in NAMES:
        assert name not in payload
        for part in name.split():
            assert part.lower() not in payload.lower(), (case_code, part)


def test_ai_answer_gets_names_back_for_the_helper(codes):
    ai_answer = "[PERSON-1] was arrested in September. [PERSON-2] brought her papers."
    assert restore(ai_answer, codes) == "Zara Quillfeather was arrested in September. Tobi Marrowbone brought her papers."


def test_payload_contains_codes_and_no_names_json_round_trip(codes):
    payload = prepare_request([SAMPLE_STORIES["SAMPLE-001"]], codes)
    as_json = json.dumps({"prompt": payload})
    for name in NAMES:
        assert name not in as_json
