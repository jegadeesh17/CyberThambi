"""WhatsApp Cloud API seam and Meta Graph API adapter (ADR-0014)."""

from typing import Annotated, Any, Protocol
from urllib.parse import urlparse

import httpx
from fastapi import Depends

from app.config import Settings, get_settings
from app.speech import get_http_client

GRAPH_API_BASE = "https://graph.facebook.com"
MEDIA_HOST_SUFFIXES = (".fbsbx.com", ".facebook.com")


def _is_allowed_media_url(url: str) -> bool:
    """Return True only for https URLs on Meta's media hosts (the bearer token goes there)."""
    try:
        parsed = urlparse(url.strip())
        port = parsed.port
    except ValueError:
        return False
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or parsed.username or port not in (None, 443):
        return False
    return host == "lookaside.fbsbx.com" or host.endswith(MEDIA_HOST_SUFFIXES)


class WhatsAppClient(Protocol):
    """Boundary between the bot logic and Meta's WhatsApp Cloud API."""

    async def download_media(self, media_id: str) -> tuple[bytes, str]: ...

    async def upload_media(self, data: bytes, mime: str) -> str: ...

    async def send_text(self, to: str, body: str) -> None: ...

    async def send_audio(self, to: str, media_id: str) -> None: ...


class WhatsAppError(Exception):
    """Raised when a WhatsApp Graph API call fails; carries only a short code."""


class MetaWhatsAppClient:
    """Async Graph API client for WhatsApp Cloud API media and message operations."""

    def __init__(
        self,
        token: str,
        phone_number_id: str,
        graph_version: str,
        client: httpx.AsyncClient,
        timeout_s: float = 10.0,
        max_audio_bytes: int = 5_000_000,
    ) -> None:
        self._token = token
        self._phone_number_id = phone_number_id
        self._base_url = f"{GRAPH_API_BASE}/{graph_version.strip('/')}"
        self._client = client
        self._timeout_s = timeout_s
        self._max_audio_bytes = max_audio_bytes

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    async def _request(self, method: str, url: str, op: str, **kwargs: Any) -> httpx.Response:
        try:
            response = await self._client.request(
                method,
                url,
                headers=self._auth_headers(),
                timeout=self._timeout_s,
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise WhatsAppError(f"wa_{op}_transport_error") from exc

        if not (200 <= response.status_code < 300):
            raise WhatsAppError(f"wa_{op}_http_{response.status_code}")
        return response

    @staticmethod
    def _parse_json_dict(response: httpx.Response, op: str) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise WhatsAppError(f"wa_{op}_invalid_json") from exc
        if not isinstance(payload, dict):
            raise WhatsAppError(f"wa_{op}_invalid_json")
        return payload

    async def download_media(self, media_id: str) -> tuple[bytes, str]:
        meta_resp = await self._request(
            "GET",
            f"{self._base_url}/{media_id}",
            "media_meta",
        )
        meta = self._parse_json_dict(meta_resp, "media_meta")
        media_url = meta.get("url")
        mime_type = meta.get("mime_type")
        if (
            not isinstance(media_url, str)
            or not media_url.strip()
            or not isinstance(mime_type, str)
            or not mime_type.strip()
        ):
            raise WhatsAppError("wa_media_meta_missing_fields")

        if not _is_allowed_media_url(media_url):
            raise WhatsAppError("wa_media_bad_host")

        content = await self._stream_media(media_url.strip())
        return content, mime_type.strip()

    async def _stream_media(self, url: str) -> bytes:
        chunks: list[bytes] = []
        total = 0
        try:
            async with self._client.stream(
                "GET", url, headers=self._auth_headers(), timeout=self._timeout_s
            ) as response:
                if not (200 <= response.status_code < 300):
                    raise WhatsAppError(f"wa_media_download_http_{response.status_code}")
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > self._max_audio_bytes:
                        raise WhatsAppError("wa_media_too_large")
                    chunks.append(chunk)
        except httpx.HTTPError as exc:
            raise WhatsAppError("wa_media_download_transport_error") from exc
        return b"".join(chunks)

    async def upload_media(self, data: bytes, mime: str) -> str:
        resp = await self._request(
            "POST",
            f"{self._base_url}/{self._phone_number_id}/media",
            "media_upload",
            data={"messaging_product": "whatsapp", "type": mime},
            files={"file": ("reply.mp3", data, mime)},
        )
        payload = self._parse_json_dict(resp, "media_upload")
        media_id = payload.get("id")
        if not isinstance(media_id, str) or not media_id.strip():
            raise WhatsAppError("wa_media_upload_missing_id")
        return media_id

    async def send_text(self, to: str, body: str) -> None:
        await self._request(
            "POST",
            f"{self._base_url}/{self._phone_number_id}/messages",
            "send_text",
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": body, "preview_url": False},
            },
        )

    async def send_audio(self, to: str, media_id: str) -> None:
        await self._request(
            "POST",
            f"{self._base_url}/{self._phone_number_id}/messages",
            "send_audio",
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "audio",
                "audio": {"id": media_id},
            },
        )


def get_whatsapp_client(
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> WhatsAppClient | None:
    """Provide MetaWhatsAppClient when WhatsApp is configured, otherwise None."""
    if not settings.whatsapp_enabled:
        return None
    return MetaWhatsAppClient(
        settings.whatsapp_access_token,
        settings.whatsapp_phone_number_id,
        settings.whatsapp_graph_version,
        client,
        timeout_s=settings.whatsapp_timeout_s,
        max_audio_bytes=settings.whatsapp_max_audio_bytes,
    )
