"""Coming up: deadlines 48 hours away or less, counted from 00:00 Lagos on the deadline date. Gemini is stubbed.
Every name, code, place and date here is made up."""

import json
from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

import app.ai as ai
from app import explain, models, rules
from app.main import app

LAGOS = ZoneInfo("Africa/Lagos")
client = TestClient(app, headers={"X-Device-Key": "coming-up-device-key-0001"})
OTHER = TestClient(app, headers={"X-Device-Key": "coming-up-other-device-0002"})
REMAND_RULE = "acja_s296_remand_14_days"  # remand 2026-12-07: the 14-day review is due 2026-12-21
REMAND_QUOTE = next(r for r in rules.load_rules() if r["id"] == REMAND_RULE)["quote"]
AT_47_HOURS = "2026-12-19T01:00:00+01:00"  # 47 hours before 00:00 on 2026-12-21
AT_49_HOURS = "2026-12-18T23:00:00+01:00"  # 49 hours before 00:00 on 2026-12-21
AFTER_THE_DEADLINE = "2026-12-21T10:00:00+01:00"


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
    monkeypatch.delenv("ALARM_CHECK_TOKEN", raising=False)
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


@pytest.fixture
def law_text_for_remand(monkeypatch):
    """Puts the remand rule's law text into the law index for these tests only. The real /laws file is not changed,
    and the rule's quote is still unverified there (see the generic-action test)."""
    monkeypatch.setattr(explain, "_law_index", lambda: {"acja-2015-ocr.txt": explain._normalise(REMAND_QUOTE)})


def _case(code="COMING-UP-1"):
    body = {"case_code": code, "custody_status": "custody", "pin": "1234", "arrest_date": "2026-12-01",
            "remand_order_date": "2026-12-07", "still_on_remand": True, "capital_offence": False}
    return client.post("/cases", json=body).json()["id"]


def _coming(now, lang="en", who=client, case_id=None):
    cid = case_id or _case()
    return who.get(f"/cases/{cid}/coming-up", params={"now": now, "lang": lang})


def _result(status, days_left, deadline=date(2026, 12, 21), rule_id="r"):
    return rules.DeadlineResult(rule_id=rule_id, title=rule_id, source="s", verified=True, deadline_date=deadline,
                                status=status, completed_on=None, days_left=days_left)


# --- the rule: hours counted from 00:00 Lagos on the deadline date -----------------------------

def test_a_deadline_47_hours_away_is_coming_up():
    now = datetime(2026, 12, 19, 1, 0, tzinfo=LAGOS)
    hits = rules.coming_up([_result("due soon", 2)], now)
    assert len(hits) == 1 and round(hits[0][1]) == 47


def test_a_deadline_49_hours_away_is_not_coming_up():
    now = datetime(2026, 12, 18, 23, 0, tzinfo=LAGOS)
    assert rules.coming_up([_result("due soon", 3)], now) == []


def test_a_deadline_already_passed_is_not_coming_up():
    now = datetime(2026, 12, 21, 10, 0, tzinfo=LAGOS)
    assert rules.coming_up([_result("passed", -1)], now) == []


def test_met_and_unknown_deadlines_are_never_coming_up():
    now = datetime(2026, 12, 19, 1, 0, tzinfo=LAGOS)
    for status in ("met", "met late", "unknown"):
        assert rules.coming_up([_result(status, 2)], now) == [], status


def test_the_soonest_is_listed_first():
    now = datetime(2026, 12, 19, 1, 0, tzinfo=LAGOS)
    results = [_result("upcoming", 2, deadline=date(2026, 12, 21), rule_id="later"),
               _result("due soon", 1, deadline=date(2026, 12, 20), rule_id="sooner")]
    assert [r.rule_id for r, _ in rules.coming_up(results, now)] == ["sooner", "later"]


# --- the route -------------------------------------------------------------------------------

def test_a_case_with_a_deadline_47_hours_away_triggers_the_alarm(law_text_for_remand):
    alarms = _coming(AT_47_HOURS).json()["coming_up"]
    assert [a["rule_id"] for a in alarms] == [REMAND_RULE]
    assert alarms[0]["deadline_date"] == "2026-12-21"
    assert alarms[0]["hours_left"] == 47


def test_a_case_with_a_deadline_49_hours_away_does_not_trigger_the_alarm():
    assert _coming(AT_49_HOURS).json()["coming_up"] == []


def test_a_passed_deadline_is_not_coming_up_and_the_clock_says_passed():
    case_id = _case("COMING-UP-PASSED")
    assert _coming(AFTER_THE_DEADLINE, case_id=case_id).json()["coming_up"] == []
    clock = client.get(f"/cases/{case_id}/clock", params={"today": "2026-12-22"}).json()
    status = next(d["status"] for d in clock["deadlines"] if d["rule_id"] == REMAND_RULE)
    assert status == "passed"


def test_every_alarm_carries_a_draft_letter_for_its_deadline(law_text_for_remand):
    letter = _coming(AT_47_HOURS).json()["coming_up"][0]["letter"]
    assert letter["sent"] is False
    assert "Application for arraignment before the 14-day remand limit expires on 2026-12-21" in letter["text"]
    assert "[your name]" in letter["text"]
    assert "NOT SENT" in letter["label"]


def test_without_verified_law_text_there_is_no_ai_text_but_the_date_and_letter_are_kept():
    alarm = _coming(AT_47_HOURS).json()["coming_up"][0]
    assert alarm["what"] is None and alarm["action"] is None
    assert alarm["action_key"] == "coming.genericAction"
    assert alarm["deadline_date"] == "2026-12-21"
    assert alarm["letter"]["text"]


def test_gemini_writes_the_words_in_the_chosen_language_from_the_law_text(stub_gemini, law_text_for_remand):
    reply = {"what": f"Remand review ends on the deadline: {REMAND_QUOTE}", "action": "Ask the court for the review today."}
    stub = stub_gemini(json.dumps(reply))
    alarm = _coming(AT_47_HOURS, lang="ig").json()["coming_up"][0]
    assert alarm["source"] == "gemini" and alarm["language"] == "ig"
    assert alarm["action"] == "Ask the court for the review today."
    assert "Write in Igbo" in str(stub.calls[0]["contents"])
    assert REMAND_QUOTE in str(stub.calls[0]["contents"])


def test_words_that_are_not_in_the_law_text_fall_back_to_the_generic_action(stub_gemini, law_text_for_remand):
    stub_gemini(json.dumps({"what": 'Remand: "the police may hold the person without any court at all"', "action": "Act now."}))
    alarm = _coming(AT_47_HOURS).json()["coming_up"][0]
    assert alarm["what"] is None and alarm["action_key"] == "coming.genericAction"
    assert "could not be checked" in alarm["label"]


def test_another_device_cannot_see_the_alarm_for_a_case_it_does_not_own():
    cid = _case("COMING-UP-OWNED")
    assert _coming(AT_47_HOURS, who=OTHER, case_id=cid).status_code == 404


def test_an_unknown_language_is_refused():
    assert _coming(AT_47_HOURS, lang="fr").status_code == 422


def test_a_bad_now_is_refused():
    assert client.get(f"/cases/{_case('COMING-UP-BAD')}/coming-up", params={"now": "tomorrow"}).status_code == 422


# --- the check for the future SMS step ---------------------------------------------------------

def test_the_alarm_check_is_off_until_a_token_is_set():
    assert client.get("/alarms/check", params={"now": AT_47_HOURS}).status_code == 503


def test_the_alarm_check_refuses_a_wrong_or_missing_token(monkeypatch):
    monkeypatch.setenv("ALARM_CHECK_TOKEN", "check-token-for-tests")
    assert client.get("/alarms/check", params={"now": AT_47_HOURS}).status_code == 401
    assert client.get("/alarms/check", params={"now": AT_47_HOURS}, headers={"X-Alarm-Token": "wrong"}).status_code == 401


def test_the_alarm_check_lists_cases_within_48_hours_and_no_names_or_letters(monkeypatch):
    monkeypatch.setenv("ALARM_CHECK_TOKEN", "check-token-for-tests")
    _case("COMING-UP-SCAN")
    headers = {"X-Alarm-Token": "check-token-for-tests"}
    data = client.get("/alarms/check", params={"now": AT_47_HOURS}, headers=headers).json()
    codes = [c["case_code"] for c in data["cases"]]
    assert "COMING-UP-SCAN" in codes
    text = json.dumps(data)
    assert "letter" not in text and "Application" not in text and "COMING-UP-SCAN" in text
    assert "COMING-UP-SCAN" not in json.dumps(client.get("/alarms/check", params={"now": AFTER_THE_DEADLINE}, headers=headers).json()["cases"])


def test_the_alarm_check_leaves_out_cases_with_no_deadline_within_48_hours(monkeypatch):
    monkeypatch.setenv("ALARM_CHECK_TOKEN", "check-token-for-tests")
    _case("COMING-UP-FAR")
    headers = {"X-Alarm-Token": "check-token-for-tests"}
    codes = [c["case_code"] for c in client.get("/alarms/check", params={"now": AT_49_HOURS}, headers=headers).json()["cases"]]
    assert "COMING-UP-FAR" not in codes
