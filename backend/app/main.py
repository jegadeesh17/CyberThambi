"""FastAPI routes, request validation, catch-all error handling, and static mount."""

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any, Literal

import httpx
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import scam_rules, whatsapp_bot
from app.config import Settings, get_settings, load_settings
from app.speech import (
    SpeechDisabled,
    SpeechError,
    Synthesizer,
    Transcriber,
    get_synthesizer,
    get_transcriber,
    get_whatsapp_synthesizer,
)
from app.whatsapp_client import WhatsAppClient, get_whatsapp_client

logger = logging.getLogger("cyber_thambi")

NoticeCode = Literal["no_key", "cant_hear", "more_detail", "voice_down", "error"]
ErrorCode = Literal[
    "missing_input",
    "both_inputs",
    "empty_text",
    "text_too_long",
    "not_audio",
    "audio_too_large",
    "invalid_request",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"


class VerdictOut(BaseModel):
    """JSON representation of a scam check verdict."""

    level: scam_rules.Level
    rule_ids: list[str]
    signs: list[str]
    headline_ta: str
    advice_ta: list[str]
    spoken_ta: str


class CheckResponse(BaseModel):
    """Response payload for POST /api/check."""

    heard: str
    verdict: VerdictOut | None
    audio_base64: str | None
    notice: NoticeCode | None


class SpeakResponse(BaseModel):
    """Response payload for POST /api/speak."""

    audio_base64: str | None
    notice: NoticeCode | None


class ConfigResponse(BaseModel):
    """Response payload for GET /api/config."""

    voice_enabled: bool
    speak_enabled: bool


class HealthResponse(BaseModel):
    """Response payload for GET /api/health."""

    status: Literal["ok"]


class SpeakRequest(BaseModel):
    """Request body for POST /api/speak."""

    text: str = Field(...)


class _BodyTooLargeError(Exception):
    """Internal signal raised when streaming request body exceeds max_body_bytes."""


class _SeenMessageIds:
    """Bounded in-memory set of SHA-256 hashed WhatsApp message IDs."""

    def __init__(self, max_size: int = 1000) -> None:
        self._max_size = max_size
        self._items: dict[str, None] = {}

    def add_if_new(self, message_id: str) -> bool:
        digest = hashlib.sha256(message_id.encode("utf-8")).hexdigest()
        if digest in self._items:
            return False
        if len(self._items) >= self._max_size:
            oldest = next(iter(self._items))
            del self._items[oldest]
        self._items[digest] = None
        return True


def _error_response(status_code: int, code: ErrorCode) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "heard": "",
            "verdict": None,
            "audio_base64": None,
            "notice": "error",
            "error": code,
        },
    )


def _verdict_to_out(verdict: scam_rules.Verdict) -> VerdictOut:
    return VerdictOut(
        level=verdict.level,
        rule_ids=list(verdict.rule_ids),
        signs=list(verdict.signs),
        headline_ta=verdict.headline_ta,
        advice_ta=list(verdict.advice_ta),
        spoken_ta=verdict.spoken_ta,
    )


class CatchAllMiddleware:
    """Outermost ASGI middleware ensuring unexpected exceptions become notice='error'."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def send_wrapper(message: dict[str, Any]) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as exc:
            logger.error("unhandled_exception class=%s", type(exc).__name__)
            if not response_started:
                response = JSONResponse(
                    status_code=200,
                    content={
                        "heard": "",
                        "verdict": None,
                        "audio_base64": None,
                        "notice": "error",
                    },
                )
                await response(scope, receive, send)


class BodyCapMiddleware:
    """Rejects request bodies exceeding Settings.max_body_bytes with 413 before parsing."""

    def __init__(self, app: Any) -> None:
        self.app = app

    def _max_body_bytes(self) -> int:
        provider = app.dependency_overrides.get(get_settings, get_settings)
        return int(provider().max_body_bytes)

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        max_bytes = self._max_body_bytes()
        for raw_name, raw_value in scope.get("headers", []):
            if raw_name.lower() == b"content-length":
                try:
                    content_length = int(raw_value.decode("ascii"))
                except ValueError:
                    response = _error_response(400, "invalid_request")
                    await response(scope, receive, send)
                    return
                if content_length > max_bytes:
                    response = _error_response(413, "audio_too_large")
                    await response(scope, receive, send)
                    return

        seen_bytes = 0

        async def capped_receive() -> dict[str, Any]:
            nonlocal seen_bytes
            message = await receive()
            if message["type"] == "http.request":
                seen_bytes += len(message.get("body", b""))
                if seen_bytes > max_bytes:
                    raise _BodyTooLargeError()
            return message

        try:
            await self.app(scope, capped_receive, send)
        except _BodyTooLargeError:
            response = _error_response(413, "audio_too_large")
            await response(scope, receive, send)


WEBHOOK_PATH = "/api/whatsapp/webhook"


class PublicHostGuardMiddleware:
    """Serves only the exact WhatsApp webhook path when a request arrives through a public host.

    A host is public when it equals a configured suffix domain or is a subdomain of it.
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    @staticmethod
    def _host(scope: dict[str, Any]) -> str:
        for raw_name, raw_value in scope.get("headers", []):
            if raw_name.lower() == b"host":
                host = raw_value.decode("latin-1").strip().lower()
                if not host.startswith("[") and ":" in host:
                    host = host.rsplit(":", 1)[0]
                return host
        return ""

    @staticmethod
    def _matches_suffix(host: str, suffix: str) -> bool:
        """True when host is the suffix domain itself or one of its subdomains."""
        domain = suffix.lower().lstrip(".")
        return host == domain or host.endswith("." + domain)

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        provider = app.dependency_overrides.get(get_settings, get_settings)
        suffixes = tuple(provider().public_host_suffixes)
        host = self._host(scope)
        is_public = bool(host) and any(self._matches_suffix(host, suffix) for suffix in suffixes)
        if is_public and scope.get("path", "") != WEBHOOK_PATH:
            if scope["type"] == "http":
                response = JSONResponse(status_code=404, content={"error": "not_found"})
                await response(scope, receive, send)
            else:
                await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(scope, receive, send)


class _WebhookAccessLogFilter(logging.Filter):
    """Drops uvicorn access records for the webhook path, whose query holds the verify token."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str):
            return not args[2].startswith(WEBHOOK_PATH)
        return True


def configure_logging(level_name: str) -> None:
    """Set the log level and keep request URLs and secrets out of library logs."""
    logging.basicConfig(level=getattr(logging, level_name, logging.INFO))
    # httpx logs full request URLs at INFO (media ids, signed media URLs, provider URLs).
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    access_logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _WebhookAccessLogFilter) for f in access_logger.filters):
        access_logger.addFilter(_WebhookAccessLogFilter())


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
    """Manage shared HTTP client lifecycle without storing any user data."""
    settings = load_settings()
    configure_logging(settings.log_level)
    fastapi_app.state.seen_wa_ids = _SeenMessageIds()
    async with httpx.AsyncClient() as client:
        fastapi_app.state.http_client = client
        yield


app = FastAPI(title="Cyber Thambi", lifespan=lifespan)

# Added in reverse order: the host guard is outermost, then CatchAllMiddleware,
# then BodyCapMiddleware.
app.add_middleware(BodyCapMiddleware)
app.add_middleware(CatchAllMiddleware)
app.add_middleware(PublicHostGuardMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Replace FastAPI default 422 responses with 400 error bodies."""
    return _error_response(400, "invalid_request")


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness check."""
    return HealthResponse(status="ok")


@app.get("/api/config", response_model=ConfigResponse)
async def read_config(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ConfigResponse:
    """Expose public feature capability without revealing secrets."""
    return ConfigResponse(
        voice_enabled=settings.voice_enabled,
        speak_enabled=settings.voice_enabled and settings.spoken_reply,
    )


async def _synthesize_inline(
    verdict: scam_rules.Verdict,
    settings: Settings,
    synthesizer: Synthesizer,
) -> tuple[str | None, bool, int]:
    if not (settings.spoken_reply and settings.inline_tts and settings.voice_enabled):
        return None, False, 0

    tts_start = time.monotonic()
    try:
        audio_bytes = await asyncio.wait_for(
            synthesizer.synthesize(verdict.spoken_ta),
            timeout=settings.tts_timeout_s,
        )
    except SpeechDisabled:
        tts_ms = int((time.monotonic() - tts_start) * 1000)
        return None, False, tts_ms
    except (SpeechError, TimeoutError):
        tts_ms = int((time.monotonic() - tts_start) * 1000)
        return None, True, tts_ms

    tts_ms = int((time.monotonic() - tts_start) * 1000)
    return base64.b64encode(audio_bytes).decode("ascii"), False, tts_ms


def _log_request(
    *,
    path: str,
    level: str | None,
    rule_ids: tuple[str, ...],
    notice: NoticeCode | None,
    stt_ms: int,
    tts_ms: int,
    total_ms: int,
) -> None:
    logger.info(
        "path=%s level=%s rule_ids=%s notice=%s stt_ms=%d tts_ms=%d total_ms=%d",
        path,
        level,
        ",".join(rule_ids) if rule_ids else "-",
        notice,
        stt_ms,
        tts_ms,
        total_ms,
    )


@app.post("/api/check", response_model=CheckResponse)
async def check_message(
    settings: Annotated[Settings, Depends(get_settings)],
    transcriber: Annotated[Transcriber, Depends(get_transcriber)],
    synthesizer: Annotated[Synthesizer, Depends(get_synthesizer)],
    text: Annotated[str | None, Form()] = None,
    audio: Annotated[UploadFile | None, File()] = None,
) -> CheckResponse | JSONResponse:
    """Run deterministic scam rules on typed text or transcribed voice audio."""
    total_start = time.monotonic()
    stt_ms = 0

    if text is not None and audio is not None:
        return _error_response(400, "both_inputs")
    if text is None and audio is None:
        return _error_response(400, "missing_input")

    if text is not None:
        path = "text"
        heard = text.strip()
        if not heard:
            return _error_response(400, "empty_text")
        if len(heard) > settings.max_text_chars:
            return _error_response(400, "text_too_long")
    else:
        assert audio is not None
        path = "audio"
        mime = (audio.content_type or "").strip()
        if not mime.lower().startswith("audio/"):
            return _error_response(400, "not_audio")
        audio_bytes = await audio.read()
        if len(audio_bytes) > settings.max_audio_bytes:
            return _error_response(413, "audio_too_large")

        stt_start = time.monotonic()
        try:
            transcript = await asyncio.wait_for(
                transcriber.transcribe(audio_bytes, mime),
                timeout=settings.stt_timeout_s,
            )
        except SpeechDisabled:
            stt_ms = int((time.monotonic() - stt_start) * 1000)
            total_ms = int((time.monotonic() - total_start) * 1000)
            _log_request(
                path=path,
                level=None,
                rule_ids=(),
                notice="no_key",
                stt_ms=stt_ms,
                tts_ms=0,
                total_ms=total_ms,
            )
            return CheckResponse(heard="", verdict=None, audio_base64=None, notice="no_key")
        except (SpeechError, TimeoutError):
            stt_ms = int((time.monotonic() - stt_start) * 1000)
            total_ms = int((time.monotonic() - total_start) * 1000)
            _log_request(
                path=path,
                level=None,
                rule_ids=(),
                notice="voice_down",
                stt_ms=stt_ms,
                tts_ms=0,
                total_ms=total_ms,
            )
            return CheckResponse(heard="", verdict=None, audio_base64=None, notice="voice_down")

        stt_ms = int((time.monotonic() - stt_start) * 1000)
        heard = transcript.strip()[: settings.max_text_chars].strip()
        if not heard:
            total_ms = int((time.monotonic() - total_start) * 1000)
            _log_request(
                path=path,
                level=None,
                rule_ids=(),
                notice="cant_hear",
                stt_ms=stt_ms,
                tts_ms=0,
                total_ms=total_ms,
            )
            return CheckResponse(heard="", verdict=None, audio_base64=None, notice="cant_hear")

    verdict = scam_rules.check(heard)
    audio_b64, tts_failed, tts_ms = await _synthesize_inline(verdict, settings, synthesizer)

    notice: NoticeCode | None = None
    if scam_rules.word_count(heard) <= 2:
        notice = "more_detail"
    elif tts_failed:
        notice = "voice_down"

    total_ms = int((time.monotonic() - total_start) * 1000)
    _log_request(
        path=path,
        level=verdict.level,
        rule_ids=verdict.rule_ids,
        notice=notice,
        stt_ms=stt_ms,
        tts_ms=tts_ms,
        total_ms=total_ms,
    )
    return CheckResponse(
        heard=heard,
        verdict=_verdict_to_out(verdict),
        audio_base64=audio_b64,
        notice=notice,
    )


@app.post("/api/speak", response_model=SpeakResponse)
async def speak_verdict(
    payload: SpeakRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    synthesizer: Annotated[Synthesizer, Depends(get_synthesizer)],
) -> SpeakResponse | JSONResponse:
    """Synthesize Tamil spoken verdict audio on the fallback path (ADR-0010)."""
    total_start = time.monotonic()
    trimmed = payload.text.strip()
    if not trimmed:
        return _error_response(400, "empty_text")
    if len(trimmed) > settings.max_speak_chars:
        return _error_response(400, "text_too_long")
    if not settings.spoken_reply:
        return SpeakResponse(audio_base64=None, notice=None)

    tts_start = time.monotonic()
    try:
        audio_bytes = await asyncio.wait_for(
            synthesizer.synthesize(trimmed),
            timeout=settings.tts_timeout_s,
        )
    except SpeechDisabled:
        tts_ms = int((time.monotonic() - tts_start) * 1000)
        total_ms = int((time.monotonic() - total_start) * 1000)
        _log_request(
            path="speak",
            level=None,
            rule_ids=(),
            notice="no_key",
            stt_ms=0,
            tts_ms=tts_ms,
            total_ms=total_ms,
        )
        return SpeakResponse(audio_base64=None, notice="no_key")
    except (SpeechError, TimeoutError):
        tts_ms = int((time.monotonic() - tts_start) * 1000)
        total_ms = int((time.monotonic() - total_start) * 1000)
        _log_request(
            path="speak",
            level=None,
            rule_ids=(),
            notice="voice_down",
            stt_ms=0,
            tts_ms=tts_ms,
            total_ms=total_ms,
        )
        return SpeakResponse(audio_base64=None, notice="voice_down")

    tts_ms = int((time.monotonic() - tts_start) * 1000)
    total_ms = int((time.monotonic() - total_start) * 1000)
    _log_request(
        path="speak",
        level=None,
        rule_ids=(),
        notice=None,
        stt_ms=0,
        tts_ms=tts_ms,
        total_ms=total_ms,
    )
    return SpeakResponse(
        audio_base64=base64.b64encode(audio_bytes).decode("ascii"),
        notice=None,
    )


def _verify_whatsapp_signature(raw_body: bytes, header_sig: str, app_secret: str) -> bool:
    if not header_sig.startswith("sha256="):
        return False
    expected = (
        "sha256=" + hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    )
    return hmac.compare_digest(header_sig.encode("utf-8"), expected.encode("utf-8"))


@app.get(WEBHOOK_PATH)
async def verify_whatsapp_webhook(
    settings: Annotated[Settings, Depends(get_settings)],
    hub_mode: Annotated[str, Query(alias="hub.mode")] = "",
    hub_verify_token: Annotated[str, Query(alias="hub.verify_token")] = "",
    hub_challenge: Annotated[str, Query(alias="hub.challenge")] = "",
) -> Response:
    """Handle Meta webhook verification handshake when WhatsApp is configured."""
    if not settings.whatsapp_enabled:
        return Response(status_code=404)
    if hub_mode == "subscribe" and hmac.compare_digest(
        hub_verify_token.encode("utf-8"), settings.whatsapp_verify_token.encode("utf-8")
    ):
        return PlainTextResponse(content=hub_challenge, status_code=200)
    return Response(status_code=403)


@app.post(WEBHOOK_PATH)
async def receive_whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    settings: Annotated[Settings, Depends(get_settings)],
    transcriber: Annotated[Transcriber, Depends(get_transcriber)],
    synthesizer: Annotated[Synthesizer, Depends(get_whatsapp_synthesizer)],
    wa: Annotated[WhatsAppClient | None, Depends(get_whatsapp_client)],
) -> Response:
    """Verify Meta webhook signature, deduplicate message IDs, and handle in background."""
    if not settings.whatsapp_enabled:
        return Response(status_code=404)

    raw_body = await request.body()
    signature = request.headers.get("x-hub-signature-256", "")
    if not _verify_whatsapp_signature(raw_body, signature, settings.whatsapp_app_secret):
        return Response(status_code=403)

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return _error_response(400, "invalid_request")

    if not isinstance(payload, dict):
        return JSONResponse(status_code=200, content={"status": "ok"})

    whatsapp_bot.log_statuses(payload)

    seen_ids: _SeenMessageIds = request.app.state.seen_wa_ids
    if wa is not None:
        for msg in whatsapp_bot.parse_messages(payload):
            if seen_ids.add_if_new(msg.message_id):
                background_tasks.add_task(
                    whatsapp_bot.handle_incoming,
                    msg,
                    settings,
                    transcriber,
                    synthesizer,
                    wa,
                )

    return JSONResponse(status_code=200, content={"status": "ok"})


if FRONTEND_DIST_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST_DIR, html=True), name="frontend")
