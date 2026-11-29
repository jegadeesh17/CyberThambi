"""Application configuration loaded from environment variables and defaults."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_STT_MODEL = "saarika:v2.5"  # unverified — confirmed in the Sarvam spike
DEFAULT_TTS_MODEL = "bulbul:v2"  # unverified — confirmed in the Sarvam spike
DEFAULT_TTS_SPEAKER = "anushka"  # unverified — confirmed in the Sarvam spike
DEFAULT_LOG_LEVEL = "INFO"


@dataclass(frozen=True)
class Settings:
    """Immutable runtime configuration for the backend service."""

    sarvam_api_key: str = ""
    sarvam_stt_model: str = DEFAULT_STT_MODEL  # confirmed in the Sarvam spike
    sarvam_tts_model: str = DEFAULT_TTS_MODEL  # confirmed in the Sarvam spike
    sarvam_tts_speaker: str = DEFAULT_TTS_SPEAKER  # confirmed in the Sarvam spike
    log_level: str = DEFAULT_LOG_LEVEL

    stt_timeout_s: float = 8.0
    tts_timeout_s: float = 6.0
    inline_tts: bool = True
    max_text_chars: int = 2000
    max_audio_bytes: int = 1_000_000
    max_body_bytes: int = 1_048_576
    max_speak_chars: int = 400

    @property
    def voice_enabled(self) -> bool:
        """Return True only when a non-blank Sarvam API key is configured."""
        return bool(self.sarvam_api_key.strip())


def _env_or_default(name: str, default: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or default


def load_settings() -> Settings:
    """Load environment variables (if `.env` exists) into a frozen Settings instance."""
    load_dotenv()
    return Settings(
        sarvam_api_key=os.environ.get("SARVAM_API_KEY", "").strip(),
        sarvam_stt_model=_env_or_default("SARVAM_STT_MODEL", DEFAULT_STT_MODEL),
        sarvam_tts_model=_env_or_default("SARVAM_TTS_MODEL", DEFAULT_TTS_MODEL),
        sarvam_tts_speaker=_env_or_default("SARVAM_TTS_SPEAKER", DEFAULT_TTS_SPEAKER),
        log_level=_env_or_default("LOG_LEVEL", DEFAULT_LOG_LEVEL).upper(),
    )


def get_settings() -> Settings:
    """FastAPI dependency returning the current Settings."""
    return load_settings()
