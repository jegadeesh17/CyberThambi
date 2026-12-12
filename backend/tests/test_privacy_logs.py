import asyncio
import base64
import logging

import httpx
import pytest
from app import main, scam_rules, whatsapp_bot, whatsapp_client
from app.config import Settings, get_settings
from app.speech import Transcript, get_synthesizer, get_transcriber
from fakes import FakeSynthesizer, FakeTranscriber, FakeWhatsAppClient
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


def test_privacy_logs_whatsapp_client_never_logs_media_id_recipient_or_body(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The real Graph API client must not leak URLs, numbers or text through httpx logs."""
    media_id = "MEDIA_ID_MARKER_5566778899"
    signed_part = "SIGNED_MEDIA_URL_MARKER_abc123"
    recipient = "919876500123"
    body_text = "BODY_TEXT_MARKER_OTP_KYC"

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith(f"/{media_id}"):
            return httpx.Response(
                200,
                json={
                    "url": f"https://lookaside.fbsbx.com/attachments/?sig={signed_part}",
                    "mime_type": "audio/ogg",
                },
            )
        if signed_part in url:
            return httpx.Response(200, content=b"OggS-bytes")
        return httpx.Response(200, json={"messages": [{"id": "wamid.out"}]})

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            wa = whatsapp_client.MetaWhatsAppClient("wa-token", "phone-1", "v23.0", http)
            await wa.download_media(media_id)
            await wa.send_text(recipient, body_text)

    # The app lifespan (started by the `client` fixture) has already applied its logging setup.
    caplog.set_level(logging.DEBUG)
    asyncio.run(run())

    messages = [record.getMessage() for record in caplog.records]
    all_logs = "\n".join(messages)
    for item in (media_id, signed_part, recipient, body_text, "wa-token"):
        assert item not in all_logs
    assert not [r for r in caplog.records if r.name in {"httpx", "httpcore"} and r.levelno < 30]


def test_privacy_logs_family_card_flow_never_logs_card_text_number_or_heard_text(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    recipient = "919876500777"
    heard_secret = "SECRET_CARD_FLOW_HEARD_7788 Digital arrest CBI call, share OTP now"
    caplog.set_level(logging.DEBUG)
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("wamid.card", recipient, "text", text=heard_secret)
    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg,
            Settings(sarvam_api_key="live-key"),
            FakeTranscriber(""),
            FakeSynthesizer(b"ID3SECRET"),
            wa,
        )
    )

    sent = [body for name, (_, body) in wa.calls if name == "send_text"]
    assert len(sent) == 2
    all_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "channel=whatsapp" in all_logs
    for item in (recipient, "SECRET_CARD_FLOW_HEARD_7788", *sent):
        assert str(item) not in all_logs


def test_privacy_logs_english_and_unsupported_voice_notes_leak_nothing(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    recipient = "919876500888"
    english_secret = "SECRET_ENGLISH_VOICE_7712 the police said I must share my OTP"
    other_secret = "SECRET_OTHER_LANGUAGE_VOICE_3344"
    caplog.set_level(logging.DEBUG)
    wa = FakeWhatsAppClient(download_result=(b"RAW_VOICE_BYTES_MARKER_55", "audio/ogg"))
    settings = Settings(sarvam_api_key="live-key")
    for text, code in ((english_secret, "en-IN"), (other_secret, "hi-IN")):
        msg = whatsapp_bot.Incoming(
            "wamid.lang", recipient, "audio", media_id="m1", mime="audio/ogg"
        )
        transcriber = FakeTranscriber("", detected=Transcript(text, code, 0.93))
        asyncio.run(
            whatsapp_bot.handle_incoming(
                msg, settings, transcriber, FakeSynthesizer(b"ID3SECRET"), wa
            )
        )

    sent = [args[1] for name, args in wa.calls if name == "send_text"]
    assert len(sent) == 3
    all_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "reply_lang=en lang_code=en-IN lang_p=0.93" in all_logs
    assert "reply_lang=unsupported lang_code=hi-IN lang_p=0.93" in all_logs
    for item in (recipient, "SECRET_ENGLISH_VOICE_7712", other_secret, "RAW_VOICE_BYTES", *sent):
        assert str(item) not in all_logs
