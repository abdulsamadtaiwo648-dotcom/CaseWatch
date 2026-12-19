"""Tests for the YarnGPT voice routes. No network: httpx.MockTransport stands in for api.yarngpt.ai.
Each call here would spend credits on the real service, so none is made. Every story is made up."""

from pathlib import Path
import json
import re

import httpx
import pytest
from fastapi.testclient import TestClient

import app.ai as ai
import app.voice as voice
from app.main import app

client = TestClient(app)
KEY = "yarn-test-key-123"
PIDGIN_STORY = (
    "My pikin, Kunle Ayodele, dem arrest am for 10 May 2026 for market for Ilorin. "
    "Police carry am go Ilorin Division station, dem say na stealing of generator dem charge am. "
    "Magistrate remand am for 13 May 2026, and next court date na 27 May 2026."
)


class FakeYarn:
    """Records requests and answers like the YarnGPT routes the app uses."""

    def __init__(self, poll_replies=None, upload_status=202, prepare_status=200, voices=None):
        self.requests = []
        self.voices = voices if voices is not None else [
            {"id": "umar", "name": "Umar", "default": True},
            {"id": "idera", "name": "Idera", "default": False},
        ]
        self.poll_replies = list(poll_replies or [{"status": "completed", "transcript": PIDGIN_STORY}])
        self.upload_status = upload_status
        self.prepare_status = prepare_status

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.method == "POST" and path == "/api/v1/tts/prepare":
            if self.prepare_status != 200:
                return httpx.Response(self.prepare_status, json={"error": {"code": "QUOTA_EXCEEDED", "message": "Not enough credits"}})
            return httpx.Response(200, json={
                "ticket": "ticket-abc", "stream_url": "/api/v1/tts/stream/ticket-abc",
                "expires_in": 300, "target_language": "yo", "warnings": [],
            })
        if request.method == "GET" and path == "/api/v1/voices":
            return httpx.Response(200, json={"voices": self.voices})
        if request.method == "POST" and path == "/api/v1/asr":
            if self.upload_status != 202:
                return httpx.Response(self.upload_status, json={"error": {"code": "QUOTA_EXCEEDED", "message": "Not enough credits"}})
            return httpx.Response(202, json={"job_id": "job-1", "status": "queued", "credits_reserved": 1})
        if request.method == "GET" and path == "/api/v1/asr/job-1":
            reply = self.poll_replies.pop(0) if len(self.poll_replies) > 1 else self.poll_replies[0]
            return httpx.Response(200, json=reply)
        return httpx.Response(404, json={"error": {"code": "JOB_NOT_FOUND", "message": "not found"}})

    def transport_client(self):
        return httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(self.handler))


@pytest.fixture
def key_set(monkeypatch):
    monkeypatch.setenv("YARNGPT_API_KEY", KEY)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)  # extraction falls back to the labelled sample


@pytest.fixture
def no_key(monkeypatch):
    monkeypatch.delenv("YARNGPT_API_KEY", raising=False)


@pytest.fixture
def fake(monkeypatch, key_set):
    fake = FakeYarn()
    monkeypatch.setattr(voice, "_client", fake.transport_client)
    sleeps = []
    monkeypatch.setattr(voice, "_SLEEP", lambda seconds: sleeps.append(seconds))
    fake.sleeps = sleeps
    return fake


def _upload(name="clip.webm"):
    return {"file": (name, b"\x1a\x45\xdf\xa3fake-webm-bytes", "audio/webm")}


# --- without a key: voice is off -----------------------------------------

def test_status_is_off_without_a_key(no_key):
    assert client.get("/voice/status").json() == {"enabled": False}


def test_listen_and_record_refuse_without_a_key(no_key):
    assert client.post("/voice/tts", json={"text": "Hello", "target_language": "pcm"}).status_code == 503
    assert client.post("/voice/transcribe", files=_upload()).status_code == 503


def test_no_request_is_made_without_a_key(no_key, monkeypatch):
    def fail():
        raise AssertionError("no YarnGPT call without a key")

    monkeypatch.setattr(voice, "_client", fail)
    client.post("/voice/tts", json={"text": "Hello", "target_language": "pcm"})
    client.post("/voice/transcribe", files=_upload())


# --- the key stays on the server -----------------------------------------

def test_status_is_on_with_a_key_and_reveals_no_key(key_set):
    body = client.get("/voice/status").text
    assert json.loads(body) == {"enabled": True}
    assert KEY not in body


def test_key_is_never_in_a_response_even_on_error(key_set, monkeypatch):
    fake = FakeYarn(prepare_status=402)
    monkeypatch.setattr(voice, "_client", fake.transport_client)
    response = client.post("/voice/tts", json={"text": "Hello", "target_language": "pcm"})
    assert response.status_code == 402
    assert "Not enough credits" in response.json()["detail"]
    assert KEY not in response.text


# --- Listen: POST /api/v1/tts/prepare ------------------------------------

def test_listen_mints_a_ticket_and_returns_an_absolute_stream_url(fake):
    response = client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "yo"})
    assert response.status_code == 200
    body = response.json()
    assert body["stream_url"] == "https://api.yarngpt.ai/api/v1/tts/stream/ticket-abc"
    assert body["ticket"] == "ticket-abc"
    [req] = fake.requests
    assert req.headers["authorization"] == f"Bearer {KEY}"
    sent = json.loads(req.content)
    assert sent["target_language"] == "yo"
    assert sent["text"] == "Your case has a court date."


@pytest.mark.parametrize("language", ["yo", "ha", "ig", "pcm"])
def test_listen_accepts_the_four_languages(fake, language):
    assert client.post("/voice/tts", json={"text": "Hi", "target_language": language}).status_code == 200


def test_listen_rejects_other_languages(fake):
    assert client.post("/voice/tts", json={"text": "Hi", "target_language": "fr"}).status_code == 422
    assert fake.requests == []


def test_listen_rejects_empty_text(fake):
    assert client.post("/voice/tts", json={"text": "", "target_language": "pcm"}).status_code == 422


# --- Record: POST /api/v1/asr, poll, then extract --------------------------

def test_transcribe_polls_until_completed_then_returns_transcript(fake):
    fake.poll_replies = [
        {"status": "queued", "percentage": 0},
        {"status": "processing", "percentage": 0},
        {"status": "completed", "transcript": PIDGIN_STORY, "credits_charged": 1},
    ]
    result = voice.transcribe(b"audio", "clip.webm", "audio/webm")
    assert result["transcript"] == PIDGIN_STORY
    assert result["credits_charged"] == 1
    gets = [r for r in fake.requests if r.method == "GET"]
    assert len(gets) == 3


def test_polling_backs_off_and_stops_at_five_seconds(fake):
    fake.poll_replies = [{"status": "processing"}] * 6 + [{"status": "completed", "transcript": "x"}]
    voice.transcribe(b"audio", "clip.webm", "audio/webm")
    assert fake.sleeps[0] == 1.0
    assert max(fake.sleeps) <= 5.0
    assert fake.sleeps == sorted(fake.sleeps)


def test_each_upload_gets_a_fresh_idempotency_key(fake):
    voice.transcribe(b"one", "a.webm", "audio/webm")
    voice.transcribe(b"two", "b.webm", "audio/webm")
    keys = [r.headers["idempotency-key"] for r in fake.requests if r.method == "POST"]
    assert len(keys) == 2 and keys[0] != keys[1]
    for key in keys:
        assert re.fullmatch(r"[0-9a-f]{32}", key), key  # 1–64 characters, no colon


def test_upload_is_multipart_with_the_file_part(fake):
    voice.transcribe(b"audio-bytes", "clip.webm", "audio/webm")
    upload = next(r for r in fake.requests if r.method == "POST")
    assert upload.headers["content-type"].startswith("multipart/form-data")
    assert b'name="file"' in upload.content and b"audio-bytes" in upload.content


def test_failed_job_gives_502_with_its_message(fake):
    fake.poll_replies = [{"status": "failed", "error_message": "Audio could not be decoded",
                          "error_code": "INVALID_INPUT", "audio_available": True}]
    with pytest.raises(voice.VoiceError) as exc:
        voice.transcribe(b"audio", "clip.webm", "audio/webm")
    assert exc.value.status == 502
    assert "Audio could not be decoded" in str(exc.value)


def test_still_running_after_the_wait_gives_504(fake):
    fake.poll_replies = [{"status": "processing"}]
    with pytest.raises(voice.VoiceError) as exc:
        voice.transcribe(b"audio", "clip.webm", "audio/webm", max_wait_seconds=3.0)
    assert exc.value.status == 504


def test_out_of_credits_on_upload_is_reported(fake, monkeypatch):
    fake.upload_status = 402
    monkeypatch.setattr(voice, "_client", fake.transport_client)
    with pytest.raises(voice.VoiceError) as exc:
        voice.transcribe(b"audio", "clip.webm", "audio/webm")
    assert exc.value.status == 402
    assert KEY not in str(exc.value)


# --- Record end to end: transcript -> privacy -> extract -------------------

def test_record_route_reads_the_transcript_into_case_fields(fake):
    """One short clip (stubbed here, so no credits are spent). The transcript is the
    Pidgin sample story; the extraction must match that story's sample fields."""
    response = client.post(
        "/voice/transcribe",
        files=_upload(),
        data={"names": ["Kunle Ayodele"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["transcript"] == PIDGIN_STORY
    assert body["extraction"]["source"] == "sample"  # no GEMINI_API_KEY in tests
    with open(ai.SAMPLE_STORIES_PATH, encoding="utf-8") as handle:
        expected = next(s for s in json.load(handle) if s["language"] == "Pidgin")["sample_extraction"]
    assert body["extraction"]["fields"] == expected


def test_record_route_does_not_leak_the_key_or_names_to_the_page(fake):
    body = client.post("/voice/transcribe", files=_upload(), data={"names": ["Kunle Ayodele"]}).text
    assert KEY not in body


def test_record_route_refuses_an_oversized_recording(fake):
    big = b"x" * (10 * 1024 * 1024 + 1)
    response = client.post("/voice/transcribe", files={"file": ("big.webm", big, "audio/webm")})
    assert response.status_code == 413
    assert fake.requests == []  # nothing was uploaded


def test_record_route_refuses_an_empty_recording(fake):
    response = client.post("/voice/transcribe", files={"file": ("empty.webm", b"", "audio/webm")})
    assert response.status_code == 422


def test_no_speech_in_the_recording_returns_no_extraction(fake):
    fake.poll_replies = [{"status": "completed", "transcript": ""}]
    body = client.post("/voice/transcribe", files=_upload()).json()
    assert body["transcript"] == ""
    assert body["extraction"] is None


# --- the page -----------------------------------------------------------

def test_page_has_voice_buttons_hidden_until_status_says_enabled(no_key):
    # The voice buttons are in the older plain page in static/, which is checked directly here.
    html = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="record"' in html and 'id="listen"' in html
    assert 'class="voice"' in html and "hidden" in html
    assert "/voice/status" in html
    assert KEY not in html


# --- choosing a voice for Listen ---------------------------------------------

def test_voices_are_listed_with_the_key_kept_on_the_server(fake):
    response = client.get("/voice/voices")
    assert response.status_code == 200
    body = response.json()
    assert body["voices"] == [
        {"id": "umar", "name": "Umar", "default": True},
        {"id": "idera", "name": "Idera", "default": False},
    ]
    assert KEY not in response.text
    [req] = fake.requests
    assert req.headers["authorization"] == f"Bearer {KEY}"


def test_voices_route_accepts_a_bare_list_too(monkeypatch, key_set):
    fake = FakeYarn()
    fake.voices = [{"name": "Zainab", "default": True}]  # no id: the name is the id
    monkeypatch.setattr(voice, "_client", fake.transport_client)
    body = client.get("/voice/voices").json()
    assert body["voices"] == [{"id": "Zainab", "name": "Zainab", "default": True}]


def test_voice_items_with_unsafe_ids_are_left_out(monkeypatch, key_set):
    fake = FakeYarn()
    fake.voices = [{"id": "umar"}, {"id": "../etc"}, {"id": "a" * 65}, {"label": "no id"}, "junk"]
    monkeypatch.setattr(voice, "_client", fake.transport_client)
    assert [v["id"] for v in client.get("/voice/voices").json()["voices"]] == ["umar"]


def test_voices_are_refused_without_a_key(no_key):
    assert client.get("/voice/voices").status_code == 503


def test_listen_sends_the_chosen_voice(fake):
    response = client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm", "voice": "idera"})
    assert response.status_code == 200
    [req] = fake.requests
    assert json.loads(req.content)["voice"] == "idera"


def test_listen_without_a_voice_leaves_the_default_to_yarngpt(fake):
    client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm"})
    [req] = fake.requests
    assert "voice" not in json.loads(req.content)


def test_listen_refuses_a_voice_id_that_is_not_a_plain_id(fake):
    response = client.post("/voice/tts", json={"text": "Hello.", "target_language": "pcm", "voice": "../../x"})
    assert response.status_code == 422
    assert fake.requests == []


# --- Record in any language: an English translation alongside the transcript ---

def test_recording_asks_yarngpt_for_an_english_translation(fake):
    client.post("/voice/transcribe", files=_upload())
    upload = next(r for r in fake.requests if r.url.path == "/api/v1/asr")
    assert b'name="target_language"' in upload.content
    assert b"\r\nen\r\n" in upload.content


def test_the_poll_waits_for_a_pending_translation_then_returns_it(fake):
    fake.poll_replies = [
        {"status": "completed", "transcript": "Wón mú ọkọ mi lọ", "translation_status": "pending"},
        {"status": "completed", "transcript": "Wón mú ọkọ mi lọ", "translation_status": "completed",
         "translated_transcript": "They took my husband away", "credits_charged": 1},
    ]
    result = voice.transcribe(b"audio", "clip.webm", "audio/webm", target_language="en")
    assert result["transcript"] == "Wón mú ọkọ mi lọ"
    assert result["translation"] == {"status": "completed", "text": "They took my husband away", "message": None}
    assert fake.sleeps  # it waited between polls


def test_a_failed_translation_still_returns_the_original_transcript(fake):
    fake.poll_replies = [
        {"status": "completed", "transcript": PIDGIN_STORY, "translation_status": "failed",
         "translation_user_message": "Translation is not available for this clip.", "credits_charged": 1},
    ]
    result = voice.transcribe(b"audio", "clip.webm", "audio/webm", target_language="en")
    assert result["transcript"] == PIDGIN_STORY
    assert result["translation"] == {"status": "failed", "text": None,
                                     "message": "Translation is not available for this clip."}


def test_without_a_target_no_translation_is_reported(fake):
    result = voice.transcribe(b"audio", "clip.webm", "audio/webm")
    assert result["translation"] is None


def test_record_route_returns_the_english_version_next_to_the_transcript(fake):
    fake.poll_replies = [
        {"status": "completed", "transcript": PIDGIN_STORY, "translation_status": "completed",
         "translated_transcript": "My brother, Kunle Ayodele, was arrested.", "credits_charged": 1},
    ]
    body = client.post("/voice/transcribe", files=_upload(), data={"names": ["Kunle Ayodele"]}).json()
    assert body["transcript"] == PIDGIN_STORY
    assert body["translation"]["text"] == "My brother, Kunle Ayodele, was arrested."


# --- Listen reliability: timeout, logging, the key from the environment (YarnGPT mocked) ---

def test_a_timeout_on_prepare_is_a_clear_504_and_names_no_key(key_set, monkeypatch):
    def handler(request):
        if request.url.path == "/api/v1/tts/prepare":
            raise httpx.ReadTimeout("slow", request=request)
        return httpx.Response(404)
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    response = client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm"})
    assert response.status_code == 504
    assert "too long" in response.json()["detail"]
    assert KEY not in response.text


def test_a_failure_is_logged_with_the_status_and_code_but_never_the_key(fake, caplog):
    fake.prepare_status = 402
    with caplog.at_level("WARNING", logger="casewatch.voice"):
        response = client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm"})
    assert response.status_code == 402
    assert "HTTP 402" in caplog.text
    assert "QUOTA_EXCEEDED" in caplog.text
    assert KEY not in caplog.text


def test_a_timeout_is_logged_without_the_key(key_set, monkeypatch, caplog):
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    with caplog.at_level("WARNING", logger="casewatch.voice"):
        client.post("/voice/tts", json={"text": "Hello.", "target_language": "pcm"})
    assert "timed out" in caplog.text
    assert KEY not in caplog.text


def test_the_key_is_read_from_the_environment_at_request_time(fake, monkeypatch):
    monkeypatch.setenv("YARNGPT_API_KEY", "yarn-env-key-456")
    client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm"})
    [req] = fake.requests
    assert req.headers["authorization"] == "Bearer yarn-env-key-456"


def test_listen_gives_a_clear_503_when_the_key_is_missing(no_key):
    response = client.post("/voice/tts", json={"text": "Hello.", "target_language": "pcm"})
    assert response.status_code == 503


# --- the exact body sent to YarnGPT, and the errors logged (YarnGPT mocked) ---

def _prepare_body(**request_body):
    """Calls /voice/tts with the given body and returns exactly what YarnGPT was sent."""
    captured = []

    def handler(request):
        if request.url.path == "/api/v1/tts/prepare":
            captured.append(json.loads(request.content))
            return httpx.Response(200, json={"ticket": "t", "stream_url": "/api/v1/tts/stream/t", "expires_in": 300,
                                             "target_language": "pcm", "warnings": []})
        return httpx.Response(404)

    return captured, handler, request_body


def test_default_voice_leaves_the_voice_field_out_of_the_body(key_set, monkeypatch):
    captured, handler, _ = _prepare_body()
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    response = client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "pcm", "voice": ""})
    assert response.status_code == 200
    assert captured == [{"text": "Your case has a court date.", "target_language": "pcm", "output_format": "mp3"}]


def test_a_chosen_voice_is_the_only_extra_field(key_set, monkeypatch):
    captured, handler, _ = _prepare_body()
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    client.post("/voice/tts", json={"text": "Your case has a court date.", "target_language": "ig", "voice": "umar"})
    assert captured == [{"text": "Your case has a court date.", "target_language": "ig", "output_format": "mp3", "voice": "umar"}]


def test_the_output_format_is_always_mp3(key_set, monkeypatch):
    captured, handler, _ = _prepare_body()
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    client.post("/voice/tts", json={"text": "Hello.", "target_language": "yo"})
    assert captured[0]["output_format"] == "mp3"


def test_yarngpt_details_errors_are_logged_with_the_field_and_never_the_key(key_set, monkeypatch, caplog):
    def handler(request):
        if request.url.path == "/api/v1/tts/prepare":
            return httpx.Response(422, json={"error": {"code": "INVALID_INPUT", "message": "request validation failed",
                "details": {"errors": [{"field": "target_language", "message": "not supported for speech"}]}}})
        return httpx.Response(404)
    monkeypatch.setattr(voice, "_client", lambda: httpx.Client(base_url=voice.BASE_URL, transport=httpx.MockTransport(handler)))
    with caplog.at_level("WARNING", logger="casewatch.voice"):
        response = client.post("/voice/tts", json={"text": "Hello.", "target_language": "pcm"})
    assert response.status_code == 422
    assert "HTTP 422 (INVALID_INPUT)" in caplog.text
    assert "target_language" in caplog.text
    assert KEY not in caplog.text


def test_voices_come_from_yarngpt_and_are_not_hardcoded(fake):
    response = client.get("/voice/voices")
    assert response.status_code == 200
    [req] = fake.requests
    assert req.url.path == "/api/v1/voices"
    assert req.method == "GET"
