import asyncio

from app.speech import Transcript


class FakeTranscriber:
    """Deterministic test double for Transcriber."""

    def __init__(
        self,
        result: str | BaseException,
        delay_s: float = 0.0,
        detected: Transcript | None = None,
    ) -> None:
        self.result = result
        self.delay_s = delay_s
        self.detected = detected
        self.calls: list[tuple[bytes, str]] = []

    async def transcribe(self, audio: bytes, mime: str) -> str:
        self.calls.append((audio, mime))
        if self.delay_s > 0:
            await asyncio.sleep(self.delay_s)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result

    async def transcribe_detect(self, audio: bytes, mime: str) -> Transcript:
        """Return `detected` when given, else the plain result tagged as Tamil with p=0.99."""
        text = await self.transcribe(audio, mime)
        if self.detected is not None:
            return self.detected
        return Transcript(text, "ta-IN", 0.99)


class FakeSynthesizer:
    """Deterministic test double for Synthesizer."""

    def __init__(self, result: bytes | BaseException, delay_s: float = 0.0) -> None:
        self.result = result
        self.delay_s = delay_s
        self.calls: list[str] = []
        self.language_codes: list[str] = []

    async def synthesize(self, text: str, language_code: str = "ta-IN") -> bytes:
        self.calls.append(text)
        self.language_codes.append(language_code)
        if self.delay_s > 0:
            await asyncio.sleep(self.delay_s)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


class FakeWhatsAppClient:
    """Deterministic test double for WhatsAppClient that records every call."""

    def __init__(
        self,
        *,
        download_result: tuple[bytes, str] | BaseException = (
            b"fake-ogg",
            "audio/ogg; codecs=opus",
        ),
        upload_result: str | BaseException = "media-out-1",
        send_text_error: BaseException | None = None,
        send_audio_error: BaseException | None = None,
    ) -> None:
        self.download_result = download_result
        self.upload_result = upload_result
        self.send_text_error = send_text_error
        self.send_audio_error = send_audio_error
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    async def download_media(self, media_id: str) -> tuple[bytes, str]:
        self.calls.append(("download_media", (media_id,)))
        if isinstance(self.download_result, BaseException):
            raise self.download_result
        return self.download_result

    async def upload_media(self, data: bytes, mime: str) -> str:
        self.calls.append(("upload_media", (data, mime)))
        if isinstance(self.upload_result, BaseException):
            raise self.upload_result
        return self.upload_result

    async def send_text(self, to: str, body: str) -> None:
        self.calls.append(("send_text", (to, body)))
        if self.send_text_error is not None:
            raise self.send_text_error

    async def send_audio(self, to: str, media_id: str) -> None:
        self.calls.append(("send_audio", (to, media_id)))
        if self.send_audio_error is not None:
            raise self.send_audio_error
