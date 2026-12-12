import asyncio
import logging

import pytest
from app import scam_rules, texts_en, texts_ta, whatsapp_bot
from app.config import Settings
from app.speech import DisabledSpeech, SpeechError, Transcript
from app.whatsapp_client import WhatsAppError
from fakes import FakeSynthesizer, FakeTranscriber, FakeWhatsAppClient

FORBIDDEN_SAFE_WORDS = ("safe", "பாதுகாப்பானது", "paadhugaappu")


def test_parse_messages_handles_real_payload_statuses_and_garbage() -> None:
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            "not-a-dict",
            {
                "changes": [
                    {
                        "value": {
                            "statuses": [{"id": "wamid.status", "status": "delivered"}],
                            "messages": [
                                {
                                    "id": "wamid.aud1",
                                    "from": "919876543210",
                                    "type": "audio",
                                    "audio": {
                                        "id": "media-aud-1",
                                        "mime_type": "audio/ogg; codecs=opus",
                                        "voice": True,
                                    },
                                },
                                {
                                    "id": "wamid.txt1",
                                    "from": "919876543211",
                                    "type": "text",
                                    "text": {"body": "OTP sollunga"},
                                },
                                {
                                    "id": "wamid.img1",
                                    "from": "919876543212",
                                    "type": "image",
                                    "image": {"id": "img-1"},
                                },
                                {"broken": "no id or from"},
                            ],
                        }
                    }
                ]
            },
        ],
    }

    parsed = whatsapp_bot.parse_messages(payload)
    assert parsed == [
        whatsapp_bot.Incoming(
            message_id="wamid.aud1",
            from_number="919876543210",
            kind="audio",
            text="",
            media_id="media-aud-1",
            mime="audio/ogg; codecs=opus",
        ),
        whatsapp_bot.Incoming(
            message_id="wamid.txt1",
            from_number="919876543211",
            kind="text",
            text="OTP sollunga",
            media_id="",
            mime="",
        ),
        whatsapp_bot.Incoming(
            message_id="wamid.img1",
            from_number="919876543212",
            kind="image_or_doc",
            text="",
            media_id="",
            mime="",
        ),
    ]

    status_only = {"entry": [{"changes": [{"value": {"statuses": [{"id": "s1"}]}}]}]}
    assert whatsapp_bot.parse_messages(status_only) == []
    assert whatsapp_bot.parse_messages({"unexpected": 123}) == []


@pytest.mark.parametrize(
    "sample_text",
    [
        "Digital arrest warrant CBI",
        "EB bill due today",
        "Amma nalla irukkeengala?",
    ],
)
def test_format_reply_all_levels_contain_no_safe_words_and_fit_limit(sample_text: str) -> None:
    verdict = scam_rules.check(sample_text)
    reply = whatsapp_bot.format_reply(verdict, sample_text + " " + ("x" * 500), "more_detail")
    assert len(reply) < 4000
    assert f"*{texts_ta.WA_LEVEL_LABELS[verdict.level]}*" in reply
    assert verdict.headline_ta in reply
    assert texts_ta.WA_MORE_DETAIL in reply
    assert "https://cybercrime.gov.in" in reply
    assert texts_ta.WA_FORWARD_LINE in reply
    assert texts_ta.WA_PRIVACY_LINE in reply
    assert "🟢" not in reply
    folded = reply.casefold()
    for word in FORBIDDEN_SAFE_WORDS:
        assert word not in folded


def test_format_reply_strips_whatsapp_formatting_from_heard_excerpt() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    reply = whatsapp_bot.format_reply(verdict, "*pay now* _urgent_ ~old~ `code` OTP", None)
    heard_line = next(
        line for line in reply.splitlines() if line.startswith(texts_ta.WA_HEARD_PREFIX)
    )
    assert heard_line == f"{texts_ta.WA_HEARD_PREFIX} pay now urgent old code OTP"


def test_handle_incoming_voice_note_order_transcribe_then_text_then_audio() -> None:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    transcriber = FakeTranscriber("Bank KYC blocked share OTP now")
    synthesizer = FakeSynthesizer(b"ID3mp3")
    wa = FakeWhatsAppClient(
        download_result=(b"ogg-bytes", "audio/ogg; codecs=opus"),
        upload_result="wa-mp3-id",
    )
    msg = whatsapp_bot.Incoming(
        message_id="wamid.1",
        from_number="919876543210",
        kind="audio",
        media_id="in-media-1",
        mime="audio/ogg; codecs=opus",
    )

    asyncio.run(whatsapp_bot.handle_incoming(msg, settings, transcriber, synthesizer, wa))

    assert [name for name, _ in wa.calls] == [
        "download_media",
        "send_text",
        "send_text",
        "upload_media",
        "send_audio",
    ]
    assert transcriber.calls == [(b"ogg-bytes", "audio/ogg; codecs=opus")]
    sent_to, sent_body = wa.calls[1][1]
    assert sent_to == "919876543210"
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(sent_body)
    assert wa.calls[3][1] == (b"ID3mp3", "audio/mpeg")
    assert wa.calls[4][1] == ("919876543210", "wa-mp3-id")


def test_handle_incoming_typed_message_gets_text_and_card_but_no_audio() -> None:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    transcriber = FakeTranscriber("unused")
    synthesizer = FakeSynthesizer(b"ID3mp3")
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming(
        message_id="wamid.2",
        from_number="919876543210",
        kind="text",
        text="Digital arrest CBI call",
    )

    asyncio.run(whatsapp_bot.handle_incoming(msg, settings, transcriber, synthesizer, wa))

    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    assert synthesizer.calls == []
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa.calls[0][1][1])


def test_handle_incoming_empty_transcript_sends_cant_hear() -> None:
    settings = Settings(sarvam_api_key="live-key")
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("w1", "919876543210", "audio", media_id="m1", mime="audio/ogg")

    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg, settings, FakeTranscriber("   "), FakeSynthesizer(b"mp3"), wa
        )
    )
    assert wa.calls == [
        ("download_media", ("m1",)),
        ("send_text", ("919876543210", texts_ta.WA_CANT_HEAR)),
    ]


def test_handle_incoming_stt_timeout_sends_voice_down() -> None:
    settings = Settings(sarvam_api_key="live-key", stt_timeout_s=0.05)
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("w1", "919876543210", "audio", media_id="m1", mime="audio/ogg")

    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg,
            settings,
            FakeTranscriber("ignored", delay_s=0.2),
            FakeSynthesizer(b"mp3"),
            wa,
        )
    )
    assert wa.calls == [
        ("download_media", ("m1",)),
        ("send_text", ("919876543210", texts_ta.WA_VOICE_DOWN)),
    ]


def test_handle_incoming_tts_failure_sends_text_only() -> None:
    settings = Settings(sarvam_api_key="live-key")
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("w1", "919876543210", "text", text="OTP sollunga urgent")

    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg,
            settings,
            FakeTranscriber(""),
            FakeSynthesizer(SpeechError("tts failed")),
            wa,
        )
    )
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]


def test_handle_incoming_disabled_speech_audio_and_text_paths() -> None:
    settings = Settings()
    disabled = DisabledSpeech()

    wa_audio = FakeWhatsAppClient()
    audio_msg = whatsapp_bot.Incoming(
        "w1", "919876543210", "audio", media_id="m1", mime="audio/ogg"
    )
    asyncio.run(whatsapp_bot.handle_incoming(audio_msg, settings, disabled, disabled, wa_audio))
    assert wa_audio.calls == [
        ("download_media", ("m1",)),
        ("send_text", ("919876543210", texts_ta.WA_VOICE_DOWN)),
    ]

    wa_text = FakeWhatsAppClient()
    text_msg = whatsapp_bot.Incoming("w2", "919876543210", "text", text="Bank KYC OTP urgent")
    asyncio.run(whatsapp_bot.handle_incoming(text_msg, settings, disabled, disabled, wa_text))
    assert [name for name, _ in wa_text.calls] == ["send_text", "send_text"]
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa_text.calls[0][1][1])


def test_handle_incoming_other_kind_and_swallows_whatsapp_errors() -> None:
    settings = Settings()
    disabled = DisabledSpeech()

    wa_other = FakeWhatsAppClient()
    other_msg = whatsapp_bot.Incoming("w3", "919876543210", "other")
    asyncio.run(whatsapp_bot.handle_incoming(other_msg, settings, disabled, disabled, wa_other))
    assert wa_other.calls == [("send_text", ("919876543210", texts_ta.WA_UNSUPPORTED))]

    wa_broken = FakeWhatsAppClient(send_text_error=WhatsAppError("wa_send_text_http_500"))
    asyncio.run(whatsapp_bot.handle_incoming(other_msg, settings, disabled, disabled, wa_broken))


def _parse_one(msg_type: str, body: dict[str, object] | None = None) -> whatsapp_bot.Incoming:
    raw: dict[str, object] = {"id": "wamid.x", "from": "919876543210", "type": msg_type}
    if body is not None:
        raw[msg_type] = body
    payload = {"entry": [{"changes": [{"value": {"messages": [raw]}}]}]}
    parsed = whatsapp_bot.parse_messages(payload)
    assert len(parsed) == 1
    return parsed[0]


@pytest.mark.parametrize("msg_type", ["image", "document", "video"])
def test_image_document_and_video_parse_as_image_or_doc(msg_type: str) -> None:
    assert _parse_one(msg_type, {"id": "m1"}).kind == "image_or_doc"


def test_reaction_parses_as_ignore() -> None:
    assert _parse_one("reaction", {"message_id": "wamid.y", "emoji": "\U0001f44d"}).kind == "ignore"


@pytest.mark.parametrize("msg_type", ["sticker", "location", "contacts", "interactive", "button"])
def test_sticker_location_contacts_and_other_types_parse_as_other(msg_type: str) -> None:
    assert _parse_one(msg_type, {}).kind == "other"


def _run_kind(kind: str, wa: FakeWhatsAppClient) -> None:
    settings = Settings(sarvam_api_key="live-key")
    transcriber = FakeTranscriber("should not be used")
    msg = whatsapp_bot.Incoming("wamid.k", "919876543210", kind)  # type: ignore[arg-type]
    asyncio.run(
        whatsapp_bot.handle_incoming(msg, settings, transcriber, FakeSynthesizer(b"mp3"), wa)
    )
    assert transcriber.calls == []


def test_reaction_gets_no_message_no_download_and_no_transcription() -> None:
    wa = FakeWhatsAppClient()
    _run_kind("ignore", wa)
    assert wa.calls == []


@pytest.mark.parametrize("msg_type", ["image", "document", "video"])
def test_image_document_and_video_get_the_type_or_say_it_message(msg_type: str) -> None:
    wa = FakeWhatsAppClient()
    msg = _parse_one(msg_type, {"id": "m1"})
    settings = Settings(sarvam_api_key="live-key")
    transcriber = FakeTranscriber("should not be used")
    asyncio.run(
        whatsapp_bot.handle_incoming(msg, settings, transcriber, FakeSynthesizer(b"mp3"), wa)
    )
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_MEDIA_TYPE_IT))]
    assert transcriber.calls == []


def test_sticker_still_gets_the_unsupported_message() -> None:
    wa = FakeWhatsAppClient()
    msg = _parse_one("sticker", {"id": "s1"})
    disabled = DisabledSpeech()
    asyncio.run(whatsapp_bot.handle_incoming(msg, Settings(), disabled, disabled, wa))
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_UNSUPPORTED))]


def test_media_type_text_is_tamil_and_has_no_safe_word() -> None:
    text = texts_ta.WA_MEDIA_TYPE_IT
    assert any("஀" <= ch <= "௿" for ch in text)
    assert text != texts_ta.WA_UNSUPPORTED
    assert not any(word in text.lower() for word in FORBIDDEN_SAFE_WORDS)


def test_ignored_media_and_unsupported_kinds_log_a_reason_code_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    _run_kind("ignore", FakeWhatsAppClient())
    _run_kind("image_or_doc", FakeWhatsAppClient())
    _run_kind("other", FakeWhatsAppClient())
    logs = [r.getMessage() for r in caplog.records if "channel=whatsapp" in r.getMessage()]
    assert len(logs) == 3
    assert "kind=ignore" in logs[0] and "notice=ignored" in logs[0]
    assert "kind=image_or_doc" in logs[1] and "notice=media_type" in logs[1]
    assert "kind=other" in logs[2] and "notice=unsupported" in logs[2]
    assert all("919876543210" not in line and "wamid" not in line for line in logs)


def test_handle_incoming_download_media_failure_sends_voice_down() -> None:
    settings = Settings(sarvam_api_key="live-key")
    wa = FakeWhatsAppClient(download_result=WhatsAppError("wa_media_too_large"))
    msg = whatsapp_bot.Incoming("w4", "919876543210", "audio", media_id="m-big", mime="audio/ogg")

    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg,
            settings,
            FakeTranscriber("unused"),
            FakeSynthesizer(b"mp3"),
            wa,
        )
    )
    assert wa.calls == [
        ("download_media", ("m-big",)),
        ("send_text", ("919876543210", texts_ta.WA_VOICE_DOWN)),
    ]


def test_handle_incoming_download_and_send_text_failure_ends_silently() -> None:
    settings = Settings(sarvam_api_key="live-key")
    wa = FakeWhatsAppClient(
        download_result=WhatsAppError("wa_media_meta_http_500"),
        send_text_error=WhatsAppError("wa_send_text_http_500"),
    )
    msg = whatsapp_bot.Incoming("w5", "919876543210", "audio", media_id="m-err", mime="audio/ogg")

    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg,
            settings,
            FakeTranscriber("unused"),
            FakeSynthesizer(b"mp3"),
            wa,
        )
    )
    assert wa.calls == [
        ("download_media", ("m-err",)),
        ("send_text", ("919876543210", texts_ta.WA_VOICE_DOWN)),
    ]


def test_whatsapp_privacy_logs_never_contain_number_ids_text_or_audio(
    caplog: pytest.LogCaptureFixture,
) -> None:
    phone_secret = "919876500112"
    msg_id_secret = "wamid.SECRET_ID_999"
    media_id_secret = "MEDIA_SECRET_ID_888"
    text_secret = "SECRET_WA_TEXT_AADHAAR_OTP"
    transcript_secret = "SECRET_WA_TRANSCRIPT_BANK_KYC_OTP"
    audio_bytes = b"SECRET_AUDIO_OGG_BYTES"

    caplog.set_level(logging.DEBUG)
    settings = Settings(sarvam_api_key="live-key")
    wa = FakeWhatsAppClient(download_result=(audio_bytes, "audio/ogg; codecs=opus"))

    asyncio.run(
        whatsapp_bot.handle_incoming(
            whatsapp_bot.Incoming(
                message_id=msg_id_secret,
                from_number=phone_secret,
                kind="audio",
                media_id=media_id_secret,
                mime="audio/ogg; codecs=opus",
            ),
            settings,
            FakeTranscriber(transcript_secret),
            FakeSynthesizer(b"ID3SECRET"),
            wa,
        )
    )
    asyncio.run(
        whatsapp_bot.handle_incoming(
            whatsapp_bot.Incoming(
                message_id=msg_id_secret,
                from_number=phone_secret,
                kind="text",
                text=text_secret,
            ),
            settings,
            FakeTranscriber(""),
            FakeSynthesizer(b"ID3SECRET"),
            wa,
        )
    )

    all_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "channel=whatsapp" in all_logs
    for forbidden in (
        phone_secret,
        msg_id_secret,
        media_id_secret,
        text_secret,
        transcript_secret,
        audio_bytes.decode("ascii"),
    ):
        assert forbidden not in all_logs


def _status_payload(statuses: list) -> dict:
    return {"entry": [{"changes": [{"value": {"statuses": statuses}}]}]}


def test_log_statuses_failed_logs_code_and_title_at_warning_without_identifiers(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="cyber_thambi")
    whatsapp_bot.log_statuses(
        _status_payload(
            [
                {
                    "id": "wamid.SECRETID",
                    "status": "failed",
                    "recipient_id": "919876543210",
                    "errors": [
                        {
                            "code": 131030,
                            "title": "Recipient phone number not in allowed list",
                            "error_data": {"details": "919876543210 is not allowed"},
                        }
                    ],
                }
            ]
        )
    )
    records = [r for r in caplog.records if r.name == "cyber_thambi"]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    line = records[0].getMessage()
    assert line == (
        "channel=whatsapp status=failed error_code=131030 "
        "error_title=Recipient phone number not in allowed list"
    )
    assert "919876543210" not in line
    assert "SECRETID" not in line


def test_log_statuses_delivered_logs_at_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="cyber_thambi")
    whatsapp_bot.log_statuses(
        _status_payload([{"id": "wamid.X", "status": "delivered", "recipient_id": "9198"}])
    )
    records = [r for r in caplog.records if r.name == "cyber_thambi"]
    assert [r.levelno for r in records] == [logging.INFO]
    assert records[0].getMessage() == "channel=whatsapp status=delivered error_code=- error_title=-"


def test_log_statuses_ignores_garbage(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="cyber_thambi")
    for payload in (
        None,
        [],
        "x",
        {},
        {"entry": "x"},
        {"entry": [None, 3, {"changes": "x"}, {"changes": [None, {"value": 1}]}]},
        _status_payload("x"),
        _status_payload([None, 5, "s", {"status": {"a": 1}, "errors": "bad"}]),
        _status_payload([{"status": "failed", "errors": [None]}]),
    ):
        whatsapp_bot.log_statuses(payload)  # type: ignore[arg-type]
    lines = [r.getMessage() for r in caplog.records if r.name == "cyber_thambi"]
    assert lines == [
        "channel=whatsapp status=- error_code=- error_title=-",
        "channel=whatsapp status=failed error_code=- error_title=-",
    ]


def test_handle_incoming_spoken_reply_off_sends_text_only() -> None:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=False)
    synthesizer = FakeSynthesizer(b"ID3mp3")
    wa = FakeWhatsAppClient(download_result=(b"ogg-bytes", "audio/ogg; codecs=opus"))
    transcriber = FakeTranscriber("Bank KYC blocked share OTP now")
    voice_msg = whatsapp_bot.Incoming(
        message_id="wamid.off1",
        from_number="919876543210",
        kind="audio",
        media_id="in-media-2",
        mime="audio/ogg; codecs=opus",
    )

    asyncio.run(whatsapp_bot.handle_incoming(voice_msg, settings, transcriber, synthesizer, wa))

    assert [name for name, _ in wa.calls] == ["download_media", "send_text", "send_text"]
    assert transcriber.calls == [(b"ogg-bytes", "audio/ogg; codecs=opus")]
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa.calls[1][1][1])
    assert synthesizer.calls == []

    wa_text = FakeWhatsAppClient()
    text_msg = whatsapp_bot.Incoming(
        message_id="wamid.off2",
        from_number="919876543210",
        kind="text",
        text="Digital arrest CBI call",
    )
    asyncio.run(whatsapp_bot.handle_incoming(text_msg, settings, transcriber, synthesizer, wa_text))
    assert [name for name, _ in wa_text.calls] == ["send_text", "send_text"]
    assert synthesizer.calls == []


def _run_text(
    text: str, *, spoken_reply: bool = True
) -> tuple[FakeWhatsAppClient, FakeSynthesizer]:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=spoken_reply)
    synthesizer = FakeSynthesizer(b"ID3mp3")
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("wamid.t", "919876543210", "text", text=text)
    asyncio.run(
        whatsapp_bot.handle_incoming(msg, settings, FakeTranscriber("unused"), synthesizer, wa)
    )
    return wa, synthesizer


@pytest.mark.parametrize("greeting", ["வணக்கம்", "hi", "Hello", "vanakkam"])
def test_greeting_gets_welcome_only_without_verdict_or_audio(greeting: str) -> None:
    wa, synthesizer = _run_text(greeting, spoken_reply=True)
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_WELCOME))]
    assert synthesizer.calls == []


def test_greeting_sent_as_voice_note_gets_welcome_only() -> None:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    wa = FakeWhatsAppClient()
    msg = whatsapp_bot.Incoming("w1", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    synthesizer = FakeSynthesizer(b"mp3")
    asyncio.run(
        whatsapp_bot.handle_incoming(msg, settings, FakeTranscriber("வணக்கம்"), synthesizer, wa)
    )
    assert [name for name, _ in wa.calls] == ["download_media", "send_text"]
    assert wa.calls[1][1] == ("919876543210", texts_ta.WA_WELCOME)
    assert synthesizer.calls == []


@pytest.mark.parametrize(
    ("off_topic", "expected"),
    [
        ("இன்னைக்கு ரொம்ப வெயில், பேரன் கல்யாணம் அடுத்த வாரம்", texts_ta.WA_OFF_TOPIC),
        ("The weather is very hot today", texts_en.WA_OFF_TOPIC),
    ],
)
def test_message_without_call_context_gets_off_topic_prompt_only(
    off_topic: str, expected: str
) -> None:
    wa, synthesizer = _run_text(off_topic, spoken_reply=True)
    assert wa.calls == [("send_text", ("919876543210", expected))]
    assert synthesizer.calls == []


def test_greeting_followed_by_scam_description_keeps_the_normal_verdict() -> None:
    wa, _ = _run_text("hi, bank la irunthu call pannanga OTP kettanga", spoken_reply=False)
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    body = str(wa.calls[0][1][1])
    assert body not in (texts_ta.WA_WELCOME, texts_ta.WA_OFF_TOPIC)
    assert texts_ta.WA_HEARD_PREFIX in body


def test_harmless_call_description_keeps_the_not_sure_verdict() -> None:
    wa, _ = _run_text("my son called about dinner", spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert body.startswith(
        f"{texts_ta.WA_LEVEL_ICONS['not_sure']} *{texts_en.WA_LEVEL_LABELS['not_sure']}*"
    )
    assert texts_en.WA_OFF_TOPIC not in body


def test_greeting_and_off_topic_log_a_notice_without_user_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    _run_text("hello", spoken_reply=False)
    _run_text("LUNCHTALK_HOTWEATHER_XYZ", spoken_reply=False)
    logs = [r.getMessage() for r in caplog.records if "channel=whatsapp" in r.getMessage()]
    assert "notice=greeting" in logs[0]
    assert "notice=off_topic" in logs[1]
    assert all("LUNCHTALK" not in line and "hello" not in line for line in logs)


def test_blank_text_gets_the_unsupported_reply_and_logs_that_notice(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    wa, _ = _run_text("   ", spoken_reply=False)
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_UNSUPPORTED))]
    logs = [r.getMessage() for r in caplog.records if "channel=whatsapp" in r.getMessage()]
    assert len(logs) == 1
    assert "kind=text" in logs[0] and "notice=unsupported" in logs[0]


def test_tamil_off_topic_reply_ends_with_an_english_line() -> None:
    # A short English message ("ok", "thanks") is routed to the Tamil reply, so it needs English.
    wa, _ = _run_text("thanks", spoken_reply=False)
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_OFF_TOPIC))]
    tamil_part, english_part = texts_ta.WA_OFF_TOPIC.split("\n\n")
    assert any("஀" <= ch <= "௿" for ch in tamil_part)
    assert english_part.isascii()
    assert "Tell me who contacted you and what they asked for." in english_part
    assert not any(word in english_part.lower() for word in FORBIDDEN_SAFE_WORDS)


def _run_voice(transcript: str) -> str:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=False)
    wa = FakeWhatsAppClient(download_result=(b"ogg", "audio/ogg"))
    msg = whatsapp_bot.Incoming("wamid.v", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg, settings, FakeTranscriber(transcript), FakeSynthesizer(b"mp3"), wa
        )
    )
    return str(wa.calls[1][1][1])


def test_voice_reply_has_heard_fix_hint_directly_after_heard_line() -> None:
    body = _run_voice("Bank KYC blocked share OTP now")
    lines = body.splitlines()
    heard_idx = next(i for i, line in enumerate(lines) if line.startswith(texts_ta.WA_HEARD_PREFIX))
    assert lines[heard_idx + 1] == texts_ta.WA_HEARD_FIX_HINT
    assert body.count(texts_ta.WA_HEARD_FIX_HINT) == 1


def test_typed_and_forwarded_text_reply_has_no_heard_fix_hint() -> None:
    wa, _ = _run_text("Bank KYC blocked share OTP now", spoken_reply=False)
    assert texts_ta.WA_HEARD_FIX_HINT not in str(wa.calls[0][1][1])


def test_format_reply_defaults_to_no_heard_fix_hint() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    assert texts_ta.WA_HEARD_FIX_HINT not in whatsapp_bot.format_reply(verdict, "OTP", None)
    assert texts_ta.WA_HEARD_FIX_HINT in whatsapp_bot.format_reply(
        verdict, "OTP", None, from_voice=True
    )


def test_voice_reply_with_very_long_transcript_stays_under_cap_and_keeps_hint() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    reply = whatsapp_bot.format_reply(
        verdict, "digital arrest OTP " * 400, "more_detail", max_chars=3999, from_voice=True
    )
    assert len(reply) < 3999
    assert texts_ta.WA_HEARD_FIX_HINT in reply
    assert texts_ta.WA_PRIVACY_LINE in reply


def test_paid_scam_text_gets_urgent_steps_right_after_the_headline() -> None:
    text = "OTP sonnen, 20000 anuppiten"
    verdict = scam_rules.check(text)
    assert verdict.level in ("danger", "suspicious")
    wa, _ = _run_text(text, spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert texts_ta.WA_ALREADY_PAID in body
    assert body.startswith(
        f"{texts_ta.WA_LEVEL_ICONS[verdict.level]} *{texts_ta.WA_LEVEL_LABELS[verdict.level]}*"
    )
    assert body.split("\n\n")[1] == verdict.headline_ta
    assert body.split("\n\n")[2].startswith(texts_ta.WA_ALREADY_PAID.split("\n")[0])
    assert body.count(texts_ta.WA_ALREADY_PAID) == 1


def test_paid_but_not_sure_text_gets_no_urgent_steps() -> None:
    assert scam_rules.payment_made("my son called, I paid the school fees")
    wa, _ = _run_text("my son called, I paid the school fees", spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert body.startswith(
        f"{texts_ta.WA_LEVEL_ICONS['not_sure']} *{texts_en.WA_LEVEL_LABELS['not_sure']}*"
    )
    assert texts_en.WA_ALREADY_PAID not in body


@pytest.mark.parametrize("text", ["I paid the electricity bill", "naan current bill kattiten"])
def test_routine_electricity_bill_payment_gets_no_urgent_steps(text: str) -> None:
    verdict = scam_rules.check(text)
    assert verdict.level == "suspicious"
    assert set(verdict.rule_ids) == {"PRETEXT_EB"}
    assert scam_rules.payment_made(text)
    assert texts_ta.WA_ALREADY_PAID not in whatsapp_bot.format_reply(verdict, text, None)
    assert texts_en.WA_ALREADY_PAID not in whatsapp_bot.format_reply(verdict, text, None, lang="en")
    wa, _ = _run_text(text, spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert texts_ta.WA_ALREADY_PAID not in body
    assert texts_en.WA_ALREADY_PAID not in body


@pytest.mark.parametrize(
    "text",
    [
        "EB office la irunthu call pannanga, tonight power cut nu sonnanga, udane 500 anuppiten",
        "police nu call pannanga, case irukku nu sonnanga, 10000 anuppiten",
    ],
)
def test_suspicious_payment_with_a_non_routine_warning_sign_gets_urgent_steps(text: str) -> None:
    verdict = scam_rules.check(text)
    assert verdict.level == "suspicious"
    wa, _ = _run_text(text, spoken_reply=False)
    assert texts_ta.WA_ALREADY_PAID in str(wa.calls[0][1][1])


def test_scam_text_without_payment_words_gets_no_urgent_steps() -> None:
    wa, _ = _run_text("Digital arrest CBI call, share OTP now", spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert body.startswith(texts_ta.WA_LEVEL_ICONS["danger"])
    assert texts_ta.WA_ALREADY_PAID not in body


def test_format_reply_urgent_steps_need_a_risky_level() -> None:
    danger = scam_rules.check("Digital arrest warrant CBI")
    not_sure = scam_rules.check("my son called about dinner")
    assert danger.level == "danger"
    assert not_sure.level == "not_sure"
    assert texts_ta.WA_ALREADY_PAID in whatsapp_bot.format_reply(danger, "I paid 5000", None)
    assert texts_ta.WA_ALREADY_PAID not in whatsapp_bot.format_reply(danger, "digital arrest", None)
    assert texts_ta.WA_ALREADY_PAID not in whatsapp_bot.format_reply(not_sure, "I paid 5000", None)


def test_voice_note_with_payment_and_scam_cue_has_hint_and_urgent_steps_under_cap() -> None:
    body = _run_voice("Digital arrest CBI call, OTP sonnen, 20000 anuppiten")
    assert texts_ta.WA_ALREADY_PAID in body
    assert texts_ta.WA_HEARD_FIX_HINT in body
    assert len(body) < Settings(sarvam_api_key="live-key").whatsapp_reply_max_chars


def test_urgent_steps_survive_a_very_long_transcript_under_the_cap() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    heard = "digital arrest OTP anuppiten " * 400
    reply = whatsapp_bot.format_reply(
        verdict, heard, "more_detail", max_chars=3999, from_voice=True
    )
    assert len(reply) < 3999
    assert texts_ta.WA_ALREADY_PAID in reply
    assert texts_ta.WA_HEARD_FIX_HINT in reply
    assert texts_ta.WA_PRIVACY_LINE in reply


def test_already_paid_text_is_tamil_and_names_only_1930_and_the_portal() -> None:
    text = texts_ta.WA_ALREADY_PAID
    assert any("஀" <= ch <= "௿" for ch in text)
    assert "1930" in text
    assert "cybercrime.gov.in" in text
    numbers = {tok for tok in "".join(c if c.isdigit() else " " for c in text).split()}
    assert numbers <= {"1", "2", "3", "1930"}
    folded = text.casefold()
    for word in FORBIDDEN_SAFE_WORDS:
        assert word not in folded


def test_heard_fix_hint_has_no_safe_word_and_is_tamil() -> None:
    assert any("஀" <= ch <= "௿" for ch in texts_ta.WA_HEARD_FIX_HINT)
    folded = texts_ta.WA_HEARD_FIX_HINT.casefold()
    for word in FORBIDDEN_SAFE_WORDS:
        assert word not in folded


_DANGER_TEXT = "Digital arrest CBI call, share OTP now"
_SUSPICIOUS_TEXT = "I paid the electricity bill"


def test_danger_verdict_sends_the_verdict_then_the_family_card() -> None:
    verdict = scam_rules.check(_DANGER_TEXT)
    assert verdict.level == "danger"
    wa, _ = _run_text(_DANGER_TEXT, spoken_reply=False)
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa.calls[0][1][1])
    assert wa.calls[1][1] == ("919876543210", whatsapp_bot.format_family_card(verdict))


def test_suspicious_and_not_sure_verdicts_send_no_family_card() -> None:
    assert scam_rules.check(_SUSPICIOUS_TEXT).level == "suspicious"
    wa_suspicious, _ = _run_text(_SUSPICIOUS_TEXT, spoken_reply=False)
    assert [name for name, _ in wa_suspicious.calls] == ["send_text"]

    assert scam_rules.check("my son called about dinner").level == "not_sure"
    wa_not_sure, _ = _run_text("my son called about dinner", spoken_reply=False)
    assert [name for name, _ in wa_not_sure.calls] == ["send_text"]


def test_greeting_and_off_topic_stay_a_single_message() -> None:
    for text in ("hi", "LUNCHTALK_HOTWEATHER_XYZ"):
        wa, _ = _run_text(text, spoken_reply=True)
        assert [name for name, _ in wa.calls] == ["send_text"]


def test_family_card_never_contains_what_was_heard() -> None:
    secret = "SECRETHEARDMARKER4455"
    heard = f"{secret} Digital arrest CBI call, share OTP now"
    wa, _ = _run_text(heard, spoken_reply=False)
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    assert secret in str(wa.calls[0][1][1])
    card = str(wa.calls[1][1][1])
    assert secret not in card
    assert "Digital arrest" not in card
    assert texts_ta.WA_HEARD_PREFIX not in card


def test_family_card_names_at_most_two_signs_joined_naturally() -> None:
    verdict = scam_rules.check(_DANGER_TEXT)
    assert len(verdict.signs) > 2
    card = whatsapp_bot.format_family_card(verdict)
    assert verdict.signs[0] in card
    assert verdict.signs[1] in card
    assert texts_ta.WA_FAMILY_CARD_SIGNS_JOINER in card
    assert not any(sign in card for sign in verdict.signs[2:])
    assert "{" not in card


def test_family_card_with_one_sign_has_no_joiner() -> None:
    verdict = scam_rules.Verdict(
        level="danger",
        headline_ta="h",
        signs=("ஒரே அறிகுறி",),
        advice_ta=("a",),
        spoken_ta="s",
        rule_ids=("ASK_OTP",),
    )
    card = whatsapp_bot.format_family_card(verdict)
    assert "ஒரே அறிகுறி" in card
    assert texts_ta.WA_FAMILY_CARD_SIGNS_JOINER not in card


def test_family_card_without_signs_still_reads_correctly() -> None:
    verdict = scam_rules.Verdict(
        level="danger",
        headline_ta="h",
        signs=(),
        advice_ta=("a",),
        spoken_ta="s",
        rule_ids=(),
    )
    card = whatsapp_bot.format_family_card(verdict)
    assert card == texts_ta.WA_FAMILY_CARD_NO_SIGNS
    assert "{" not in card
    assert "()" not in card


def test_family_card_text_has_no_safe_word_and_is_tamil() -> None:
    for text in (texts_ta.WA_FAMILY_CARD_TEMPLATE, texts_ta.WA_FAMILY_CARD_NO_SIGNS):
        assert any("஀" <= ch <= "௿" for ch in text)
        folded = text.casefold()
        for word in FORBIDDEN_SAFE_WORDS:
            assert word not in folded


def test_family_card_send_failure_logs_only_a_reason_code_and_audio_still_follows(
    caplog: pytest.LogCaptureFixture,
) -> None:
    class _CardFailsClient(FakeWhatsAppClient):
        async def send_text(self, to: str, body: str) -> None:
            await super().send_text(to, body)
            if len([c for c in self.calls if c[0] == "send_text"]) == 2:
                raise WhatsAppError("wa_send_text_http_500")

    caplog.set_level(logging.DEBUG)
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    wa = _CardFailsClient()
    msg = whatsapp_bot.Incoming("wamid.t", "919876500112", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg, settings, FakeTranscriber(_DANGER_TEXT), FakeSynthesizer(b"ID3mp3"), wa
        )
    )
    assert [name for name, _ in wa.calls] == [
        "download_media",
        "send_text",
        "send_text",
        "upload_media",
        "send_audio",
    ]
    card = whatsapp_bot.format_family_card(scam_rules.check(_DANGER_TEXT))
    logs = "\n".join(r.getMessage() for r in caplog.records)
    assert "whatsapp_family_card_send_error class=WhatsAppError" in logs
    assert card not in logs
    assert "919876500112" not in logs
    assert _DANGER_TEXT not in logs


def test_family_card_comes_after_the_verdict_and_before_the_audio() -> None:
    wa, _ = _run_detected(_DANGER_TEXT, "ta-IN", 0.9, spoken_reply=True)
    assert [name for name, _ in wa.calls] == [
        "download_media",
        "send_text",
        "send_text",
        "upload_media",
        "send_audio",
    ]


_ENGLISH_SCAM = "my son called and said the police will arrest me, he asked for the OTP"
_TAMIL_RE_START, _TAMIL_RE_END = "஀", "௿"


def _has_tamil(text: str) -> bool:
    return any(_TAMIL_RE_START <= ch <= _TAMIL_RE_END for ch in text)


def _run_detected(
    text: str, code: str | None, probability: float | None, *, spoken_reply: bool = False
) -> tuple[FakeWhatsAppClient, FakeSynthesizer]:
    settings = Settings(sarvam_api_key="live-key", spoken_reply=spoken_reply)
    synthesizer = FakeSynthesizer(b"ID3mp3")
    wa = FakeWhatsAppClient(download_result=(b"ogg", "audio/ogg"))
    transcriber = FakeTranscriber("", detected=Transcript(text, code, probability))
    msg = whatsapp_bot.Incoming("wamid.v", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(whatsapp_bot.handle_incoming(msg, settings, transcriber, synthesizer, wa))
    return wa, synthesizer


def test_tamil_detected_voice_note_gets_the_same_tamil_reply_as_before() -> None:
    text = "Bank KYC blocked share OTP now"
    wa, _ = _run_detected(text, "ta-IN", 0.83)
    verdict = scam_rules.check(text)
    expected = whatsapp_bot.format_reply(verdict, text, None, from_voice=True)
    assert wa.calls[1][1] == ("919876543210", expected)
    assert _has_tamil(expected)


def test_english_voice_note_gets_a_fully_english_reply_and_card() -> None:
    wa, _ = _run_detected(_ENGLISH_SCAM, "en-IN", 0.996)
    verdict = scam_rules.check(_ENGLISH_SCAM)
    assert verdict.level == "danger"
    assert [name for name, _ in wa.calls] == ["download_media", "send_text", "send_text"]
    body = str(wa.calls[1][1][1])
    assert body == whatsapp_bot.format_reply(
        verdict, _ENGLISH_SCAM, None, from_voice=True, lang="en"
    )
    assert texts_en.WA_HEARD_FIX_HINT in body
    assert texts_en.HEADLINES["danger"] in body
    assert "*Danger*" in body
    for rid in verdict.rule_ids:
        assert texts_en.SIGNS[rid] in body
    for line in scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en):
        assert line in body
    assert not _has_tamil(body)
    card = str(wa.calls[2][1][1])
    assert card == whatsapp_bot.format_family_card(verdict, "en")
    assert not _has_tamil(card)
    assert "Cyber Thambi" in card


def test_english_reply_with_payment_has_the_english_urgent_steps() -> None:
    text = "I paid 5000 after the CBI said digital arrest and asked for my OTP"
    assert scam_rules.payment_made(text)
    wa, _ = _run_detected(text, "en-IN", 0.9)
    body = str(wa.calls[1][1][1])
    assert texts_en.WA_ALREADY_PAID in body
    assert texts_ta.WA_ALREADY_PAID not in body
    assert not _has_tamil(body)


@pytest.mark.parametrize(
    ("code", "probability"), [("en-IN", 0.69), ("en-IN", None), ("en-IN", 0.0)]
)
def test_unsure_english_detection_falls_back_to_a_tamil_reply(
    code: str, probability: float | None
) -> None:
    wa, _ = _run_detected(_ENGLISH_SCAM, code, probability)
    body = str(wa.calls[1][1][1])
    assert texts_ta.WA_LEVEL_LABELS["danger"] in body
    assert texts_en.WA_HEARD_FIX_HINT not in body
    assert texts_ta.WA_HEARD_FIX_HINT in body


def test_other_language_voice_note_gets_only_the_bilingual_unsupported_message() -> None:
    wa, synthesizer = _run_detected(_ENGLISH_SCAM, "hi-IN", 0.9, spoken_reply=True)
    assert wa.calls == [
        ("download_media", ("m1",)),
        ("send_text", ("919876543210", texts_ta.WA_LANG_UNSUPPORTED)),
    ]
    assert synthesizer.calls == []


def test_other_language_voice_note_with_low_probability_gets_a_tamil_verdict() -> None:
    wa, _ = _run_detected("Bank KYC blocked share OTP now", "hi-IN", 0.5)
    assert texts_ta.WA_LEVEL_LABELS["danger"] in str(wa.calls[1][1][1])


def test_typed_english_gets_an_english_reply_at_the_level_check_gives() -> None:
    wa, _ = _run_text(_ENGLISH_SCAM, spoken_reply=False)
    verdict = scam_rules.check(_ENGLISH_SCAM)
    body = str(wa.calls[0][1][1])
    assert f"*{texts_en.WA_LEVEL_LABELS[verdict.level]}*" in body
    assert texts_en.HEADLINES[verdict.level] in body
    assert texts_en.WA_HEARD_FIX_HINT not in body
    assert not _has_tamil(body)
    assert verdict.level == "danger"
    assert [name for name, _ in wa.calls] == ["send_text", "send_text"]
    assert wa.calls[1][1] == ("919876543210", whatsapp_bot.format_family_card(verdict, "en"))


def test_typed_tanglish_gets_a_tamil_reply() -> None:
    wa, _ = _run_text("bank la irunthu call pannanga OTP kettanga", spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert texts_ta.WA_HEARD_PREFIX in body
    assert texts_en.WA_HEARD_PREFIX not in body


def test_typed_devanagari_gets_only_the_unsupported_message() -> None:
    wa, synthesizer = _run_text("मुझे पुलिस का फोन आया", spoken_reply=True)
    assert wa.calls == [("send_text", ("919876543210", texts_ta.WA_LANG_UNSUPPORTED))]
    assert synthesizer.calls == []


def test_greeting_keeps_the_bilingual_welcome_whatever_the_language() -> None:
    wa, _ = _run_detected("hello", "en-IN", 0.99)
    assert wa.calls[1][1] == ("919876543210", texts_ta.WA_WELCOME)
    wa_hindi, _ = _run_detected("hello", "hi-IN", 0.99)
    assert wa_hindi.calls[1][1] == ("919876543210", texts_ta.WA_WELCOME)


def test_english_voice_note_without_a_call_gets_the_english_off_topic_prompt() -> None:
    wa, _ = _run_detected("The weather is very hot today", "en-IN", 0.95)
    assert wa.calls[1][1] == ("919876543210", texts_en.WA_OFF_TOPIC)


def test_format_reply_defaults_to_tamil_and_english_uses_english_text_only() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    default = whatsapp_bot.format_reply(verdict, "OTP", None)
    assert default == whatsapp_bot.format_reply(verdict, "OTP", None, lang="ta")
    english = whatsapp_bot.format_reply(verdict, "OTP", "more_detail", lang="en")
    assert texts_en.WA_MORE_DETAIL in english
    assert texts_en.WA_PRIVACY_LINE in english
    assert texts_en.WA_FORWARD_LINE in english
    assert "🔴" in english
    assert not _has_tamil(english)
    folded = english.casefold()
    for word in FORBIDDEN_SAFE_WORDS:
        assert word not in folded


def test_english_reply_with_a_very_long_transcript_stays_under_the_cap() -> None:
    verdict = scam_rules.check("Digital arrest warrant CBI")
    reply = whatsapp_bot.format_reply(
        verdict,
        "digital arrest OTP " * 400,
        "more_detail",
        max_chars=3999,
        from_voice=True,
        lang="en",
    )
    assert len(reply) < 3999
    assert texts_en.WA_HEARD_FIX_HINT in reply
    assert texts_en.WA_PRIVACY_LINE in reply


def test_english_family_card_names_at_most_two_english_signs() -> None:
    verdict = scam_rules.check(_DANGER_TEXT)
    card = whatsapp_bot.format_family_card(verdict, "en")
    signs = [texts_en.SIGNS[rid] for rid in verdict.rule_ids]
    assert signs[0] in card and signs[1] in card
    assert texts_en.WA_FAMILY_CARD_SIGNS_JOINER in card
    assert not any(sign in card for sign in signs[2:])
    assert not any(sign in card for sign in verdict.signs)
    no_signs = scam_rules.Verdict(
        level="danger",
        rule_ids=(),
        signs=(),
        headline_ta="h",
        advice_ta=("a",),
        spoken_ta="s",
    )
    assert whatsapp_bot.format_family_card(no_signs, "en") == texts_en.WA_FAMILY_CARD_NO_SIGNS


def test_language_decision_is_logged_without_text_or_transcript(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    _run_detected("LANGLOGSECRET " + _ENGLISH_SCAM, "en-IN", 0.9961)
    _run_detected("Bank KYC OTP", "hi-IN", 0.9)
    _run_text("bank la OTP kettanga", spoken_reply=False)
    _run_detected("Bank KYC OTP", "weird code with secret text", 0.5)
    logs = [r.getMessage() for r in caplog.records if "channel=whatsapp" in r.getMessage()]
    assert "reply_lang=en lang_code=en-IN lang_p=1.00" in logs[0]
    assert "reply_lang=unsupported lang_code=hi-IN lang_p=0.90" in logs[1]
    assert "reply_lang=ta lang_code=none lang_p=none" in logs[2]
    assert "reply_lang=ta lang_code=none lang_p=0.50" in logs[3]
    assert all("LANGLOGSECRET" not in line and "secret text" not in line for line in logs)


def test_voice_disabled_still_takes_the_voice_down_path_and_typed_text_routes_by_language() -> None:
    disabled = DisabledSpeech()
    wa = FakeWhatsAppClient()
    audio = whatsapp_bot.Incoming("w1", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(whatsapp_bot.handle_incoming(audio, Settings(), disabled, disabled, wa))
    assert wa.calls[1] == ("send_text", ("919876543210", texts_ta.WA_VOICE_DOWN))
    wa_en = FakeWhatsAppClient()
    text = whatsapp_bot.Incoming("w2", "919876543210", "text", text=_ENGLISH_SCAM)
    asyncio.run(whatsapp_bot.handle_incoming(text, Settings(), disabled, disabled, wa_en))
    assert texts_en.WA_HEARD_PREFIX in str(wa_en.calls[0][1][1])


# --- Spoken reply: voice notes only, in the reply language ---


def _kinds(wa: FakeWhatsAppClient) -> list[str]:
    return [name for name, _ in wa.calls]


def test_tamil_voice_note_gets_text_card_then_tamil_audio() -> None:
    wa, synth = _run_detected(_DANGER_TEXT, "ta-IN", 0.9, spoken_reply=True)
    assert _kinds(wa) == ["download_media", "send_text", "send_text", "upload_media", "send_audio"]
    assert synth.calls == [scam_rules.check(_DANGER_TEXT).spoken_ta]
    assert synth.language_codes == ["ta-IN"]


def test_english_voice_note_gets_english_audio_requested_with_en_in() -> None:
    wa, synth = _run_detected(_ENGLISH_SCAM, "en-IN", 0.996, spoken_reply=True)
    verdict = scam_rules.check(_ENGLISH_SCAM)
    assert _kinds(wa) == ["download_media", "send_text", "send_text", "upload_media", "send_audio"]
    assert synth.language_codes == ["en-IN"]
    assert synth.calls == [whatsapp_bot.build_spoken_en(verdict)]
    assert not _has_tamil(synth.calls[0])


def test_voice_note_with_spoken_reply_off_gets_no_audio() -> None:
    wa, synth = _run_detected(_DANGER_TEXT, "ta-IN", 0.9, spoken_reply=False)
    assert _kinds(wa) == ["download_media", "send_text", "send_text"]
    assert synth.calls == []


def test_typed_english_and_tamil_messages_never_call_the_synthesizer() -> None:
    for text in (_ENGLISH_SCAM, _DANGER_TEXT):
        wa, synth = _run_text(text, spoken_reply=True)
        assert "upload_media" not in _kinds(wa)
        assert synth.calls == []


@pytest.mark.parametrize(
    "failure", [SpeechError("tts_http_500"), SpeechError("tts_transport_error")]
)
def test_tts_failure_on_a_voice_note_keeps_text_and_card_and_logs_a_reason_code(
    failure: SpeechError, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    wa = FakeWhatsAppClient(download_result=(b"ogg", "audio/ogg"))
    transcriber = FakeTranscriber("", detected=Transcript(_DANGER_TEXT, "ta-IN", 0.9))
    msg = whatsapp_bot.Incoming("wamid.f", "919876500113", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(
        whatsapp_bot.handle_incoming(msg, settings, transcriber, FakeSynthesizer(failure), wa)
    )
    assert _kinds(wa) == ["download_media", "send_text", "send_text"]
    logs = "\n".join(r.getMessage() for r in caplog.records)
    assert f"whatsapp_tts_failed reason={failure}" in logs
    assert _DANGER_TEXT not in logs
    assert "919876500113" not in logs


def test_tts_timeout_on_a_voice_note_keeps_text_and_logs_timeout(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True, tts_timeout_s=0.05)
    wa = FakeWhatsAppClient(download_result=(b"ogg", "audio/ogg"))
    transcriber = FakeTranscriber("", detected=Transcript(_DANGER_TEXT, "ta-IN", 0.9))
    msg = whatsapp_bot.Incoming("wamid.g", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg, settings, transcriber, FakeSynthesizer(b"mp3", delay_s=0.3), wa
        )
    )
    assert _kinds(wa) == ["download_media", "send_text", "send_text"]
    assert "whatsapp_tts_failed reason=tts_timeout" in "\n".join(
        r.getMessage() for r in caplog.records
    )


def test_tts_failure_reason_with_unexpected_text_is_logged_as_a_generic_code(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    leak = "Private words 12345"
    settings = Settings(sarvam_api_key="live-key", spoken_reply=True)
    wa = FakeWhatsAppClient(download_result=(b"ogg", "audio/ogg"))
    transcriber = FakeTranscriber("", detected=Transcript(_DANGER_TEXT, "ta-IN", 0.9))
    msg = whatsapp_bot.Incoming("wamid.h", "919876543210", "audio", media_id="m1", mime="audio/ogg")
    asyncio.run(
        whatsapp_bot.handle_incoming(
            msg, settings, transcriber, FakeSynthesizer(SpeechError(leak)), wa
        )
    )
    logs = "\n".join(r.getMessage() for r in caplog.records)
    assert "whatsapp_tts_failed reason=tts_error" in logs
    assert leak not in logs


@pytest.mark.parametrize("text", [_ENGLISH_SCAM, "Digital arrest CBI call, share OTP now"])
def test_build_spoken_en_is_short_english_with_headline_signs_and_first_advice(
    text: str,
) -> None:
    verdict = scam_rules.check(text)
    spoken = whatsapp_bot.build_spoken_en(verdict)
    assert len(spoken) < 400
    assert spoken.startswith(texts_en.HEADLINES[verdict.level])
    first_advice = scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en)[0]
    assert first_advice in spoken
    signs = [texts_en.SIGNS[r] for r in verdict.rule_ids if r in texts_en.SIGNS]
    for sign in signs[:3]:
        assert texts_en.SIGNS[verdict.rule_ids[signs.index(sign)]] in spoken
    for sign in signs[3:]:
        assert sign not in spoken
    assert not _has_tamil(spoken)


def test_build_spoken_en_without_signs_is_headline_and_first_advice() -> None:
    verdict = scam_rules.check("my son called about dinner")
    spoken = whatsapp_bot.build_spoken_en(verdict)
    assert spoken == f"{texts_en.HEADLINES[verdict.level]} {texts_en.NOT_SURE_LINE}"


def test_build_spoken_en_stays_under_400_characters_even_with_long_signs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verdict = scam_rules.check(_ENGLISH_SCAM)
    long_signs = {rid: "x" * 150 for rid in texts_en.SIGNS}
    monkeypatch.setattr(texts_en, "SIGNS", long_signs)
    spoken = whatsapp_bot.build_spoken_en(verdict)
    assert len(spoken) < 400
    assert spoken.startswith(texts_en.HEADLINES[verdict.level])


def test_english_link_only_reply_and_spoken_name_the_link_not_money() -> None:
    verdict = scam_rules.check("please open the link and update your KYC")
    assert verdict.level == "danger"
    link_line = texts_en.ADVICE_BY_RULE["ASK_LINK"]
    spoken = whatsapp_bot.build_spoken_en(verdict)
    assert link_line in spoken
    assert texts_en.ADVICE_CORE[0] not in spoken
    body = whatsapp_bot.format_reply(verdict, "open the link", None, lang="en")
    assert f"1. {link_line}" in body
    assert texts_en.NEXT_STEP_LINE in body
    assert texts_en.ADVICE_CORE[0] not in body
    assert texts_en.SIGNS["ASK_PAY"] not in body


def test_english_and_tamil_replies_have_the_same_number_of_advice_lines() -> None:
    for text in (_ENGLISH_SCAM, "open the link", "digital arrest", "my son called about dinner"):
        verdict = scam_rules.check(text)
        english = whatsapp_bot.format_reply(verdict, text, None, lang="en")
        tamil = whatsapp_bot.format_reply(verdict, text, None, lang="ta")
        n = len(verdict.advice_ta)
        assert f"\n{n}. " in english
        assert f"\n{n + 1}. " not in english
        assert f"\n{n}. " in tamil
        assert f"\n{n + 1}. " not in tamil


def test_build_spoken_en_stays_under_400_characters_for_every_specific_first_line() -> None:
    for rule_id in texts_en.ADVICE_BY_RULE:
        verdict = scam_rules.Verdict(
            level="danger",
            rule_ids=(rule_id, "PRETEXT_POLICE", "PRESSURE_URGENT", "PRESSURE_SECRET"),
            signs=(),
            headline_ta="",
            advice_ta=(),
            spoken_ta="",
        )
        spoken = whatsapp_bot.build_spoken_en(verdict)
        assert len(spoken) < 400
        assert texts_en.ADVICE_BY_RULE[rule_id] in spoken


def test_unpaid_bill_text_gets_no_already_paid_steps() -> None:
    text = (
        "Your electricity bill was not paid, power will be disconnected tonight, call this number"
    )
    assert not scam_rules.payment_made(text)
    wa, _ = _run_text(text, spoken_reply=False)
    body = str(wa.calls[0][1][1])
    assert texts_en.WA_ALREADY_PAID not in body
    assert texts_ta.WA_ALREADY_PAID not in body
