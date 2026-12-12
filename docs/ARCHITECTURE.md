# Cyber Thambi: Architecture

Status: FROZEN (2026-11-28)
Amended 2026-11-29 by ADR-0014
Corrected 2026-11-30 to match the shipped code (timeouts, config response, public host guard, file list); no contract change
Amended 2026-12-12 by ADR-0016 to ADR-0024 (English WhatsApp replies, rule changes, spoken reply, hosting); the web API contract is unchanged

How Cyber Thambi is built: stack, modules, API contract, tests and setup. Requirements live in [the spec](SPEC.md); the reasons behind each choice live in [the decision records](DECISIONS.md). From here on, this document changes only together with a new decision record that supersedes the one it changes.

## Overview

Cyber Thambi is one web screen served by one FastAPI process in one container at http://localhost:8000. The browser sends either typed text or a short voice recording to `POST /api/check`. The server turns voice into text through Sarvam speech-to-text, runs the deterministic scam rules (`scam_rules.check`), turns the spoken verdict into Tamil audio through Sarvam text-to-speech, and returns everything in one response. Nothing is stored on the server. The family name and number stay in the browser's localStorage. Without a `SARVAM_API_KEY` the app runs fully on typed text and sample phrases. The main channel is a WhatsApp contact: a signed Meta webhook brings in a voice note or text, and the same rules and speech seam send back a text verdict in Tamil or English and, for a voice note, a spoken reply ([WhatsApp channel](#whatsapp-channel), [ADR-0014](DECISIONS.md#adr-0014-whatsapp-voice-note-contact-as-the-main-channel-web-app-as-keyless-demo), [ADR-0016](DECISIONS.md#adr-0016-english-replies-and-language-routing-on-whatsapp)). The webhook is hosted on Render, which serves nothing else ([Hosting](#hosting), [ADR-0020](DECISIONS.md#adr-0020-hosting-the-whatsapp-webhook-on-render)). The web screen is the keyless demo and backup. The external services are Sarvam ([ADR-0002](DECISIONS.md#adr-0002-sarvam-for-speech-in-both-directions)) and, only when WhatsApp is configured, Meta's WhatsApp Cloud API.

## Technology stack

| Layer | Choice |
|---|---|
| Backend | Python 3.13, FastAPI, Pydantic v2, httpx (async), python-multipart, python-dotenv, uvicorn |
| Backend tests and lint | pytest, ruff |
| Frontend | React 19, Vite, TypeScript; Noto Sans and Noto Sans Tamil variable fonts bundled from `@fontsource-variable` ([ADR-0013](DECISIONS.md#adr-0013-bundled-noto-sans-tamil-fonts)) |
| Frontend tests and lint | Vitest with jsdom and Testing Library (config in the `test` block of `frontend/vite.config.ts`), oxlint, `tsc` type check |
| Browser tests | Playwright with Chromium, `@axe-core/playwright` for contrast checks (dev dependencies added with the browser-test suite) |
| Packaging | One multi-stage Docker image (`node:24-slim` build stage, `python:3.13-slim` runtime), one-service `docker-compose.yml` |

Python dependencies are pinned in one root `requirements.txt`; tool configuration lives in the root `pyproject.toml` ([ADR-0009](DECISIONS.md#adr-0009-one-pinned-requirementstxt-at-the-repository-root)).

## Test commands

All commands run from the repository root with the root `.venv` activated (`source .venv/Scripts/activate` in Git Bash).

- **Fast** (after every change):
  `python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test`
- **Full** (before a commit that completes a feature):
  `python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test && npm --prefix frontend run build && docker compose build`
- **One file:** `python -m pytest -q backend/tests/test_<module>.py`, or `npm --prefix frontend run test -- src/<path>.test.tsx` (the path is relative to `frontend/`, because npm runs scripts there).
- **Browser checks** (needs the container running): `docker compose up -d --build`, then `npm --prefix frontend run e2e`. This covers screenshots at 360 px and desktop, computed text sizes, touch targets, axe contrast and horizontal scroll. The `e2e` script is not part of the fast or full command.

Configuration that makes these commands work:

- Root `pyproject.toml`, `[tool.pytest.ini_options]`: `testpaths = ["backend/tests"]`, `pythonpath = ["backend"]` (tests import `app.scam_rules`), `addopts = "--strict-markers"`, and `markers = ["slow: calls live Sarvam or needs a running server; excluded from the fast suite"]`.
- Root `pyproject.toml`, `[tool.ruff]`: `target-version = "py313"`, `line-length = 100`, lint rules `E, F, I, B, UP`.
- `frontend/package.json` scripts: `dev` = `vite`, `build` = `tsc -b && vite build`, `preview` = `vite preview`, `lint` = `oxlint src e2e && tsc -b`, `e2e` = `playwright test`, `test` = `vitest run`.
- Live Sarvam tests are marked `slow` and skip when `SARVAM_API_KEY` is unset. Other tests never read the real `.env`: a `conftest.py` fixture overrides `get_settings` with explicit values.
- Speech timeouts come from `Settings`, so timeout tests use a 0.05 s limit and a fake that sleeps 0.2 s. No test waits 8 s.

## Preview and screenshot commands

Which API the screen talks to is decided in the browser (see [API client and mock adapter](#api-client-and-mock-adapter)): `?mock=1` forces the mock, `?mock=0` forces the real API, and otherwise the mock is used under Vite `--mode mock` or while `DEFAULT_TO_MOCK` is `true`. `DEFAULT_TO_MOCK` is `false`, so the real API is used unless `?mock=1` is given.

- **Preview (container):** `docker compose up --build`, then open http://localhost:8000.
- **Preview (development):** `python -m uvicorn app.main:app --app-dir backend --reload --port 8000` and, in a second terminal, `npm --prefix frontend run dev`. Open http://localhost:5173; Vite proxies `/api` to `127.0.0.1:8000`, so the browser still sees one origin.
- **Preview (frontend only, mock API):** `npm --prefix frontend run dev -- --mode mock`, or open http://localhost:5173/?mock=1 on any dev server. The mock adapter answers every call, so the backend is not needed. Add `voice=off` to simulate a server without a Sarvam key, and `demo=off` to hide the examples (for example `?mock=1&voice=off&demo=off`).
- **Preview (built frontend):** `npm --prefix frontend run build && npm --prefix frontend run preview`, then open http://localhost:4173 (the same `/api` proxy applies).
- **Screenshot:** `npx --prefix frontend playwright screenshot --viewport-size=360,800 --full-page http://localhost:8000 <temp-dir>/main-360.png` (and `--viewport-size=1280,800` for desktop). For the mock prototype, use `http://localhost:5173/?mock=1` instead. Verdict screenshots for AC-38 come from the e2e suite, which types a sample and waits for the verdict.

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
  META[(Meta WhatsApp Cloud API)] -->|signed webhook /api/whatsapp/webhook| R
  R -->|BackgroundTasks| BOT[whatsapp_bot.handle_incoming]
  BOT --> SR
  BOT --> RL[reply_language]
  BOT --> TE[texts_en]
  BOT --> SEAM
  BOT --> WSEAM{{WhatsApp seam: WhatsAppClient}}
  WSEAM --> MC[MetaWhatsAppClient] --> META
```

- **scam_rules:** turns text into a `Verdict`. Pure, deterministic, standard library plus `texts_ta` only.
- **texts_ta:** every Tamil verdict string, in one file for native review, including the WhatsApp reply strings.
- **texts_en:** the English wording of the WhatsApp verdict replies, using the same constant names as `texts_ta`.
- **reply_language:** picks the WhatsApp reply language (`ta`, `en` or `unsupported`) from the detected voice language or the text's script and words. Standard library only.
- **speech:** the speech seam, its two Sarvam adapters and the keyless adapter.
- **config:** reads environment variables once into a frozen `Settings`.
- **main (routes):** validates input, calls speech and rules, picks the notice, never returns 500, and serves the frontend. It also checks the webhook signature and schedules WhatsApp messages.
- **whatsapp_client:** the WhatsApp seam (`WhatsAppClient`) and its Graph API adapter `MetaWhatsAppClient`.
- **whatsapp_bot:** parses webhook payloads, logs delivery statuses, runs one message through speech and rules, and formats and sends the reply.
- **frontend:** one screen. It renders the verdict, plays the audio, records voice and keeps the family number.

## Directory layout

```
backend/app/main.py          routes, request validation, catch-all handler, public-host guard, static mount
backend/app/scam_rules.py    check(text) -> Verdict and the public helpers (see Scam rules module)
backend/app/texts_ta.py      Tamil verdict strings (signs, headlines, advice, spoken lines, WhatsApp texts)
backend/app/texts_en.py      English WhatsApp verdict strings, same names as in texts_ta
backend/app/reply_language.py  from_voice(), from_text(): WhatsApp reply language
backend/app/speech.py        Transcript, Transcriber, Synthesizer, Sarvam adapters, DisabledSpeech, providers
backend/app/config.py        Settings, load_settings(), get_settings()
backend/app/whatsapp_client.py  WhatsAppClient, WhatsAppError, MetaWhatsAppClient
backend/app/whatsapp_bot.py  Incoming, parse_messages, log_statuses, format_reply, format_family_card,
                             build_spoken_en, handle_incoming
backend/tests/               pytest: conftest.py, fakes.py, test_scam_rules.py, test_corpus.py,
                             test_samples.py, test_api_check.py, test_api_speak.py,
                             test_privacy_logs.py, test_structure.py, test_speech.py,
                             test_config.py, test_reply_language.py, test_whatsapp_client.py,
                             test_whatsapp_bot.py, test_whatsapp_flows.py (signed payloads through
                             the real route, fakes only at the seams), test_api_whatsapp.py,
                             test_public_host_guard.py, test_eval_heldout.py, test_smoke.py,
                             test_live_sarvam.py (slow)
backend/eval/                held-out set (heldout.json), digital-arrest development set
                             (dev_digital_arrest.json) and run_eval.py (--dataset), a report, not a gate
frontend/src/                main.tsx, App.tsx, texts.ts, styles.css, vite-env.d.ts; *.test.ts(x) sit next to their code
frontend/src/api/            types, httpClient, mockClient, mockVerdicts, mockAudio, select, ApiProvider
frontend/src/components/     one file per screen component, plus Modal and Icon
frontend/src/hooks/          useRecorder.ts
frontend/src/lib/            storage.ts, phone.ts, audio.ts
frontend/src/test/setup.ts   Vitest setup (Testing Library matchers)
frontend/src/samples.json    the 4 sample phrases (read by the UI and by test_samples.py)
frontend/e2e/                Playwright specs and helpers (screenshots, layout, axe); config in frontend/playwright.config.ts
.github/workflows/ci.yml     CI: lint, fast tests, build, then the keyless container checks and the e2e suite
Dockerfile  .dockerignore  docker-compose.yml  .env.example  requirements.txt  pyproject.toml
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
def normalise_tokens(text: str) -> list[str]: ...
def has_call_context(text: str) -> bool: ...   # mentions a call, message, request, bank or similar
def is_greeting(text: str) -> bool: ...        # at most 3 words, every word a greeting
def payment_made(text: str) -> bool: ...       # says money was already sent ("was not paid" is not)
def advice_lines(level, rule_ids, texts: ModuleType) -> tuple[str, ...]: ...   # texts_ta or texts_en
def build_spoken_text(headline, signs, tail, texts: ModuleType) -> str: ...    # under 400 characters
```

The WhatsApp bot uses the helpers; `advice_lines` and `build_spoken_text` take the texts module, so Tamil and English replies are built by the same code and always have the same number of lines.

Hidden implementation:

- **Normalisation:** Unicode NFC, `casefold()`, every character that is not a letter, digit or combining mark becomes a space (Tamil vowel signs are combining marks and are kept), then whitespace collapses into tokens. A second form, `compact`, joins the tokens with no spaces.
- **Matching** ([ADR-0012](DECISIONS.md#adr-0012-stem-substring-matching-and-its-false-alarms)): every stem is stored already normalised and without spaces. A stem of 3 characters or fewer (`otp`, `upi`, `pin`, `eb`, `cbi`, `kyc`, `apk`, `now`) matches only a whole token, or the token plus a digit or a short Tanglish ending (`s`, `a`, `la`, `ku`, `um` and similar), so `otpa`, `apps` and `appla` match while `shopping`, `applied`, `appointment` and `panna` do not. Tamil-script short stems keep matching at the start of a token. A longer stem matches anywhere in `compact`, which covers suffixes, merged words and split words (`digital arrest`, `digitalarrest`, `digi tal arrest`).
- **Cue table:** `CUES: tuple[Cue, ...]`, where `Cue(rule_id, group, stems, word_stems)` lists Tamil-script, Tanglish and English stems plus common mis-hearings. `word_stems` are Latin stems that start other everyday words (`polic` in "policy", `court` in "courtesy"), so they get the whole-token test of short stems. A structural test checks that every stem is normalised and that every rule id has a sign in `texts_ta.SIGNS`.

| Group | Rule ids |
|---|---|
| ASK | `ASK_PAY`, `ASK_OTP`, `ASK_INSTALL`, `ASK_REMOTE_APP`, `ASK_LINK`, `ASK_ID_DETAILS` |
| PRETEXT | `PRETEXT_POLICE` (police, CBI, customs, court, arrest, parcel or courier with drugs), `PRETEXT_DIGITAL_ARREST`, `PRETEXT_EB`, `PRETEXT_BANK_KYC`, `PRETEXT_PRIZE`, `PRETEXT_JOB`, `PRETEXT_TRADING`, `PRETEXT_REFUND`, `PRETEXT_CHALLAN`, `PRETEXT_RECOVERY` |
| PRESSURE | `PRESSURE_URGENT` (now, urgent, within 1 hour, today only), `PRESSURE_STAY_ON_CALL`, `PRESSURE_SECRET`, `PRESSURE_THREAT` |

- **OTP warning, not an ask** ([ADR-0024](DECISIONS.md#adr-0024-a-message-that-only-warns-about-otps-is-not-an-otp-request)): when `ASK_OTP` matches but `_is_otp_warning_only` finds only "do not share" wording ("never share your OTP", "yaarukum sollaadheenga", "சொல்லாதீர்கள்") and no unnegated request or ask verb, and the message names no caller (`_has_call_word` is false, as in a forwarded bank SMS), `ASK_OTP` is dropped before any level rule runs. A caller report keeps `ASK_OTP`, because a scammer's own "don't tell anyone" reads like a warning; the caller rule still ignores warning-only wording. A Tanglish "tell no one" verb negates only itself, so "OTP sollunga, yaarukum sollaadheenga" still asks.
- **Levels:** `danger` if any ASK id matches together with any PRETEXT or PRESSURE id; if `PRETEXT_DIGITAL_ARREST` or `ASK_REMOTE_APP` matches alone; if `_digital_arrest_pattern` holds, that is an authority story (narrow whole-word police, CBI, customs, arrest or warrant words, or `PRETEXT_DIGITAL_ARREST`) plus stay-on-the-call or secrecy pressure, with no money ask needed ([ADR-0017](DECISIONS.md#adr-0017-digital-arrest-pattern-rule)); or if `ASK_OTP` matches and a call word says someone contacted the reader ("called", "rang", "call panni", "அழைத்"), not counting "I called" ([ADR-0022](DECISIONS.md#adr-0022-a-caller-asking-for-an-otp-is-danger)). `suspicious` if anything else matches. `not_sure` if nothing matches (empty `rule_ids` and `signs`). There is no fourth level and never a "safe" one ([ADR-0004](DECISIONS.md#adr-0004-never-give-a-safe-verdict)).
- **Advice** (`advice_lines`, [ADR-0021](DECISIONS.md#adr-0021-specific-advice-per-ask)): danger and suspicious get one line per matched ASK id from `ADVICE_BY_RULE` (at most two, in cue order), then `NEXT_STEP_LINE` unless money was asked. With no ASK id they get `ADVICE_CORE`. not_sure gets `NOT_SURE_LINE`. Every verdict ends with `CALL_FAMILY_LINE`, then `CALL_1930_LINE`.
- **Spoken text** (`build_spoken_text`): headline, up to 3 signs, the first advice line and the two call lines, joined as one paragraph. Signs are dropped from the end until the paragraph is under 400 characters.
- **Guarantees, each tested:** the same input gives the same output; imports are standard library and `texts_ta` only (an `ast` test); no file or network access; no verdict field contains `safe`, `பாதுகாப்பானது` or `paadhugaappu`.

## Tamil texts module

`backend/app/texts_ta.py` holds constants only: `SIGNS: dict[str, str]` (rule id to chip label), `HEADLINES: dict[Level, str]`, `ADVICE_CORE`, `ADVICE_BY_RULE` (one line per ASK id), `NEXT_STEP_LINE`, `NOT_SURE_LINE`, `CALL_FAMILY_LINE`, `CALL_1930_LINE`, the joiners used to build `spoken_ta`, and the `WA_*` WhatsApp texts. A header comment marks the wording as a draft awaiting the project owner's native review. `backend/app/texts_en.py` holds the English version of the verdict texts and of the `WA_*` texts a verdict reply uses, under the same names. The level icons and the replies that do not depend on the reply language (`WA_WELCOME`, `WA_CANT_HEAR`, `WA_VOICE_DOWN`, `WA_UNSUPPORTED`, `WA_MEDIA_TYPE_IT`, `WA_LANG_UNSUPPORTED`) live only in `texts_ta` and are written in Tamil and English together. `WA_OFF_TOPIC` exists in both modules: bilingual in `texts_ta`, English in `texts_en`. Tests compare against these constants, never against literal Tamil, so a wording change does not break tests. Screen and notice strings live in the frontend (`frontend/src/texts.ts`).

## Speech seam

`backend/app/speech.py`. The seam sits between the routes and any speech provider.

```python
@dataclass(frozen=True)
class Transcript:
    text: str
    language_code: str | None          # as detected by the provider, for example "en-IN"
    language_probability: float | None # 0.0-1.0, None when missing or out of range

class Transcriber(Protocol):
    async def transcribe(self, audio: bytes, mime: str) -> str: ...                 # Tamil (ta-IN)
    async def transcribe_detect(self, audio: bytes, mime: str) -> Transcript: ...   # language detected

class Synthesizer(Protocol):
    async def synthesize(self, text: str, language_code: str = "ta-IN") -> bytes: ...   # WAV, or MP3 for WhatsApp

class SpeechError(Exception): ...           # any provider failure, wraps httpx errors
class SpeechDisabled(SpeechError): ...      # no key configured
```

| Adapter | Behaviour |
|---|---|
| `SarvamTranscriber(api_key, model, client)` | Sends the bytes from memory as a multipart `file` to Sarvam speech-to-text, with `language_code=ta-IN` for `transcribe` (the web path) or `unknown` for `transcribe_detect` (WhatsApp), which also reads the response's `language_code` and `language_probability`. The upload filename follows the mime type with parameters (`; codecs=opus`) stripped: `audio/ogg` → `audio.ogg`, `audio/webm` → `audio.webm`, `audio/mpeg` → `audio.mp3`, `audio/mp4` or `audio/aac` → `audio.m4a`, anything else → `audio.bin`. The full mime is still sent as the content type. httpx timeout 8 s. |
| `SarvamSynthesizer(api_key, model, speaker, client, output_codec: str \| None = None)` | Sends the text with `target_language_code` set to `language_code` (`ta-IN` by default, `en-IN` for an English WhatsApp reply) to Sarvam text-to-speech and returns the decoded audio bytes. When `output_codec` is set, the request JSON adds `"output_audio_codec": output_codec`; when it is None the request is unchanged, so the web path keeps getting WAV. httpx timeout 60 s (`TTS_HTTP_TIMEOUT_S`, kept no shorter than `tts_timeout_s`). |
| `DisabledSpeech` | Implements both protocols. Every call raises `SpeechDisabled`. Used when `SARVAM_API_KEY` is unset. |
| Shared request helper `_post_sarvam` | Both Sarvam adapters post through it; any failure becomes `SpeechError` with a fixed reason code (`stt_http_500`, `tts_transport_error`, ...), never a response body. |
| `FakeTranscriber(result, delay_s=0, detected=None)`, `FakeSynthesizer(result, delay_s=0)` | Live in `backend/tests/fakes.py`. `result` is a value or an exception to raise. `transcribe_detect` returns `detected`, or the result tagged `ta-IN` at 0.99. Each fake records its calls. |

The exact Sarvam request fields and model names are confirmed in S1 (see [Open questions](#open-questions)). The speech-to-text model is a setting; the current default is deprecated upstream and its replacement is a one-setting switch ([ADR-0019](DECISIONS.md#adr-0019-speech-to-text-model-is-a-setting)).

**Wiring:** FastAPI dependencies `get_transcriber` and `get_synthesizer` (in `speech.py`) take `Settings` and the shared `httpx.AsyncClient`. The client is created in the app lifespan and closed on shutdown. They return the Sarvam adapters when a key is set and `DisabledSpeech` otherwise. Tests plug fakes in through `app.dependency_overrides[get_transcriber]` and `app.dependency_overrides[get_synthesizer]`. Overriding only `get_settings` with no key gives the real `DisabledSpeech` path. `get_whatsapp_synthesizer(settings, client)` is the same as `get_synthesizer` but builds `SarvamSynthesizer(..., output_codec="mp3")`, because WhatsApp accepts MP3 audio and not WAV; it returns `DisabledSpeech` when there is no Sarvam key. The `Synthesizer` protocol does not change.

**Timeouts are enforced by the caller,** so they apply to fakes too: the routes wrap each call in `asyncio.wait_for(..., settings.stt_timeout_s)` or `settings.tts_timeout_s`. The httpx timeouts in the adapters are a second guard.

## Configuration

`backend/app/config.py` defines `Settings`, a frozen dataclass. Pydantic-settings is not used. `load_settings()` calls `load_dotenv()` (it does nothing if there is no `.env`), then reads `os.environ`. `get_settings()` is the FastAPI dependency.

| Variable (`.env.example`) | Default | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | unset | Turns voice on. Unset or empty means `voice_enabled = false`. |
| `SARVAM_STT_MODEL` | `saarika:v2.5` (verified live 2026-11-30; deprecated by Sarvam, Saaras v4 tested as its replacement on 2026-12-12, [ADR-0019](DECISIONS.md#adr-0019-speech-to-text-model-is-a-setting)) | Speech-to-text model |
| `SARVAM_TTS_MODEL` | `bulbul:v3` (verified live 2026-11-30; `bulbul:v2` is retired) | Text-to-speech model |
| `SARVAM_TTS_SPEAKER` | `kavitha` (a `bulbul:v3` voice) | TTS voice |
| `SPOKEN_REPLY` (`spoken_reply`) | off | `true`, `1`, `yes` or `on` turns the spoken reply on: `/api/speak` on the web, and an audio reply to WhatsApp voice notes only, never to typed messages ([ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)). Off in code; a deployment turns it on in its environment. Voice input does not depend on it. |
| `LOG_LEVEL` | `INFO` | Root log level |
| `WHATSAPP_ACCESS_TOKEN` (`whatsapp_access_token`) | unset | Graph API bearer token. Meta for Developers → your app → WhatsApp → API Setup. The temporary token expires after about 24 hours. |
| `WHATSAPP_PHONE_NUMBER_ID` (`whatsapp_phone_number_id`) | unset | The sending number's id, from the same API Setup page |
| `WHATSAPP_VERIFY_TOKEN` (`whatsapp_verify_token`) | unset | Any long random string you choose; also typed into the webhook settings |
| `WHATSAPP_APP_SECRET` (`whatsapp_app_secret`) | unset | Signs webhook calls. App settings → Basic. |
| `WHATSAPP_GRAPH_VERSION` (`whatsapp_graph_version`) | `v23.0` | Graph API version in every URL |
| `PUBLIC_HOST_SUFFIXES` (`public_host_suffixes`) | `trycloudflare.com` | Comma-separated domains treated as public (Render sets `onrender.com`). Requests on these hosts reach only the WhatsApp webhook; everything else gets 404 (see [Hosting](#hosting)). |

`whatsapp_enabled` is a property: true only when the access token, phone number id, verify token and app secret are all non-blank.

These are code constants on `Settings`, not environment variables: `stt_timeout_s = 8.0`, `tts_timeout_s = 60.0`, `inline_tts = False` (the [ADR-0010](DECISIONS.md#adr-0010-spoken-audio-inside-the-check-response-with-a-speak-fallback) switch; off, and deliberately not read from the environment, so only code and tests can turn it on; see [Spoken verdict timing](#spoken-verdict-timing)), `max_text_chars = 2000`, `max_audio_bytes = 1_000_000`, `max_body_bytes = 1_048_576`, `max_speak_chars = 400`, `whatsapp_timeout_s = 10.0`, `whatsapp_max_audio_bytes = 5_000_000`, `whatsapp_reply_max_chars = 4000`.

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

200 `{"voice_enabled": <bool>, "speak_enabled": <bool>}`. `voice_enabled` is true when `SARVAM_API_KEY` is set and not empty (the mic works). `speak_enabled` is `voice_enabled` and `SPOKEN_REPLY` (the verdict is also spoken). The key itself is never returned.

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
| Verdict built, TTS fails or exceeds 60 s | 200 | as given | `check(heard)` | null | `voice_down` (`more_detail` takes priority) |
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
| Spoken reply off (`SPOKEN_REPLY` unset, the default) | 200 | `{"audio_base64": null, "notice": null}`, Sarvam is not called |
| Synthesis succeeds | 200 | `{"audio_base64": "<base64 audio>", "notice": null}` |
| Spoken reply on, no key | 200 | `{"audio_base64": null, "notice": "no_key"}` |
| Fails or exceeds 60 s | 200 | `{"audio_base64": null, "notice": "voice_down"}` |
| Missing, empty or over-length text, or not JSON | 400 | error body |

The audio comes back base64-encoded in JSON, not as a raw audio body, so both endpoints share one frontend playback path.

### Error bodies

400 and 413 return `{"heard": "", "verdict": null, "audio_base64": null, "notice": "error", "error": "<code>"}`, where `<code>` is one of `missing_input`, `both_inputs`, `empty_text`, `text_too_long`, `not_audio`, `audio_too_large`, `invalid_request`. The `error` field is for tests and developers. The screen shows only S-ERROR.

## Spoken verdict timing

Text-to-speech inside `POST /api/check` can delay the text verdict by up to 60 s (up to 68 s on the voice path, with speech-to-text first), which is why `inline_tts` is off and spoken audio comes from `/api/speak`. The fallback keeps the API contract unchanged ([ADR-0010](DECISIONS.md#adr-0010-spoken-audio-inside-the-check-response-with-a-speak-fallback)).

- **Measured on 2026-11-30:** Sarvam `bulbul:v3` took 30-60 s or more per sentence (the full 300-character verdict timed out at 60 s); speech-to-text took about 2 s. So the spoken reply became **off by default** (`SPOKEN_REPLY`).
- **Measured on 2026-12-12:** the same model took 3.6-4.5 s, median 3.7 s, for a 300-character verdict, and speech-to-text about 1 s. So deployments may turn `SPOKEN_REPLY` on; WhatsApp then speaks only to voice notes ([ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)). The code default and `inline_tts` stay off.
- **Spoken reply off (code default):** `/api/check` never synthesizes; `/api/speak` returns `{"audio_base64": null, "notice": null}` without calling Sarvam; WhatsApp sends only the text verdict. The frontend reads `speak_enabled: false` from `/api/config` and shows no replay button.
- **Spoken reply on:** when `Settings.inline_tts` is `True`, the route synthesizes `spoken_ta` within `tts_timeout_s` and returns `audio_base64`, or `null` with `voice_down`. When it is `False` (always, outside tests), the route skips synthesis and the frontend renders the text verdict first, then calls `POST /api/speak` with `verdict.spoken_ta` and plays the result, or shows S-VOICE-DOWN. WhatsApp sends the text verdict (and the family card) first and the audio after it, for voice notes only.
- **With no key,** audio is always null and `/api/speak` is never called.

## WhatsApp channel

The main channel ([ADR-0014](DECISIONS.md#adr-0014-whatsapp-voice-note-contact-as-the-main-channel-web-app-as-keyless-demo)). It reuses `scam_rules.check` and its helpers, `texts_ta`, `texts_en`, `reply_language` and the speech seam, and stores nothing. With `whatsapp_enabled` false, both routes return 404 and the app behaves exactly as the web-only build. `GET /api/config` gains nothing for WhatsApp (it returns `voice_enabled` and `speak_enabled` only), and the web API contract does not change. No new dependency: httpx, `hmac`, `hashlib` and FastAPI's `BackgroundTasks`; no WhatsApp SDK, no ffmpeg, no database, no queue.

**Flow:** the person sends a voice note, or forwards or types a message, to the saved "Cyber Thambi" contact → Meta calls `POST /api/whatsapp/webhook` with a signed JSON body → the route checks the signature, schedules each new message in the background and returns 200 at once → `handle_incoming` downloads the audio, transcribes it with language detection, picks the reply language, runs the rules, sends the text verdict in Tamil or English (plus a forwardable family card on Danger), then, for a voice note when `SPOKEN_REPLY` is on, synthesizes MP3, uploads it and sends it as an audio message. The bot only replies, within 24 hours of the person's message. Messages the bot sends first, interactive buttons, templates and group chats are out of scope.

### Webhook routes

| Route | Case | Status | Body |
|---|---|---|---|
| `GET /api/whatsapp/webhook` | not configured | 404 | |
| | `hub.mode == "subscribe"` and `hub.verify_token` equals `whatsapp_verify_token` (`hmac.compare_digest`) | 200 | `hub.challenge` as `text/plain` |
| | anything else | 403 | |
| `POST /api/whatsapp/webhook` | not configured | 404 | |
| | `X-Hub-Signature-256` missing or wrong | 403 | nothing is processed |
| | signature valid | 200 | `{"status": "ok"}`, returned at once |
| | body over `max_body_bytes` | 413 | as today |

- **Signature check:** the header must be `sha256=` plus the hex HMAC-SHA256 of the raw request body, keyed with `whatsapp_app_secret`, compared with `hmac.compare_digest`. The raw body is read before any parsing. An unsigned request is never processed, because anyone who found the URL could otherwise spend the Sarvam credits.
- **Delivery statuses:** a valid body first goes through `log_statuses`, which logs each `value.statuses[]` entry's status, error code and error title (a WARNING for `failed`). Recipient numbers, message ids and error details are never read.
- **Background processing:** a valid body goes through `parse_messages`, and each message is scheduled with `handle_incoming` on FastAPI `BackgroundTasks`, because Meta retries slow webhooks.
- **De-duplication:** an in-memory bounded set (at most 1,000 entries, oldest dropped) of SHA-256 hashes of message ids already scheduled. A repeat is skipped. The raw id, the number and any content are never kept.
- **Middleware:** the routes are exempt from nothing. The body cap and the catch-all middleware still apply.
- **Dependencies:** `get_whatsapp_client(settings, client)` returns `MetaWhatsAppClient` when `whatsapp_enabled`, otherwise None; `get_whatsapp_synthesizer` supplies the MP3 synthesizer (see [Speech seam](#speech-seam)). Tests replace both through `app.dependency_overrides`.

### WhatsApp client seam

`backend/app/whatsapp_client.py`. The seam sits between the bot and Meta's Graph API.

```python
class WhatsAppClient(Protocol):
    async def download_media(self, media_id: str) -> tuple[bytes, str]: ...  # bytes, mime
    async def upload_media(self, data: bytes, mime: str) -> str: ...          # media id
    async def send_text(self, to: str, body: str) -> None: ...
    async def send_audio(self, to: str, media_id: str) -> None: ...

class WhatsAppError(Exception): ...   # carries a short code, never a response body
```

| Adapter | Behaviour |
|---|---|
| `MetaWhatsAppClient(token, phone_number_id, graph_version, client: httpx.AsyncClient)` | Base `https://graph.facebook.com/{graph_version}`, header `Authorization: Bearer <token>` on every call. **Download:** `GET /{media_id}` returns JSON with `url` and `mime_type`, then `GET <url>` with the same header returns the bytes; more than `whatsapp_max_audio_bytes` is rejected. **Upload:** `POST /{phone_number_id}/media`, multipart fields `messaging_product=whatsapp`, `type=<mime>`, `file=("reply.mp3", data, mime)`; the response JSON has `id`. **Send text:** `POST /{phone_number_id}/messages` with `{"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": body, "preview_url": false}}`. **Send audio:** the same endpoint with `{"messaging_product": "whatsapp", "to": to, "type": "audio", "audio": {"id": media_id}}`. Any httpx error, non-2xx status or missing field raises `WhatsAppError` with a short code, never the response body, which can hold the person's number. |
| `FakeWhatsAppClient` | Lives in `backend/tests/fakes.py`. Records every call and can be told to raise. Adapter tests use `httpx.MockTransport`. |

### WhatsApp bot

`backend/app/whatsapp_bot.py`:

```python
Incoming(message_id, from_number, kind, text, media_id, mime)
# kind: "audio" | "text" | "image_or_doc" | "ignore" | "other"

def parse_messages(payload: dict) -> list[Incoming]: ...
def log_statuses(payload: dict) -> None: ...
def format_reply(verdict, heard, notice, max_chars=4000, from_voice=False, lang="ta") -> str: ...
def format_family_card(verdict, lang="ta") -> str: ...
def build_spoken_en(verdict) -> str: ...
async def handle_incoming(msg, settings, transcriber, synthesizer, wa) -> None: ...
```

- **`parse_messages`** walks `entry[].changes[].value.messages[]`. Type `audio` (voice notes included) gives `"audio"`, type `text` gives `"text"` with the body from `text.body`, `image`, `document` or `video` gives `"image_or_doc"`, `reaction` gives `"ignore"`, and anything else gives `"other"`. Malformed parts are skipped, never raised.
- **Reply language** ([ADR-0016](DECISIONS.md#adr-0016-english-replies-and-language-routing-on-whatsapp)): `reply_language.from_voice(language_code, probability)` gives `en` only when English is detected with probability at least `EN_MIN_PROBABILITY` (0.7), `unsupported` when another language is detected at 0.7 or more, and `ta` otherwise, including a missing code or probability. `reply_language.from_text(text)` gives `ta` for Tamil script, `unsupported` for another Indic script, `ta` for Latin text with a Tanglish marker word or ending, `en` for Latin text with an English function word, and `ta` for the rest.
- **`format_reply`** builds the WhatsApp text in Tamil (`texts_ta`) or English (`texts_en`) under `whatsapp_reply_max_chars`: the level word in bold (`*...*`) after a red, amber or grey circle symbol (never green); the headline; `WA_ALREADY_PAID` (the urgent 1930, bank and cybercrime.gov.in steps) when `payment_made(heard)` and the level is Danger, or Suspicious with a sign other than the electricity-board pretext alone; a "What I heard" line with `heard` cut to 300 characters, plus `WA_HEARD_FIX_HINT` for a voice note; `WA_MORE_DETAIL` for `more_detail`; the signs as a bulleted list; the advice as a numbered list; the 1930 helpline line and `https://cybercrime.gov.in`; `WA_FORWARD_LINE` ([ADR-0015](DECISIONS.md#adr-0015-no-family-number-on-the-whatsapp-channel-ask-the-user-to-forward-the-reply)); and `WA_PRIVACY_LINE`. No "safe" word anywhere.
- **`format_family_card`** builds the short Danger message for a son or daughter: at most two signs, never what was heard.
- **`build_spoken_en`** builds the English spoken text (headline, up to 3 signs, the first advice line) with `scam_rules.build_spoken_text`; the Tamil spoken text is `verdict.spoken_ta`.

**`handle_incoming`** never lets an exception out: any `WhatsAppError` or unexpected exception is caught and logged by class name only.

| Message | Behaviour |
|---|---|
| `ignore` | Nothing is sent. |
| `image_or_doc` | Send `WA_MEDIA_TYPE_IT` ("type it, or say it in a voice note"). |
| `other`, or empty text | Send `WA_UNSUPPORTED`. |
| `audio` | `download_media`, then `transcribe_detect` within `stt_timeout_s` (`asyncio.wait_for`). Empty transcript → send `WA_CANT_HEAR`. Speech failure or timeout → send `WA_VOICE_DOWN`. Otherwise the reply language comes from `from_voice`, and the transcript continues as text. |
| `text` | Trim and cut to `max_text_chars`; the reply language comes from `from_text`. |
| Greeting (`is_greeting`) | Send `WA_WELCOME`. |
| Reply language `unsupported` | Send `WA_LANG_UNSUPPORTED` ("Tamil and English for now", in both languages). |
| Not sure and no `has_call_context` | Off-topic: send `WA_OFF_TOPIC`, which asks who contacted the person and what they asked for (Tamil and English together, or English only for an English reply). |
| Any other verdict | The notice is `more_detail` when `word_count` is 1 or 2. Send `format_reply(...)` **first**; on Danger send `format_family_card(...)` next. Then, only for a voice note with `SPOKEN_REPLY` on, synthesize `spoken_ta` (`ta-IN`) or `build_spoken_en` (`en-IN`) within `tts_timeout_s`, `upload_media(audio, "audio/mpeg")` and `send_audio`. If an audio step fails, send nothing more ([ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)). |
| No Sarvam key (`DisabledSpeech`) | Audio message → send `WA_VOICE_DOWN`. Text message → the text verdict only, with no audio. |

- **Audio reply format:** MP3 (`audio/mpeg`), which WhatsApp accepts and Sarvam returns directly; WAV is not accepted by WhatsApp. It arrives as an audio message, not a native voice note (see [Open questions](#open-questions)).
- **Text first:** the verdict never waits on speech synthesis.
- **Logging:** one `cyber_thambi` line per message with `channel=whatsapp`, kind, level, rule_ids, notice, reply_lang, lang_code (only if it looks like a language code), lang_p, stt_ms, tts_ms, total_ms. A failed synthesis logs only a fixed reason code. **Never logged:** the phone number, the message id, the text, the transcript, the media id or the audio. A privacy test captures every record at DEBUG and checks that the number, text and transcript never appear.
- **Never stored:** the phone number is used only as the reply address for the duration of one message. Audio and text stay in memory; only hashed message ids are kept, in the bounded de-duplication set.

## Frontend

### Components

`frontend/src/`: `main.tsx` imports the two bundled fonts and `styles.css`, then mounts `App` inside `ApiProvider`. `index.html` has `<html lang="ta">`.

| Component | Responsibility |
|---|---|
| `App.tsx` | Screen state (`idle`, `recording`, `checking`, `result`), the current text, the last response and the notice. A request counter drops stale responses. Check is disabled while a check runs or the box is blank. |
| `ConsentNotice` | S-CONSENT with one S-OK button. Writes the consent flag. |
| `MicButton` + `hooks/useRecorder` | 72 px+ mic button, seconds timer, auto-stop at `MAX_SECONDS = 25`, tap to stop. With `voice_enabled` false it shows S-NO-KEY and never starts recording. A recording under `MIN_MS = 1000` shows `cant_hear` locally and sends nothing. |
| `CheckBox` | Text area (`maxLength=2000`), labelled S-HEARD after a voice check, with S-CHECK or S-CHECK-AGAIN |
| `Examples` | Collapsible S-EXAMPLES list built from `samples.json`. A tap fills the box and runs the check. Not rendered when `?demo=off`. |
| `VerdictCard` | Level styles: danger red, suspicious amber, not_sure grey, no green token anywhere. Shows the headline, one chip per sign, every advice line, a replay button only when audio exists, and `CallButtons` |
| `CallButtons` | S-CALL-FAMILY (`tel:+91XXXXXXXXXX` with the family name, or opens `FamilySetup` when none is saved), S-CALL-1930 (`tel:1930`), and the S-REPORT link to `https://cybercrime.gov.in` |
| `FamilySetup` | Name and number form, shown in `Modal`. `normalizeIndianMobile` in `lib/phone.ts` strips spaces, accepts `^(\+91)?[6-9]\d{9}$`, returns `+91XXXXXXXXXX` (stored) or `null` (a short error is shown) |
| `NoticeBanner` | Shows `NOTICE_TEXT[notice]` |
| `Modal`, `Icon` | Shared dialog shell and inline icons; no state of their own |

Helpers: `lib/storage.ts` (`hasConsent`, `saveConsent`, `loadFamily`, `saveFamily`), `lib/phone.ts`, `lib/audio.ts` (`playBase64(b64): Promise<boolean>` plays `data:audio/wav;base64,...`, `stopAudio()` stops it; mocked in Vitest so tests can assert that the DOM renders before playback), `texts.ts` (screen strings and `NOTICE_TEXT`), and `samples.json`. `?demo=off` is read once in `App` with `new URLSearchParams(location.search).get("demo") === "off"`. Styles: one CSS file with tokens. Body and button text are 20 px or larger, touch targets 56 px or larger, `:focus-visible` outlines show focus, and the screen has a single column that fits a 360 px width.

### API client and mock adapter

```ts
export type NoticeCode = "no_key" | "cant_hear" | "more_detail" | "voice_down" | "error";
export interface ApiClient {
  getConfig(): Promise<AppConfig>;                // { voice_enabled, speak_enabled }; on failure both false
  checkText(text: string): Promise<CheckResult>;  // multipart field "text"; never rejects
  checkAudio(audio: Blob): Promise<CheckResult>;  // multipart field "audio", file "voice.webm"; never rejects
  speak(text: string): Promise<SpeakResult>;      // never rejects
}
```

- `api/types.ts` mirrors the JSON shapes above (`Level`, `NoticeCode`, `Verdict`, `CheckResult`, `SpeakResult`, `AppConfig`, `ApiClient`) and exports `ERROR_RESULT`, the `{heard: "", verdict: null, audio_base64: null, notice: "error"}` value.
- `api/httpClient.ts` (`httpClient`) is the only file that calls `fetch`; a structural test in `api/api.test.ts` enforces this. It never throws: network failures and non-2xx responses become `ERROR_RESULT`, or `{audio_base64: null, notice: "error"}` for `speak`. A non-string `audio_base64` is read as `null`.
- **Mock adapter:** `createMockClient({ voiceEnabled = true, latencyMs = 700 })` in `api/mockClient.ts` implements the same `ApiClient`. `mockVerdictFor(text)` in `api/mockVerdicts.ts` picks a canned verdict by keyword (it is not the real rule engine), its `wordCount` matches `word_count` so `more_detail` behaves as on the server, and `api/mockAudio.ts` makes a short chime WAV in place of speech. Voice checks return canned transcripts. With `voiceEnabled: false`, `getConfig` reports no voice, audio is `null`, and voice and speak calls return `no_key`.
- **Selection:** `chooseClient(search, mode)` in `api/select.ts`. `?mock=1` gives the mock, `?mock=0` gives `httpClient`, and otherwise the mock is used when `mode === "mock"` or `DEFAULT_TO_MOCK` is `true`. In mock mode, `?voice=off` passes `voiceEnabled: false`. `DEFAULT_TO_MOCK` is `false`: the app uses the real backend unless `?mock=1` or `--mode mock` asks for the mock.
- `ApiProvider` takes an optional `client` prop and otherwise calls `chooseClient(window.location.search, import.meta.env.MODE)` once. Tests inject their own client. Components reach it through `useApi()`.
- **Trade-off accepted:** the mock ships in the production bundle, so `?mock=1` also works against the container and shows canned verdicts. For a single-user local prototype this is a useful demo switch; a public deployment would have to drop it from production builds.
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

## Hosting

The WhatsApp webhook runs on Render ([ADR-0020](DECISIONS.md#adr-0020-hosting-the-whatsapp-webhook-on-render)); the service settings, variables, checks and limits are in [the deployment guide](DEPLOYMENT.md).

- **Service:** a free Render Web Service with the Docker runtime, built from the same `Dockerfile`, auto-deployed on every push to `main`. The server listens on port 8000 from the Dockerfile `CMD`, so Render's `PORT` is set to `8000`. The health check path stays empty, because every path on the public host answers 404 or 403.
- **Public-host guard:** `PublicHostGuardMiddleware` in `main.py` treats a request as public when its Host (port stripped, lower-cased) equals a `PUBLIC_HOST_SUFFIXES` domain or ends with `"." + domain`, so `onrender.com` covers `cyber-thambi.onrender.com` but not `evilonrender.com`. A public request reaches the app only when its path is exactly `/api/whatsapp/webhook`; any other path gets 404 (a WebSocket is closed). Render sets `PUBLIC_HOST_SUFFIXES=onrender.com`; without it, the default `trycloudflare.com` applies and the web app would be served publicly.
- **Fallback:** the app on a laptop with a `cloudflared` quick tunnel, and the Meta callback pointed at the tunnel address; the default suffix hides the web app there too.
- **Keep-awake:** an external monitor requests the webhook URL every 5 minutes so the free instance does not spin down.

## Logging

The `cyber_thambi` logger writes one line per web request (WhatsApp messages get their own line, see [WhatsApp bot](#whatsapp-bot)): path (`text` or `audio`), `level`, `rule_ids`, `notice`, `stt_ms`, `tts_ms`, `total_ms`. Errors log only the exception class name. Uvicorn access logs (method, path, status) stay on, except for the webhook path, whose query holds the verify token (`_WebhookAccessLogFilter`). `httpx` and `httpcore` log at WARNING only, because their INFO lines carry media ids and signed URLs. `test_privacy_logs.py` captures every log record at DEBUG during voice and typed checks and asserts that no input text, heard text or audio bytes appear.

## Security and data

- **Data handled:** voice recordings, their transcripts and typed or pasted message text. These can contain personal details, such as names, amounts, account or Aadhaar fragments and phone numbers. Also the family member's name and mobile number (web only), and on WhatsApp the sender's phone number. No payment, health or login data.
- **Never stored on the server:** audio, transcripts, input text or verdicts. There is no database, and no file is written. Audio stays in memory: the 1 MiB body cap keeps uploads inside Starlette's in-memory spool, and the adapter sends bytes, not a file path. Data lives only for the duration of one request ([ADR-0006](DECISIONS.md#adr-0006-no-storage-on-the-server)).
- **Never logged:** input text, heard text, audio, `spoken_ta`, exception messages (only class names), the API key, and the family name or number. On WhatsApp also the sender's phone number, the message id, the media id, Graph API response bodies, the access token and the app secret.
- **WhatsApp sender number:** used only as the reply address while one message is handled, never stored or logged. Only SHA-256 hashes of message ids are kept, in memory, in the bounded de-duplication set. No family number exists on this channel ([ADR-0015](DECISIONS.md#adr-0015-no-family-number-on-the-whatsapp-channel-ask-the-user-to-forward-the-reply)).
- **Browser only:** the consent flag and the family name and number, in localStorage. The frontend API client has no parameter that could carry them.
- **External service:** Sarvam receives the audio for speech-to-text and `spoken_ta` (or the English spoken text on WhatsApp) for text-to-speech, over HTTPS, with the key in a request header. It never receives the family data. Sarvam's own retention policy applies, and the consent notice tells users their voice is turned into text. The browser makes no third-party requests: fonts are bundled into the build ([ADR-0013](DECISIONS.md#adr-0013-bundled-noto-sans-tamil-fonts)).
- **Host:** on Render, messages pass through the service only in memory, as on a laptop; Render holds the secrets as environment variables.
- **Second external processor, Meta (WhatsApp Cloud API):** only when WhatsApp is configured. Meta receives the person's messages (voice notes and text) and our replies (the text verdict and the MP3 audio), over HTTPS with the access token in a header. Meta's own terms and retention apply; the reply's privacy line covers our side only.
- **Trust boundaries and validation:** browser to server: one of `text` (trimmed, 1-2,000 chars) or `audio` (`audio/*`, 1,000,000 bytes at most, body 1 MiB at most). `/api/speak` text is 1-400 chars. Server to Sarvam: 8 s (speech-to-text) and 60 s (text-to-speech) budgets, and every failure becomes a notice. Sarvam responses are parsed defensively, and a missing field counts as a failure.
- **Authentication and authorization:** none, by design: a single-user local prototype with no login (see the spec's non-goals). To keep others on the network from spending the owner's Sarvam credits, Compose publishes the port on `127.0.0.1` only. The webhook is the exception: it is authenticated by Meta's signature (`X-Hub-Signature-256`, HMAC-SHA256 with the app secret) and the handshake by the verify token; an unsigned or wrongly signed POST gets 403 and is not processed.
- **Public exposure:** the Render service and the fallback `cloudflared` tunnel both expose the whole app, but `PublicHostGuardMiddleware` answers 404 to any request on a `PUBLIC_HOST_SUFFIXES` domain (`onrender.com` on Render, default `trycloudflare.com`) unless its path is exactly the WhatsApp webhook (see [Hosting](#hosting)). So the web screen, `/api/check` and `/api/speak` are not reachable on the internet. Stop the tunnel when not testing.
- **Secrets:** `SARVAM_API_KEY` and the `WHATSAPP_*` values come only from the environment or `.env`. `.env` is git-ignored, and `.env.example` lists names only. `/api/config` exposes only two booleans, and no key or token reaches the browser.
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
| cloudflared (fallback webhook host only; free, no account) | any | `cloudflared --version`; install with `winget install Cloudflare.cloudflared`, run `cloudflared tunnel --url http://localhost:8000` |

**Accounts and credentials**

| Service | Variable | First needed | Where to get it | Cost | Tests without it |
|---|---|---|---|---|---|
| Sarvam AI (speech-to-text and text-to-speech) | `SARVAM_API_KEY` | Voice input and spoken verdicts only (typed checks need no key) | https://dashboard.sarvam.ai | about ₹1 per voice check (STT plus TTS) | `FakeTranscriber` and `FakeSynthesizer` through dependency overrides; the live tests are `slow` and skip without the key |
| Meta for Developers app (type Business) with the WhatsApp product: a free test number and up to 5 recipient numbers, each confirmed with a code | `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_GRAPH_VERSION` | The WhatsApp channel | https://developers.facebook.com: WhatsApp → API Setup (token, phone number id), App settings → Basic (app secret); the verify token is your own random string | Free in test mode | `FakeWhatsAppClient` and `httpx.MockTransport`; unset, the webhook returns 404 |
| Render (hosts the webhook) | the variables above, plus `PORT=8000` and `PUBLIC_HOST_SUFFIXES=onrender.com`, set in the Render service | Hosting the WhatsApp channel | https://render.com, see [the deployment guide](DEPLOYMENT.md) | Free instance (spins down when idle) | Not needed: tests and local runs use no host |

The temporary access token expires after about 24 hours: renew it before a demo, or create a permanent System User token in Business Settings. On the fallback tunnel, the address changes on every restart; re-register `<address>/api/whatsapp/webhook` with the verify token under WhatsApp → Configuration → Webhook and subscribe to the `messages` field.

**Local services**

None. No database, queue or extra container.

## Expensive to change

- **The API contract** (`/api/check` fields, the verdict shape, notice codes, status codes): the frontend types, the mock adapter and most backend tests are built on it. Changing a field means changing the server, `api/types.ts`, the mock and their tests together.
- **Rule ids and cue groups:** the corpus tests, the `SIGNS` mapping, the logs and the level logic all name them. Renaming means touching every layer.
- **The matching approach** (normalise, short-stem prefix, long-stem compact substring): the 50+ phrase corpus is tuned to it. Switching to fuzzy or edit-distance matching would mean re-tuning every expected level.
- **The no-storage promise:** the consent text shown to users says we keep nothing. Adding any storage would break a public promise, not just change code.
- **The speech seam signature** (async, bytes plus mime in, text out; text in, audio bytes out): it isolates Sarvam. Keeping it means another provider is one new adapter.
- **One container with the frontend served by FastAPI:** the static mount path, the Docker stages and the same-origin security stance assume it. Splitting would add CORS and a second service.
- **localStorage keys:** renaming them silently drops every device's consent flag and family number.
- **No login, web app kept local:** there are no accounts, and Compose publishes the app on the laptop only. Only the signed webhook is public, on Render, behind the public-host guard. Putting the web app on the internet would first need authentication or rate limits to protect the Sarvam credits, plus HTTPS for the microphone.
- **Hosting on Render** ([ADR-0020](DECISIONS.md#adr-0020-hosting-the-whatsapp-webhook-on-render)): the webhook URL registered with Meta is the Render address, and hiding the web app depends on `PUBLIC_HOST_SUFFIXES` being set there. Moving host means re-registering the webhook and setting the new domain as a public suffix.- **The webhook routes** (`GET` and `POST /api/whatsapp/webhook`, the signature check, the 200 `{"status": "ok"}` reply): the URL is registered in the Meta app, and Meta's verification and retry behaviour depend on the status codes. Moving or renaming them means re-registering the webhook.
- **The WhatsApp seam** (`WhatsAppClient`'s four methods and `WhatsAppError`): it isolates the Graph API, so the bot and its tests depend only on the fake. A change ripples into `whatsapp_bot`, the fake and every bot test.

## Open questions

- **Tamil wording:** every Tamil string in `frontend/src/texts.ts` and `backend/app/texts_ta.py` is a draft awaiting the project owner's native review. This includes S-ERROR ("Something went wrong. Please try again."), which we added for the `error` notice because the spec's string list has no generic error string. Backend tests compare against the `texts_ta` constants, so rewording there breaks no test.
- **AC-09 and inline audio:** Resolved (2026-11-30): `inline_tts = False`, so spoken audio always comes from `/api/speak`. With `inline_tts = True`, Check again posts text to `/api/check`, and that response already carries the new spoken audio, so `/api/speak` is called only on the fallback path. We read AC-09 as "the new verdict is spoken"; confirm.
- **Audio format:** Resolved (2026-11-30): Sarvam text-to-speech returns base64 WAV, and the frontend plays `audio/wav` (see S1).
- **Meta's 2026 "AI provider" terms:** we believe a rules-based, single-purpose scam checker is a business-specific bot, not the general-purpose AI assistant those terms bar, but Meta keeps discretion.
- **Production pricing:** a production WhatsApp number is charged per message; the rates and who pays are unresolved. The test number is free.
- **Native voice-note replies:** if Sarvam's `opus` output is Ogg-wrapped, the reply could be sent as a native voice note instead of an MP3 audio message. Unconfirmed, so MP3 stays.

### S1: live Sarvam speech check (filled in when the live test runs)

| Item | Result |
|---|---|
| Speech-to-text endpoint, request fields and model name (the project owner named Saaras; Sarvam also offers Saarika for same-language transcription; confirm which returns Tamil text rather than an English translation) | `saarika:v2.5` with `language_code: ta-IN` returns 200 in about 2 s (2026-11-30) |
| Text-to-speech endpoint, request fields, model name, Tamil speaker and returned format | `bulbul:v2` and speaker `anushka` are rejected; `bulbul:v3` with `kavitha` returns base64 WAV in `audios[0]` (2026-11-30) |
| Browser WebM/Opus accepted as is | TBD |
| Script returned for Tamil and for Tanglish speech (Tamil script, Latin or mixed), and whether the cue table covers it | TBD |
| Latency for each of the 3 recordings and 3 syntheses; decision on `inline_tts` | Text-to-speech 30-60 s or more per sentence; `inline_tts = False` and the spoken reply off by default (2026-11-30). Re-measured 2026-12-12: 3.6-4.5 s, median 3.7 s, for a 300-character verdict; speech-to-text about 1 s |
| Language detection (`language_code=unknown`) | Test audio: Tamil detected as `ta-IN` at 0.83, English as `en-IN` at 0.996 (2026-12-12) |
| Accuracy on an older voice and in a noisy room | TBD |
