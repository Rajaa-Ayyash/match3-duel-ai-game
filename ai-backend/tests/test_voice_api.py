import io
import wave

from unittest.mock import AsyncMock

import pytest

from fastapi.testclient import TestClient

from main import app
from services.speech_to_text_service import speech_to_text_service
from services.text_to_speech_service import text_to_speech_service


client = TestClient(app)

BASE_URL = "/api/v1/voice"


def create_wav():

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as audio:

        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 16000)

    return buffer.getvalue()


@pytest.fixture(autouse=True)
def enable_voice(monkeypatch):

    monkeypatch.setenv("VOICE_ENABLED", "true")
    monkeypatch.setenv("VOICE_MAX_AUDIO_BYTES", "6291456")
    monkeypatch.setenv("VOICE_MAX_AUDIO_SECONDS", "30")
    monkeypatch.setenv("VOICE_MAX_TEXT_LENGTH", "4000")


@pytest.mark.parametrize(
    "language,text",
    [
        ("en", "How much damage do three fire tiles deal?"),
        ("ar", "كم ضرر تسبب ثلاث بلاطات نار؟")
    ]
)
def test_transcription_success(monkeypatch, language, text):

    mock = AsyncMock(return_value=text)

    monkeypatch.setattr(
        speech_to_text_service,
        "transcribe_async",
        mock
    )

    audio = create_wav()

    response = client.post(
        f"{BASE_URL}/transcribe?language={language}",
        content=audio,
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 200

    assert response.json() == {
        "text": text,
        "language": language
    }

    mock.assert_awaited_once_with(audio, language)


@pytest.mark.parametrize(
    "text,language",
    [
        ("Three fire tiles deal nine damage.", "en"),
        ("ثلاث بلاطات نار تسبب تسع نقاط ضرر.", "ar"),
        ("What is a special attack?", "auto")
    ]
)
def test_synthesis_success(monkeypatch, text, language):

    audio = create_wav()

    mock = AsyncMock(return_value=audio)

    monkeypatch.setattr(
        text_to_speech_service,
        "synthesize_async",
        mock
    )

    response = client.post(
        f"{BASE_URL}/synthesize",
        json={
            "text": text,
            "language": language
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == audio
    assert response.headers["cache-control"] == "no-store"

    mock.assert_awaited_once_with(text, language)


def test_empty_audio():

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=b"",
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 422


def test_invalid_audio_format():

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=b"invalid audio",
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 422


def test_unsupported_content_type():

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=b"invalid audio",
        headers={"Content-Type": "text/plain"}
    )

    assert response.status_code == 415


def test_audio_size_limit(monkeypatch):

    monkeypatch.setenv("VOICE_MAX_AUDIO_BYTES", "100")

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=b"x" * 101,
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 413


def test_audio_duration_limit(monkeypatch):

    monkeypatch.setenv("VOICE_MAX_AUDIO_SECONDS", "0")

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=create_wav(),
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 422


def test_unsupported_transcription_language():

    response = client.post(
        f"{BASE_URL}/transcribe?language=fr",
        content=create_wav(),
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"text": ""},
        {"text": "   "},
        {"text": "x" * 4001},
        {"text": "Hello", "language": "fr"},
        {"text": "Hello", "unexpected": True},
        {}
    ]
)
def test_invalid_synthesis_request(payload):

    response = client.post(
        f"{BASE_URL}/synthesize",
        json=payload
    )

    assert response.status_code == 422


def test_configured_text_limit(monkeypatch):

    monkeypatch.setenv("VOICE_MAX_TEXT_LENGTH", "5")

    response = client.post(
        f"{BASE_URL}/synthesize",
        json={"text": "Too long"}
    )

    assert response.status_code == 422


def test_voice_disabled_transcription(monkeypatch):

    monkeypatch.setenv("VOICE_ENABLED", "false")

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=create_wav(),
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 503


def test_voice_disabled_synthesis(monkeypatch):

    monkeypatch.setenv("VOICE_ENABLED", "false")

    response = client.post(
        f"{BASE_URL}/synthesize",
        json={"text": "Hello"}
    )

    assert response.status_code == 503


def test_transcription_engine_failure(monkeypatch):

    monkeypatch.setattr(
        speech_to_text_service,
        "transcribe_async",
        AsyncMock(side_effect=RuntimeError("Engine failure"))
    )

    response = client.post(
        f"{BASE_URL}/transcribe",
        content=create_wav(),
        headers={"Content-Type": "audio/wav"}
    )

    assert response.status_code == 503


def test_synthesis_engine_failure(monkeypatch):

    monkeypatch.setattr(
        text_to_speech_service,
        "synthesize_async",
        AsyncMock(side_effect=RuntimeError("Engine failure"))
    )

    response = client.post(
        f"{BASE_URL}/synthesize",
        json={"text": "Hello"}
    )

    assert response.status_code == 503


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Hello player", "en"),
        ("مرحبا باللاعب", "ar"),
        ("ضرر Fire يساوي 9", "ar")
    ]
)
def test_language_detection(text, expected):

    assert text_to_speech_service.detect_language(text) == expected