import asyncio
import base64
import json
from types import SimpleNamespace

import httpx
import pytest
from app import config, speech


def test_sarvam_transcriber_sends_expected_multipart_and_returns_transcript() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["key"] = request.headers.get("api-subscription-key")
        captured["content_type"] = request.headers.get("content-type", "")
        captured["body"] = request.read()
        return httpx.Response(200, json={"transcript": "OTP sollunga"})

    async def run() -> str:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            transcriber = speech.SarvamTranscriber("test-key", "saarika:v2.5", client)
            return await transcriber.transcribe(b"fake-audio-bytes", "audio/webm;codecs=opus")

    transcript = asyncio.run(run())
    assert transcript == "OTP sollunga"
    assert captured["url"] == speech.SARVAM_STT_URL
    assert captured["key"] == "test-key"
    assert "multipart/form-data" in str(captured["content_type"])
    body = bytes(captured["body"])  # type: ignore[arg-type]
    assert b'name="file"; filename="audio.webm"' in body
    assert b"saarika:v2.5" in body
    assert b"ta-IN" in body
    assert b"fake-audio-bytes" in body


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, json={"error": "boom"}),
        httpx.Response(200, json={"other": "missing"}),
        httpx.Response(200, text="not-json"),
    ],
)
def test_sarvam_transcriber_raises_speech_error_on_bad_response(
    response: httpx.Response,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return response

    async def run() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            transcriber = speech.SarvamTranscriber("test-key", "saarika:v2.5", client)
            return await transcriber.transcribe(b"audio", "audio/webm")

    with pytest.raises(speech.SpeechError):
        asyncio.run(run())


def test_sarvam_transcriber_raises_speech_error_on_transport_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down", request=request)

    async def run() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            transcriber = speech.SarvamTranscriber("test-key", "saarika:v2.5", client)
            return await transcriber.transcribe(b"audio", "audio/webm")

    with pytest.raises(speech.SpeechError):
        asyncio.run(run())


def test_sarvam_synthesizer_sends_expected_json_and_decodes_wav() -> None:
    captured: dict[str, object] = {}
    wav_bytes = b"RIFF\x00\x00\x00\x00WAVEfmt "

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["key"] = request.headers.get("api-subscription-key")
        captured["json"] = json.loads(request.read().decode("utf-8"))
        return httpx.Response(200, json={"audios": [base64.b64encode(wav_bytes).decode("ascii")]})

    async def run() -> bytes:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            synthesizer = speech.SarvamSynthesizer("test-key", "bulbul:v2", "anushka", client)
            return await synthesizer.synthesize("கவனம்")

    result = asyncio.run(run())
    assert result == wav_bytes
    assert captured["url"] == speech.SARVAM_TTS_URL
    assert captured["key"] == "test-key"
    assert captured["json"] == {
        "text": "கவனம்",
        "target_language_code": "ta-IN",
        "speaker": "anushka",
        "model": "bulbul:v2",
    }


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, json={"error": "boom"}),
        httpx.Response(200, json={}),
        httpx.Response(200, json={"audios": []}),
        httpx.Response(200, json={"audios": ["!!!not-base64!!!"]}),
        httpx.Response(200, text="not-json"),
    ],
)
def test_sarvam_synthesizer_raises_speech_error_on_bad_response(
    response: httpx.Response,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return response

    async def run() -> bytes:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            synthesizer = speech.SarvamSynthesizer("test-key", "bulbul:v2", "anushka", client)
            return await synthesizer.synthesize("கவனம்")

    with pytest.raises(speech.SpeechError):
        asyncio.run(run())


def test_disabled_speech_raises_speech_disabled() -> None:
    disabled = speech.DisabledSpeech()
    with pytest.raises(speech.SpeechDisabled):
        asyncio.run(disabled.transcribe(b"abc", "audio/webm"))
    with pytest.raises(speech.SpeechDisabled):
        asyncio.run(disabled.synthesize("கவனம்"))


def test_providers_return_disabled_when_key_blank_and_sarvam_when_set() -> None:
    dummy_client = SimpleNamespace()
    blank_settings = config.Settings(sarvam_api_key="   ")
    assert isinstance(
        speech.get_transcriber(blank_settings, dummy_client),  # type: ignore[arg-type]
        speech.DisabledSpeech,
    )
    assert isinstance(
        speech.get_synthesizer(blank_settings, dummy_client),  # type: ignore[arg-type]
        speech.DisabledSpeech,
    )

    active_settings = config.Settings(sarvam_api_key="live-key")
    assert isinstance(
        speech.get_transcriber(active_settings, dummy_client),  # type: ignore[arg-type]
        speech.SarvamTranscriber,
    )
    assert isinstance(
        speech.get_synthesizer(active_settings, dummy_client),  # type: ignore[arg-type]
        speech.SarvamSynthesizer,
    )
    assert isinstance(
        speech.get_whatsapp_synthesizer(blank_settings, dummy_client),  # type: ignore[arg-type]
        speech.DisabledSpeech,
    )
    wa_synth = speech.get_whatsapp_synthesizer(active_settings, dummy_client)  # type: ignore[arg-type]
    assert isinstance(wa_synth, speech.SarvamSynthesizer)
    assert wa_synth._output_codec == "mp3"


@pytest.mark.parametrize(
    ("mime", "expected_filename"),
    [
        ("audio/ogg", "audio.ogg"),
        ("audio/ogg; codecs=opus", "audio.ogg"),
        ("audio/webm", "audio.webm"),
        ("audio/webm;codecs=opus", "audio.webm"),
        ("audio/mpeg", "audio.mp3"),
        ("audio/mp4", "audio.m4a"),
        ("audio/aac", "audio.m4a"),
        ("audio/wav", "audio.bin"),
    ],
)
def test_sarvam_transcriber_picks_filename_from_mime_and_keeps_full_content_type(
    mime: str, expected_filename: str
) -> None:
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(200, json={"transcript": "ok"})

    async def run() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            transcriber = speech.SarvamTranscriber("test-key", "saarika:v2.5", client)
            return await transcriber.transcribe(b"bytes", mime)

    assert asyncio.run(run()) == "ok"
    body = captured["body"]
    assert f'filename="{expected_filename}"'.encode("ascii") in body
    assert f"Content-Type: {mime}".encode("ascii") in body


def test_sarvam_synthesizer_includes_output_audio_codec_only_when_set() -> None:
    captured_payloads: list[dict[str, object]] = []
    mp3_bytes = b"ID3demoMP3"

    def handler(request: httpx.Request) -> httpx.Response:
        captured_payloads.append(json.loads(request.read().decode("utf-8")))
        return httpx.Response(200, json={"audios": [base64.b64encode(mp3_bytes).decode("ascii")]})

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            default_synth = speech.SarvamSynthesizer("test-key", "bulbul:v2", "anushka", client)
            mp3_synth = speech.SarvamSynthesizer(
                "test-key", "bulbul:v2", "anushka", client, output_codec="mp3"
            )
            assert await default_synth.synthesize("கவனம்") == mp3_bytes
            assert await mp3_synth.synthesize("கவனம்") == mp3_bytes

    asyncio.run(run())
    assert "output_audio_codec" not in captured_payloads[0]
    assert captured_payloads[1]["output_audio_codec"] == "mp3"


def _detect(handler_response: httpx.Response, captured: dict[str, object] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured["body"] = request.read()
        return handler_response

    async def run() -> speech.Transcript:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            transcriber = speech.SarvamTranscriber("test-key", "saarika:v2.5", client)
            return await transcriber.transcribe_detect(b"audio-bytes", "audio/ogg")

    return asyncio.run(run())


def test_transcribe_detect_asks_sarvam_to_detect_the_language() -> None:
    captured: dict[str, object] = {}
    result = _detect(
        httpx.Response(
            200,
            json={"transcript": "OTP", "language_code": "en-IN", "language_probability": 0.996},
        ),
        captured,
    )
    body = bytes(captured["body"])  # type: ignore[arg-type]
    assert b"unknown" in body
    assert b"ta-IN" not in body
    assert b"saarika:v2.5" in body
    assert b"audio-bytes" in body
    assert result == speech.Transcript("OTP", "en-IN", 0.996)


def test_transcribe_still_sends_fixed_tamil() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(200, json={"transcript": "x"})

    async def run() -> str:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await speech.SarvamTranscriber("k", "saarika:v2.5", client).transcribe(
                b"a", "a/b"
            )

    assert asyncio.run(run()) == "x"
    assert b"ta-IN" in bytes(captured["body"])  # type: ignore[arg-type]
    assert b"unknown" not in bytes(captured["body"])  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "payload",
    [
        {"transcript": "hello"},
        {"transcript": "hello", "language_code": None, "language_probability": None},
        {"transcript": "hello", "language_code": 5, "language_probability": "high"},
        {"transcript": "hello", "language_code": "  ", "language_probability": True},
    ],
)
def test_transcribe_detect_tolerates_missing_null_or_malformed_language_fields(
    payload: dict[str, object],
) -> None:
    assert _detect(httpx.Response(200, json=payload)) == speech.Transcript("hello", None, None)


def test_transcribe_detect_keeps_code_when_probability_is_null() -> None:
    result = _detect(
        httpx.Response(
            200, json={"transcript": "x", "language_code": "ta-IN", "language_probability": None}
        )
    )
    assert result == speech.Transcript("x", "ta-IN", None)


@pytest.mark.parametrize(
    ("response", "code"),
    [
        (httpx.Response(500, json={"error": "boom"}), "stt_http_500"),
        (httpx.Response(200, json={"language_code": "en-IN"}), "stt_missing_transcript"),
        (httpx.Response(200, text="not-json"), "stt_invalid_json"),
    ],
)
def test_transcribe_detect_maps_errors_to_the_same_speech_error_codes(
    response: httpx.Response, code: str
) -> None:
    with pytest.raises(speech.SpeechError, match=code):
        _detect(response)


def test_transcribe_detect_maps_transport_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down", request=request)

    async def run() -> speech.Transcript:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await speech.SarvamTranscriber("k", "m", client).transcribe_detect(b"a", "a/b")

    with pytest.raises(speech.SpeechError, match="stt_transport_error"):
        asyncio.run(run())


def test_disabled_speech_transcribe_detect_raises_speech_disabled() -> None:
    with pytest.raises(speech.SpeechDisabled):
        asyncio.run(speech.DisabledSpeech().transcribe_detect(b"abc", "audio/webm"))


def test_sarvam_synthesizer_sends_the_requested_language_code() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["json"] = json.loads(request.read().decode("utf-8"))
        return httpx.Response(200, json={"audios": [base64.b64encode(b"mp3").decode("ascii")]})

    async def run() -> bytes:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            synthesizer = speech.SarvamSynthesizer(
                "test-key", "bulbul:v3", "kavitha", client, output_codec="mp3"
            )
            return await synthesizer.synthesize("Be careful.", "en-IN")

    assert asyncio.run(run()) == b"mp3"
    assert captured["json"] == {
        "text": "Be careful.",
        "target_language_code": "en-IN",
        "speaker": "kavitha",
        "model": "bulbul:v3",
        "output_audio_codec": "mp3",
    }


def test_disabled_speech_synthesize_accepts_a_language_code_and_still_rejects() -> None:
    with pytest.raises(speech.SpeechDisabled):
        asyncio.run(speech.DisabledSpeech().synthesize("text", "en-IN"))
    with pytest.raises(speech.SpeechDisabled):
        asyncio.run(speech.DisabledSpeech().synthesize("text"))


@pytest.mark.parametrize("probability", [1.5, -0.1])
def test_transcribe_detect_treats_a_probability_outside_zero_to_one_as_missing(
    probability: float,
) -> None:
    result = _detect(
        httpx.Response(
            200,
            json={"transcript": "x", "language_code": "en-IN", "language_probability": probability},
        )
    )
    assert result == speech.Transcript("x", "en-IN", None)
