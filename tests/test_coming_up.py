"""The 'Coming up' alarm: the deadline ending within 48 hours, its words from Gemini (stubbed), and checks.
Every name, code and date here is made up."""

import json
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.ai as ai
from app import explain, models, rules
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "coming-up-device-key-0001"})
OTHER = TestClient(app, headers={"X-Device-Key": "coming-up-other-device-0002"})
REMAND_RULE = "acja_s296_remand_14_days"
REMAND_QUOTE = next(r for r in rules.load_rules() if r["id"] == REMAND_RULE)["quote"]
TOMORROW = "2026-03-19"  # the remand deadline (2026-03-20) is tomorrow
TWO_DAYS = "2026-03-18"  # two days before: not within 48 hours


class StubModels:
    def __init__(self, reply_text):
        self.calls = []
        self.reply_text = reply_text

    def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents})
        return SimpleNamespace(text=self.reply_text)


class StubClient:
    def __init__(self, models_stub):
        self.models = models_stub


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "coming.db")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    yield


@pytest.fixture
def law_text_for_remand(monkeypatch):
    """Puts the remand rule's law text into the law index for these tests only. The real /laws file is not changed,
    and the rule's quote is still unverified there (see the generic-action test)."""
    monkeypatch.setattr(explain, "_law_index", lambda: {"acja-2015-ocr.txt": explain._normalise(REMAND_QUOTE)})


@pytest.fixture
def stub_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    def make(reply_text):
        stub = StubModels(reply_text)
        monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(stub))
        return stub

    return make


def _case_id():
    body = {"case_code": "COMING-UP-1", "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03",
            "remand_order_date": "2026-03-06", "still_on_remand": True, "capital_offence": False}
    return client.post("/cases", json=body).json()["id"]


def _alarm(today=TOMORROW, lang="en", case_id=None, who=client):
    cid = case_id or _case_id()
    return who.get(f"/cases/{cid}/coming-up", params={"today": today, "lang": lang})


# --- which deadline counts: within 48 hours (today or tomorrow), not met, passed or unknown ------

def _result(status, days_left, rule_id="r", deadline=date(2026, 3, 20)):
    return rules.DeadlineResult(rule_id=rule_id, title=rule_id, source="s", verified=True, deadline_date=deadline,
                                status=status, completed_on=None, days_left=days_left)


def test_the_earliest_deadline_today_or_tomorrow_is_chosen():
    results = [_result("upcoming", 1, "later"), _result("due soon", 0, "today"), _result("due soon", 1, "tomorrow")]
    assert rules.next_within_48_hours(results).rule_id == "today"


def test_deadlines_two_or_more_days_away_passed_met_or_unknown_are_not_chosen():
    for status, days in [("due soon", 2), ("upcoming", 5), ("passed", -1), ("met", None), ("unknown", None)]:
        assert rules.next_within_48_hours([_result(status, days)]) is None, status


# --- the route ------------------------------------------------------------------------------

def test_no_alarm_when_nothing_ends_within_48_hours():
    data = _alarm(today=TWO_DAYS).json()
    assert data["coming_up"] is None


def test_the_alarm_names_the_deadline_date_and_days_left_from_the_rules():
    alarm = _alarm().json()["coming_up"]
    assert alarm["rule_id"] == REMAND_RULE
    assert alarm["deadline_date"] == "2026-03-20"
    assert alarm["days_left"] == 1


def test_the_remand_quote_is_not_verified_in_laws_so_only_the_date_and_generic_action_are_shown():
    alarm = _alarm().json()["coming_up"]
    assert alarm["deadline_date"] == "2026-03-20"
    assert alarm["what"] is None and alarm["action"] is None
    assert alarm["action_key"] == "coming.genericAction"
    assert alarm["source"] == "generic"
    assert alarm["notice"] == "This is guidance, not legal advice."


def test_without_a_key_a_verified_law_text_gives_a_labelled_sample(monkeypatch, law_text_for_remand):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    alarm = _alarm().json()["coming_up"]
    assert alarm["source"] == "sample"
    assert alarm["what"] is None and alarm["action"] is None
    assert alarm["label"].startswith("SAMPLE RESPONSE")
    assert alarm["notice"] == "This is guidance, not legal advice."


def test_gemini_writes_the_words_in_the_chosen_language_from_the_law_text(stub_gemini, law_text_for_remand):
    reply = {"what": f"Remand ends tomorrow: {REMAND_QUOTE}", "action": "Ask the court about the next step today."}
    stub = stub_gemini(json.dumps(reply))
    alarm = _alarm(lang="ig").json()["coming_up"]
    assert alarm["source"] == "gemini"
    assert alarm["language"] == "ig"
    assert alarm["action"] == "Ask the court about the next step today."
    assert alarm["action_key"] is None
    assert "Write in Igbo" in str(stub.calls[0]["contents"])
    assert REMAND_QUOTE in str(stub.calls[0]["contents"])  # the law text is what the AI is given


def test_words_that_are_not_in_the_law_text_fall_back_to_the_generic_action(stub_gemini, law_text_for_remand):
    reply = {"what": 'Remand: "the police may hold the person without any court at all"', "action": "Act now."}
    stub_gemini(json.dumps(reply))
    alarm = _alarm().json()["coming_up"]
    assert alarm["what"] is None and alarm["action"] is None
    assert alarm["action_key"] == "coming.genericAction"
    assert "could not be checked" in alarm["label"]


def test_a_reply_missing_a_part_falls_back_to_the_generic_action(stub_gemini, law_text_for_remand):
    stub_gemini(json.dumps({"what": "Remand ends tomorrow."}))
    alarm = _alarm().json()["coming_up"]
    assert alarm["action"] is None and alarm["action_key"] == "coming.genericAction"


def test_another_device_cannot_see_the_alarm_for_a_case_it_does_not_own():
    cid = _case_id()
    assert OTHER.get(f"/cases/{cid}/coming-up", params={"today": TOMORROW}).status_code == 404


def test_an_unknown_language_is_refused():
    assert _alarm(lang="fr").status_code == 422
