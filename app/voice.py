"""YarnGPT voice: text-to-speech (Listen) and speech-to-text (Record).

The API key stays on the server. It is read from YARNGPT_API_KEY (.env) and is
never returned to the page. Docs: https://yarngpt.ai/api-docs

Every YarnGPT call spends real credits. Tests use a fake transport and never reach the network.
"""

from __future__ import annotations

import logging
import os
import re
import time
import uuid
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("casewatch.voice")
# Listen asks YarnGPT for a ticket; a slow answer past this many seconds is reported as a timeout.
PREPARE_TIMEOUT_SECONDS = 12.0

BASE_URL = "https://api.yarngpt.ai"
TTS_LANGUAGES = ("yo", "ha", "ig", "pcm")
_SLEEP = time.sleep  # module-level so tests can replace it
POLL_START_SECONDS = 1.0
POLL_MAX_SECONDS = 5.0


class VoiceError(RuntimeError):
    """A YarnGPT call failed. `status` is the HTTP status the page should see."""

    def __init__(self, message: str, status: int = 502, code: Optional[str] = None):
        super().__init__(message)
        self.status = status
        self.code = code  # YarnGPT's error code, for the log; never the key


def api_key() -> Optional[str]:
    key = os.getenv("YARNGPT_API_KEY", "").strip()
    return key or None


def voice_enabled() -> bool:
    """True only when a key is set. The page hides the voice buttons when this is False."""
    return api_key() is not None


def _require_key() -> str:
    key = api_key()
    if key is None:
        raise VoiceError("voice is not set up on this server (YARNGPT_API_KEY is not set)", status=503)
    return key


def _client() -> httpx.Client:
    return httpx.Client(base_url=BASE_URL, timeout=30.0)


def _error_from(response: httpx.Response) -> VoiceError:
    """Turn a non-success reply into a readable error. Never includes the key."""
    code, message = None, None
    try:
        body = response.json()
        err = body.get("error", body) if isinstance(body, dict) else {}
        if isinstance(err, dict):
            code = err.get("code")
            message = err.get("message")
    except ValueError:
        pass
    text = message or f"YarnGPT returned HTTP {response.status_code}"
    if code:
        text = f"{text} ({code})"
    status = response.status_code if response.status_code in (401, 402, 403, 404, 409, 422, 429) else 502
    return VoiceError(text, status=status, code=code)


VOICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


# YarnGPT's voice list, kept for a while so each Listen click does not fetch it again.
VOICE_CACHE_SECONDS = 3600
_VOICE_CACHE: dict = {"voices": None, "at": 0.0}


def list_voices(client: Optional[httpx.Client] = None) -> list[dict]:
    """The voices YarnGPT offers, as {id, name, default}. The key is used here and never returned.

    YarnGPT's list is not in its public docs, so this accepts a list or an object with a
    `voices` list, and an item with `id` or `name`. Items without either are left out.
    The list is cached for VOICE_CACHE_SECONDS."""
    if _VOICE_CACHE["voices"] is not None and time.monotonic() - _VOICE_CACHE["at"] < VOICE_CACHE_SECONDS:
        return list(_VOICE_CACHE["voices"])
    key = _require_key()
    owns = client is None
    client = client or _client()
    try:
        try:
            response = client.get("/api/v1/voices", headers={"Authorization": f"Bearer {key}"}, timeout=PREPARE_TIMEOUT_SECONDS)
        except httpx.TimeoutException as exc:
            logger.warning("YarnGPT /api/v1/voices timed out after %.0f seconds", PREPARE_TIMEOUT_SECONDS)
            raise VoiceError("Voice took too long to answer. Try again in a moment.", status=504) from exc
        if response.status_code != 200:
            raise _error_from(response)
        body = response.json()
    finally:
        if owns:
            client.close()
    items = body.get("voices", []) if isinstance(body, dict) else body
    voices = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        voice_id = item.get("id") or item.get("name")
        if not isinstance(voice_id, str) or not VOICE_ID_PATTERN.match(voice_id):
            continue
        voices.append({"id": voice_id, "name": item.get("name") or voice_id, "default": bool(item.get("default"))})
    if voices:
        _VOICE_CACHE.update(voices=list(voices), at=time.monotonic())
    return voices


def default_voice(voices: list[dict]) -> str:
    """The voice to use when the family chooses Default voice: the one marked default, else the first."""
    if not voices:
        raise VoiceError("no voices are available from YarnGPT right now", status=503)
    marked = next((v for v in voices if v.get("default")), None)
    return (marked or voices[0])["id"]


def prepare_tts(text: str, target_language: str, voice_id: Optional[str] = None,
                client: Optional[httpx.Client] = None) -> dict:
    """Mint a streaming ticket for Listen. The page plays `stream_url` in an audio element.
    With no `voice_id`, YarnGPT's default voice is used. The key is never logged."""
    key = _require_key()
    if target_language not in TTS_LANGUAGES:
        raise VoiceError(f"target_language must be one of {', '.join(TTS_LANGUAGES)}", status=422)
    if voice_id and not VOICE_ID_PATTERN.match(voice_id):
        raise VoiceError("voice must be a voice id from the list of voices", status=422)
    if not voice_id:
        # YarnGPT requires a voice on every request, even though its docs say it is optional.
        voice_id = default_voice(list_voices())
    payload = {"text": text, "target_language": target_language, "output_format": "mp3", "voice": voice_id}
    owns = client is None
    client = client or _client()
    try:
        try:
            response = client.post(
                "/api/v1/tts/prepare",
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
                timeout=PREPARE_TIMEOUT_SECONDS,
            )
        except httpx.TimeoutException as exc:
            logger.warning("YarnGPT /tts/prepare timed out after %.0f seconds", PREPARE_TIMEOUT_SECONDS)
            raise VoiceError("Voice took too long to answer. Try again in a moment.", status=504) from exc
        if response.status_code not in (200, 201, 202):
            error = _error_from(response)
            logger.warning("YarnGPT /tts/prepare returned HTTP %s (%s)", response.status_code, error.code)
            raise error
        body = response.json()
    finally:
        if owns:
            client.close()
    return {
        "ticket": body.get("ticket"),
        "stream_url": BASE_URL + body["stream_url"],
        "expires_in": body.get("expires_in"),
        "target_language": body.get("target_language"),
        "warnings": body.get("warnings", []),
    }


def transcribe(
    audio: bytes,
    filename: str,
    content_type: str,
    target_language: Optional[str] = None,
    client: Optional[httpx.Client] = None,
    max_wait_seconds: float = 120.0,
) -> dict:
    """Upload a recording, poll until the transcript is ready, and return it.

    YarnGPT cannot be told which language is spoken. `target_language` only asks for a
    translation of the transcript, so a family can speak any language and still get an
    English version to check. If the translation fails, the original transcript is still returned.

    Each upload gets a fresh Idempotency-Key, so a second recording is never
    mistaken for a replay of the first.
    """
    key = _require_key()
    auth = {"Authorization": f"Bearer {key}"}
    owns = client is None
    client = client or _client()
    try:
        idempotency_key = uuid.uuid4().hex  # 32 characters, no colon
        response = client.post(
            "/api/v1/asr",
            headers={**auth, "Idempotency-Key": idempotency_key},
            files={"file": (filename, audio, content_type)},
            data={"target_language": target_language} if target_language else {},
        )
        if response.status_code != 202:
            raise _error_from(response)
        job_id = response.json()["job_id"]

        waited, delay = 0.0, POLL_START_SECONDS
        while True:
            response = client.get(f"/api/v1/asr/{job_id}", headers=auth)
            if response.status_code != 200:
                raise _error_from(response)
            body = response.json()
            # A translation runs after transcription; wait for it when one was asked for.
            translation_pending = bool(target_language) and body.get("translation_status") == "pending"
            if body.get("status") == "completed" and not (translation_pending and waited < max_wait_seconds):
                translation_status = body.get("translation_status") if target_language else None
                return {
                    "job_id": job_id,
                    "transcript": body.get("transcript") or "",
                    "translation": {
                        "status": translation_status,
                        "text": body.get("translated_transcript") if translation_status == "completed" else None,
                        "message": body.get("translation_user_message"),
                    } if target_language else None,
                    "credits_charged": body.get("credits_charged"),
                }
            if body.get("status") == "failed":
                raise VoiceError(body.get("error_message") or "transcription failed", status=502)
            if waited >= max_wait_seconds:
                raise VoiceError("transcription is still running; please try again in a moment", status=504)
            (_SLEEP)(delay)
            waited += delay
            delay = min(delay * 1.5, POLL_MAX_SECONDS)
    finally:
        if owns:
            client.close()
