"""Local CPU speech recognition and free Edge TTS synthesis."""

import asyncio
import os
import tempfile
from pathlib import Path

from edge_tts import Communicate
from faster_whisper import WhisperModel

_WHISPER_MODEL: WhisperModel | None = None


def _whisper_model() -> WhisperModel:
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")
    return _WHISPER_MODEL


def transcribe(audio_bytes: bytes, filename: str = "audio.webm") -> str:
    """Transcribe uploaded audio locally with faster-whisper."""
    if not audio_bytes:
        raise ValueError("Uploaded audio is empty")
    suffix = Path(filename).suffix or ".audio"
    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="helpdesk-audio-", suffix=suffix, delete=False) as temp_file:
            temp_file.write(audio_bytes)
            temp_path = temp_file.name
        segments, _info = _whisper_model().transcribe(temp_path)
        return " ".join(segment.text.strip() for segment in segments).strip()
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


async def synthesize(text: str, voice: str = "en-US-AriaNeural") -> bytes:
    """Synthesize MP3 audio asynchronously using Edge TTS."""
    if not text.strip():
        raise ValueError("Text to synthesize is empty")
    with tempfile.NamedTemporaryFile(prefix="helpdesk-tts-", suffix=".mp3", delete=False) as temp_file:
        temp_path = temp_file.name
    try:
        communicate = Communicate(text=text, voice=voice)
        await communicate.save(temp_path)
        return Path(temp_path).read_bytes()
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
