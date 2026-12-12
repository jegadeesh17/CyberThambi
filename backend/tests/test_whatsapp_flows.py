"""End-to-end WhatsApp flows through the real webhook route.

Each test posts a signed Meta payload to the webhook and asserts the exact ordered list of
calls made to the WhatsApp client. Only the external boundaries are fakes: the WhatsApp Cloud
API client, the speech-to-text transcriber and the text-to-speech synthesizer. Routing,
language choice, verdicts, reply formatting and de-duplication all run as in production.
"""

import hashlib
import hmac
import json
import logging
from dataclasses import dataclass

import pytest
from app import main, scam_rules, texts_en, texts_ta, whatsapp_bot
from app.config import Settings, get_settings
from app.speech import SpeechError, Transcript, get_transcriber, get_whatsapp_synthesizer
from app.whatsapp_client import get_whatsapp_client
from fakes import FakeSynthesizer, FakeTranscriber, FakeWhatsAppClient
from fastapi.testclient import TestClient
from test_structure import FORBIDDEN_SAFE_WORDS

WEBHOOK = "/api/whatsapp/webhook"
APP_SECRET = "app-secret"
PHONE = "919876543210"
MAX_REPLY_CHARS = Settings(sarvam_api_key="").whatsapp_reply_max_chars

# Forbidden in English replies, as in the English text checks in test_structure.
ENGLISH_EXTRA_FORBIDDEN = ("no risk", "genuine", "not a scam", "nothing to worry")

TA_DIGITAL_ARREST = (
    "மும்பை போலீஸ் ஆபீசர் பேசுறார். உங்க ஆதார்ல கேஸ் இருக்கு. வீடியோ கால்ல இருங்க. வீட்ல யார்கிட்டயும் சொல்லக்கூடாது."
)
EN_DIGITAL_ARREST = (
    "The police officer called me on video and said I am in a digital arrest case. "
    "Do not tell anyone."
)
EN_DIGITAL_ARREST_PAID = (
    "The police officer called me on video and said I am in a digital arrest case. "
    "I have sent money already. Do not tell anyone."
)
HI_TEXT = "मेरे पास पुलिस का फोन आया था"
TA_SMALL_TALK = "இன்னைக்கு ரொம்ப வெயில், பேரன் கல்யாணம் அடுத்த வாரம்"
EN_SMALL_TALK = "The weather is very hot today and my grandson is getting married next week."
TA_ELECTRICITY = "நான் EB பில் கட்டிட்டேன்"
EN_ELECTRICITY = "I paid the electricity bill"
# Marks text the person said or sent; it must never reach the logs.
SECRET_MARK = "SECRETMARK4411"


def _settings(*, spoken_reply: bool = True) -> Settings:
    return Settings(
        sarvam_api_key="sarvam-key",
        whatsapp_access_token="wa-token",
        whatsapp_phone_number_id="123456",
        whatsapp_verify_token="verify-secret",
        whatsapp_app_secret=APP_SECRET,
        spoken_reply=spoken_reply,
    )


@dataclass
class Rig:
    """The fake external adapters that one test wires into the webhook route."""

    wa: FakeWhatsAppClient
    synth: FakeSynthesizer
    transcriber: FakeTranscriber


def _install(
    *,
    transcriber: FakeTranscriber | None = None,
    spoken_reply: bool = True,
) -> Rig:
    rig = Rig(
        wa=FakeWhatsAppClient(),
        synth=FakeSynthesizer(b"ID3mp3"),
        transcriber=transcriber or FakeTranscriber("unused"),
    )
    main.app.dependency_overrides[get_settings] = lambda: _settings(spoken_reply=spoken_reply)
    main.app.dependency_overrides[get_transcriber] = lambda: rig.transcriber
    main.app.dependency_overrides[get_whatsapp_synthesizer] = lambda: rig.synth
    main.app.dependency_overrides[get_whatsapp_client] = lambda: rig.wa
    return rig


def _sign(body: bytes, secret: str = APP_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _payload(message_id: str, message: dict[str, object]) -> bytes:
    body = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [{"id": message_id, "from": PHONE, **message}],
                        }
                    }
                ]
            }
        ],
    }
    return json.dumps(body).encode("utf-8")


def _text_msg(message_id: str, text: str) -> bytes:
    return _payload(message_id, {"type": "text", "text": {"body": text}})


def _audio_msg(message_id: str, media_id: str = "media-in-1") -> bytes:
    audio = {"id": media_id, "mime_type": "audio/ogg; codecs=opus"}
    return _payload(message_id, {"type": "audio", "audio": audio})


def _post(client: TestClient, body: bytes, secret: str = APP_SECRET) -> int:
    response = client.post(
        WEBHOOK, content=body, headers={"X-Hub-Signature-256": _sign(body, secret)}
    )
    return response.status_code


def _text_bodies(wa: FakeWhatsAppClient) -> list[str]:
    return [args[1] for name, args in wa.calls if name == "send_text"]


def _section_after(body: str, prefix: str) -> str:
    """Return the line right after the line that starts with prefix (the heard-line hint)."""
    lines = body.split("\n")
    index = next(i for i, line in enumerate(lines) if line.startswith(prefix))
    return lines[index + 1]


def _assert_reply_hygiene(wa: FakeWhatsAppClient) -> None:
    """Every reply sent stays under the reply cap and contains no reassuring 'safe' wording."""
    forbidden = (*FORBIDDEN_SAFE_WORDS, *ENGLISH_EXTRA_FORBIDDEN)
    for body in _text_bodies(wa):
        assert len(body) < MAX_REPLY_CHARS, "reply exceeds whatsapp_reply_max_chars"
        folded = body.casefold()
        for word in forbidden:
            assert word not in folded, f"forbidden word {word!r} in a reply"


def _ta_danger_calls(rig: Rig, message_id: str, heard: str, from_number: str = PHONE) -> None:
    """Shared expectations for a Tamil digital-arrest voice note with the spoken reply on."""
    verdict = scam_rules.check(heard)
    assert verdict.level == "danger"
    bodies = _text_bodies(rig.wa)
    assert len(bodies) == 2
    reply, card = bodies
    expected_card = whatsapp_bot.format_family_card(verdict, "ta")
    assert card == expected_card
    assert texts_ta.WA_HEARD_PREFIX not in card and heard not in card
    assert reply.split("\n")[0] == f"🔴 *{texts_ta.WA_LEVEL_LABELS['danger']}*"
    assert _section_after(reply, texts_ta.WA_HEARD_PREFIX) == texts_ta.WA_HEARD_FIX_HINT
    assert rig.wa.calls == [
        ("download_media", ("media-in-1",)),
        ("send_text", (from_number, reply)),
        ("send_text", (from_number, card)),
        ("upload_media", (b"ID3mp3", "audio/mpeg")),
        ("send_audio", (from_number, "media-out-1")),
    ]
    assert rig.synth.calls == [verdict.spoken_ta]
    assert rig.synth.language_codes == ["ta-IN"]


def test_tamil_digital_arrest_voice_note_gets_text_card_then_tamil_audio(
    client: TestClient,
) -> None:
    rig = _install(
        transcriber=FakeTranscriber(
            TA_DIGITAL_ARREST, detected=Transcript(TA_DIGITAL_ARREST, "ta-IN", 0.9)
        )
    )
    assert _post(client, _audio_msg("wamid.flow.01")) == 200
    _ta_danger_calls(rig, "wamid.flow.01", TA_DIGITAL_ARREST)
    _assert_reply_hygiene(rig.wa)


def test_english_voice_note_with_payment_words_gets_paid_block_and_english_audio(
    client: TestClient,
) -> None:
    detected = Transcript(EN_DIGITAL_ARREST_PAID, "en-IN", 0.95)
    rig = _install(transcriber=FakeTranscriber(EN_DIGITAL_ARREST_PAID, detected=detected))
    assert _post(client, _audio_msg("wamid.flow.02")) == 200

    verdict = scam_rules.check(EN_DIGITAL_ARREST_PAID)
    assert verdict.level == "danger"
    assert scam_rules.payment_made(EN_DIGITAL_ARREST_PAID)
    reply, card = _text_bodies(rig.wa)

    # The English already-paid block follows the headline, directly.
    sections = reply.split("\n\n")
    assert sections[0] == f"🔴 *{texts_en.WA_LEVEL_LABELS['danger']}*"
    assert sections[1] == texts_en.HEADLINES["danger"]
    assert sections[2] == texts_en.WA_ALREADY_PAID
    assert _section_after(reply, texts_en.WA_HEARD_PREFIX) == texts_en.WA_HEARD_FIX_HINT
    assert card == whatsapp_bot.format_family_card(verdict, "en")
    assert texts_ta.WA_LEVEL_LABELS["danger"] not in reply

    assert rig.wa.calls == [
        ("download_media", ("media-in-1",)),
        ("send_text", (PHONE, reply)),
        ("send_text", (PHONE, card)),
        ("upload_media", (b"ID3mp3", "audio/mpeg")),
        ("send_audio", (PHONE, "media-out-1")),
    ]
    assert rig.synth.calls == [whatsapp_bot.build_spoken_en(verdict)]
    assert rig.synth.language_codes == ["en-IN"]
    _assert_reply_hygiene(rig.wa)


def test_hindi_voice_note_gets_only_the_bilingual_unsupported_language_message(
    client: TestClient,
) -> None:
    detected = Transcript(HI_TEXT, "hi-IN", 0.95)
    rig = _install(transcriber=FakeTranscriber(HI_TEXT, detected=detected))
    assert _post(client, _audio_msg("wamid.flow.03")) == 200
    assert rig.wa.calls == [
        ("download_media", ("media-in-1",)),
        ("send_text", (PHONE, texts_ta.WA_LANG_UNSUPPORTED)),
    ]
    assert rig.synth.calls == []
    _assert_reply_hygiene(rig.wa)


def test_tamil_voice_note_with_low_english_confidence_gets_tamil_reply(client: TestClient) -> None:
    detected = Transcript(TA_DIGITAL_ARREST, "en-IN", 0.5)
    rig = _install(transcriber=FakeTranscriber(TA_DIGITAL_ARREST, detected=detected))
    assert _post(client, _audio_msg("wamid.flow.04")) == 200
    _ta_danger_calls(rig, "wamid.flow.04", TA_DIGITAL_ARREST)
    _assert_reply_hygiene(rig.wa)


def test_typed_english_danger_with_a_sent_amount_gets_the_already_paid_block(
    client: TestClient,
) -> None:
    text = "Police officer called, digital arrest, I already sent 20000"
    rig = _install()
    assert _post(client, _text_msg("wamid.flow.05b", text)) == 200

    verdict = scam_rules.check(text)
    assert verdict.level == "danger"
    assert scam_rules.payment_made(text)
    reply, card = _text_bodies(rig.wa)
    sections = reply.split("\n\n")
    assert sections[0] == f"🔴 *{texts_en.WA_LEVEL_LABELS['danger']}*"
    assert sections[1] == texts_en.HEADLINES["danger"]
    assert sections[2] == texts_en.WA_ALREADY_PAID
    assert card == whatsapp_bot.format_family_card(verdict, "en")
    assert rig.synth.calls == []
    _assert_reply_hygiene(rig.wa)


def test_typed_english_danger_gets_english_text_and_card_without_speech(client: TestClient) -> None:
    rig = _install()
    assert _post(client, _text_msg("wamid.flow.05", EN_DIGITAL_ARREST)) == 200

    verdict = scam_rules.check(EN_DIGITAL_ARREST)
    assert verdict.level == "danger"
    reply, card = _text_bodies(rig.wa)
    assert reply.split("\n\n")[1] == texts_en.HEADLINES["danger"]
    assert texts_en.WA_ALREADY_PAID not in reply
    assert card == whatsapp_bot.format_family_card(verdict, "en")
    # A typed message was not heard, so it never gets the heard-fix hint, and no audio.
    assert texts_en.WA_HEARD_FIX_HINT not in reply
    assert rig.wa.calls == [
        ("send_text", (PHONE, reply)),
        ("send_text", (PHONE, card)),
    ]
    assert rig.synth.calls == []
    assert rig.transcriber.calls == []
    _assert_reply_hygiene(rig.wa)


@pytest.mark.parametrize("greeting", ["வணக்கம்", "hi"])
def test_typed_greeting_gets_only_the_bilingual_welcome(client: TestClient, greeting: str) -> None:
    rig = _install()
    assert _post(client, _text_msg(f"wamid.flow.06.{greeting}", greeting)) == 200
    assert rig.wa.calls == [("send_text", (PHONE, texts_ta.WA_WELCOME))]
    _assert_reply_hygiene(rig.wa)


def test_typed_small_talk_without_call_context_gets_off_topic_prompt_in_matching_language(
    client: TestClient,
) -> None:
    rig = _install()
    assert _post(client, _text_msg("wamid.flow.07a", TA_SMALL_TALK)) == 200
    assert _post(client, _text_msg("wamid.flow.07b", EN_SMALL_TALK)) == 200
    assert rig.wa.calls == [
        ("send_text", (PHONE, texts_ta.WA_OFF_TOPIC)),
        ("send_text", (PHONE, texts_en.WA_OFF_TOPIC)),
    ]
    _assert_reply_hygiene(rig.wa)


@pytest.mark.parametrize(
    ("message_id", "text", "language_name", "expected_label"),
    [
        ("wamid.flow.08a", TA_ELECTRICITY, "Tamil", texts_ta.WA_LEVEL_LABELS["suspicious"]),
        ("wamid.flow.08b", EN_ELECTRICITY, "English", texts_en.WA_LEVEL_LABELS["suspicious"]),
    ],
)
def test_paid_electricity_bill_gets_verdict_without_already_paid_block(
    client: TestClient,
    message_id: str,
    text: str,
    language_name: str,
    expected_label: str,
) -> None:
    rig = _install()
    assert _post(client, _text_msg(message_id, text)) == 200

    assert scam_rules.payment_made(text)
    assert scam_rules.check(text).level == "suspicious"
    (reply,) = _text_bodies(rig.wa)
    assert expected_label in reply, language_name
    assert texts_ta.WA_ALREADY_PAID not in reply
    assert texts_en.WA_ALREADY_PAID not in reply
    assert len(rig.wa.calls) == 1
    _assert_reply_hygiene(rig.wa)


def test_reaction_sends_nothing_and_image_and_sticker_get_their_bilingual_messages(
    client: TestClient,
) -> None:
    rig = _install()
    reaction = _payload(
        "wamid.flow.09a", {"type": "reaction", "reaction": {"message_id": "wamid.x", "emoji": "👍"}}
    )
    image = _payload(
        "wamid.flow.09b", {"type": "image", "image": {"id": "img-1", "mime_type": "image/jpeg"}}
    )
    sticker = _payload(
        "wamid.flow.09c", {"type": "sticker", "sticker": {"id": "stk-1", "mime_type": "image/webp"}}
    )

    for body in (reaction, image, sticker):
        assert _post(client, body) == 200

    assert rig.wa.calls == [
        ("send_text", (PHONE, texts_ta.WA_MEDIA_TYPE_IT)),
        ("send_text", (PHONE, texts_ta.WA_UNSUPPORTED)),
    ]
    assert rig.transcriber.calls == []
    _assert_reply_hygiene(rig.wa)


def test_same_message_id_delivered_twice_is_processed_once(client: TestClient) -> None:
    rig = _install()
    body = _text_msg("wamid.flow.10", "Digital arrest warrant CBI")
    assert _post(client, body) == 200
    assert _post(client, body) == 200

    assert [name for name, _ in rig.wa.calls] == ["send_text", "send_text"]
    assert scam_rules.check("Digital arrest warrant CBI").level == "danger"
    _assert_reply_hygiene(rig.wa)


def test_speech_to_text_failure_on_voice_note_gets_only_the_bilingual_voice_down_message(
    client: TestClient,
) -> None:
    rig = _install(transcriber=FakeTranscriber(SpeechError("stt_http_500")))
    assert _post(client, _audio_msg("wamid.flow.11")) == 200
    assert rig.wa.calls == [
        ("download_media", ("media-in-1",)),
        ("send_text", (PHONE, texts_ta.WA_VOICE_DOWN)),
    ]
    assert rig.synth.calls == []
    _assert_reply_hygiene(rig.wa)


def test_invalid_inputs_get_safe_fallbacks_and_no_calls(client: TestClient) -> None:
    rig = _install(transcriber=FakeTranscriber("   ", detected=Transcript("   ", "ta-IN", 0.99)))

    # A voice note that transcribes to nothing asks for another recording.
    assert _post(client, _audio_msg("wamid.flow.12a")) == 200
    assert rig.wa.calls[-1] == ("send_text", (PHONE, texts_ta.WA_CANT_HEAR))

    # Whitespace-only typed text gets the unsupported-message prompt.
    assert _post(client, _text_msg("wamid.flow.12b", "   ")) == 200
    assert rig.wa.calls[-1] == ("send_text", (PHONE, texts_ta.WA_UNSUPPORTED))

    # A bad signature is rejected before any download or reply.
    before = list(rig.wa.calls)
    assert _post(client, _audio_msg("wamid.flow.12c"), secret="wrong-secret") == 403
    assert rig.wa.calls == before

    # Malformed JSON with a valid signature is a client error with no reply.
    assert _post(client, b"not json") == 400
    assert rig.wa.calls == before
    _assert_reply_hygiene(rig.wa)


def test_logs_for_every_flow_contain_no_phone_number_transcript_or_reply_text(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    secret_voice = f"{TA_DIGITAL_ARREST} {SECRET_MARK}"
    voice = FakeTranscriber(secret_voice, detected=Transcript(secret_voice, "ta-IN", 0.9))
    rig = _install(transcriber=voice)
    assert _post(client, _audio_msg("wamid.flow.13a")) == 200

    typed = f"{EN_DIGITAL_ARREST} {SECRET_MARK}"
    assert _post(client, _text_msg("wamid.flow.13b", typed)) == 200
    assert _post(client, _text_msg("wamid.flow.13c", TA_SMALL_TALK)) == 200

    messages = [record.getMessage() for record in caplog.records]
    all_logs = "\n".join(messages)
    assert "channel=whatsapp" in all_logs, "the handler should still log its metadata line"
    assert PHONE not in all_logs
    assert SECRET_MARK not in all_logs
    for body in _text_bodies(rig.wa):
        assert body not in all_logs
