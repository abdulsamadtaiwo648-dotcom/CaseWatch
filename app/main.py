"""FastAPI app and routes."""

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import ai, voice

app = FastAPI(title="CaseWatch")

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # a short clip; the YarnGPT limit is 64 MiB and 600 seconds


class ExtractRequest(BaseModel):
    story: str = Field(min_length=1, max_length=8000, description="The family's account, in English or Pidgin")
    names: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Names of people in the story. They are replaced with codes before anything is sent to the AI.",
    )


class ListenRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    target_language: Literal["yo", "ha", "ig", "pcm"]


@app.post("/cases/extract")
def extract_case(body: ExtractRequest) -> dict:
    """Turn a family's story into case fields: arrest date, place held, charge, remand and court dates."""
    try:
        return ai.extract_case_fields(body.story, body.names)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- voice (YarnGPT). The key never leaves the server. ---------------------

@app.get("/voice/status")
def voice_status() -> dict:
    """Tells the page whether to show the voice buttons. Returns no key and no key details."""
    return {"enabled": voice.voice_enabled()}


@app.post("/voice/tts")
def voice_tts(body: ListenRequest) -> dict:
    """Listen: mint a stream ticket for the text. The page plays stream_url."""
    if not voice.voice_enabled():
        raise HTTPException(status_code=503, detail="voice is not set up on this server")
    try:
        return voice.prepare_tts(body.text, body.target_language)
    except voice.VoiceError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@app.post("/voice/transcribe")
def voice_transcribe(file: UploadFile = File(...), names: list[str] = Form(default=[])) -> dict:
    """Record: transcribe the clip, then read the transcript into case fields (names removed first)."""
    if not voice.voice_enabled():
        raise HTTPException(status_code=503, detail="voice is not set up on this server")
    audio = file.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="recording is too large; keep it under 10 MB")
    if not audio:
        raise HTTPException(status_code=422, detail="the recording is empty")
    try:
        result = voice.transcribe(audio, file.filename or "recording.webm", file.content_type or "audio/webm")
    except voice.VoiceError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
    transcript = result["transcript"]
    try:
        extraction = ai.extract_case_fields(transcript, names[:20]) if transcript.strip() else None
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"transcript": transcript, "extraction": extraction, "credits_charged": result["credits_charged"]}


# The page itself. Mounted last so the API routes above take priority.
app.mount("/", StaticFiles(directory="static", html=True), name="static")
