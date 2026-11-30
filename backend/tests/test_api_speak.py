import base64

from app import main
from app.config import Settings, get_settings
from app.speech import SpeechError, get_synthesizer
from fakes import FakeSynthesizer
from fastapi.testclient import TestClient


def test_speak_succeeds(client: TestClient) -> None:
    wav_bytes = b"RIFFspeak"
    synth = FakeSynthesizer(wav_bytes)
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: synth

    resp = client.post("/api/speak", json={"text": "  கவனம்  "})
    assert resp.status_code == 200
    assert resp.json() == {
        "audio_base64": base64.b64encode(wav_bytes).decode("ascii"),
        "notice": None,
    }
    assert synth.calls == ["கவனம்"]


def test_speak_keyless_returns_no_key(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(spoken_reply=True)
    resp = client.post("/api/speak", json={"text": "கவனம்"})
    assert resp.status_code == 200
    assert resp.json() == {"audio_base64": None, "notice": "no_key"}


def test_speak_spoken_reply_off_returns_null_without_synthesizing(client: TestClient) -> None:
    synth = FakeSynthesizer(b"WAV")
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", spoken_reply=False
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: synth

    resp = client.post("/api/speak", json={"text": "கவனம்"})
    assert resp.status_code == 200
    assert resp.json() == {"audio_base64": None, "notice": None}
    assert synth.calls == []


def test_speak_failure_and_timeout_return_voice_down(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", tts_timeout_s=0.05, spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(
        SpeechError("tts error")
    )
    r_err = client.post("/api/speak", json={"text": "கவனம்"})
    assert r_err.status_code == 200
    assert r_err.json() == {"audio_base64": None, "notice": "voice_down"}

    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(b"WAV", delay_s=0.2)
    r_timeout = client.post("/api/speak", json={"text": "கவனம்"})
    assert r_timeout.status_code == 200
    assert r_timeout.json() == {"audio_base64": None, "notice": "voice_down"}


def test_speak_validation_errors_return_400(client: TestClient) -> None:
    r_empty = client.post("/api/speak", json={"text": "   "})
    assert r_empty.status_code == 400
    assert r_empty.json()["error"] == "empty_text"

    r_long = client.post("/api/speak", json={"text": "a" * 401})
    assert r_long.status_code == 400
    assert r_long.json()["error"] == "text_too_long"

    r_missing = client.post("/api/speak", json={})
    assert r_missing.status_code == 400
    assert r_missing.json()["error"] == "invalid_request"

    r_not_json = client.post(
        "/api/speak",
        content=b"not json",
        headers={"Content-Type": "text/plain"},
    )
    assert r_not_json.status_code == 400
    assert r_not_json.json()["error"] == "invalid_request"
