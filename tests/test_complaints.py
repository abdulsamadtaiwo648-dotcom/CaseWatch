"""The complaint helper. No network: Gemini is replaced with a stub. Every name and message here is made up."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import ai, complaints, models
from app.main import app

client = TestClient(app)
NOTICE = "This is guidance, not legal advice."
NAME = "Tunde Ayodele"
MESSAGE = f"Inspector {NAME} stopped me at the market and said I stole a phone. I did not do it."


class StubModels:
    def __init__(self, reply_text):
        self.calls = []
        self.reply_text = reply_text

    def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.reply_text)


class StubClient:
    def __init__(self, models_stub):
        self.models = models_stub


@pytest.fixture
def stub_gemini(monkeypatch):
    """Turns on the Gemini path and returns a function that sets the stub's reply."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    def make(reply_text):
        stub = StubModels(reply_text)
        monkeypatch.setattr(ai, "_make_client", lambda api_key: StubClient(stub))
        return stub

    return make


@pytest.fixture
def no_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def _chat(message=MESSAGE, **extra):
    body = {"message": message, "names": [NAME], "history": [], "lang": "en"}
    body.update(extra)
    return client.post("/complaints/chat", json=body)


# --- names are replaced before Gemini ------------------------------------------

def test_names_are_replaced_with_codes_before_gemini(stub_gemini):
    stub = stub_gemini(json.dumps({"reply": "Write down the date.", "office_ids": [], "custody": False}))
    response = _chat()
    assert response.status_code == 200
    sent = str(stub.calls[0]["contents"])
    assert NAME not in sent
    assert "[PERSON-1]" in sent


def test_a_name_in_the_chat_history_is_also_replaced(stub_gemini):
    stub = stub_gemini(json.dumps({"reply": "Keep the paper.", "office_ids": [], "custody": False}))
    _chat(history=[{"role": "person", "text": f"{NAME} took my phone."}, {"role": "assistant", "text": "Noted."}])
    sent = str(stub.calls[0]["contents"])
    assert NAME not in sent


def test_a_name_in_a_letter_is_replaced_before_gemini(stub_gemini):
    stub = stub_gemini(json.dumps({"letter": "I was stopped by [PERSON-1]."}))
    client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc", "names": [NAME]})
    sent = str(stub.calls[0]["contents"])
    assert NAME not in sent


# --- nothing is stored --------------------------------------------------------

def test_nothing_is_stored_in_the_database(no_key, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the complaint helper must not use the database")

    monkeypatch.setattr(models, "connect", fail)
    assert _chat().status_code == 200
    assert client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc"}).status_code == 200


def test_the_complaint_module_does_not_use_the_database_or_a_log():
    source = open(complaints.__file__, encoding="utf-8").read()
    assert "from app import" not in source or "models" not in source.split("from app import")[1].split("\n")[0]
    assert "models.connect" not in source and "import models" not in source
    assert "logging" not in source and "print(" not in source


def test_no_file_is_written_by_a_complaint(no_key, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _chat()
    client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc"})
    assert list(tmp_path.iterdir()) == []


# --- the disclaimer is always shown -------------------------------------------

def test_the_disclaimer_ends_every_reply_without_a_key(no_key):
    assert _chat().json()["reply"].endswith(NOTICE)


def test_the_disclaimer_ends_every_reply_with_a_key_even_if_the_model_leaves_it_out(stub_gemini):
    stub_gemini(json.dumps({"reply": "Write down the date.", "office_ids": [], "custody": False}))
    assert _chat().json()["reply"].endswith(NOTICE)


def test_every_letter_and_chat_response_carries_the_notice(no_key):
    assert _chat().json()["notice"] == NOTICE
    assert client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc"}).json()["notice"] == NOTICE


# --- custody shows the detention clock button ---------------------------------

def test_a_message_about_an_arrest_sets_custody(no_key):
    assert _chat("Police arrested my brother last night and he is in custody.").json()["custody"] is True


def test_a_harassment_message_without_custody_does_not_set_it(no_key):
    assert _chat("A police officer shouted at me on the road.").json()["custody"] is False


def test_the_model_can_also_set_custody(stub_gemini):
    stub_gemini(json.dumps({"reply": "Ask for the charge in writing.", "office_ids": [], "custody": True}))
    assert _chat("They say I am a thief.").json()["custody"] is True


# --- offices: only the listed ones ------------------------------------------

def test_an_office_the_model_makes_up_is_dropped(stub_gemini):
    stub_gemini(json.dumps({"reply": "Go to the office.", "office_ids": ["made_up_office", "pcc"], "custody": False}))
    data = _chat().json()
    assert [o["id"] for o in data["offices"]] == ["pcc"]


def test_every_office_comes_with_its_source_and_its_status():
    for office in complaints.load_offices()["offices"]:
        assert office["source_url"].startswith("https://"), office["id"]
        assert office["status"] in ("confirmed", "unconfirmed"), office["id"]
        if office["status"] == "unconfirmed":
            assert office["phone"] is None, office["id"]


def test_the_emergency_number_comes_from_an_official_source():
    emergency = complaints.load_offices()["emergency"]
    assert emergency["number"] == "112"
    assert emergency["source_url"].startswith("https://ncc.gov.ng/")


def test_the_offices_include_the_kwara_offices_asked_for():
    ids = {o["id"] for o in complaints.load_offices()["offices"]}
    assert {"kwara_police", "kwara_chief_judge", "kwara_justice", "lac_kwara"} <= ids


# --- letters are drafts and never say they were sent ---------------------------

def test_a_letter_is_always_marked_as_a_draft_not_sent(no_key):
    data = client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc"}).json()
    assert data["sent"] is False
    assert data["letter"].startswith("DRAFT, NOT SENT")
    assert "Nothing has been filed or sent" in data["label"]


def test_a_letter_from_the_model_is_still_marked_as_a_draft(stub_gemini):
    stub_gemini(json.dumps({"letter": "Dear Sir, I was stopped at the market. Yours faithfully."}))
    data = client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "pcc"}).json()
    assert data["letter"].startswith("DRAFT, NOT SENT")
    assert data["sent"] is False


def test_the_letter_is_refused_for_an_office_not_in_the_list():
    assert client.post("/complaints/letter", json={"message": MESSAGE, "office_id": "nobody"}).status_code == 422


# --- small checks ------------------------------------------------------------

def test_an_unknown_language_is_refused():
    assert _chat(lang="fr").status_code == 422


def test_the_office_list_is_public_and_returns_the_emergency_number():
    data = client.get("/complaints/offices").json()
    assert data["emergency"]["number"] == "112"
    assert len(data["offices"]) >= 6
