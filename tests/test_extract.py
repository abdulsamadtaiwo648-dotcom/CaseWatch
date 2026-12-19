"""Tests for POST /cases/extract. No network: the Gemini client is replaced with a stub.
Every name and story here is made up."""

import json
from datetime import date
from datetime import date as _date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.ai as ai
from app.main import app
from app.privacy import find_names, make_codes, redact

client = TestClient(app)


def _samples():
    with open(ai.SAMPLE_STORIES_PATH, encoding="utf-8") as handle:
        return json.load(handle)


SAMPLES = _samples()
SAMPLE_IDS = [s["id"] for s in SAMPLES]


class StubModels:
    """Stands in for client.models. Records each call and returns a canned reply."""

    def __init__(self, reply_text=None, reply_for=None):
        self.calls = []
        self.reply_text = reply_text
        self.reply_for = reply_for  # callable: contents -> reply text

    def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        text = self.reply_for(contents) if self.reply_for else self.reply_text
        return SimpleNamespace(text=text)


class StubClient:
    def __init__(self, models):
        self.models = models


def _reply_with_expected_fields(contents):
    """Pretend the model read the story correctly: return that story's expected fields."""
    for sample in SAMPLES:
        # Find the sample whose story (redacted exactly as the app redacts it) is in the payload.
        redacted = redact(sample["story"], make_codes(sample["names"]))
        if redacted in contents:
            return json.dumps(sample["sample_extraction"])
    return json.dumps({})


@pytest.fixture
def no_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture
def with_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")


def _use_stub(monkeypatch, models):
    monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(models))


# --- the sample stories themselves ----------------------------------------

def test_five_sample_stories_and_two_are_pidgin():
    assert len(SAMPLES) == 5
    assert sum(1 for s in SAMPLES if s["language"] == "Pidgin") == 2


def test_sample_stories_contain_no_names_outside_their_own_names_list():
    # Each story must name its people, so the privacy layer can redact them.
    for sample in SAMPLES:
        # A story may have no names at all (the design's story only says "my brother").
        for name in sample["names"]:
            assert name in sample["story"] or name.split()[0] in sample["story"], sample["id"]


# --- without a key: labelled sample, nothing sent -------------------------

@pytest.mark.parametrize("index", range(len(SAMPLES)), ids=SAMPLE_IDS)
def test_no_key_returns_labelled_sample_for_each_sample_story(no_key, index):
    sample = SAMPLES[index]
    response = client.post("/cases/extract", json={"story": sample["story"], "names": sample["names"]})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "sample"
    assert body["label"].startswith("SAMPLE RESPONSE: no GEMINI_API_KEY is set")
    fields, warnings = _expected_sample(sample)
    assert body["fields"] == fields
    assert body["warnings"] == warnings
    assert body["notice"] == "This is guidance, not legal advice."


def test_no_key_and_unknown_story_returns_labelled_fields_with_no_invented_facts(no_key):
    response = client.post("/cases/extract", json={"story": "Something unrelated happened on a Monday."})
    body = response.json()
    assert body["source"] == "sample"
    assert "not one of the sample stories" in body["label"]
    # Only the day phrase is used, and the warning asks the family to check the date.
    assert {k: v for k, v in body["fields"].items() if k != "arrest_date"} == {k: None for k in body["fields"] if k != "arrest_date"}
    assert body["fields"]["arrest_date"] is not None
    assert any("Check it." in w for w in body["warnings"])


def test_no_key_makes_no_network_call(no_key, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("client must not be built without a key")

    monkeypatch.setattr(ai, "_make_client", fail)
    response = client.post("/cases/extract", json={"story": SAMPLES[0]["story"], "names": SAMPLES[0]["names"]})
    assert response.status_code == 200


# --- with a key: stub model, check what would be sent -----------------------

@pytest.mark.parametrize("index", range(len(SAMPLES)), ids=SAMPLE_IDS)
def test_with_key_returns_fields_read_from_each_sample_story(with_key, monkeypatch, index):
    models = StubModels(reply_for=_reply_with_expected_fields)
    _use_stub(monkeypatch, models)
    sample = SAMPLES[index]
    response = client.post("/cases/extract", json={"story": sample["story"], "names": sample["names"]})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "gemini"
    assert body["label"] is None
    fields, warnings = _expected_sample(sample)
    assert body["fields"] == fields
    assert body["warnings"] == warnings


@pytest.mark.parametrize("index", range(len(SAMPLES)), ids=SAMPLE_IDS)
def test_no_name_from_a_sample_story_reaches_gemini(with_key, monkeypatch, index):
    models = StubModels(reply_for=_reply_with_expected_fields)
    _use_stub(monkeypatch, models)
    sample = SAMPLES[index]
    client.post("/cases/extract", json={"story": sample["story"], "names": sample["names"]})
    [call] = models.calls
    payload = call["contents"]
    assert find_names(payload, make_codes(sample["names"])) == []
    for name in sample["names"]:
        for part in name.split():
            assert part not in payload, (sample["id"], part)
    if sample["names"]:  # a story with no names has no codes to find
        assert "[PERSON-1]" in payload


def test_pidgin_story_is_sent_with_its_names_replaced(with_key, monkeypatch):
    models = StubModels(reply_for=_reply_with_expected_fields)
    _use_stub(monkeypatch, models)
    pidgin = next(s for s in SAMPLES if s["language"] == "Pidgin")
    client.post("/cases/extract", json={"story": pidgin["story"], "names": pidgin["names"]})
    payload = models.calls[0]["contents"]
    assert "pikin" in payload  # the Pidgin wording is kept
    assert "Kunle" not in payload and "Ayodele" not in payload


def test_bad_date_from_model_is_left_empty_with_a_warning(with_key, monkeypatch):
    reply = json.dumps({"arrest_date": "3rd March", "place_held": "Oyo Road Police Station",
                        "charge": None, "remand_order_date": None, "court_appearance_date": None})
    _use_stub(monkeypatch, StubModels(reply_text=reply))
    body = client.post("/cases/extract", json={"story": "A story."}).json()
    assert body["fields"]["arrest_date"] is None
    assert body["fields"]["place_held"] == "Oyo Road Police Station"
    assert any("arrest_date" in w for w in body["warnings"])


def test_invalid_json_from_model_gives_502(with_key, monkeypatch):
    _use_stub(monkeypatch, StubModels(reply_text="not json at all"))
    response = client.post("/cases/extract", json={"story": "A story."})
    assert response.status_code == 502


def test_non_object_json_from_model_gives_502(with_key, monkeypatch):
    _use_stub(monkeypatch, StubModels(reply_text="[1, 2, 3]"))
    response = client.post("/cases/extract", json={"story": "A story."})
    assert response.status_code == 502


def test_key_without_model_uses_the_default_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    stub = StubModels(reply_text="{}")
    _use_stub(monkeypatch, stub)
    client.post("/cases/extract", json={"story": "A story."})
    assert stub.calls[0]["model"] == ai.DEFAULT_GEMINI_MODEL


def test_names_come_back_in_the_fields(with_key, monkeypatch):
    # If the model echoes a code in a text field, the helper sees the name again.
    reply = json.dumps({"arrest_date": None, "place_held": None, "charge": "[PERSON-1] charged",
                        "remand_order_date": None, "court_appearance_date": None})
    _use_stub(monkeypatch, StubModels(reply_text=reply))
    body = client.post("/cases/extract", json={"story": "Tunde Ayodele charged.", "names": ["Tunde Ayodele"]}).json()
    assert body["fields"]["charge"] == "Tunde Ayodele charged"


# --- request validation -----------------------------------------------------

def test_empty_story_is_rejected(no_key):
    assert client.post("/cases/extract", json={"story": ""}).status_code == 422


# --- today's date is sent, so a weekday like "Monday night" can become a date ---





# --- place of arrest is kept apart from place held ---

def _sample_story_4():
    return next(s for s in SAMPLES if s["id"] == "sample-story-4")


def test_the_sample_story_gives_the_place_of_arrest_and_not_the_place_held(no_key):
    story = _sample_story_4()
    result = ai.extract_case_fields(story["story"], story["names"])
    assert result["source"] == "sample"
    assert result["fields"]["place_of_arrest"] == "Tanke"
    assert result["fields"]["place_held"] is None


def test_the_sample_story_keeps_the_place_of_arrest_when_gemini_answers(with_key, monkeypatch):
    story = _sample_story_4()
    reply = '{"arrest_date": null, "place_of_arrest": "Tanke", "place_held": null, "charge": null, "remand_order_date": null, "court_appearance_date": null}'
    models = StubModels(reply_text=reply)
    _use_stub(monkeypatch, models)
    result = ai.extract_case_fields(story["story"], story["names"], today=date(2026, 12, 18))
    assert result["fields"]["place_of_arrest"] == "Tanke"
    assert result["fields"]["place_held"] is None


def test_the_prompt_separates_the_place_of_arrest_from_the_place_held():
    assert "place_of_arrest" in ai.INSTRUCTIONS
    assert "Not the place of arrest." in ai.INSTRUCTIONS


# --- the date sent to Gemini is today in Lagos, not the server's date ---


def _expected_sample(sample):
    """The sample's fields, with the arrest date worked out from a day phrase when the sample gives none."""
    import app.rules as rules
    today = rules.lagos_today()
    fields = dict(sample["sample_extraction"])
    warnings = []
    if fields["arrest_date"] is None:
        found = rules.find_arrest_day(sample["story"], today)
        if found is not None:
            fields["arrest_date"] = found[1].isoformat()
            warnings.append(f'The arrest date was worked out from "{found[0]}" as {found[1].isoformat()}. Check it.')
    return fields, warnings


# --- day phrases: the AI leaves them alone, and the app works the date out (in code) ---

def test_today_is_not_sent_to_the_model_because_the_model_never_works_out_dates(with_key, monkeypatch):
    models = StubModels(reply_text='{"arrest_date": null}')
    _use_stub(monkeypatch, models)
    ai.extract_case_fields("Police arrest my brother Monday night for Tanke.", [], today=_date(2026, 12, 18))
    assert "Today's date" not in models.calls[0]["contents"]
    assert "Do not work out the date" in ai.INSTRUCTIONS


def test_a_day_phrase_becomes_the_arrest_date_in_code_with_a_warning(with_key, monkeypatch):
    from app import rules
    monkeypatch.setattr(rules, "lagos_today", lambda now=None: _date(2027, 1, 1))
    models = StubModels(reply_text='{"arrest_date": null}')
    _use_stub(monkeypatch, models)
    result = ai.extract_case_fields("Police arrest my brother last night for Tanke.", [])
    assert result["fields"]["arrest_date"] == "2026-12-31"
    assert 'worked out from "last night" as 2026-12-31' in result["warnings"][0]


def test_a_date_the_model_gives_is_not_replaced(with_key, monkeypatch):
    models = StubModels(reply_text='{"arrest_date": "2026-12-01"}')
    _use_stub(monkeypatch, models)
    result = ai.extract_case_fields("Police arrest my brother yesterday for Tanke.", [], today=_date(2026, 12, 18))
    assert result["fields"]["arrest_date"] == "2026-12-01"
    assert result["warnings"] == []


def test_last_week_monday_works_without_a_key(no_key):
    result = ai.extract_case_fields("Police arrest my brother last week Monday for Tanke.", [], today=_date(2026, 12, 18))
    assert result["fields"]["arrest_date"] == "2026-12-07"
    assert result["source"] == "sample"


def test_a_story_that_states_its_date_is_left_as_stated(no_key):
    result = ai.extract_case_fields("Police arrest my brother on 3 March 2026 for Tanke.", [], today=_date(2026, 12, 18))
    assert result["fields"]["arrest_date"] is None  # no day phrase: nothing is guessed


# --- the fields from a full family story (fixture: sample-story-5, made-up names and places) ---

FIXTURE = next(s for s in SAMPLES if s["id"] == "sample-story-5")


def test_the_fixture_story_has_no_real_names_in_it():
    # The live-test story was real; only made-up names may be in the repository.
    assert FIXTURE["names"] == ["Ope Example", "Segun Example", "Sgt. Test"]
    assert "Tunde" not in FIXTURE["story"] and "Kemi" not in FIXTURE["story"]


def test_the_fixture_gives_every_expected_field_when_the_model_returns_them(with_key, monkeypatch):
    models = StubModels(reply_text=json.dumps(FIXTURE["sample_extraction"]))
    _use_stub(monkeypatch, models)
    result = ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    assert result["fields"] == FIXTURE["sample_extraction"]
    assert result["warnings"] == []


def test_without_a_key_the_fixture_gives_the_same_fields_labelled_as_a_sample(no_key):
    response = client.post("/cases/extract", json={"story": FIXTURE["story"], "names": FIXTURE["names"]})
    body = response.json()
    assert body["source"] == "sample"
    assert body["fields"] == FIXTURE["sample_extraction"]


def test_the_first_court_date_is_kept_separate_from_the_next_court_date(with_key, monkeypatch):
    models = StubModels(reply_text=json.dumps(FIXTURE["sample_extraction"]))
    _use_stub(monkeypatch, models)
    fields = ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])["fields"]
    assert fields["police_bail_or_court_date"] == "2026-12-04"
    assert fields["court_appearance_date"] == "2026-12-21"
    assert fields["police_bail_or_court_date"] != fields["court_appearance_date"]


def test_the_next_court_date_is_never_used_as_the_first_one(with_key, monkeypatch):
    reply = dict(FIXTURE["sample_extraction"], police_bail_or_court_date="2026-12-21")
    _use_stub(monkeypatch, StubModels(reply_text=json.dumps(reply)))
    result = ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    assert result["fields"]["police_bail_or_court_date"] is None
    assert any("first court date" in w for w in result["warnings"])


def test_the_prompt_asks_for_each_new_field_and_the_yes_no_rules(with_key, monkeypatch):
    models = StubModels(reply_text=json.dumps(FIXTURE["sample_extraction"]))
    _use_stub(monkeypatch, models)
    ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    prompt = models.calls[0]["contents"]
    for needle in ["around 10pm", "22:00", "FIRST court appearance", "NEXT court date only",
                   "still held, still inside", "nobody has asked for an extension", "Use null only when the account does not say"]:
        assert needle in prompt, needle


def test_the_model_is_sent_a_response_schema_with_every_field(with_key, monkeypatch):
    models = StubModels(reply_text=json.dumps(FIXTURE["sample_extraction"]))
    _use_stub(monkeypatch, models)
    ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    schema = models.calls[0]["config"].response_schema
    assert schema == ai.RESPONSE_SCHEMA
    assert set(schema["properties"]) == set(ai.FIELDS)
    assert schema["properties"]["still_on_remand"]["enum"] == ["yes", "no"]


def test_an_invalid_time_is_left_empty_with_a_warning(with_key, monkeypatch):
    reply = dict(FIXTURE["sample_extraction"], arrest_time="10pm")
    _use_stub(monkeypatch, StubModels(reply_text=json.dumps(reply)))
    result = ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    assert result["fields"]["arrest_time"] is None
    assert any("arrest_time" in w for w in result["warnings"])


def test_a_yes_or_no_answer_is_kept_in_lower_case_and_anything_else_is_dropped(with_key, monkeypatch):
    reply = dict(FIXTURE["sample_extraction"], still_on_remand="Yes", remand_extended="maybe")
    _use_stub(monkeypatch, StubModels(reply_text=json.dumps(reply)))
    result = ai.extract_case_fields(FIXTURE["story"], FIXTURE["names"])
    assert result["fields"]["still_on_remand"] == "yes"
    assert result["fields"]["remand_extended"] is None
    assert any("remand_extended" in w for w in result["warnings"])


def test_a_null_answer_is_not_reported_as_a_problem(with_key, monkeypatch):
    reply = {name: None for name in ai.FIELDS}
    _use_stub(monkeypatch, StubModels(reply_text=json.dumps(reply)))
    result = ai.extract_case_fields("Police took my brother.", [])
    assert result["warnings"] == []
