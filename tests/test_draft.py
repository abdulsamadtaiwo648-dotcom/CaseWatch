"""Tests for POST /cases/{id}/actions/draft. Gemini is stubbed: no network.
Every name, case code and date here is made up."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import ai, drafting, explain, models, rules
from app.main import app

client = TestClient(app)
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


def _reply(office, draft):
    return json.dumps({"office": office, "draft": draft})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "draft.db")
    # These tests check the drafting flow, not the quotes. Most ACJA quotes in rules.json are not yet a
    # word-for-word match with the OCR text, so the law check is stubbed for ACJA rules only.
    # Real refusals are tested in test_explain.py, and the Constitution rules keep the real check.
    real_check = explain.check_quote

    def stubbed_check(rule):
        file_name, reason = real_check(rule)
        if file_name is None and rule["source"].startswith(explain.ACJA_TITLE):
            return explain.ACJA_OCR_PATH.name, None
        return file_name, reason

    monkeypatch.setattr(explain, "check_quote", stubbed_check)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    yield


@pytest.fixture
def stub_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    def make(reply_text):
        stub = StubModels(reply_text)
        monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(stub))
        return stub

    return make


def _case_id(code="SAMPLE-DRAFT-1", **overrides):
    # capital_offence False makes the police bail deadline (section 30) apply; it is passed by 10 March.
    body = {"case_code": code, "custody_status": "custody", "arrest_date": "2026-03-03", "capital_offence": False}
    body.update(overrides)
    return client.post("/cases", json=body).json()["id"]


def _draft(case_id, today="2026-03-10", rule_id=None):
    body = {} if rule_id is None else {"rule_id": rule_id}
    return client.post(f"/cases/{case_id}/actions/draft", params={"today": today}, json=body)


# --- which deadline ------------------------------------------------------------

def test_no_passed_deadline_is_422():
    # On 3 March itself nothing has passed yet.
    response = _draft(_case_id(), today="2026-03-03")
    assert response.status_code == 422
    assert "no deadline has passed" in response.json()["detail"]


def test_upcoming_deadline_asked_for_explicitly_is_422():
    response = _draft(_case_id(), rule_id="const_s35_custody_court")
    assert response.status_code == 422
    assert "upcoming" in response.json()["detail"]


def test_unknown_rule_or_case_is_404():
    assert _draft(_case_id(), rule_id="no_such_rule").status_code == 404
    assert _draft(999).status_code == 404


def test_without_a_rule_id_the_first_passed_deadline_is_drafted_for():
    data = _draft(_case_id()).json()
    assert data["rule_id"] == "acja_s30_1_police_bail"
    assert data["status"] == "passed"
    assert data["days_overdue"] == 6


def test_choose_rule_returns_first_passed_result():
    results = rules.evaluate({"custody_status": "custody", "arrest_date": "2026-03-03", "capital_offence": False}, rules.date(2026, 3, 10))
    chosen = drafting.choose_rule(results, None)
    assert chosen.status == rules.PASSED


# --- without a key: a labelled template, no office chosen ----------------------

def test_without_a_key_the_template_has_no_office_and_lists_the_options():
    data = _draft(_case_id()).json()
    assert data["draft_source"] == "sample"
    assert data["label"].startswith("SAMPLE RESPONSE")
    assert data["office"] is None
    assert data["office_options"] == ["legal_aid", "court", "human_rights"]
    assert RULES["acja_s30_1_police_bail"]["quote"] in data["draft"]
    assert "section 30" in data["draft"]
    assert "your name" in data["placeholders"]  # listed without the brackets
    assert data["notice"] == "This is guidance, not legal advice."


# --- with a key: the AI chooses the office -------------------------------------

def test_gemini_office_choice_and_draft_are_returned(stub_gemini):
    stub = stub_gemini(_reply("human_rights", "Under section 30, the arrest must be recorded. Dear [your name]..."))
    data = _draft(_case_id()).json()
    assert data["draft_source"] == "gemini"
    assert data["office"] == "human_rights"
    assert data["office_name"] == "National Human Rights Commission"
    assert data["office_verified"] is False
    assert any("not yet been checked" in w for w in data["warnings"])
    assert len(stub.calls) == 1
    sent = stub.calls[0]["contents"]
    assert RULES["acja_s30_1_police_bail"]["quote"] in sent  # law text sent verbatim
    assert "Days overdue: 6" in sent                              # the engine's number, not the AI's
    assert "legal_aid" in sent and "court" in sent                # the fixed list is given to the AI


def test_office_not_on_the_list_is_refused(stub_gemini):
    stub_gemini(_reply("the Ministry of Magic", "Under section 30... [your name]"))
    response = _draft(_case_id())
    assert response.status_code == 502
    assert "not on the list" in response.json()["detail"]


def test_draft_that_does_not_name_the_section_is_refused(stub_gemini):
    stub_gemini(_reply("legal_aid", "Please help us with this matter. [your name]"))
    response = _draft(_case_id())
    assert response.status_code == 502
    assert "section 30" in response.json()["detail"]


def test_reply_that_is_not_json_is_refused(stub_gemini):
    stub_gemini("not json")
    assert _draft(_case_id()).status_code == 502


def test_missing_model_uses_the_default_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert ai.gemini_model() == ai.DEFAULT_GEMINI_MODEL


# --- law text missing from /laws -----------------------------------------------

def test_constitution_deadline_gets_no_draft_and_says_why(stub_gemini):
    stub = stub_gemini(_reply("legal_aid", "should not be used"))
    # Custody case, arrest 3 March; the Constitution's 2-month rule is passed by 10 May.
    response = _draft(_case_id(), today="2026-05-10", rule_id="const_s35_custody_court")
    assert response.status_code == 200
    data = response.json()
    assert data["law_text_available"] is False
    assert data["draft"] is None
    assert "not in /laws" in data["reason"]
    assert stub.calls == []


# --- helpers -------------------------------------------------------------------

def test_placeholders_skip_person_codes_and_repeats():
    text = "Dear [court name], for [PERSON-1] and [your name]. Sign [your name]."
    assert drafting.placeholders_in(text) == ["court name", "your name"]


# --- scope note: the ACJA applies in federal courts and the FCT only -----------

def test_acja_draft_starts_with_the_scope_note_without_a_key():
    data = _draft(_case_id()).json()
    assert data["draft"].startswith("[Note to you, delete before sending: ")
    assert "federal courts and the FCT" in data["draft"]
    assert data["scope_note"] == drafting.explain.ACJA_SCOPE_NOTE
    assert not any("Note to you" in p for p in data["placeholders"])


def test_acja_draft_with_gemini_starts_with_the_scope_note(stub_gemini):
    stub_gemini(_reply("legal_aid", "Under section 30 the arrest must be recorded. [your name]"))
    data = _draft(_case_id()).json()
    assert data["draft"].startswith("[Note to you, delete before sending: ")
    assert "Under section 30" in data["draft"]
    assert data["placeholders"] == ["your name"]


def test_scope_note_is_not_added_outside_the_acja():
    rule = {"source": "Constitution of the Federal Republic of Nigeria 1999, s.35(4)(a)"}
    assert drafting.add_scope_note("Dear sir", rule) == "Dear sir"


def test_auto_choice_skips_a_passed_deadline_with_no_law_text():
    # On 10 May the Constitution's 2-month custody rule has passed, but its law text is not in /laws.
    # The ACJA arrest-recording rule has also passed and has law text, so that one is drafted.
    data = _draft(_case_id(), today="2026-05-10").json()
    assert data["rule_id"] == "acja_s30_1_police_bail"
    assert data["law_text_available"] is True
    assert data["draft"] is not None


def test_only_passed_deadlines_without_law_text_gives_a_clear_refusal():
    # Only a Constitution deadline has passed, and its law text is not in /laws.
    rule = RULES["const_s35_custody_court"]
    result = rules.DeadlineResult(
        rule_id=rule["id"], title=rule["title"], source=rule["source"], verified=False,
        deadline_date=rules.date(2026, 5, 3), status=rules.PASSED, completed_on=None, days_left=-7,
    )
    with pytest.raises(ValueError, match="law text"):
        drafting.choose_rule([result], None, [rule])


def test_ai_outage_is_a_readable_502_not_a_server_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    class BusyModels:
        def generate_content(self, model, contents, config):
            raise RuntimeError("503 UNAVAILABLE")

    monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(BusyModels()))
    response = _draft(_case_id(code="SAMPLE-DRAFT-BUSY"))
    assert response.status_code == 502
    assert "busy" in response.json()["detail"]


def test_an_invented_person_code_becomes_a_plain_placeholder(stub_gemini):
    stub_gemini(_reply("legal_aid", "I write about [PERSON-1], section 30 applies. [your name]"))
    data = _draft(_case_id(code="SAMPLE-DRAFT-CODE")).json()
    assert "[PERSON-1]" not in data["draft"]
    assert "[name of person held]" in data["draft"]
    assert "name of person held" in data["placeholders"]
