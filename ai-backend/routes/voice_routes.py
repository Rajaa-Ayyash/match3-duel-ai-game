import asyncio
import logging
import os

from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response

from models.voice_models import (
    SynthesisRequest,
    TranscriptionResponse
)

from services.speech_to_text_service import (
    speech_to_text_service
)

from services.text_to_speech_service import (
    text_to_speech_service
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/voice",
    tags=["Voice Assistant"]
)


voice_lock = asyncio.Lock()


def ensure_voice_enabled():

    if os.getenv("VOICE_ENABLED", "false").lower() != "true":

        raise HTTPException(
            status_code=503,
            detail="Voice features are disabled."
        )


@router.post(
    "/transcribe",
    response_model=TranscriptionResponse,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "audio/wav": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            }
        }
    }
)
async def transcribe(
    request: Request,
    language: Literal["en", "ar"] = "en"
) -> TranscriptionResponse:

    ensure_voice_enabled()

    content_type = (
        request.headers.get("content-type", "")
        .split(";")[0]
        .strip()
        .lower()
    )

    if content_type not in (
        "audio/wav",
        "audio/x-wav",
        "application/octet-stream"
    ):

        raise HTTPException(
            status_code=415,
            detail="Expected WAV audio."
        )

    max_bytes = int(
        os.getenv("VOICE_MAX_AUDIO_BYTES", "6291456")
    )

    audio = bytearray()

    async for chunk in request.stream():

        if len(audio) + len(chunk) > max_bytes:

            raise HTTPException(
                status_code=413,
                detail="Audio file exceeds the size limit."
            )

        audio.extend(chunk)

    if not audio:

        raise HTTPException(
            status_code=422,
            detail="Audio cannot be empty."
        )

    if voice_lock.locked():

        raise HTTPException(
            status_code=429,
            detail="Voice assistant is busy. Try again."
        )

    try:

        async with voice_lock:

            text = await speech_to_text_service.transcribe_async(
                bytes(audio),
                language
            )

        return TranscriptionResponse(
            text=text,
            language=language
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except RuntimeError as error:

        logger.exception("Speech recognition failed.")

        raise HTTPException(
            status_code=503,
            detail="Speech recognition is temporarily unavailable."
        ) from error


@router.post(
    "/synthesize",
    response_class=Response,
    responses={
        200: {
            "content": {
                "audio/wav": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            },
            "description": "Generated WAV audio."
        }
    }
)
async def synthesize(
    request: SynthesisRequest
) -> Response:

    ensure_voice_enabled()

    if voice_lock.locked():

        raise HTTPException(
            status_code=429,
            detail="Voice assistant is busy. Try again."
        )

    try:

        async with voice_lock:

            audio = await text_to_speech_service.synthesize_async(
                request.text,
                request.language
            )

        return Response(
            content=audio,
            media_type="audio/wav",
            headers={
                "Cache-Control": "no-store"
            }
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except RuntimeError as error:

        logger.exception("Speech synthesis failed.")

        raise HTTPException(
            status_code=503,
            detail="Speech synthesis is temporarily unavailable."
        ) from error