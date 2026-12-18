"""FastAPI app and routes."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import ai

app = FastAPI(title="CaseWatch")


class ExtractRequest(BaseModel):
    story: str = Field(min_length=1, max_length=8000, description="The family's account, in English or Pidgin")
    names: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Names of people in the story. They are replaced with codes before anything is sent to the AI.",
    )


@app.post("/cases/extract")
def extract_case(body: ExtractRequest) -> dict:
    """Turn a family's story into case fields: arrest date, place held, charge, remand and court dates."""
    try:
        return ai.extract_case_fields(body.story, body.names)
    except ai.AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
