import asyncio


class FakeTranscriber:
    """Deterministic test double for Transcriber."""

    def __init__(self, result: str | BaseException, delay_s: float = 0.0) -> None:
        self.result = result
        self.delay_s = delay_s
        self.calls: list[tuple[bytes, str]] = []

    async def transcribe(self, audio: bytes, mime: str) -> str:
        self.calls.append((audio, mime))
        if self.delay_s > 0:
            await asyncio.sleep(self.delay_s)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


class FakeSynthesizer:
    """Deterministic test double for Synthesizer."""

    def __init__(self, result: bytes | BaseException, delay_s: float = 0.0) -> None:
        self.result = result
        self.delay_s = delay_s
        self.calls: list[str] = []

    async def synthesize(self, text_ta: str) -> bytes:
        self.calls.append(text_ta)
        if self.delay_s > 0:
            await asyncio.sleep(self.delay_s)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result
