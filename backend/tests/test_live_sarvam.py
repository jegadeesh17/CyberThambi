import asyncio
import os

import httpx
import pytest
from app import config, speech

HAS_SARVAM_KEY = bool(os.environ.get("SARVAM_API_KEY", "").strip())


@pytest.mark.slow
@pytest.mark.skipif(not HAS_SARVAM_KEY, reason="SARVAM_API_KEY not set")
def test_live_sarvam_tts_and_stt_roundtrip() -> None:
    settings = config.load_settings()

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient() as client:
            synthesizer = speech.SarvamSynthesizer(
                settings.sarvam_api_key,
                settings.sarvam_tts_model,
                settings.sarvam_tts_speaker,
                client,
            )
            audio = await asyncio.wait_for(
                synthesizer.synthesize("வணக்கம், இது ஒரு சோதனை."),
                timeout=settings.tts_timeout_s,
            )
            transcriber = speech.SarvamTranscriber(
                settings.sarvam_api_key,
                settings.sarvam_stt_model,
                client,
            )
            transcript = await asyncio.wait_for(
                transcriber.transcribe(audio, "audio/wav"),
                timeout=settings.stt_timeout_s,
            )
            return audio, transcript

    audio_bytes, transcript = asyncio.run(run())
    assert len(audio_bytes) > 0
    assert isinstance(transcript, str)
