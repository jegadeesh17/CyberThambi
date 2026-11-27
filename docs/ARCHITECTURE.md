# Cyber Thambi: Architecture

Status: DRAFT

How Cyber Thambi is built: stack, modules, API contract, tests and setup. Requirements live in [the spec](SPEC.md); the reasons behind each choice live in [the decision records](DECISIONS.md).

## Overview

Cyber Thambi is one web screen served by one FastAPI process in one container at http://localhost:8000. The browser sends either typed text or a short voice recording to `POST /api/check`. The server turns voice into text through Sarvam speech-to-text, runs the deterministic scam rules (`scam_rules.check`), turns the spoken verdict into Tamil audio through Sarvam text-to-speech, and returns everything in one response. Nothing is stored on the server. The family name and number stay in the browser's localStorage. Without a `SARVAM_API_KEY` the app runs fully on typed text and sample phrases. The only external service is Sarvam ([ADR-0002](DECISIONS.md#adr-0002-sarvam-for-speech-in-both-directions)).

## Technology stack

| Layer | Choice |
|---|---|
| Backend | Python 3.13, FastAPI, Pydantic v2, httpx (async), python-multipart, python-dotenv, uvicorn |
| Backend tests and lint | pytest, ruff |
| Frontend | React 19, Vite, TypeScript |
| Frontend tests and lint | Vitest with jsdom and Testing Library, oxlint, `tsc` type check |
| Browser tests | Playwright with Chromium, `@axe-core/playwright` for contrast checks |
| Packaging | One multi-stage Docker image (`node:24-slim` build stage, `python:3.13-slim` runtime), one-service `docker-compose.yml` |

Python dependencies are pinned in one root `requirements.txt`; tool configuration lives in the root `pyproject.toml` ([ADR-0009](DECISIONS.md#adr-0009-one-pinned-requirementstxt-at-the-repository-root)).

## Test commands

All commands run from the repository root with the root `.venv` activated (`source .venv/Scripts/activate` in Git Bash).

- **Fast** (after every change):
  `python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test`
- **Full** (before a commit that closes a milestone):
  `python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test && npm --prefix frontend run build && docker compose build`
- **One file:** `python -m pytest -q backend/tests/test_<module>.py`, or `npm --prefix frontend run test -- src/<path>.test.tsx` (the path is relative to `frontend/`, because npm runs scripts there).
- **Browser checks** (needs the container running): `docker compose up -d --build`, then `npm --prefix frontend run e2e`. This covers screenshots at 360 px and desktop, computed text sizes, touch targets, axe contrast and horizontal scroll.

Configuration that makes these commands work:

- Root `pyproject.toml`, `[tool.pytest.ini_options]`: `testpaths = ["backend/tests"]`, `pythonpath = ["backend"]` (tests import `app.scam_rules`), `addopts = "--strict-markers"`, and `markers = ["slow: calls live Sarvam or needs a running server; excluded from the fast suite"]`.
- Root `pyproject.toml`, `[tool.ruff]`: `target-version = "py313"`, `line-length = 100`, lint rules `E, F, I, B, UP`.
- `frontend/package.json` scripts: `lint` = `oxlint src e2e && tsc -b`, `test` = `vitest run`, `build` = `tsc -b && vite build`, `dev` = `vite`, `e2e` = `playwright test`.
- Live Sarvam tests are marked `slow` and skip when `SARVAM_API_KEY` is unset. Other tests never read the real `.env`: a `conftest.py` fixture overrides `get_settings` with explicit values.
- Speech timeouts come from `Settings`, so timeout tests use a 0.05 s limit and a fake that sleeps 0.2 s. No test waits 8 s.

## Preview and screenshot commands

- **Preview (container):** `docker compose up --build`, then open http://localhost:8000.
- **Preview (development):** `python -m uvicorn app.main:app --app-dir backend --reload --port 8000` and, in a second terminal, `npm --prefix frontend run dev`. Open http://localhost:5173; Vite proxies `/api` to port 8000, so the browser still sees one origin.
- **Preview (frontend only, mock API):** `npm --prefix frontend run dev -- --mode mock`. The mock adapter answers every call, so the backend is not needed.
- **Screenshot:** `npx --prefix frontend playwright screenshot --viewport-size=360,800 --full-page http://localhost:8000 <temp-dir>/main-360.png` (and `--viewport-size=1280,800` for desktop). Verdict screenshots for AC-38 come from the e2e suite, which types a sample and waits for the verdict.

## Components

```mermaid
flowchart LR
  UI[Browser: one React screen] -->|same origin /api| R[main.py routes]
  UI --> LS[(localStorage: consent flag, family name and number)]
  R --> SR[scam_rules.check]
  SR --> TT[texts_ta]
  R --> SEAM{{speech seam: Transcriber, Synthesizer}}
  SEAM --> ST[SarvamTranscriber] --> SV1[(Sarvam speech-to-text)]
  SEAM --> SS[SarvamSynthesizer] --> SV2[(Sarvam text-to-speech)]
  SEAM --> DS[DisabledSpeech]
  R --> CF[config.Settings]
  R --> STATIC[built frontend in frontend/dist]
```

- **scam_rules:** turns text into a `Verdict`. Pure, deterministic, standard library plus `texts_ta` only.
- **texts_ta:** every Tamil verdict string, in one file for native review.
- **speech:** the speech seam, its two Sarvam adapters and the keyless adapter.
- **config:** reads environment variables once into a frozen `Settings`.
- **main (routes):** validates input, calls speech and rules, picks the notice, never returns 500, and serves the frontend.
- **frontend:** one screen. It renders the verdict, plays the audio, records voice and keeps the family number.

## Directory layout

```
backend/app/main.py          routes, request validation, catch-all handler, static mount
backend/app/scam_rules.py    check(text) -> Verdict, word_count(text)
backend/app/texts_ta.py      Tamil verdict strings (signs, headlines, advice, spoken lines)
backend/app/speech.py        Transcriber, Synthesizer, Sarvam adapters, DisabledSpeech, providers
backend/app/config.py        Settings, load_settings(), get_settings()
backend/tests/               pytest: conftest.py, fakes.py, test_scam_rules.py, test_corpus.py,
                             test_samples.py, test_api_check.py, test_api_speak.py,
                             test_privacy_logs.py, test_structure.py, test_live_sarvam.py (slow)
frontend/src/                React app; *.test.ts(x) files sit next to the code they test
frontend/src/samples.json    the 4 sample phrases (read by the UI and by test_samples.py)
frontend/e2e/                Playwright specs (screenshots, layout, axe)
Dockerfile  docker-compose.yml  .env.example  requirements.txt  pyproject.toml
```

## Scam rules module

`backend/app/scam_rules.py` is the deep module of the project. Callers know only this interface:

```python
Level = Literal["danger", "suspicious", "not_sure"]

@dataclass(frozen=True)
class Verdict:
    level: Level
    rule_ids: tuple[str, ...]   # matched cue ids, in cue-table order
    signs: tuple[str, ...]      # one Tamil label per rule id, same order
    headline_ta: str
    advice_ta: tuple[str, ...]
    spoken_ta: str              # one paragraph, under 400 characters

def check(text: str) -> Verdict: ...
def word_count(text: str) -> int: ...   # len(text.split())
```

Hidden implementation:

- **Normalisation:** Unicode NFC, `casefold()`, every character that is not a letter, digit or combining mark becomes a space (Tamil vowel signs are combining marks and are kept), then whitespace collapses into tokens. A second form, `compact`, joins the tokens with no spaces.
- **Matching** ([ADR-0012](DECISIONS.md#adr-0012-stem-substring-matching-and-its-false-alarms)): every stem is stored already normalised and without spaces. A stem of 3 characters or fewer (`otp`, `upi`, `pin`, `eb`, `cbi`, `kyc`, `apk`, `now`) matches only at the start of a token, so `otpa` matches and `shopping` does not match `pin`. A longer stem matches anywhere in `compact`, which covers suffixes, merged words and split words (`digital arrest`, `digitalarrest`, `digi tal arrest`).
- **Cue table:** `CUES: tuple[Cue, ...]`, where `Cue(rule_id, group, stems)` lists Tamil-script, Tanglish and English stems plus common mis-hearings. A structural test checks that every stem is normalised and that every rule id has a sign in `texts_ta.SIGNS`.

| Group | Rule ids |
|---|---|
| ASK | `ASK_PAY`, `ASK_OTP`, `ASK_INSTALL`, `ASK_REMOTE_APP`, `ASK_LINK`, `ASK_ID_DETAILS` |
| PRETEXT | `PRETEXT_POLICE` (police, CBI, customs, court, arrest, parcel or courier with drugs), `PRETEXT_DIGITAL_ARREST`, `PRETEXT_EB`, `PRETEXT_BANK_KYC`, `PRETEXT_PRIZE`, `PRETEXT_JOB`, `PRETEXT_TRADING`, `PRETEXT_REFUND`, `PRETEXT_CHALLAN`, `PRETEXT_RECOVERY` |
| PRESSURE | `PRESSURE_URGENT` (now, urgent, within 1 hour, today only), `PRESSURE_STAY_ON_CALL`, `PRESSURE_SECRET`, `PRESSURE_THREAT` |

- **Levels:** `danger` if any ASK id matches together with any PRETEXT or PRESSURE id, or if `PRETEXT_DIGITAL_ARREST` or `ASK_REMOTE_APP` matches alone. `suspicious` if anything else matches. `not_sure` if nothing matches (empty `rule_ids` and `signs`). There is no fourth level and never a "safe" one ([ADR-0004](DECISIONS.md#adr-0004-never-give-a-safe-verdict)).
- **Advice:** danger and suspicious get `ADVICE_CORE` first. not_sure gets `NOT_SURE_LINE`. Every verdict ends with `CALL_FAMILY_LINE`, then `CALL_1930_LINE`.
- **Spoken text:** headline, up to 3 signs, the first advice line and the two call lines, joined as one paragraph. Signs are dropped from the end until the paragraph is under 400 characters.
- **Guarantees, each tested:** the same input gives the same output; imports are standard library and `texts_ta` only (an `ast` test); no file or network access; no verdict field contains `safe`, `பாதுகாப்பானது` or `paadhugaappu`.

## Tamil texts module

`backend/app/texts_ta.py` holds constants only: `SIGNS: dict[str, str]` (rule id to chip label), `HEADLINES: dict[Level, str]`, `ADVICE_CORE`, `NOT_SURE_LINE`, `CALL_FAMILY_LINE`, `CALL_1930_LINE`, and the joiners used to build `spoken_ta`. A header comment marks the wording as a draft awaiting the project owner's native review. Tests compare against these constants, never against literal Tamil, so a wording change does not break tests. Screen and notice strings live in the frontend (`frontend/src/texts.ts`).

## Speech seam

`backend/app/speech.py`. The seam sits between the routes and any speech provider.

```python
class Transcriber(Protocol):
    async def transcribe(self, audio: bytes, mime: str) -> str: ...

class Synthesizer(Protocol):
    async def synthesize(self, text_ta: str) -> bytes: ...   # audio file bytes (WAV expected)

class SpeechError(Exception): ...           # any provider failure, wraps httpx errors
class SpeechDisabled(SpeechError): ...      # no key configured
```

| Adapter | Behaviour |
|---|---|
| `SarvamTranscriber(api_key, model, client)` | Sends the bytes from memory as a multipart `file` with `language_code=ta-IN` to Sarvam speech-to-text and returns the transcript. httpx timeout 8 s. |
| `SarvamSynthesizer(api_key, model, speaker, client)` | Sends `text_ta` with `target_language_code=ta-IN` to Sarvam text-to-speech and returns the decoded audio bytes. httpx timeout 6 s. |
| `DisabledSpeech` | Implements both protocols. Every call raises `SpeechDisabled`. Used when `SARVAM_API_KEY` is unset. |
| `FakeTranscriber(result, delay_s=0)`, `FakeSynthesizer(result, delay_s=0)` | Live in `backend/tests/fakes.py`. `result` is a value or an exception to raise. Each fake records its calls. |

The exact Sarvam request fields and model names are confirmed in S1 (see [Open questions](#open-questions)).

**Wiring:** FastAPI dependencies `get_transcriber` and `get_synthesizer` (in `speech.py`) take `Settings` and the shared `httpx.AsyncClient`. The client is created in the app lifespan and closed on shutdown. They return the Sarvam adapters when a key is set and `DisabledSpeech` otherwise. Tests plug fakes in through `app.dependency_overrides[get_transcriber]` and `app.dependency_overrides[get_synthesizer]`. Overriding only `get_settings` with no key gives the real `DisabledSpeech` path.

**Timeouts are enforced by the caller,** so they apply to fakes too: the routes wrap each call in `asyncio.wait_for(..., settings.stt_timeout_s)` or `settings.tts_timeout_s`. The httpx timeouts in the adapters are a second guard.

## Configuration

`backend/app/config.py` defines `Settings`, a frozen dataclass. Pydantic-settings is not used. `load_settings()` calls `load_dotenv()` (it does nothing if there is no `.env`), then reads `os.environ`. `get_settings()` is the FastAPI dependency.

| Variable (`.env.example`) | Default | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | unset | Turns voice on. Unset or empty means `voice_enabled = false`. |
| `SARVAM_STT_MODEL` | Sarvam's current Tamil transcription model, confirmed in S1 | Speech-to-text model |
| `SARVAM_TTS_MODEL` | Sarvam's current Bulbul model, confirmed in S1 | Text-to-speech model |
| `SARVAM_TTS_SPEAKER` | a Tamil-capable Bulbul voice, confirmed in S1 | TTS voice |
| `LOG_LEVEL` | `INFO` | Root log level |

These are code constants on `Settings`, not environment variables: `stt_timeout_s = 8.0`, `tts_timeout_s = 6.0`, `inline_tts = True` (see [Spoken verdict timing](#spoken-verdict-timing)), `max_text_chars = 2000`, `max_audio_bytes = 1_000_000`, `max_body_bytes = 1_048_576`, `max_speak_chars = 400`.

## Routes

`backend/app/main.py` holds the routes, the Pydantic response models (`VerdictOut`, `CheckResponse`, `SpeakResponse`, `ConfigResponse`), input validation and the notice choice. It contains no rule logic.

- **Body cap middleware:** a request body over `max_body_bytes` gets 413 before multipart parsing starts. This keeps every accepted upload below Starlette's 1 MiB in-memory spool limit, so audio never spills to a temporary file.
- **Catch-all middleware:** the outermost middleware catches any exception, logs only its class name, and returns 200 with `{"heard": "", "verdict": null, "audio_base64": null, "notice": "error"}`. Nothing reaches Starlette's 500 handler.
- **Validation errors:** FastAPI's default 422 is replaced by 400 with the error body below.
- **Static frontend:** `StaticFiles(directory=<repo>/frontend/dist, html=True)` is mounted at `/` after the `/api` routes, and only if the directory exists.
- **No CORS middleware:** the frontend is same-origin, both in the container and through the Vite proxy.

## API contract

All bodies are JSON unless stated. Every outcome that is not a validation error returns 200, and problems are reported in `notice`.

### Notice codes

| `notice` | Frontend string | Meaning |
|---|---|---|
| `no_key` | S-NO-KEY | Voice was asked for, but no Sarvam key is set |
| `cant_hear` | S-CANT-HEAR | The transcript was empty, or the frontend found the recording shorter than 1 s |
| `more_detail` | S-MORE-DETAIL | The input had 1-2 words; the verdict is still returned and shown |
| `voice_down` | S-VOICE-DOWN | Speech-to-text or text-to-speech failed or timed out |
| `error` | S-ERROR (new; wording needed, see [Open questions](#open-questions)) | Invalid request, network failure or unexpected server error |
| `null` | none | No notice |

The frontend maps codes to Tamil strings in `frontend/src/texts.ts` (`NOTICE_TEXT: Record<NoticeCode, string>`). An unknown code is shown as S-ERROR.

### GET /api/health

200 `{"status": "ok"}`.

### GET /api/config

200 `{"voice_enabled": true}` when `SARVAM_API_KEY` is set and not empty, otherwise `{"voice_enabled": false}`. The key itself is never returned.

### POST /api/check

Request: `multipart/form-data` with exactly one of `text` (string) or `audio` (file, content type `audio/*`, for example `audio/webm;codecs=opus`).

Response 200:

```json
{
  "heard": "string",
  "verdict": {
    "level": "danger | suspicious | not_sure",
    "rule_ids": ["ASK_OTP", "PRETEXT_BANK_KYC"],
    "signs": ["<Tamil label>", "<Tamil label>"],
    "headline_ta": "string",
    "advice_ta": ["string"],
    "spoken_ta": "string"
  },
  "audio_base64": "string or null",
  "notice": "no_key | cant_hear | more_detail | voice_down | error | null"
}
```

| Case | Status | heard | verdict | audio_base64 | notice |
|---|---|---|---|---|---|
| Text, 3+ words, voice on, TTS succeeds | 200 | trimmed text | `check(heard)` | base64 audio | null |
| Text, no key | 200 | trimmed text | `check(heard)` | null | null |
| Text or transcript with 1-2 words | 200 | as given | `check(heard)` | as for a normal check | `more_detail` |
| Verdict built, TTS fails or exceeds 6 s | 200 | as given | `check(heard)` | null | `voice_down` (`more_detail` takes priority) |
| Audio, no key | 200 | `""` | null | null | `no_key` |
| Audio, STT fails or exceeds 8 s | 200 | `""` | null | null | `voice_down` |
| Audio, transcript empty or whitespace | 200 | `""` | null | null | `cant_hear` |
| Audio, transcript heard | 200 | trimmed transcript, cut to 2,000 chars | `check(heard)` | as for text | as for text |
| Neither field, both fields, empty trimmed text, text over 2,000 chars, audio not `audio/*` | 400 | error body | | | |
| Audio over 1,000,000 bytes, or body over 1 MiB | 413 | error body | | | |
| Any unexpected exception | 200 | `""` | null | null | `error` |

### POST /api/speak

Used when the check response has no audio (see [Spoken verdict timing](#spoken-verdict-timing)). Request `{"text": "string"}`: 1-400 characters after trimming, normally `verdict.spoken_ta`.

| Case | Status | Body |
|---|---|---|
| Synthesis succeeds | 200 | `{"audio_base64": "<base64 audio>", "notice": null}` |
| No key | 200 | `{"audio_base64": null, "notice": "no_key"}` |
| Fails or exceeds 6 s | 200 | `{"audio_base64": null, "notice": "voice_down"}` |
| Missing, empty or over-length text, or not JSON | 400 | error body |

The audio comes back base64-encoded in JSON, not as a raw audio body, so both endpoints share one frontend playback path.

### Error bodies

400 and 413 return `{"heard": "", "verdict": null, "audio_base64": null, "notice": "error", "error": "<code>"}`, where `<code>` is one of `missing_input`, `both_inputs`, `empty_text`, `text_too_long`, `not_audio`, `audio_too_large`, `invalid_request`. The `error` field is for tests and developers. The screen shows only S-ERROR.

## Spoken verdict timing

Text-to-speech inside `POST /api/check` can delay the text verdict by up to 6 s (up to 14 s on the voice path, with speech-to-text first). The fallback keeps the API contract unchanged ([ADR-0010](DECISIONS.md#adr-0010-spoken-audio-inside-the-check-response-with-a-speak-fallback)).

- **Server:** when `Settings.inline_tts` is `True`, the route synthesizes `spoken_ta` within the 6 s budget and returns `audio_base64`, or `null` with `voice_down`. When it is `False`, the route skips synthesis and returns `audio_base64: null` with no notice.
- **Frontend, always:** render the full text verdict first. Then, if `audio_base64` is present, play it. If it is null, `voice_enabled` is true, a verdict exists and `notice` is not `voice_down` or `no_key`, call `POST /api/speak` with `verdict.spoken_ta` and play the result, or show S-VOICE-DOWN.
- **M1 behaviour:** `inline_tts = True`. Tests cover both values. With no key, audio is always null and `/api/speak` is never called.
- **M2 switch:** if S1 measures text-to-speech above 2 s median, set `inline_tts = False`. The text verdict then arrives right after the rules run, and audio follows through `/api/speak`. It is a one-line change, with no contract or frontend change.

## Frontend

### Components

`frontend/src/`: `main.tsx` mounts `App` inside `ApiProvider`. `index.html` has `<html lang="ta">`.

| Component | Responsibility |
|---|---|
| `App.tsx` | Screen state (`idle`, `recording`, `checking`, `result`), the current text, the last response and the notice. A request counter drops stale responses. Check is disabled while a check runs or the box is blank. |
| `ConsentNotice` | S-CONSENT with one S-OK button. Writes the consent flag. |
| `MicButton` + `useRecorder` | 72 px+ mic button, seconds timer, auto-stop at 25 s, tap to stop. With `voice_enabled` false it shows S-NO-KEY and never starts recording. A recording under 1 s shows `cant_hear` locally and sends nothing. |
| `CheckBox` | Text area (`maxLength=2000`), labelled S-HEARD after a voice check, with S-CHECK or S-CHECK-AGAIN |
| `Examples` | Collapsible S-EXAMPLES list built from `samples.json`. A tap fills the box and runs the check. Not rendered when `?demo=off`. |
| `VerdictCard` | Level styles: danger red, suspicious amber, not_sure grey, no green token anywhere. Shows the headline, one chip per sign, every advice line, a replay button only when audio exists, and `CallButtons` |
| `CallButtons` | S-CALL-FAMILY (`tel:+91XXXXXXXXXX` with the family name, or opens `FamilySetup` when none is saved), S-CALL-1930 (`tel:1930`), and the S-REPORT link to `https://cybercrime.gov.in` |
| `FamilySetup` | Name and number form. `lib/phone.ts` strips spaces, accepts `^(\+91)?[6-9]\d{9}$`, stores `+91XXXXXXXXXX`, and shows a short error otherwise |
| `NoticeBanner` | Shows `NOTICE_TEXT[notice]` |

Helpers: `lib/storage.ts`, `lib/phone.ts`, `lib/audio.ts` (`playBase64(b64)` plays `data:audio/wav;base64,...` and is mocked in Vitest so tests can assert that the DOM renders before playback), `texts.ts` (screen strings and `NOTICE_TEXT`), and `samples.json`. `?demo=off` is read once in `App` with `new URLSearchParams(location.search).get("demo") === "off"`. Styles: one CSS file with tokens. Body and button text are 20 px or larger, touch targets 56 px or larger, `:focus-visible` outlines show focus, and the screen has a single column that fits a 360 px width.

### API client and mock adapter

```ts
export type NoticeCode = "no_key" | "cant_hear" | "more_detail" | "voice_down" | "error";
export interface ApiClient {
  getConfig(): Promise<{ voice_enabled: boolean }>;   // on failure: { voice_enabled: false }
  checkText(text: string): Promise<CheckResult>;      // multipart field "text"
  checkAudio(audio: Blob): Promise<CheckResult>;      // multipart field "audio", file "voice.webm"
  speak(text: string): Promise<SpeakResult>;
}
```

- `api/types.ts` mirrors the JSON shapes above.
- `api/httpClient.ts` is the only file that calls `fetch`; a Vitest structural test enforces this. It never throws: network failures and non-2xx responses become `{heard: "", verdict: null, audio_base64: null, notice: "error"}`.
- `api/mockClient.ts` returns canned verdicts for every level and every notice. It is used by Vitest and by `--mode mock`.
- `ApiProvider` picks `mockClient` when `import.meta.env.MODE === "mock"` and `httpClient` otherwise. Tests inject their own client.
- The client takes no family data, so the name and number cannot enter a request.

### Browser storage

localStorage only, wrapped in try/catch so that private browsing still works:

- `cyberThambi.consent` = `"1"`
- `cyberThambi.family` = `{"name": "...", "number": "+91XXXXXXXXXX"}`

Nothing else is stored, and nothing in storage is sent to the server.

### Recording

`MediaRecorder` records `audio/webm;codecs=opus` when the browser supports it, otherwise the browser default. The blob is sent as is, with no conversion and no ffmpeg. Twenty-five seconds of Opus is about 100 KB, far below the 1 MB limit. The microphone needs a secure context: `localhost` works on the laptop, and an Android phone can reach the laptop through `adb reverse tcp:8000 tcp:8000` and then open `http://localhost:8000`.

## Docker

- **`Dockerfile`, stage 1 (`node:24-slim`):** `npm ci` and `npm run build` in `/web`.
- **`Dockerfile`, stage 2 (`python:3.13-slim`):** `pip install --no-cache-dir -r requirements.txt`, copy `backend/` to `/app/backend` and the build output to `/app/frontend/dist`, run as a non-root user, then `CMD ["uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]`.
- **`docker-compose.yml`:** one service `app`, `build: .`, `ports: ["127.0.0.1:8000:8000"]`, and `env_file: [{path: .env, required: false}]` (needs Compose 2.24 or later).

## Logging

The `cyber_thambi` logger writes one line per request: path (`text` or `audio`), `level`, `rule_ids`, `notice`, `stt_ms`, `tts_ms`, `total_ms`. Errors log only the exception class name. Uvicorn access logs (method, path, status) stay on, because URLs carry no user data. `test_privacy_logs.py` captures every log record at DEBUG during voice and typed checks and asserts that no input text, heard text or audio bytes appear.

## Security and data

- **Data handled:** voice recordings, their transcripts and typed or pasted message text. These can contain personal details, such as names, amounts, account or Aadhaar fragments and phone numbers. Also the family member's name and mobile number. No payment, health or login data.
- **Never stored on the server:** audio, transcripts, input text or verdicts. There is no database, and no file is written. Audio stays in memory: the 1 MiB body cap keeps uploads inside Starlette's in-memory spool, and the adapter sends bytes, not a file path. Data lives only for the duration of one request ([ADR-0006](DECISIONS.md#adr-0006-no-storage-on-the-server)).
- **Never logged:** input text, heard text, audio, `spoken_ta`, exception messages (only class names), the API key, and the family name or number.
- **Browser only:** the consent flag and the family name and number, in localStorage. The frontend API client has no parameter that could carry them.
- **External service:** Sarvam receives the audio for speech-to-text and `spoken_ta` for text-to-speech, over HTTPS, with the key in a request header. It never receives the family data. Sarvam's own retention policy applies, and the consent notice tells users their voice is turned into text.
- **Trust boundaries and validation:** browser to server: one of `text` (trimmed, 1-2,000 chars) or `audio` (`audio/*`, 1,000,000 bytes at most, body 1 MiB at most). `/api/speak` text is 1-400 chars. Server to Sarvam: 8 s and 6 s budgets, and every failure becomes a notice. Sarvam responses are parsed defensively, and a missing field counts as a failure.
- **Authentication and authorization:** none, by design: a single-user local prototype with no login (see the spec's non-goals). To keep others on the network from spending the owner's Sarvam credits, Compose publishes the port on `127.0.0.1` only.
- **Secrets:** `SARVAM_API_KEY` comes only from the environment or `.env`. `.env` is git-ignored, and `.env.example` lists names only. `/api/config` exposes only a boolean, and the key never reaches the browser.
- **CORS:** not enabled. The app is same-origin only.

## Setup requirements

**Tools**

| Tool | Minimum version | Check command |
|---|---|---|
| Git | 2.40 | `git --version` |
| Python | 3.13 | `python --version` |
| Node.js (with npm) | 24 | `node --version` |
| Docker Engine / Desktop | 24 | `docker --version` |
| Docker Compose | 2.24 (for `required: false`) | `docker compose version` |
| Playwright with Chromium | 1.50 | `npx --prefix frontend playwright --version`; install the browser with `npx --prefix frontend playwright install chromium` |
| Impeccable (optional design check) | any | the project owner's launcher check |

**Accounts and credentials**

| Service | Variable | First needed | Where to get it | Cost | Tests without it |
|---|---|---|---|---|---|
| Sarvam AI (speech-to-text and text-to-speech) | `SARVAM_API_KEY` | M2 (M1 needs no key) | https://dashboard.sarvam.ai | about ₹1 per voice check (STT plus TTS) | `FakeTranscriber` and `FakeSynthesizer` through dependency overrides; the live tests are `slow` and skip without the key |

**Local services**

None. No database, queue or extra container.

## Expensive to change

- **The API contract** (`/api/check` fields, the verdict shape, notice codes, status codes): the frontend types, the mock adapter and most backend tests are built on it.
- **Rule ids and cue groups:** the corpus tests, the `SIGNS` mapping, the logs and the level logic all name them. Renaming means touching every layer.
- **The matching approach** (normalise, short-stem prefix, long-stem compact substring): the 50+ phrase corpus is tuned to it. Switching to fuzzy or edit-distance matching would mean re-tuning every expected level.
- **The no-storage promise:** the consent text shown to users says we keep nothing. Adding any storage would break a public promise, not just change code.
- **The speech seam signature** (async, bytes plus mime in, text out; text in, audio bytes out): it isolates Sarvam. Keeping it means another provider is one new adapter.
- **One container with the frontend served by FastAPI:** the static mount path, the Docker stages and the same-origin security stance assume it. Splitting would add CORS and a second service.
- **localStorage keys:** renaming them silently drops every device's consent flag and family number.

## Open questions

- **S-ERROR wording:** the spec's string list has no generic error string. We added S-ERROR ("Something went wrong. Please try again.") for the `error` notice; the Tamil wording needs the project owner's review.
- **AC-09 and inline audio:** with `inline_tts = True`, Check again posts text to `/api/check`, and that response already carries the new spoken audio, so `/api/speak` is called only on the fallback path. We read AC-09 as "the new verdict is spoken"; confirm.
- **Audio format:** we expect Sarvam text-to-speech to return base64 WAV, and the frontend plays `audio/wav`. Confirm in S1.

### S1: live Sarvam speech check (to fill in M2)

| Item | Result |
|---|---|
| Speech-to-text endpoint, request fields and model name (the project owner named Saaras; Sarvam also offers Saarika for same-language transcription; confirm which returns Tamil text rather than an English translation) | TBD |
| Text-to-speech endpoint, request fields, model name, Tamil speaker and returned format | TBD |
| Browser WebM/Opus accepted as is | TBD |
| Script returned for Tamil and for Tanglish speech (Tamil script, Latin or mixed), and whether the cue table covers it | TBD |
| Latency for each of the 3 recordings and 3 syntheses; decision on `inline_tts` | TBD |
| Accuracy on an older voice and in a noisy room | TBD |
