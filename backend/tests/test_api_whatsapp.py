import hashlib
import hmac
import json
import logging

import pytest
from app import main, texts_ta
from app.config import Settings, get_settings
from app.speech import get_transcriber, get_whatsapp_synthesizer
from app.whatsapp_client import get_whatsapp_client
from fakes import FakeSynthesizer, FakeTranscriber, FakeWhatsAppClient
from fastapi.testclient import TestClient


def _wa_settings(
    *,
    sarvam_api_key: str = "sarvam-key",
    max_body_bytes: int = 1_048_576,
    spoken_reply: bool = True,
) -> Settings:
    return Settings(
        sarvam_api_key=sarvam_api_key,
        whatsapp_access_token="wa-token",
        whatsapp_phone_number_id="123456",
        whatsapp_verify_token="verify-secret",
        whatsapp_app_secret="app-secret",
        max_body_bytes=max_body_bytes,
        spoken_reply=spoken_reply,
    )


def _sign(body: bytes, secret: str = "app-secret") -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _text_payload(message_id: str, text: str) -> bytes:
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": message_id,
                                    "from": "919876543210",
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }
    return json.dumps(payload).encode("utf-8")


def test_whatsapp_webhook_returns_404_when_unconfigured(client: TestClient) -> None:
    get_resp = client.get(
        "/api/whatsapp/webhook",
        params={"hub.mode": "subscribe", "hub.verify_token": "x", "hub.challenge": "123"},
    )
    assert get_resp.status_code == 404

    post_resp = client.post("/api/whatsapp/webhook", content=b"{}")
    assert post_resp.status_code == 404


def test_whatsapp_webhook_verify_handshake_and_config_unchanged(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: _wa_settings(sarvam_api_key="")

    ok_resp = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "verify-secret",
            "hub.challenge": "challenge-999",
        },
    )
    assert ok_resp.status_code == 200
    assert ok_resp.headers["content-type"].startswith("text/plain")
    assert ok_resp.text == "challenge-999"

    bad_token = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong",
            "hub.challenge": "challenge-999",
        },
    )
    assert bad_token.status_code == 403

    bad_mode = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "unsubscribe",
            "hub.verify_token": "verify-secret",
            "hub.challenge": "challenge-999",
        },
    )
    assert bad_mode.status_code == 403

    cfg = client.get("/api/config")
    assert cfg.status_code == 200
    assert cfg.json() == {"voice_enabled": False, "speak_enabled": False}


def test_whatsapp_post_valid_signature_schedules_handling_and_deduplicates(
    client: TestClient,
) -> None:
    wa = FakeWhatsAppClient()
    synth = FakeSynthesizer(b"ID3mp3")
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber("unused")
    main.app.dependency_overrides[get_whatsapp_synthesizer] = lambda: synth
    main.app.dependency_overrides[get_whatsapp_client] = lambda: wa

    body = _text_payload("wamid.100", "Digital arrest warrant CBI")
    headers = {"X-Hub-Signature-256": _sign(body)}

    first = client.post("/api/whatsapp/webhook", content=body, headers=headers)
    assert first.status_code == 200
    assert first.json() == {"status": "ok"}
    # A typed message gets the verdict and the family card only, never audio.
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    assert synth.calls == []
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa.calls[0][1][1])

    # Duplicate delivery with the same message_id must be skipped.
    second = client.post("/api/whatsapp/webhook", content=body, headers=headers)
    assert second.status_code == 200
    assert second.json() == {"status": "ok"}
    assert len(wa.calls) == 2


def _typed_payload(message_id: str, msg_type: str, body: dict[str, object]) -> bytes:
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": message_id,
                                    "from": "919876543210",
                                    "type": msg_type,
                                    msg_type: body,
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }
    return json.dumps(payload).encode("utf-8")


def test_whatsapp_post_reaction_sends_nothing_and_image_gets_type_it_message_once(
    client: TestClient,
) -> None:
    wa = FakeWhatsAppClient()
    transcriber = FakeTranscriber("unused")
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_transcriber] = lambda: transcriber
    main.app.dependency_overrides[get_whatsapp_synthesizer] = lambda: FakeSynthesizer(b"ID3mp3")
    main.app.dependency_overrides[get_whatsapp_client] = lambda: wa

    reaction = _typed_payload(
        "wamid.200", "reaction", {"message_id": "wamid.1", "emoji": "\U0001f44d"}
    )
    resp = client.post(
        "/api/whatsapp/webhook", content=reaction, headers={"X-Hub-Signature-256": _sign(reaction)}
    )
    assert resp.status_code == 200
    assert wa.calls == []
    assert transcriber.calls == []

    image = _typed_payload("wamid.201", "image", {"id": "img-1", "mime_type": "image/jpeg"})
    headers = {"X-Hub-Signature-256": _sign(image)}
    for _ in range(2):
        resp = client.post("/api/whatsapp/webhook", content=image, headers=headers)
        assert resp.status_code == 200
    # The repeated delivery of the same message id is processed only once.
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_MEDIA_TYPE_IT))]


def test_whatsapp_post_bad_or_missing_signature_returns_403_with_no_calls(
    client: TestClient,
) -> None:
    wa = FakeWhatsAppClient()
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_whatsapp_client] = lambda: wa

    body = _text_payload("wamid.200", "OTP sollunga")

    missing = client.post("/api/whatsapp/webhook", content=body)
    assert missing.status_code == 403
    assert wa.calls == []

    wrong = client.post(
        "/api/whatsapp/webhook",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body, secret="wrong-secret")},
    )
    assert wrong.status_code == 403
    assert wa.calls == []


def test_whatsapp_post_status_only_returns_200_with_no_calls(client: TestClient) -> None:
    wa = FakeWhatsAppClient()
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_whatsapp_client] = lambda: wa

    body = json.dumps(
        {
            "object": "whatsapp_business_account",
            "entry": [{"changes": [{"value": {"statuses": [{"id": "s1", "status": "read"}]}}]}],
        }
    ).encode("utf-8")
    resp = client.post(
        "/api/whatsapp/webhook",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body)},
    )
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert wa.calls == []


def test_whatsapp_post_respects_body_cap_413(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: _wa_settings(max_body_bytes=64)
    body = _text_payload("wamid.300", "A" * 200)
    resp = client.post(
        "/api/whatsapp/webhook",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body)},
    )
    assert resp.status_code == 413


def test_seen_message_ids_evicts_oldest_after_max_size() -> None:
    seen = main._SeenMessageIds(max_size=2)
    assert seen.add_if_new("id-1") is True
    assert seen.add_if_new("id-1") is False
    assert seen.add_if_new("id-2") is True
    assert seen.add_if_new("id-3") is True
    # id-1 was evicted when id-3 was added, while id-2 remains deduplicated.
    assert seen.add_if_new("id-2") is False
    assert seen.add_if_new("id-1") is True


def test_whatsapp_verify_non_ascii_token_returns_403(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: _wa_settings(sarvam_api_key="")
    resp = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "verify-secrét-த",
            "hub.challenge": "challenge-999",
        },
    )
    assert resp.status_code == 403


def test_whatsapp_post_non_ascii_signature_returns_403_with_no_calls(
    client: TestClient,
) -> None:
    wa = FakeWhatsAppClient()
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_whatsapp_client] = lambda: wa

    body = _text_payload("wamid.400", "OTP sollunga")
    resp = client.post(
        "/api/whatsapp/webhook",
        content=body,
        headers={"X-Hub-Signature-256": "sha256=éé".encode()},
    )
    assert resp.status_code == 403
    assert wa.calls == []


def test_webhook_access_log_filter_drops_only_webhook_paths() -> None:
    log_filter = main._WebhookAccessLogFilter()

    def record(path: str) -> logging.LogRecord:
        return logging.LogRecord(
            "uvicorn.access",
            logging.INFO,
            __file__,
            0,
            '%s - "%s %s HTTP/%s" %d',
            ("127.0.0.1:1234", "GET", path, "1.1", 200),
            None,
        )

    webhook = "/api/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=verify-secret"
    assert log_filter.filter(record(webhook)) is False
    assert log_filter.filter(record("/api/whatsapp/webhook")) is False
    assert log_filter.filter(record("/api/check")) is True
    assert log_filter.filter(logging.makeLogRecord({"msg": "plain", "args": None})) is True


def test_lifespan_installs_webhook_filter_on_uvicorn_access_logger(client: TestClient) -> None:
    filters = logging.getLogger("uvicorn.access").filters
    assert sum(isinstance(f, main._WebhookAccessLogFilter) for f in filters) == 1


def test_whatsapp_post_logs_failed_status_after_signature_check(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    main.app.dependency_overrides[get_settings] = _wa_settings
    main.app.dependency_overrides[get_whatsapp_client] = lambda: FakeWhatsAppClient()
    caplog.set_level(logging.DEBUG, logger="cyber_thambi")

    body = json.dumps(
        {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "statuses": [
                                    {
                                        "id": "wamid.ID",
                                        "status": "failed",
                                        "recipient_id": "919876543210",
                                        "errors": [{"code": 131030, "title": "Not allowed"}],
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
    ).encode("utf-8")

    bad = client.post("/api/whatsapp/webhook", content=body, headers={"X-Hub-Signature-256": "x"})
    assert bad.status_code == 403
    assert not [r for r in caplog.records if "status=failed" in r.getMessage()]

    ok = client.post(
        "/api/whatsapp/webhook", content=body, headers={"X-Hub-Signature-256": _sign(body)}
    )
    assert ok.status_code == 200
    lines = [r.getMessage() for r in caplog.records if "status=failed" in r.getMessage()]
    assert lines == ["channel=whatsapp status=failed error_code=131030 error_title=Not allowed"]
