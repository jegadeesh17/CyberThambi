"""Speech seam protocols, Sarvam adapters, and keyless disabled adapter (ADR-0002)."""

import base64
import binascii
from typing import Annotated, Protocol

import httpx
from fastapi import Depends, Request

from app.config import Settings, get_settings

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
TAMIL_LANGUAGE_CODE = "ta-IN"


class Transcriber(Protocol):
    """Speech-to-text boundary."""

    async def transcribe(self, audio: bytes, mime: str) -> str: ...


class Synthesizer(Protocol):
    """Text-to-speech boundary returning audio bytes (WAV expected)."""

    async def synthesize(self, text_ta: str) -> bytes: ...


class SpeechError(Exception):
    """Raised when a speech provider fails or returns an invalid response."""


class SpeechDisabled(SpeechError):
    """Raised when speech is called without a configured API key."""


class SarvamTranscriber:
    """Sarvam speech-to-text REST adapter sending audio bytes from memory."""

    def __init__(self, api_key: str, model: str, client: httpx.AsyncClient) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client

    async def transcribe(self, audio: bytes, mime: str) -> str:
        content_type = mime.strip() or "audio/webm"
        try:
            response = await self._client.post(
                SARVAM_STT_URL,
                headers={"api-subscription-key": self._api_key},
                files={"file": ("audio.webm", audio, content_type)},
                data={"model": self._model, "language_code": TAMIL_LANGUAGE_CODE},
                timeout=8.0,
            )
        except httpx.HTTPError as exc:
            raise SpeechError("stt_transport_error") from exc

        if not (200 <= response.status_code < 300):
            raise SpeechError(f"stt_http_{response.status_code}")

        try:
            payload = response.json()
        except ValueError as exc:
            raise SpeechError("stt_invalid_json") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("transcript"), str):
            raise SpeechError("stt_missing_transcript")

        return payload["transcript"]


class SarvamSynthesizer:
    """Sarvam text-to-speech REST adapter returning decoded WAV bytes."""

    def __init__(
        self, api_key: str, model: str, speaker: str, client: httpx.AsyncClient
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._speaker = speaker
        self._client = client

    async def synthesize(self, text_ta: str) -> bytes:
        try:
            response = await self._client.post(
                SARVAM_TTS_URL,
                headers={"api-subscription-key": self._api_key},
                json={
                    "text": text_ta,
                    "target_language_code": TAMIL_LANGUAGE_CODE,
                    "speaker": self._speaker,
                    "model": self._model,
                },
                timeout=6.0,
            )
        except httpx.HTTPError as exc:
            raise SpeechError("tts_transport_error") from exc

        if not (200 <= response.status_code < 300):
            raise SpeechError(f"tts_http_{response.status_code}")

        try:
            payload = response.json()
        except ValueError as exc:
            raise SpeechError("tts_invalid_json") from exc

        audios = payload.get("audios") if isinstance(payload, dict) else None
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            raise SpeechError("tts_missing_audios")

        try:
            decoded = base64.b64decode(audios[0], validate=True)
        except (ValueError, binascii.Error) as exc:
            raise SpeechError("tts_invalid_base64") from exc

        if not decoded:
            raise SpeechError("tts_empty_audio")
        return decoded


class DisabledSpeech:
    """Keyless speech adapter that rejects speech requests cleanly."""

    async def transcribe(self, audio: bytes, mime: str) -> str:
        raise SpeechDisabled("speech_disabled")

    async def synthesize(self, text_ta: str) -> bytes:
        raise SpeechDisabled("speech_disabled")


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Return the lifespan-managed shared httpx.AsyncClient."""
    return request.app.state.http_client


def get_transcriber(
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> Transcriber:
    """Provide SarvamTranscriber when voice is enabled, otherwise DisabledSpeech."""
    if not settings.voice_enabled:
        return DisabledSpeech()
    return SarvamTranscriber(settings.sarvam_api_key, settings.sarvam_stt_model, client)


def get_synthesizer(
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> Synthesizer:
    """Provide SarvamSynthesizer when voice is enabled, otherwise DisabledSpeech."""
    if not settings.voice_enabled:
        return DisabledSpeech()
    return SarvamSynthesizer(
        settings.sarvam_api_key,
        settings.sarvam_tts_model,
        settings.sarvam_tts_speaker,
        client,
    )
