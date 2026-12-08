"""
VoxMind | AI Integration API
Built by Sundas Waqas

Architecture:
Client -> HTTP request -> FastAPI -> Groq (chat + Whisper) -> JSON response

Run locally:
    uvicorn app:app --reload

Run on a server (for example Render):
    uvicorn app:app --host 0.0.0.0 --port $PORT

Open interactive API documentation:
    http://127.0.0.1:8000/docs

Endpoints:
GET  /health  - Check the server
POST /chat    - Send a text question to the AI
POST /voice   - Upload audio, transcribe it with Groq Whisper, get an AI reply
"""

import json
import os
from time import perf_counter

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field


# STEP 1: Load settings from .env (locally) or from environment variables
# (on the hosting platform). Never put the API key in code or on GitHub.
load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "whisper-large-v3")
MAX_AUDIO_BYTES = 12 * 1024 * 1024


# STEP 2: Create the FastAPI application.
app = FastAPI(
    title="VoxMind | AI Assistant API",
    description=(
        "Send text or audio to FastAPI; the server uses Groq for answers "
        "and Groq Whisper for speech recognition."
    ),
    version="2.0.0",
)


# STEP 3: Define the JSON structure expected by POST /chat.
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    history: list[dict[str, str]] = Field(default_factory=list)


# STEP 4: One helper that creates the Groq client.
# Both chat and speech recognition use it.
def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is missing. Add it to the server settings.",
        )

    # Import only when needed, so /health and /docs load even if the
    # Groq package has not been initialized yet.
    from groq import Groq

    return Groq(api_key=api_key)


# STEP 5: Keep the chat call in one reusable function.
# Both /chat and /voice use this same function.
def generate_reply(
    message: str,
    history: list[dict[str, str]] | None = None,
) -> dict:
    client = get_groq_client()

    messages = [
        {
            "role": "system",
            "content": (
                "You are VoxMind, a helpful AI voice assistant built by "
                "Sundas Waqas. "
                "Give accurate, clear and practical answers. "
                "Use simple language and keep answers focused. "
                "Reply in the language used by the user; you may use "
                "English, Urdu script or Roman Urdu. Do not claim to browse "
                "the web or access private files unless that capability "
                "is provided."
            ),
        }
    ]

    # Keep only the last six valid turns to limit prompt size.
    for turn in (history or [])[-6:]:
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({"role": role, "content": content[:1500]})

    messages.append({"role": "user", "content": message})

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.3,
            max_completion_tokens=500,
        )
    except Exception as exc:
        # Keep provider details and secrets out of the response sent to clients.
        raise HTTPException(
            status_code=502,
            detail="The AI provider request failed. Check the server logs and model settings.",
        ) from exc

    answer = response.choices[0].message.content or "I could not generate an answer."
    usage = getattr(response, "usage", None)

    return {
        "reply": answer,
        "model": GROQ_MODEL,
        "input_tokens": getattr(usage, "prompt_tokens", None),
        "output_tokens": getattr(usage, "completion_tokens", None),
    }


# STEP 6: Convert an uploaded audio file into text using Groq Whisper.
# The audio is sent to Groq, so no model runs on this server.
def speech_to_text(
    audio_bytes: bytes,
    suffix: str,
    language: str,
) -> tuple[str, str]:
    client = get_groq_client()

    options = {
        "file": (f"recording{suffix}", audio_bytes),
        "model": WHISPER_MODEL,
        "response_format": "verbose_json",
        "temperature": 0.0,
    }
    # With "auto" we leave the language out so Whisper detects it.
    if language != "auto":
        options["language"] = language

    transcription = client.audio.transcriptions.create(**options)

    transcript = (getattr(transcription, "text", "") or "").strip()
    detected = getattr(transcription, "language", None) or language

    return transcript, detected


# STEP 7: GET /health - check whether the API is running.
@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "VoxMind | AI Assistant",
        "llm_configured": bool(os.getenv("GROQ_API_KEY")),
        "llm_model": GROQ_MODEL,
        "speech_model": f"{WHISPER_MODEL} (Groq Whisper)",
    }


# STEP 8: POST /chat - accept a text question and return an AI answer.
@app.post("/chat")
def chat(request: ChatRequest):
    start = perf_counter()
    result = generate_reply(request.message, request.history)
    result["elapsed_seconds"] = round(perf_counter() - start, 2)
    return result


# STEP 9: POST /voice - accept WAV/MP3 audio, transcribe, then ask the same AI.
@app.post("/voice")
def voice(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    history_json: str = Form("[]"),
):
    start = perf_counter()

    if language not in ("auto", "en", "ur"):
        raise HTTPException(
            status_code=422,
            detail="language must be auto, en, or ur",
        )

    supported_types = {
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/mpeg",
        "audio/mp3",
    }
    if file.content_type not in supported_types:
        raise HTTPException(
            status_code=415,
            detail="Please send a WAV or MP3 audio file.",
        )

    audio_bytes = file.file.read(MAX_AUDIO_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="The audio recording is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Audio is too large. Keep it below 12 MB.",
        )

    try:
        history = json.loads(history_json)
        if not isinstance(history, list) or not all(
            isinstance(item, dict) for item in history
        ):
            raise ValueError("history_json must be a list of objects")
    except (json.JSONDecodeError, ValueError):
        raise HTTPException(
            status_code=422,
            detail='history_json must be a JSON list, for example: [{"role":"user","content":"Hello"}].',
        )

    suffix = (
        ".mp3"
        if file.content_type in ("audio/mpeg", "audio/mp3")
        else ".wav"
    )

    try:
        transcript, detected_language = speech_to_text(
            audio_bytes,
            suffix,
            language,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Speech recognition failed. Check the server logs.",
        ) from exc

    if not transcript:
        raise HTTPException(
            status_code=422,
            detail="No speech was detected. Please try a clearer recording.",
        )

    result = generate_reply(transcript[:1500], history)
    result.update(
        {
            "transcript": transcript,
            "detected_language": detected_language,
            "speech_model": WHISPER_MODEL,
            "elapsed_seconds": round(perf_counter() - start, 2),
        }
    )
    return result
