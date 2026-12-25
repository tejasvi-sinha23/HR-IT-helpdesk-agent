"""FastAPI endpoints for text and voice helpdesk requests."""

import base64
import os
import traceback
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent import run_agent
from app.voice import synthesize, transcribe

app = FastAPI(title="HR IT Helpdesk Agent")
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "NEXUS_ALLOWED_ORIGINS",
        "http://localhost:8501,http://127.0.0.1:8501",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    employee_id: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest) -> dict:
    """Run text through the shared LangGraph agent and its guardrails."""
    try:
        return run_agent(request.message, request.employee_id)
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/voice")
async def voice(
    audio: UploadFile = File(...),
    employee_id: str | None = Form(default=None),
) -> dict:
    """Transcribe, run the same agent/guardrails as /chat, and return MP3 audio."""
    filename = Path(audio.filename or "audio.webm").name
    try:
        audio_bytes = await audio.read()
        transcript = transcribe(audio_bytes, filename)
        if not transcript:
            raise HTTPException(status_code=422, detail="No speech was detected in the audio")
        result = run_agent(transcript, employee_id)
        # run_agent returns only after output_guard has redacted the answer.
        redacted_answer = result["answer"]
        audio_mp3 = await synthesize(redacted_answer)
        return {
            "transcript": transcript,
            "answer": redacted_answer,
            "sources": result["sources"],
            "audio_base64": base64.b64encode(audio_mp3).decode("ascii"),
            "audio_content_type": "audio/mpeg",
            "blocked": result["blocked"],
            "block_reason": result["block_reason"],
        }
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        await audio.close()
