"""Speech seam protocols, Sarvam adapters, and keyless disabled adapter (ADR-0002)."""

import base64
import binascii
import math
from dataclasses import dataclass
from typing import Annotated, Any, Protocol

import httpx
from fastapi import Depends, Request

from app.config import Settings, get_settings

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
TAMIL_LANGUAGE_CODE = "ta-IN"
# Asks Sarvam to detect the spoken language instead of assuming one.
DETECT_LANGUAGE_CODE = "unknown"
# Must not be shorter than Settings.tts_timeout_s, or the HTTP call is cut off first.
TTS_HTTP_TIMEOUT_S = 60.0

_MIME_FILENAMES: dict[str, str] = {
    "audio/ogg": "audio.ogg",
    "audio/webm": "audio.webm",
    "audio/mpeg": "audio.mp3",
    "audio/mp4": "audio.m4a",
    "audio/aac": "audio.m4a",
}


def _upload_filename(mime: str) -> str:
    base_mime = mime.split(";", 1)[0].strip().lower()
    return _MIME_FILENAMES.get(base_mime, "audio.bin")


@dataclass(frozen=True)
class Transcript:
    """Transcribed text plus the language the speech provider detected, when it said."""

    text: str
    language_code: str | None
    language_probability: float | None


class Transcriber(Protocol):
    """Speech-to-text boundary."""

    async def transcribe(self, audio: bytes, mime: str) -> str: ...

    async def transcribe_detect(self, audio: bytes, mime: str) -> Transcript: ...


class Synthesizer(Protocol):
    """Text-to-speech boundary returning audio bytes (WAV expected)."""

    async def synthesize(self, text: str, language_code: str = TAMIL_LANGUAGE_CODE) -> bytes: ...


class SpeechError(Exception):
    """Raised when a speech provider fails or returns an invalid response."""


class SpeechDisabled(SpeechError):
    """Raised when speech is called without a configured API key."""


async def _post_sarvam(
    client: httpx.AsyncClient,
    url: str,
    api_key: str,
    op: str,
    timeout: float,
    **request_kwargs: Any,
) -> Any:
    """POST to a Sarvam endpoint and return its parsed JSON.

    Raises SpeechError with reason ``{op}_transport_error``, ``{op}_http_<status>``
    or ``{op}_invalid_json``.
    """
    try:
        response = await client.post(
            url,
            headers={"api-subscription-key": api_key},
            timeout=timeout,
            **request_kwargs,
        )
    except httpx.HTTPError as exc:
        raise SpeechError(f"{op}_transport_error") from exc

    if not (200 <= response.status_code < 300):
        raise SpeechError(f"{op}_http_{response.status_code}")

    try:
        return response.json()
    except ValueError as exc:
        raise SpeechError(f"{op}_invalid_json") from exc


class SarvamTranscriber:
    """Sarvam speech-to-text REST adapter sending audio bytes from memory."""

    def __init__(self, api_key: str, model: str, client: httpx.AsyncClient) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client

    async def transcribe(self, audio: bytes, mime: str) -> str:
        payload = await self._request(audio, mime, TAMIL_LANGUAGE_CODE)
        return payload["transcript"]

    async def transcribe_detect(self, audio: bytes, mime: str) -> Transcript:
        """Transcribe with language auto-detection; language fields may be missing or null."""
        payload = await self._request(audio, mime, DETECT_LANGUAGE_CODE)
        return Transcript(
            text=payload["transcript"],
            language_code=_clean_language_code(payload.get("language_code")),
            language_probability=_clean_probability(payload.get("language_probability")),
        )

    async def _request(self, audio: bytes, mime: str, language_code: str) -> dict[str, Any]:
        content_type = mime.strip() or "audio/webm"
        filename = _upload_filename(content_type)
        payload = await _post_sarvam(
            self._client,
            SARVAM_STT_URL,
            self._api_key,
            "stt",
            8.0,
            files={"file": (filename, audio, content_type)},
            data={"model": self._model, "language_code": language_code},
        )

        if not isinstance(payload, dict) or not isinstance(payload.get("transcript"), str):
            raise SpeechError("stt_missing_transcript")

        return payload


def _clean_language_code(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip() or None


def _clean_probability(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and 0.0 <= number <= 1.0 else None


class SarvamSynthesizer:
    """Sarvam text-to-speech REST adapter returning decoded audio bytes."""

    def __init__(
        self,
        api_key: str,
        model: str,
        speaker: str,
        client: httpx.AsyncClient,
        output_codec: str | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._speaker = speaker
        self._client = client
        self._output_codec = output_codec

    async def synthesize(self, text: str, language_code: str = TAMIL_LANGUAGE_CODE) -> bytes:
        request_json: dict[str, str] = {
            "text": text,
            "target_language_code": language_code,
            "speaker": self._speaker,
            "model": self._model,
        }
        if self._output_codec is not None:
            request_json["output_audio_codec"] = self._output_codec

        payload = await _post_sarvam(
            self._client,
            SARVAM_TTS_URL,
            self._api_key,
            "tts",
            TTS_HTTP_TIMEOUT_S,
            json=request_json,
        )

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

    async def transcribe_detect(self, audio: bytes, mime: str) -> Transcript:
        raise SpeechDisabled("speech_disabled")

    async def synthesize(self, text: str, language_code: str = TAMIL_LANGUAGE_CODE) -> bytes:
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


def get_whatsapp_synthesizer(
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> Synthesizer:
    """Provide MP3 SarvamSynthesizer for WhatsApp when voice is enabled, else DisabledSpeech."""
    if not settings.voice_enabled:
        return DisabledSpeech()
    return SarvamSynthesizer(
        settings.sarvam_api_key,
        settings.sarvam_tts_model,
        settings.sarvam_tts_speaker,
        client,
        output_codec="mp3",
    )
