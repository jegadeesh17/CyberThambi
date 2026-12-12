"""WhatsApp webhook message parser, Tamil reply formatter, and background handler."""

import asyncio
import logging
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal

from app import reply_language, scam_rules, texts_en, texts_ta
from app.config import Settings
from app.speech import TAMIL_LANGUAGE_CODE, SpeechDisabled, SpeechError, Synthesizer, Transcriber
from app.whatsapp_client import WhatsAppClient, WhatsAppError

logger = logging.getLogger("cyber_thambi")

IncomingKind = Literal["audio", "text", "image_or_doc", "ignore", "other"]
ReplyLang = reply_language.ReplyLang
VerdictLang = Literal["ta", "en"]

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


def _iter_webhook_values(payload: Any) -> Iterator[dict[str, Any]]:
    """Yield each entry[].changes[].value dict of a Meta webhook payload, skipping bad parts."""
    if not isinstance(payload, dict):
        return
    entries = payload.get("entry")
    if not isinstance(entries, list):
        return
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
            if isinstance(value, dict):
                yield value


def parse_messages(payload: dict[str, Any]) -> list[Incoming]:
    """Extract incoming messages from a Meta webhook payload, ignoring statuses and noise."""
    messages: list[Incoming] = []
    for value in _iter_webhook_values(payload):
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
    for value in _iter_webhook_values(payload):
        statuses = value.get("statuses")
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


def _signs_for(verdict: scam_rules.Verdict, lang: VerdictLang) -> list[str]:
    """Return the verdict's warning signs in the reply language."""
    if lang == "en":
        return [texts_en.SIGNS[rid] for rid in verdict.rule_ids if rid in texts_en.SIGNS]
    return list(verdict.signs)


def format_reply(
    verdict: scam_rules.Verdict,
    heard: str,
    notice: str | None,
    max_chars: int = 4000,
    from_voice: bool = False,
    lang: VerdictLang = "ta",
) -> str:
    """Format a verdict into a WhatsApp text message in Tamil or English within max_chars.

    For a voice note (from_voice), a line telling the person how to fix a mis-heard
    transcript follows the "What I heard" line. When the message says money was already
    sent and the verdict is danger or suspicious, urgent steps follow the headline.
    """
    t = texts_en if lang == "en" else texts_ta
    icon = texts_ta.WA_LEVEL_ICONS[verdict.level]
    label = t.WA_LEVEL_LABELS[verdict.level]
    headline = texts_en.HEADLINES[verdict.level] if lang == "en" else verdict.headline_ta
    advice = (
        scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en)
        if lang == "en"
        else verdict.advice_ta
    )
    signs = _signs_for(verdict, lang)
    plain_heard = heard.translate(_WHATSAPP_FORMAT_STRIP)
    heard_excerpt = " ".join(plain_heard.strip().split())[:_MAX_HEARD_EXCERPT_CHARS]
    already_paid = scam_rules.payment_made(heard) and (
        verdict.level == "danger"
        or (
            verdict.level == "suspicious" and not set(verdict.rule_ids) <= _ROUTINE_PAYMENT_PRETEXTS
        )
    )

    def build(excerpt: str) -> str:
        heard_line = f"{t.WA_HEARD_PREFIX} {excerpt}".strip()
        if from_voice:
            heard_line = f"{heard_line}\n{t.WA_HEARD_FIX_HINT}"
        sections: list[str] = [f"{icon} *{label}*", headline]
        if already_paid:
            sections.append(t.WA_ALREADY_PAID)
        sections.append(heard_line)
        if notice == "more_detail":
            sections.append(t.WA_MORE_DETAIL)
        if signs:
            sign_lines = "\n".join(f"• {sign}" for sign in signs)
            sections.append(f"{t.WA_SIGNS_TITLE}\n{sign_lines}")
        advice_lines = "\n".join(f"{idx}. {line}" for idx, line in enumerate(advice, start=1))
        sections.append(f"{t.WA_ADVICE_TITLE}\n{advice_lines}")
        sections.append(f"{t.WA_CALL_1930_LINE}\n{t.WA_REPORT_LINE}")
        sections.append(t.WA_FORWARD_LINE)
        sections.append(t.WA_PRIVACY_LINE)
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


def build_spoken_en(verdict: scam_rules.Verdict) -> str:
    """Build the short English text read aloud: headline, up to 3 signs, first advice line.

    Drops signs one at a time if the text would reach 400 characters, and cuts the
    result to fit as a last resort.
    """
    headline = texts_en.HEADLINES[verdict.level]
    first_advice = scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en)[0]
    return scam_rules.build_spoken_text(
        headline, _signs_for(verdict, "en"), (first_advice,), texts_en
    )


_MAX_CARD_SIGNS = 2


def format_family_card(verdict: scam_rules.Verdict, lang: VerdictLang = "ta") -> str:
    """Build the short card, in Tamil or English, a person can forward to their son or daughter.

    It names at most two warning signs from the verdict and never includes what was heard.
    """
    t = texts_en if lang == "en" else texts_ta
    signs = [sign for sign in _signs_for(verdict, lang)[:_MAX_CARD_SIGNS] if sign.strip()]
    if not signs:
        return t.WA_FAMILY_CARD_NO_SIGNS
    return t.WA_FAMILY_CARD_TEMPLATE.format(signs=t.WA_FAMILY_CARD_SIGNS_JOINER.join(signs))


# A language code like "ta-IN"; anything else is logged as "none".
_LOGGABLE_LANG_CODE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?")


_REASON_CODE = re.compile(r"[a-z0-9_]{1,40}")


def _reason_code(exc: Exception) -> str:
    """Return a speech error's fixed reason code (like tts_http_500), or "tts_error"."""
    message = str(exc)
    return message if _REASON_CODE.fullmatch(message) else "tts_error"


def _log_whatsapp(
    *,
    kind: IncomingKind,
    level: str | None,
    rule_ids: tuple[str, ...],
    notice: str | None,
    stt_ms: int,
    tts_ms: int,
    total_ms: int,
    reply_lang: ReplyLang | None = None,
    lang_code: str | None = None,
    lang_p: float | None = None,
) -> None:
    code = lang_code if lang_code and _LOGGABLE_LANG_CODE.fullmatch(lang_code) else None
    logger.info(
        "channel=whatsapp kind=%s level=%s rule_ids=%s notice=%s reply_lang=%s lang_code=%s "
        "lang_p=%s stt_ms=%d tts_ms=%d total_ms=%d",
        kind,
        level,
        ",".join(rule_ids) if rule_ids else "-",
        notice,
        reply_lang or "none",
        code or "none",
        f"{lang_p:.2f}" if lang_p is not None else "none",
        stt_ms,
        tts_ms,
        total_ms,
    )


@dataclass
class _HandlerState:
    """What handle_incoming logs at the end, kept outside the helpers so it survives an error."""

    level: str | None = None
    rule_ids: tuple[str, ...] = ()
    notice: str | None = None
    reply_lang: ReplyLang | None = None
    lang_code: str | None = None
    lang_p: float | None = None
    stt_ms: int = 0
    tts_ms: int = 0


async def _transcribe_incoming(
    msg: Incoming,
    settings: Settings,
    transcriber: Transcriber,
    wa: WhatsAppClient,
    state: _HandlerState,
) -> str | None:
    """Download and transcribe a voice note, recording language and timing in state.

    Returns the heard text, or None after sending the matching failure reply.
    """
    try:
        audio_bytes, mime = await wa.download_media(msg.media_id)
    except WhatsAppError as exc:
        logger.error("whatsapp_media_download_error class=%s", type(exc).__name__)
        state.notice = "voice_down"
        await wa.send_text(msg.from_number, texts_ta.WA_VOICE_DOWN)
        return None
    stt_start = time.monotonic()
    try:
        transcript = await asyncio.wait_for(
            transcriber.transcribe_detect(audio_bytes, mime),
            timeout=settings.stt_timeout_s,
        )
    except (SpeechError, TimeoutError):
        state.stt_ms = int((time.monotonic() - stt_start) * 1000)
        state.notice = "voice_down"
        await wa.send_text(msg.from_number, texts_ta.WA_VOICE_DOWN)
        return None
    state.stt_ms = int((time.monotonic() - stt_start) * 1000)
    heard = transcript.text.strip()[: settings.max_text_chars].strip()
    if not heard:
        state.notice = "cant_hear"
        await wa.send_text(msg.from_number, texts_ta.WA_CANT_HEAR)
        return None
    state.lang_code = transcript.language_code
    state.lang_p = transcript.language_probability
    state.reply_lang = reply_language.from_voice(state.lang_code, state.lang_p)
    return heard


async def _send_voice_reply(
    msg: Incoming,
    settings: Settings,
    synthesizer: Synthesizer,
    wa: WhatsAppClient,
    verdict: scam_rules.Verdict,
    lang: VerdictLang,
    state: _HandlerState,
) -> None:
    """Speak the verdict back as a voice note, recording the synthesis time in state."""
    if lang == "en":
        spoken_text, spoken_code = build_spoken_en(verdict), "en-IN"
    else:
        spoken_text, spoken_code = verdict.spoken_ta, TAMIL_LANGUAGE_CODE
    tts_start = time.monotonic()
    try:
        mp3_bytes = await asyncio.wait_for(
            synthesizer.synthesize(spoken_text, spoken_code),
            timeout=settings.tts_timeout_s,
        )
    except (SpeechDisabled, SpeechError, TimeoutError) as exc:
        state.tts_ms = int((time.monotonic() - tts_start) * 1000)
        reason = "tts_timeout" if isinstance(exc, TimeoutError) else _reason_code(exc)
        logger.warning("whatsapp_tts_failed reason=%s", reason)
        return
    state.tts_ms = int((time.monotonic() - tts_start) * 1000)

    try:
        media_id = await wa.upload_media(mp3_bytes, "audio/mpeg")
        await wa.send_audio(msg.from_number, media_id)
    except WhatsAppError as exc:
        logger.error("whatsapp_audio_send_error class=%s", type(exc).__name__)


async def handle_incoming(
    msg: Incoming,
    settings: Settings,
    transcriber: Transcriber,
    synthesizer: Synthesizer,
    wa: WhatsAppClient,
) -> None:
    """Process one incoming WhatsApp message without storing or logging user data."""
    total_start = time.monotonic()
    state = _HandlerState()

    try:
        if msg.kind == "ignore":
            state.notice = "ignored"
            return

        if msg.kind == "image_or_doc":
            state.notice = "media_type"
            await wa.send_text(msg.from_number, texts_ta.WA_MEDIA_TYPE_IT)
            return

        if msg.kind == "other":
            state.notice = "unsupported"
            await wa.send_text(msg.from_number, texts_ta.WA_UNSUPPORTED)
            return

        if msg.kind == "audio":
            heard = await _transcribe_incoming(msg, settings, transcriber, wa, state)
            if heard is None:
                return
        else:
            heard = msg.text.strip()[: settings.max_text_chars].strip()
            if not heard:
                state.notice = "unsupported"
                await wa.send_text(msg.from_number, texts_ta.WA_UNSUPPORTED)
                return
            state.reply_lang = reply_language.from_text(heard)

        if scam_rules.is_greeting(heard):
            state.notice = "greeting"
            await wa.send_text(msg.from_number, texts_ta.WA_WELCOME)
            return

        if state.reply_lang == "unsupported":
            state.notice = "lang_unsupported"
            await wa.send_text(msg.from_number, texts_ta.WA_LANG_UNSUPPORTED)
            return
        lang: VerdictLang = "en" if state.reply_lang == "en" else "ta"

        verdict = scam_rules.check(heard)
        if verdict.level == "not_sure" and not scam_rules.has_call_context(heard):
            state.notice = "off_topic"
            off_topic = texts_en.WA_OFF_TOPIC if lang == "en" else texts_ta.WA_OFF_TOPIC
            await wa.send_text(msg.from_number, off_topic)
            return

        state.level = verdict.level
        state.rule_ids = verdict.rule_ids
        if scam_rules.word_count(heard) <= 2:
            state.notice = "more_detail"

        reply_text = format_reply(
            verdict,
            heard,
            state.notice,
            max_chars=settings.whatsapp_reply_max_chars,
            from_voice=msg.kind == "audio",
            lang=lang,
        )
        await wa.send_text(msg.from_number, reply_text)
        if verdict.level == "danger":
            try:
                await wa.send_text(msg.from_number, format_family_card(verdict, lang))
            except WhatsAppError as exc:
                logger.error("whatsapp_family_card_send_error class=%s", type(exc).__name__)
        # A spoken reply goes only to people who sent a voice note, after the text and card.
        if not settings.spoken_reply or msg.kind != "audio":
            return
        await _send_voice_reply(msg, settings, synthesizer, wa, verdict, lang, state)
    except Exception as exc:
        logger.error("whatsapp_handler_error class=%s", type(exc).__name__)
    finally:
        total_ms = int((time.monotonic() - total_start) * 1000)
        _log_whatsapp(
            kind=msg.kind,
            level=state.level,
            rule_ids=state.rule_ids,
            notice=state.notice,
            stt_ms=state.stt_ms,
            tts_ms=state.tts_ms,
            total_ms=total_ms,
            reply_lang=state.reply_lang,
            lang_code=state.lang_code,
            lang_p=state.lang_p,
        )
