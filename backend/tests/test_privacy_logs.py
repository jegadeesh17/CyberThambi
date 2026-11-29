import base64
import logging

import pytest
from app import main, scam_rules
from app.config import Settings, get_settings
from app.speech import get_synthesizer, get_transcriber
from fakes import FakeSynthesizer, FakeTranscriber
from fastapi.testclient import TestClient


def test_privacy_logs_never_contain_user_text_or_audio(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    typed_secret = "SECRET_TYPED_AADHAAR_9988776655_OTP"
    heard_secret = "SECRET_HEARD_BANK_KYC_1122334455"
    raw_audio = b"RAW_AUDIO_BYTES_MARKER_XYZ123"
    tts_audio = b"TTS_AUDIO_BYTES_MARKER_ABC789"
    tts_b64 = base64.b64encode(tts_audio).decode("ascii")
    exc_secret = "EXCEPTION_PAYLOAD_SECRET_999"

    caplog.set_level(logging.DEBUG)

    main.app.dependency_overrides[get_settings] = lambda: Settings(sarvam_api_key="KEY_SECRET_XYZ")
    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber(heard_secret)
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(tts_audio)

    typed_resp = client.post("/api/check", data={"text": typed_secret})
    assert typed_resp.status_code == 200
    typed_spoken = typed_resp.json()["verdict"]["spoken_ta"]

    voice_resp = client.post(
        "/api/check",
        files={"audio": ("voice.webm", raw_audio, "audio/webm")},
    )
    assert voice_resp.status_code == 200
    voice_spoken = voice_resp.json()["verdict"]["spoken_ta"]

    def failing_check(_text: str) -> scam_rules.Verdict:
        raise RuntimeError(exc_secret)

    monkeypatch.setattr(scam_rules, "check", failing_check)
    err_resp = client.post("/api/check", data={"text": typed_secret})
    assert err_resp.status_code == 200
    assert err_resp.json()["notice"] == "error"

    all_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "path=text" in all_logs
    assert "path=audio" in all_logs
    assert "unhandled_exception class=RuntimeError" in all_logs

    forbidden = (
        typed_secret,
        heard_secret,
        typed_spoken,
        voice_spoken,
        raw_audio.decode("ascii"),
        tts_audio.decode("ascii"),
        tts_b64,
        "KEY_SECRET_XYZ",
        exc_secret,
    )
    for item in forbidden:
        assert item not in all_logs
