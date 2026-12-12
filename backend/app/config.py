"""Application configuration loaded from environment variables and defaults."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_STT_MODEL = "saarika:v2.5"  # verified against the live Sarvam API on 2026-11-30
DEFAULT_TTS_MODEL = "bulbul:v3"  # verified against the live Sarvam API on 2026-11-30
DEFAULT_TTS_SPEAKER = "kavitha"  # verified against the live Sarvam API on 2026-11-30
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_WHATSAPP_GRAPH_VERSION = "v23.0"
DEFAULT_PUBLIC_HOST_SUFFIXES = ("trycloudflare.com",)


@dataclass(frozen=True)
class Settings:
    """Immutable runtime configuration for the backend service."""

    sarvam_api_key: str = ""
    sarvam_stt_model: str = DEFAULT_STT_MODEL  # confirmed in the Sarvam spike
    sarvam_tts_model: str = DEFAULT_TTS_MODEL  # confirmed in the Sarvam spike
    sarvam_tts_speaker: str = DEFAULT_TTS_SPEAKER  # confirmed in the Sarvam spike
    log_level: str = DEFAULT_LOG_LEVEL
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_graph_version: str = DEFAULT_WHATSAPP_GRAPH_VERSION

    stt_timeout_s: float = 8.0
    tts_timeout_s: float = 60.0
    # Off by default and deliberately not read from the environment. This is the ADR-0010
    # switch for putting spoken audio inside the /api/check response if Sarvam
    # text-to-speech becomes fast enough; tests turn it on.
    inline_tts: bool = False
    spoken_reply: bool = False
    max_text_chars: int = 2000
    max_audio_bytes: int = 1_000_000
    max_body_bytes: int = 1_048_576
    max_speak_chars: int = 400
    whatsapp_timeout_s: float = 10.0
    whatsapp_max_audio_bytes: int = 5_000_000
    whatsapp_reply_max_chars: int = 4000
    public_host_suffixes: tuple[str, ...] = DEFAULT_PUBLIC_HOST_SUFFIXES

    @property
    def voice_enabled(self) -> bool:
        """Return True only when a non-blank Sarvam API key is configured."""
        return bool(self.sarvam_api_key.strip())

    @property
    def whatsapp_enabled(self) -> bool:
        """Return True only when all four required WhatsApp secrets/IDs are non-blank."""
        return all(
            value.strip()
            for value in (
                self.whatsapp_access_token,
                self.whatsapp_phone_number_id,
                self.whatsapp_verify_token,
                self.whatsapp_app_secret,
            )
        )


def _env_or_default(name: str, default: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or default


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def _public_host_suffixes() -> tuple[str, ...]:
    raw = os.environ.get("PUBLIC_HOST_SUFFIXES", "")
    suffixes = tuple(part.strip().lower() for part in raw.split(",") if part.strip())
    return suffixes or DEFAULT_PUBLIC_HOST_SUFFIXES


def load_settings() -> Settings:
    """Load environment variables (if `.env` exists) into a frozen Settings instance."""
    load_dotenv()
    return Settings(
        sarvam_api_key=os.environ.get("SARVAM_API_KEY", "").strip(),
        sarvam_stt_model=_env_or_default("SARVAM_STT_MODEL", DEFAULT_STT_MODEL),
        sarvam_tts_model=_env_or_default("SARVAM_TTS_MODEL", DEFAULT_TTS_MODEL),
        sarvam_tts_speaker=_env_or_default("SARVAM_TTS_SPEAKER", DEFAULT_TTS_SPEAKER),
        log_level=_env_or_default("LOG_LEVEL", DEFAULT_LOG_LEVEL).upper(),
        whatsapp_access_token=os.environ.get("WHATSAPP_ACCESS_TOKEN", "").strip(),
        whatsapp_phone_number_id=os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "").strip(),
        whatsapp_verify_token=os.environ.get("WHATSAPP_VERIFY_TOKEN", "").strip(),
        whatsapp_app_secret=os.environ.get("WHATSAPP_APP_SECRET", "").strip(),
        whatsapp_graph_version=_env_or_default(
            "WHATSAPP_GRAPH_VERSION", DEFAULT_WHATSAPP_GRAPH_VERSION
        ),
        spoken_reply=_env_flag("SPOKEN_REPLY"),
        public_host_suffixes=_public_host_suffixes(),
    )


def get_settings() -> Settings:
    """FastAPI dependency returning the current Settings."""
    return load_settings()
