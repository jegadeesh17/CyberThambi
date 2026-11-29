import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest
from app import config, whatsapp_client


def test_download_media_fetches_metadata_then_binary_with_bearer_auth() -> None:
    seen_requests: list[tuple[str, str, str | None]] = []
    media_bytes = b"OggS-voice-note-bytes"

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(
            (request.method, str(request.url), request.headers.get("authorization"))
        )
        if str(request.url) == "https://graph.facebook.com/v23.0/media-123":
            return httpx.Response(
                200,
                json={
                    "url": "https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=123",
                    "mime_type": "audio/ogg; codecs=opus",
                },
            )
        if str(request.url) == "https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=123":
            return httpx.Response(200, content=media_bytes)
        raise AssertionError(f"Unexpected URL: {request.url}")

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("wa-token", "phone-1", "v23.0", http)
            return await client.download_media("media-123")

    data, mime = asyncio.run(run())
    assert data == media_bytes
    assert mime == "audio/ogg; codecs=opus"
    assert seen_requests == [
        ("GET", "https://graph.facebook.com/v23.0/media-123", "Bearer wa-token"),
        (
            "GET",
            "https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=123",
            "Bearer wa-token",
        ),
    ]


def test_download_media_rejects_audio_exceeding_max_bytes() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/media-big"):
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/big", "mime_type": "audio/ogg"},
            )
        return httpx.Response(200, content=b"x" * 100)

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient(
                "wa-token", "phone-1", "v23.0", http, max_audio_bytes=50
            )
            return await client.download_media("media-big")

    with pytest.raises(whatsapp_client.WhatsAppError) as exc_info:
        asyncio.run(run())
    assert "too_large" in str(exc_info.value)


def test_download_media_stops_streaming_once_cap_is_exceeded() -> None:
    chunks_sent = 0

    async def body():  # noqa: ANN202
        nonlocal chunks_sent
        for _ in range(100):
            chunks_sent += 1
            yield b"x" * 20

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/media-stream"):
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/s", "mime_type": "audio/ogg"},
            )
        return httpx.Response(200, content=body())

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient(
                "wa-token", "phone-1", "v23.0", http, max_audio_bytes=50
            )
            return await client.download_media("media-stream")

    with pytest.raises(whatsapp_client.WhatsAppError) as exc_info:
        asyncio.run(run())
    assert "too_large" in str(exc_info.value)
    assert chunks_sent < 100


@pytest.mark.parametrize(
    "media_url",
    [
        "https://evil.example/audio",
        "http://lookaside.fbsbx.com/audio",
        "https://fbsbx.com.evil.example/audio",
        "https://notfbsbx.com/audio",
        "https://user@lookaside.fbsbx.com/audio",
        "https://lookaside.fbsbx.com:8443/audio",
        "file:///etc/passwd",
    ],
)
def test_download_media_rejects_unlisted_host_without_sending_token(media_url: str) -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if str(request.url) == "https://graph.facebook.com/v23.0/media-bad":
            return httpx.Response(200, json={"url": media_url, "mime_type": "audio/ogg"})
        raise AssertionError(f"Unexpected request to {request.url}")

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("wa-token", "phone-1", "v23.0", http)
            return await client.download_media("media-bad")

    with pytest.raises(whatsapp_client.WhatsAppError) as exc_info:
        asyncio.run(run())
    assert str(exc_info.value) == "wa_media_bad_host"
    assert requested == ["https://graph.facebook.com/v23.0/media-bad"]


def test_download_media_accepts_facebook_com_subdomain() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/media-ok"):
            return httpx.Response(
                200, json={"url": "https://cdn.facebook.com/a", "mime_type": "audio/ogg"}
            )
        return httpx.Response(200, content=b"abc")

    async def run() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("wa-token", "phone-1", "v23.0", http)
            return await client.download_media("media-ok")

    assert asyncio.run(run()) == (b"abc", "audio/ogg")


def test_upload_media_posts_multipart_and_returns_id() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["content_type"] = request.headers.get("content-type", "")
        captured["body"] = request.read()
        return httpx.Response(200, json={"id": "uploaded-media-42"})

    async def run() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("wa-token", "98765", "v23.0", http)
            return await client.upload_media(b"ID3mp3bytes", "audio/mpeg")

    media_id = asyncio.run(run())
    assert media_id == "uploaded-media-42"
    assert captured["method"] == "POST"
    assert captured["url"] == "https://graph.facebook.com/v23.0/98765/media"
    assert captured["auth"] == "Bearer wa-token"
    assert "multipart/form-data" in str(captured["content_type"])
    body = bytes(captured["body"])  # type: ignore[arg-type]
    assert b'name="messaging_product"\r\n\r\nwhatsapp' in body
    assert b'name="type"\r\n\r\naudio/mpeg' in body
    assert b'name="file"; filename="reply.mp3"' in body
    assert b"ID3mp3bytes" in body


def test_send_text_and_send_audio_post_expected_json() -> None:
    requests: list[tuple[str, str | None, dict[str, object]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(
            (
                str(request.url),
                request.headers.get("authorization"),
                json.loads(request.read().decode("utf-8")),
            )
        )
        return httpx.Response(200, json={"messages": [{"id": "wamid.1"}]})

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("wa-token", "98765", "v23.0", http)
            await client.send_text("919876543210", "Vanakkam")
            await client.send_audio("919876543210", "media-42")

    asyncio.run(run())
    assert requests == [
        (
            "https://graph.facebook.com/v23.0/98765/messages",
            "Bearer wa-token",
            {
                "messaging_product": "whatsapp",
                "to": "919876543210",
                "type": "text",
                "text": {"body": "Vanakkam", "preview_url": False},
            },
        ),
        (
            "https://graph.facebook.com/v23.0/98765/messages",
            "Bearer wa-token",
            {
                "messaging_product": "whatsapp",
                "to": "919876543210",
                "type": "audio",
                "audio": {"id": "media-42"},
            },
        ),
    ]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(400, json={"error": {"message": "919876543210 failed"}}),
        httpx.Response(500, text="919876543210 server error"),
        httpx.Response(200, text="919876543210 not json"),
        httpx.Response(200, json={"unexpected": "919876543210"}),
    ],
)
def test_errors_raise_whatsapp_error_without_response_body(response: httpx.Response) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return response

    async def run_download() -> tuple[bytes, str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("tok", "98765", "v23.0", http)
            return await client.download_media("m1")

    async def run_upload() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("tok", "98765", "v23.0", http)
            return await client.upload_media(b"mp3", "audio/mpeg")

    with pytest.raises(whatsapp_client.WhatsAppError) as dl_exc:
        asyncio.run(run_download())
    assert "919876543210" not in str(dl_exc.value)

    with pytest.raises(whatsapp_client.WhatsAppError) as up_exc:
        asyncio.run(run_upload())
    assert "919876543210" not in str(up_exc.value)


def test_transport_error_raises_whatsapp_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = whatsapp_client.MetaWhatsAppClient("tok", "98765", "v23.0", http)
            await client.send_text("919876543210", "hi")

    with pytest.raises(whatsapp_client.WhatsAppError):
        asyncio.run(run())


def test_get_whatsapp_client_returns_none_when_disabled_and_meta_when_enabled() -> None:
    dummy_http = SimpleNamespace()
    disabled = config.Settings()
    assert whatsapp_client.get_whatsapp_client(disabled, dummy_http) is None  # type: ignore[arg-type]

    enabled = config.Settings(
        whatsapp_access_token="tok",
        whatsapp_phone_number_id="123",
        whatsapp_verify_token="ver",
        whatsapp_app_secret="sec",
    )
    client = whatsapp_client.get_whatsapp_client(enabled, dummy_http)  # type: ignore[arg-type]
    assert isinstance(client, whatsapp_client.MetaWhatsAppClient)
