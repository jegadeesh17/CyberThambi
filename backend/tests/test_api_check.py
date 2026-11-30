import base64

from app import main, scam_rules
from app.config import Settings, get_settings
from app.speech import SpeechError, get_synthesizer, get_transcriber
from fakes import FakeSynthesizer, FakeTranscriber
from fastapi.testclient import TestClient


def test_health_and_config_keyless_and_keyed(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/config").json() == {"voice_enabled": False, "speak_enabled": False}

    main.app.dependency_overrides[get_settings] = lambda: Settings(sarvam_api_key="test-key")
    resp = client.get("/api/config")
    assert resp.status_code == 200
    assert resp.json() == {"voice_enabled": True, "speak_enabled": False}

    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", spoken_reply=True
    )
    assert client.get("/api/config").json() == {"voice_enabled": True, "speak_enabled": True}

    main.app.dependency_overrides[get_settings] = lambda: Settings(spoken_reply=True)
    assert client.get("/api/config").json() == {"voice_enabled": False, "speak_enabled": False}


def test_check_text_voice_on_tts_succeeds(client: TestClient) -> None:
    wav_bytes = b"RIFFdemoWAVE"
    synth = FakeSynthesizer(wav_bytes)
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=True, spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: synth

    resp = client.post(
        "/api/check",
        data={"text": "  Bank KYC blocked, share your OTP now  "},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["heard"] == "Bank KYC blocked, share your OTP now"
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] == base64.b64encode(wav_bytes).decode("ascii")
    assert body["notice"] is None
    assert synth.calls == [body["verdict"]["spoken_ta"]]


def test_check_text_no_key(client: TestClient) -> None:
    resp = client.post(
        "/api/check",
        data={"text": "  Digital arrest warrant issued for you  "},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["heard"] == "Digital arrest warrant issued for you"
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] is None
    assert body["notice"] is None


def test_check_text_inline_tts_false_skips_synthesis(client: TestClient) -> None:
    synth = FakeSynthesizer(b"WAV")
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=False
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: synth

    resp = client.post("/api/check", data={"text": "Bank KYC OTP request urgent"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] is None
    assert body["notice"] is None
    assert synth.calls == []


def test_check_text_spoken_reply_off_skips_synthesis_even_with_inline_tts(
    client: TestClient,
) -> None:
    synth = FakeSynthesizer(b"WAV")
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=True, spoken_reply=False
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: synth

    resp = client.post("/api/check", data={"text": "Bank KYC OTP request urgent"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] is None
    assert body["notice"] is None
    assert synth.calls == []


def test_check_text_one_or_two_words_returns_more_detail(client: TestClient) -> None:
    wav_bytes = b"WAV"
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=True, spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(wav_bytes)

    resp = client.post("/api/check", data={"text": "OTP kettaanga"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["heard"] == "OTP kettaanga"
    assert body["verdict"]["level"] == "suspicious"
    assert body["audio_base64"] == base64.b64encode(wav_bytes).decode("ascii")
    assert body["notice"] == "more_detail"


def test_check_text_tts_failure_returns_voice_down_with_verdict(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=True, spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(
        SpeechError("tts failed")
    )

    resp = client.post("/api/check", data={"text": "Bank KYC blocked share OTP"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] is None
    assert body["notice"] == "voice_down"


def test_check_text_tts_timeout_returns_voice_down(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", tts_timeout_s=0.05, inline_tts=True, spoken_reply=True
    )
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(b"WAV", delay_s=0.2)

    resp = client.post("/api/check", data={"text": "Bank KYC blocked share OTP"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"]["level"] == "danger"
    assert body["audio_base64"] is None
    assert body["notice"] == "voice_down"


def test_more_detail_takes_priority_over_voice_down(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(sarvam_api_key="test-key")
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(
        SpeechError("tts down")
    )

    resp = client.post("/api/check", data={"text": "OTP"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] is not None
    assert body["audio_base64"] is None
    assert body["notice"] == "more_detail"


def test_check_audio_keyless_uses_disabled_speech(client: TestClient) -> None:
    resp = client.post(
        "/api/check",
        files={"audio": ("voice.webm", b"webm-bytes", "audio/webm;codecs=opus")},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "heard": "",
        "verdict": None,
        "audio_base64": None,
        "notice": "no_key",
    }


def test_check_audio_stt_failure_and_timeout(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", stt_timeout_s=0.05
    )
    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber(
        SpeechError("stt failed")
    )
    resp = client.post(
        "/api/check",
        files={"audio": ("voice.webm", b"webm-bytes", "audio/webm")},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "heard": "",
        "verdict": None,
        "audio_base64": None,
        "notice": "voice_down",
    }

    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber(
        "ignored", delay_s=0.2
    )
    resp_timeout = client.post(
        "/api/check",
        files={"audio": ("voice.webm", b"webm-bytes", "audio/webm")},
    )
    assert resp_timeout.status_code == 200
    assert resp_timeout.json()["notice"] == "voice_down"
    assert resp_timeout.json()["verdict"] is None


def test_check_audio_empty_transcript_returns_cant_hear(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(sarvam_api_key="test-key")
    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber("   \n  ")

    resp = client.post(
        "/api/check",
        files={"audio": ("voice.webm", b"webm-bytes", "audio/webm")},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "heard": "",
        "verdict": None,
        "audio_base64": None,
        "notice": "cant_hear",
    }


def test_check_audio_transcript_heard_and_trimmed_to_limit(client: TestClient) -> None:
    long_transcript = "  Bank OTP urgent " + ("x" * 2500)
    wav_bytes = b"RIFFvoice"
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        sarvam_api_key="test-key", inline_tts=True, spoken_reply=True
    )
    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber(long_transcript)
    main.app.dependency_overrides[get_synthesizer] = lambda: FakeSynthesizer(wav_bytes)

    resp = client.post(
        "/api/check",
        files={"audio": ("voice.webm", b"webm-bytes", "audio/webm")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["heard"]) == 2000
    expected = scam_rules.check(body["heard"])
    assert body["verdict"]["level"] == expected.level
    assert body["verdict"]["rule_ids"] == list(expected.rule_ids)
    assert body["audio_base64"] == base64.b64encode(wav_bytes).decode("ascii")
    assert body["notice"] is None


def test_check_validation_errors_return_400(client: TestClient) -> None:
    # Neither field
    r_none = client.post("/api/check")
    assert r_none.status_code == 400
    assert r_none.json()["error"] == "missing_input"

    # Both fields
    r_both = client.post(
        "/api/check",
        data={"text": "hello world"},
        files={"audio": ("v.webm", b"123", "audio/webm")},
    )
    assert r_both.status_code == 400
    assert r_both.json()["error"] == "both_inputs"

    # Empty trimmed text
    r_empty = client.post("/api/check", data={"text": "   "})
    assert r_empty.status_code == 400
    assert r_empty.json()["error"] == "empty_text"

    # Text over 2000 chars
    r_long = client.post("/api/check", data={"text": "a" * 2001})
    assert r_long.status_code == 400
    assert r_long.json()["error"] == "text_too_long"

    # Audio not audio/*
    r_mime = client.post(
        "/api/check",
        files={"audio": ("note.txt", b"hello", "text/plain")},
    )
    assert r_mime.status_code == 400
    assert r_mime.json()["error"] == "not_audio"


def test_check_oversized_audio_and_body_return_413(client: TestClient) -> None:
    # Audio > 1,000,000 bytes (within 1 MiB body cap)
    r_audio = client.post(
        "/api/check",
        files={"audio": ("big.webm", b"0" * 1_000_001, "audio/webm")},
    )
    assert r_audio.status_code == 413
    assert r_audio.json()["error"] == "audio_too_large"

    # Raw body > 1,048,576 bytes rejected before multipart parsing
    r_body = client.post(
        "/api/check",
        content=b"0" * 1_048_577,
        headers={"Content-Type": "multipart/form-data; boundary=abc"},
    )
    assert r_body.status_code == 413
    assert r_body.json()["error"] == "audio_too_large"


def test_unexpected_exception_returns_200_error_notice(
    client: TestClient, monkeypatch: object
) -> None:
    def boom(_text: str) -> scam_rules.Verdict:
        raise RuntimeError("secret-user-input-never-logged")

    monkeypatch.setattr(scam_rules, "check", boom)  # type: ignore[attr-defined]
    resp = client.post("/api/check", data={"text": "some text here"})
    assert resp.status_code == 200
    assert resp.json() == {
        "heard": "",
        "verdict": None,
        "audio_base64": None,
        "notice": "error",
    }
