"""Tests for GET /cases/{id}/deadlines/{rule}/explain. Gemini is stubbed: no network.
Every name, case code and date here is made up."""

import copy
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import ai, explain, models, rules
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})
TODAY = "2026-03-10"
RULES = {r["id"]: r for r in rules.load_rules()}


class StubModels:
    def __init__(self, reply_text):
        self.reply_text = reply_text
        self.calls = []

    def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents})
        return SimpleNamespace(text=self.reply_text)


class StubClient:
    def __init__(self, models_stub):
        self.models = models_stub


def _reply(explanation):
    return json.dumps({"explanation": explanation})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "explain.db")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    yield


@pytest.fixture
def stub_gemini(monkeypatch):
    """Turns on the Gemini path and returns the stub so a test can set its reply."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    holder = {}

    def make(reply_text):
        stub = StubModels(reply_text)
        holder["stub"] = stub
        monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(stub))
        return stub

    return make


def _case(**overrides):
    body = {"case_code": "SAMPLE-EXPLAIN-1", "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(overrides)
    return body


def _case_id(**overrides):
    return client.post("/cases", json=_case(**overrides)).json()["id"]


def _explain(case_id, rule_id, today=TODAY):
    return client.get(f"/cases/{case_id}/deadlines/{rule_id}/explain", params={"today": today})


# --- the law text is not in /laws ---------------------------------------------

def test_constitution_rule_says_law_text_is_missing_and_never_calls_gemini(stub_gemini, monkeypatch):
    stub = stub_gemini(_reply("should not be used"))
    case_id = _case_id()
    response = _explain(case_id, "const_s35_custody_court")
    assert response.status_code == 200
    data = response.json()
    assert data["law_text_available"] is False
    assert data["explanation"] is None
    assert "not in /laws" in data["reason"]
    assert stub.calls == []


# --- a quote that is in /laws -------------------------------------------------

def test_without_a_key_the_quote_is_shown_with_a_labelled_sample():
    case_id = _case_id()
    data = _explain(case_id, "acja_s15_2_arrest_recorded").json()
    assert data["law_text_available"] is True
    assert data["explanation"] is None
    assert data["explanation_source"] == "sample"
    assert data["label"].startswith("SAMPLE RESPONSE")
    assert data["quote"] == RULES["acja_s15_2_arrest_recorded"]["quote"]
    assert data["notice"] == "This is guidance, not legal advice."


def test_gemini_explanation_names_the_section_and_ends_with_the_notice(stub_gemini):
    stub = stub_gemini(_reply("Section 15 says the arrest must be recorded within 48 hours."))
    case_id = _case_id()
    data = _explain(case_id, "acja_s15_2_arrest_recorded").json()
    assert data["explanation_source"] == "gemini"
    assert data["explanation"].endswith("This is guidance, not legal advice.")
    assert len(stub.calls) == 1
    sent = stub.calls[0]["contents"]
    assert RULES["acja_s15_2_arrest_recorded"]["quote"] in sent  # the law text is sent verbatim
    assert "Deadline:" in sent and "Status as of 2026-03-10" in sent


def test_notice_is_added_even_when_the_model_leaves_it_out(stub_gemini):
    stub_gemini(_reply("Section 15 says the arrest must be recorded within 48 hours."))
    data = _explain(_case_id(), "acja_s15_2_arrest_recorded").json()
    assert data["explanation"].count("This is guidance, not legal advice.") == 1


def test_reply_that_does_not_name_the_section_is_refused(stub_gemini):
    stub_gemini(_reply("The arrest must be recorded quickly."))
    response = _explain(_case_id(), "acja_s15_2_arrest_recorded")
    assert response.status_code == 502
    assert "section 15" in response.json()["detail"]


def test_reply_that_is_not_json_is_refused(stub_gemini):
    stub_gemini("not json at all")
    response = _explain(_case_id(), "acja_s15_2_arrest_recorded")
    assert response.status_code == 502


def test_acja_rules_carry_the_scope_note_and_the_unverified_warning():
    data = _explain(_case_id(), "acja_s15_2_arrest_recorded").json()
    assert "federal courts and the FCT" in data["scope_note"]
    assert any("unverified" in w for w in data["warnings"])


# --- a quote that is not found word for word in /laws -------------------------

def test_quote_not_in_laws_is_refused_without_calling_gemini(stub_gemini):
    # Cases do not yet carry still_on_remand, so this rule never reaches the endpoint.
    # Test the refusal directly with a made-up result for the rule.
    stub = stub_gemini(_reply("should not be used"))
    rule = RULES["acja_s296_2_extension"]
    result = rules.DeadlineResult(
        rule_id=rule["id"], title=rule["title"], source=rule["source"], verified=False,
        deadline_date=None, status=rules.UNKNOWN, completed_on=None, days_left=None,
    )
    data = explain.explain_rule(rule, result, rules.date(2026, 3, 10))
    assert data["law_text_available"] is False
    assert "not found word for word" in data["reason"]
    assert stub.calls == []


def test_check_quote_accepts_a_quote_found_with_different_spacing():
    rule = copy.deepcopy(RULES["acja_s15_2_arrest_recorded"])
    rule["quote"] = rule["quote"].replace(" ", "   ")  # extra spaces must not matter
    file_name, reason = explain.check_quote(rule)
    assert file_name == "acja-2015-ocr.txt"
    assert reason is None


def test_check_quote_refuses_a_made_up_quote():
    rule = copy.deepcopy(RULES["acja_s15_2_arrest_recorded"])
    rule["quote"] = "The police may keep a person for a year without telling anyone."
    file_name, reason = explain.check_quote(rule)
    assert file_name is None
    assert "not found word for word" in reason


# --- deadlines that are not in the case ----------------------------------------

def test_rule_that_does_not_apply_to_the_case_is_404():
    case_id = _case_id(custody_status="custody")
    response = _explain(case_id, "const_s35_bail_court")  # bail rule, custody case
    assert response.status_code == 404


def test_unknown_case_is_404():
    response = _explain(999, "acja_s15_2_arrest_recorded")
    assert response.status_code == 404


def test_unknown_rule_is_404():
    response = _explain(_case_id(), "no_such_rule")
    assert response.status_code == 404


def test_missing_gemini_model_uses_the_default_model(stub_gemini, monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    stub = stub_gemini(_reply("Section 15 says the arrest must be recorded within 48 hours."))
    _explain(_case_id(), "acja_s15_2_arrest_recorded")
    assert stub.calls[0]["model"] == ai.DEFAULT_GEMINI_MODEL


# --- the explanation in the family's language; the law quote stays in English -------

def test_the_explanation_is_asked_for_in_the_chosen_language(stub_gemini):
    stub = stub_gemini(_reply("Section 15 ya bu iwu: a ga-edekọ ijide n'ime awa 48."))
    case_id = _case_id()
    data = client.get(f"/cases/{case_id}/deadlines/acja_s15_2_arrest_recorded/explain",
                      params={"today": TODAY, "lang": "ig"}).json()
    assert data["explanation_source"] == "gemini"
    assert data["language"] == "ig"
    assert "Write the explanation in Igbo" in str(stub.calls[0]["contents"])
    assert data["explanation"].endswith("This is guidance, not legal advice.")


def test_a_translation_that_keeps_the_law_quote_is_shown(stub_gemini):
    quote = RULES["acja_s15_2_arrest_recorded"]["quote"]
    stub_gemini(_reply(f'Section 15 Hausa: "{quote}"'))
    case_id = _case_id()
    data = client.get(f"/cases/{case_id}/deadlines/acja_s15_2_arrest_recorded/explain",
                      params={"today": TODAY, "lang": "ha"}).json()
    assert data["language"] == "ha"
    assert not any(w == explain.TRANSLATION_NOTE["ha"] for w in data["warnings"])
    assert quote in data["explanation"]


def test_a_translation_that_changes_the_law_quote_falls_back_to_english(stub_gemini):
    stub_gemini(_reply('Section 15: "the police may keep the person forever without a court"'))
    case_id = _case_id()
    data = client.get(f"/cases/{case_id}/deadlines/acja_s15_2_arrest_recorded/explain",
                      params={"today": TODAY, "lang": "yo"}).json()
    assert data["language"] == "en"
    assert any("ìtumọ̀" in w or "àlàyé" in w for w in data["warnings"])
    assert data["explanation_source"] == "gemini"


def test_english_is_the_default_and_asks_for_no_translation(stub_gemini):
    stub = stub_gemini(_reply("Section 15 says the arrest must be recorded within 48 hours."))
    case_id = _case_id()
    data = _explain(case_id, "acja_s15_2_arrest_recorded").json()
    assert data["language"] == "en"
    assert not any("Write the explanation in" in str(part) for part in stub.calls[0]["contents"])


def test_an_unknown_language_is_refused(stub_gemini):
    stub_gemini(_reply("Section 15 says the arrest must be recorded within 48 hours."))
    case_id = _case_id()
    response = client.get(f"/cases/{case_id}/deadlines/acja_s15_2_arrest_recorded/explain",
                          params={"today": TODAY, "lang": "fr"})
    assert response.status_code == 422
