"""WhatsApp webhook message parser, Tamil reply formatter, and background handler."""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Literal

from app import scam_rules, texts_ta
from app.config import Settings
from app.speech import SpeechDisabled, SpeechError, Synthesizer, Transcriber
from app.whatsapp_client import WhatsAppClient, WhatsAppError

logger = logging.getLogger("cyber_thambi")

IncomingKind = Literal["audio", "text", "image_or_doc", "ignore", "other"]

_MEDIA_FILE_TYPES = frozenset({"image", "document", "video"})

_MAX_HEARD_EXCERPT_CHARS = 300

# Paying the electricity bill is an everyday payment, so the urgent steps need another warning sign.
_ROUTINE_PAYMENT_PRETEXTS = frozenset({"PRETEXT_EB"})


@dataclass(frozen=True)
class Incoming:
    """Normalized incoming WhatsApp message extracted from a webhook payload."""

    message_id: str
    from_number: str
    kind: IncomingKind
    text: str = ""
    media_id: str = ""
    mime: str = ""


def _parse_single_message(raw: object) -> Incoming | None:
    if not isinstance(raw, dict):
        return None
    message_id = raw.get("id")
    from_number = raw.get("from")
    if (
        not isinstance(message_id, str)
        or not message_id.strip()
        or not isinstance(from_number, str)
        or not from_number.strip()
    ):
        return None

    msg_type = raw.get("type")
    if msg_type == "audio":
        audio_obj = raw.get("audio")
        if isinstance(audio_obj, dict) and isinstance(audio_obj.get("id"), str):
            media_id = audio_obj["id"].strip()
            if media_id:
                raw_mime = audio_obj.get("mime_type")
                mime = (
                    raw_mime.strip()
                    if isinstance(raw_mime, str) and raw_mime.strip()
                    else "audio/ogg"
                )
                return Incoming(
                    message_id=message_id,
                    from_number=from_number,
                    kind="audio",
                    media_id=media_id,
                    mime=mime,
                )
        return Incoming(message_id=message_id, from_number=from_number, kind="other")

    if msg_type == "text":
        text_obj = raw.get("text")
        if isinstance(text_obj, dict) and isinstance(text_obj.get("body"), str):
            return Incoming(
                message_id=message_id,
                from_number=from_number,
                kind="text",
                text=text_obj["body"],
            )
        return Incoming(message_id=message_id, from_number=from_number, kind="other")

    if msg_type in _MEDIA_FILE_TYPES:
        return Incoming(message_id=message_id, from_number=from_number, kind="image_or_doc")

    if msg_type == "reaction":
        return Incoming(message_id=message_id, from_number=from_number, kind="ignore")

    return Incoming(message_id=message_id, from_number=from_number, kind="other")


def parse_messages(payload: dict[str, Any]) -> list[Incoming]:
    """Extract incoming messages from a Meta webhook payload, ignoring statuses and noise."""
    if not isinstance(payload, dict):
        return []
    entries = payload.get("entry")
    if not isinstance(entries, list):
        return []

    messages: list[Incoming] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        changes = entry.get("changes")
        if not isinstance(changes, list):
            continue
        for change in changes:
            if not isinstance(change, dict):
                continue
            value = change.get("value")
            if not isinstance(value, dict):
                continue
            raw_messages = value.get("messages")
            if not isinstance(raw_messages, list):
                continue
            for raw in raw_messages:
                parsed = _parse_single_message(raw)
                if parsed is not None:
                    messages.append(parsed)
    return messages


def _status_field(value: Any, limit: int = 100) -> str:
    """Return a short single-line log value, or "-" when missing or not a string/number."""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return "-"
    text = " ".join(str(value).split())[:limit]
    return text or "-"


def log_statuses(payload: dict[str, Any]) -> None:
    """Log the delivery status of outgoing messages from a Meta webhook payload.

    Only the status, error code and error title are logged. Recipient numbers, message
    ids and error details are never read, because they can identify a person.
    """
    if not isinstance(payload, dict):
        return
    entries = payload.get("entry")
    if not isinstance(entries, list):
        return
    for entry in entries:
        changes = entry.get("changes") if isinstance(entry, dict) else None
        if not isinstance(changes, list):
            continue
        for change in changes:
            value = change.get("value") if isinstance(change, dict) else None
            statuses = value.get("statuses") if isinstance(value, dict) else None
            if not isinstance(statuses, list):
                continue
            for raw in statuses:
                if not isinstance(raw, dict):
                    continue
                status = _status_field(raw.get("status"), 20)
                code = title = "-"
                errors = raw.get("errors")
                if isinstance(errors, list) and errors and isinstance(errors[0], dict):
                    code = _status_field(errors[0].get("code"), 20)
                    title = _status_field(errors[0].get("title"))
                level = logging.WARNING if status == "failed" else logging.INFO
                logger.log(
                    level,
                    "channel=whatsapp status=%s error_code=%s error_title=%s",
                    status,
                    code,
                    title,
                )


# Characters WhatsApp treats as bold, italic, strike-through or monospace markers.
_WHATSAPP_FORMAT_STRIP = str.maketrans("", "", "*_~`")


def format_reply(
    verdict: scam_rules.Verdict,
    heard: str,
    notice: str | None,
    max_chars: int = 4000,
    from_voice: bool = False,
) -> str:
    """Format a verdict into a Tamil WhatsApp text message within max_chars.

    For a voice note (from_voice), a line telling the person how to fix a mis-heard
    transcript follows the "What I heard" line. When the message says money was already
    sent and the verdict is danger or suspicious, urgent steps follow the headline.
    """
    icon = texts_ta.WA_LEVEL_ICONS[verdict.level]
    label = texts_ta.WA_LEVEL_LABELS[verdict.level]
    plain_heard = heard.translate(_WHATSAPP_FORMAT_STRIP)
    heard_excerpt = " ".join(plain_heard.strip().split())[:_MAX_HEARD_EXCERPT_CHARS]
    already_paid = scam_rules.payment_made(heard) and (
        verdict.level == "danger"
        or (
            verdict.level == "suspicious" and not set(verdict.rule_ids) <= _ROUTINE_PAYMENT_PRETEXTS
        )
    )

    def build(excerpt: str) -> str:
        heard_line = f"{texts_ta.WA_HEARD_PREFIX} {excerpt}".strip()
        if from_voice:
            heard_line = f"{heard_line}\n{texts_ta.WA_HEARD_FIX_HINT}"
        sections: list[str] = [f"{icon} *{label}*", verdict.headline_ta]
        if already_paid:
            sections.append(texts_ta.WA_ALREADY_PAID)
        sections.append(heard_line)
        if notice == "more_detail":
            sections.append(texts_ta.WA_MORE_DETAIL)
        if verdict.signs:
            sign_lines = "\n".join(f"• {sign}" for sign in verdict.signs)
            sections.append(f"{texts_ta.WA_SIGNS_TITLE}\n{sign_lines}")
        advice_lines = "\n".join(
            f"{idx}. {line}" for idx, line in enumerate(verdict.advice_ta, start=1)
        )
        sections.append(f"{texts_ta.WA_ADVICE_TITLE}\n{advice_lines}")
        sections.append(f"{texts_ta.WA_CALL_1930_LINE}\n{texts_ta.WA_REPORT_LINE}")
        sections.append(texts_ta.WA_FORWARD_LINE)
        sections.append(texts_ta.WA_PRIVACY_LINE)
        return "\n\n".join(sections)

    reply = build(heard_excerpt)
    limit = max(1, max_chars - 1)
    if len(reply) > limit and heard_excerpt:
        overflow = len(reply) - limit
        shorter = heard_excerpt[: max(0, len(heard_excerpt) - overflow)].rstrip()
        reply = build(shorter)
    if len(reply) > limit:
        reply = reply[:limit]
    return reply


_MAX_CARD_SIGNS = 2


def format_family_card(verdict: scam_rules.Verdict) -> str:
    """Build the short Tamil card a person can forward to their son or daughter.

    It names at most two warning signs from the verdict and never includes what was heard.
    """
    signs = [sign for sign in verdict.signs[:_MAX_CARD_SIGNS] if sign.strip()]
    if not signs:
        return texts_ta.WA_FAMILY_CARD_NO_SIGNS
    return texts_ta.WA_FAMILY_CARD_TEMPLATE.format(
        signs=texts_ta.WA_FAMILY_CARD_SIGNS_JOINER.join(signs)
    )


def _log_whatsapp(
    *,
    kind: IncomingKind,
    level: str | None,
    rule_ids: tuple[str, ...],
    notice: str | None,
    stt_ms: int,
    tts_ms: int,
    total_ms: int,
) -> None:
    logger.info(
        "channel=whatsapp kind=%s level=%s rule_ids=%s notice=%s stt_ms=%d tts_ms=%d total_ms=%d",
        kind,
        level,
        ",".join(rule_ids) if rule_ids else "-",
        notice,
        stt_ms,
        tts_ms,
        total_ms,
    )


async def handle_incoming(
    msg: Incoming,
    settings: Settings,
    transcriber: Transcriber,
    synthesizer: Synthesizer,
    wa: WhatsAppClient,
) -> None:
    """Process one incoming WhatsApp message without storing or logging user data."""
    total_start = time.monotonic()
    stt_ms = 0
    tts_ms = 0
    level: str | None = None
    rule_ids: tuple[str, ...] = ()
    notice: str | None = None

    try:
        if msg.kind == "ignore":
            notice = "ignored"
            return

        if msg.kind == "image_or_doc":
            notice = "media_type"
            await wa.send_text(msg.from_number, texts_ta.WA_MEDIA_TYPE_IT)
            return

        if msg.kind == "other":
            notice = "unsupported"
            await wa.send_text(msg.from_number, texts_ta.WA_UNSUPPORTED)
            return

        if msg.kind == "audio":
            try:
                audio_bytes, mime = await wa.download_media(msg.media_id)
            except WhatsAppError as exc:
                logger.error("whatsapp_media_download_error class=%s", type(exc).__name__)
                notice = "voice_down"
                await wa.send_text(msg.from_number, texts_ta.WA_VOICE_DOWN)
                return
            stt_start = time.monotonic()
            try:
                transcript = await asyncio.wait_for(
                    transcriber.transcribe(audio_bytes, mime),
                    timeout=settings.stt_timeout_s,
                )
            except (SpeechError, TimeoutError):
                stt_ms = int((time.monotonic() - stt_start) * 1000)
                notice = "voice_down"
                await wa.send_text(msg.from_number, texts_ta.WA_VOICE_DOWN)
                return
            stt_ms = int((time.monotonic() - stt_start) * 1000)
            heard = transcript.strip()[: settings.max_text_chars].strip()
            if not heard:
                notice = "cant_hear"
                await wa.send_text(msg.from_number, texts_ta.WA_CANT_HEAR)
                return
        else:
            heard = msg.text.strip()[: settings.max_text_chars].strip()
            if not heard:
                await wa.send_text(msg.from_number, texts_ta.WA_UNSUPPORTED)
                return

        if scam_rules.is_greeting(heard):
            notice = "greeting"
            await wa.send_text(msg.from_number, texts_ta.WA_WELCOME)
            return

        verdict = scam_rules.check(heard)
        if verdict.level == "not_sure" and not scam_rules.has_call_context(heard):
            notice = "off_topic"
            await wa.send_text(msg.from_number, texts_ta.WA_OFF_TOPIC)
            return

        level = verdict.level
        rule_ids = verdict.rule_ids
        if scam_rules.word_count(heard) <= 2:
            notice = "more_detail"

        reply_text = format_reply(
            verdict,
            heard,
            notice,
            max_chars=settings.whatsapp_reply_max_chars,
            from_voice=msg.kind == "audio",
        )
        await wa.send_text(msg.from_number, reply_text)
        if verdict.level == "danger":
            try:
                await wa.send_text(msg.from_number, format_family_card(verdict))
            except WhatsAppError as exc:
                logger.error("whatsapp_family_card_send_error class=%s", type(exc).__name__)
        if not settings.spoken_reply:
            return

        tts_start = time.monotonic()
        try:
            mp3_bytes = await asyncio.wait_for(
                synthesizer.synthesize(verdict.spoken_ta),
                timeout=settings.tts_timeout_s,
            )
        except (SpeechDisabled, SpeechError, TimeoutError):
            tts_ms = int((time.monotonic() - tts_start) * 1000)
            return
        tts_ms = int((time.monotonic() - tts_start) * 1000)

        try:
            media_id = await wa.upload_media(mp3_bytes, "audio/mpeg")
            await wa.send_audio(msg.from_number, media_id)
        except WhatsAppError as exc:
            logger.error("whatsapp_audio_send_error class=%s", type(exc).__name__)
    except Exception as exc:
        logger.error("whatsapp_handler_error class=%s", type(exc).__name__)
    finally:
        total_ms = int((time.monotonic() - total_start) * 1000)
        _log_whatsapp(
            kind=msg.kind,
            level=level,
            rule_ids=rule_ids,
            notice=notice,
            stt_ms=stt_ms,
            tts_ms=tts_ms,
            total_ms=total_ms,
        )
