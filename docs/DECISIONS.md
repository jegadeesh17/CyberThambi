# Architecture Decision Records

Why Cyber Thambi is built the way it is: one record per significant decision, oldest first. See also the [architecture](ARCHITECTURE.md) and the [spec](SPEC.md).

| ID | Title | Status | Date |
|---|---|---|---|
| [ADR-0001](#adr-0001-web-app-not-a-whatsapp-bot) | Web app, not a WhatsApp bot | Superseded in part by ADR-0014 | 2026-11-27 |
| [ADR-0002](#adr-0002-sarvam-for-speech-in-both-directions) | Sarvam for speech in both directions | Accepted | 2026-11-27 |
| [ADR-0003](#adr-0003-deterministic-rules-not-an-llm-decide-the-verdict) | Deterministic rules, not an LLM, decide the verdict | Accepted | 2026-11-27 |
| [ADR-0004](#adr-0004-never-give-a-safe-verdict) | Never give a safe verdict | Accepted | 2026-11-27 |
| [ADR-0005](#adr-0005-family-call-link-not-an-alert-system) | Family call link, not an alert system | Accepted | 2026-11-27 |
| [ADR-0006](#adr-0006-no-storage-on-the-server) | No storage on the server | Accepted | 2026-11-27 |
| [ADR-0007](#adr-0007-one-container-for-api-and-frontend) | One container for API and frontend | Accepted | 2026-11-27 |
| [ADR-0008](#adr-0008-technology-stack) | Technology stack | Accepted | 2026-11-27 |
| [ADR-0009](#adr-0009-one-pinned-requirementstxt-at-the-repository-root) | One pinned requirements.txt at the repository root | Accepted | 2026-11-27 |
| [ADR-0010](#adr-0010-spoken-audio-inside-the-check-response-with-a-speak-fallback) | Spoken audio inside the check response, with a speak fallback | Superseded in part | 2026-11-27 |
| [ADR-0011](#adr-0011-whitespace-word-count-for-the-tell-me-more-rule) | Whitespace word count for the tell-me-more rule | Accepted | 2026-11-27 |
| [ADR-0012](#adr-0012-stem-substring-matching-and-its-false-alarms) | Stem substring matching and its false alarms | Accepted | 2026-11-27 |
| [ADR-0013](#adr-0013-bundled-noto-sans-tamil-fonts) | Bundled Noto Sans Tamil fonts | Accepted | 2026-11-28 |
| [ADR-0014](#adr-0014-whatsapp-voice-note-contact-as-the-main-channel-web-app-as-keyless-demo) | WhatsApp voice-note contact as the main channel; web app as keyless demo | Accepted | 2026-11-29 |
| [ADR-0015](#adr-0015-no-family-number-on-the-whatsapp-channel-ask-the-user-to-forward-the-reply) | No family number on the WhatsApp channel; ask the user to forward the reply | Accepted | 2026-11-29 |

## ADR-0001: Web app, not a WhatsApp bot

Date: 2026-11-27
Status: Superseded in part by ADR-0014

### Context
Older users already live in WhatsApp, so a bot there looks natural. But WhatsApp's 2026 business rules ban general "AI provider" bots and charge per message, and a bot needs a hosted number and approval.

### Decision
Cyber Thambi is a web page opened in the phone's browser. It runs locally for this build.

### Alternatives considered
A WhatsApp bot (blocked by policy and cost); an SMS service (cost, and no voice).

### Consequences
The user must open a page instead of forwarding a message. Paste covers forwarded SMS and WhatsApp text. No messaging platform can switch the app off.

## ADR-0002: Sarvam for speech in both directions

Date: 2026-11-27
Status: Accepted

### Context
The users speak Tamil mixed with English words. Speech must be understood (speech-to-text) and the verdict read aloud (text-to-speech) in Tamil.

### Decision
The project owner chose Sarvam AI for both directions, behind one speech seam (`Transcriber`, `Synthesizer`). It is a paid service, about ₹1 per voice check. The app works fully without it on typed text.

### Alternatives considered
Browser speech APIs (weak and inconsistent for Tamil on Android); global cloud speech providers (weaker on Tanglish, more setup). Sarvam is built for Indian languages.

### Consequences
The project depends on one paid provider. If it gets costly or stops, typed checks keep working and another provider can be added as one new adapter. Two facts are unconfirmed until the first live test: whether Sarvam accepts the browser's WebM/Opus audio as is (we send it without conversion), and which model returns Tamil text rather than an English translation. Both are tracked in the architecture's open questions.

## ADR-0003: Deterministic rules, not an LLM, decide the verdict

Date: 2026-11-27
Status: Accepted

### Context
A wrong "it's fine" could cost an older person their savings. The verdict must be explainable, testable and available without any key.

### Decision
A pure, standard-library module (`scam_rules.check`) decides the verdict from three cue groups: what is asked for, the story told, and the pressure applied. No language model is in the verdict path.

### Alternatives considered
An LLM classifier (non-deterministic, needs a key, hard to test, can be talked out of a warning); a trained model (no labelled Tamil data).

### Consequences
The same input always gives the same verdict, and every rule has a test. The rules miss scams that use none of the listed cues, so the lowest level is "Not sure", never "safe" (ADR-0004).

## ADR-0004: Never give a safe verdict

Date: 2026-11-27
Status: Accepted

### Context
Rules can only find warning signs. The absence of signs does not prove a message is genuine.

### Decision
There are three levels only: Danger (red), Suspicious (amber), Not sure (grey). There is no green and no "safe" wording in any language. A test scans every verdict for the forbidden words.

### Alternatives considered
A "looks fine" level (rejected: false reassurance is the most harmful error).

### Consequences
Harmless messages get "Not sure" with a "stop and call family if anyone asks for money" line. Some users may find this over-cautious, which we accept.

## ADR-0005: Family call link, not an alert system

Date: 2026-11-27
Status: Accepted

### Context
The best next step after a scam call is talking to a trusted person. Automatic alerts need accounts, phone numbers on a server and messaging costs. RBI's trusted-person feature and Truecaller already cover alerts.

### Decision
The app offers one-tap `tel:` buttons: the family number saved in the browser, and the 1930 cyber-crime helpline.

### Alternatives considered
SMS or WhatsApp alerts to family (cost, consent, server storage).

### Consequences
Nothing happens unless the user taps. The family number never leaves the phone.

## ADR-0006: No storage on the server

Date: 2026-11-27
Status: Accepted

### Context
Voice and message text can contain personal details, and the consent notice promises "we do not keep your voice or your words".

### Decision
The server has no database and writes no files. Audio stays in memory for one request, and the logs hold only timings, rule ids and error class names. The family data stays in the browser's localStorage.

### Alternatives considered
Storing transcripts to improve the rules (breaks the promise; needs consent and retention rules).

### Consequences
There is no history and no analytics, and the rules cannot be improved from real traffic. Privacy tests check the logs and the filesystem.

## ADR-0007: One container for API and frontend

Date: 2026-11-27
Status: Accepted

### Context
The app must start with one `docker compose up` and no keys, and the microphone only works on a secure origin such as `localhost`.

### Decision
A multi-stage Dockerfile builds the frontend with Node 24 and serves it from FastAPI on Python 3.13 at http://localhost:8000. Compose has one service, and its `.env` file is optional.

### Alternatives considered
Separate frontend and API containers (needs CORS and a second service, for no gain here).

### Consequences
There is one origin, so no CORS. One port, one image. The frontend cannot be deployed separately without changing this.

## ADR-0008: Technology stack

Date: 2026-11-27
Status: Accepted

### Context
The build window is three days, and the team works in Python and React.

### Decision
Backend: Python 3.13, FastAPI, Pydantic v2, httpx, python-multipart, python-dotenv and uvicorn, tested with pytest and ruff. Frontend: React 19, Vite and TypeScript, with oxlint, Vitest (jsdom, Testing Library) and Playwright with axe for browser checks.

### Alternatives considered
Server-rendered HTML (harder to manage recording and audio state); Next.js (more moving parts than one screen needs).

### Consequences
Two toolchains (pip and npm) for one small app. Every tool is free, and there is no paid service apart from Sarvam.

## ADR-0009: One pinned requirements.txt at the repository root

Date: 2026-11-27
Status: Accepted

### Context
Python dependencies need one obvious home that both local development and the Docker image use.

### Decision
All Python packages, runtime and test tools, are pinned with `==` in the root `requirements.txt`. Both the local `.venv` and the Docker image install it. Tool settings for pytest and ruff live in the root `pyproject.toml`, which has no dependency list.

### Alternatives considered
Separate runtime and dev requirement files (two files to keep in step); `pyproject.toml` dependency groups (need a recent pip, and add friction on fresh machines).

### Consequences
One install command everywhere. The image carries pytest and ruff (a few megabytes), which we accept for a local prototype.

## ADR-0010: Spoken audio inside the check response, with a speak fallback

Date: 2026-11-27
Status: Superseded in part (2026-11-30)

### Context
Generating the spoken verdict inside `POST /api/check` can delay the text verdict by up to 6 seconds, on top of up to 8 seconds of speech-to-text. The spec requires the text verdict to appear first, and the API contract must not change.

### Decision
The server synthesizes audio inside the check by default (`inline_tts = True`, 6-second budget). The frontend always renders the text first. When the response has no audio but voice is on and no voice error was reported, it fetches audio from `POST /api/speak`. If measured latency is too high (median text-to-speech above 2 seconds in the first live test), we set `inline_tts = False`, and audio then always comes through `/api/speak`. Update 2026-11-30: the live test measured text-to-speech at 30-60 s, so `inline_tts = False`, `tts_timeout_s = 60.0`, and the spoken reply is off by default behind `SPOKEN_REPLY`.

### Alternatives considered
Always a separate speak call (doubles round trips when the service is fast); streaming audio (complex for a prototype).

### Consequences
One round trip in the normal case, and a one-line switch with no contract or frontend change if speech is slow. Check again receives its new audio inside the check response, so `/api/speak` is called only on the fallback path.

## ADR-0011: Whitespace word count for the tell-me-more rule

Date: 2026-11-27
Status: Accepted

### Context
Very short input ("OTP kettaanga") cannot be judged well. Tamil joins words with suffixes, so counting words is rough.

### Decision
`word_count(text)` is `len(text.split())`. 1 or 2 words add the "please tell a little more" notice, and the verdict is still returned and shown.

### Alternatives considered
Counting characters or morphemes (no reliable standard-library Tamil tokenizer); hiding the verdict for short input (worse: a short "they asked for OTP" deserves a warning).

### Consequences
A long single Tamil word counts as one word and asks for more detail even when it is meaningful. Because the verdict is still shown, the cost is only an extra prompt.

## ADR-0012: Stem substring matching and its false alarms

Date: 2026-11-27
Status: Accepted

### Context
Speech-to-text gets a third or more of an older speaker's words wrong, splits or merges words, and mixes Tamil script with Latin spelling. Exact word matching would miss most scams.

### Decision
Text is normalised (case, punctuation, Unicode form). Stems longer than 3 characters match anywhere in the text with spaces removed, which covers suffixes and split or merged words. Stems of 3 characters or fewer (such as `otp`, `pin`, `eb`) match only at the start of a word. Without that limit, `pin` would match inside "shopping" and `eb` inside "web".

Amended 2026-11-30: start-of-word was not enough. A held-out set of 54 messages showed `app` firing on "applied" and "appointment", and `pan` on the Tanglish verb "panna". Short Latin-script stems now match a whole token, or the token plus a digit or a short known ending. On that set, harmless messages flagged Danger or Suspicious fell from 12 of 18 to 8 of 18, and scams flagged fell from 34 of 36 to 33 of 36, because the lost hits had come from the false `pan` match.

### Alternatives considered
Exact words (too brittle for speech errors); fuzzy edit-distance matching (more false alarms, harder to reason about and test).

### Consequences
Harmless text can still raise a false alarm. For example, "bank" in family news gives "Suspicious". We accept this because the lowest level is "Not sure", never "safe", and the harmless test corpus only has to avoid "Danger". A short stem merged into the previous word (for example "ungaotp") is missed, so the corpus covers merged-word errors through the longer stems.

## ADR-0013: Bundled Noto Sans Tamil fonts

Date: 2026-11-28
Status: Accepted

### Context
The screen is mostly large Tamil text read by older people, often on budget Android phones. Built-in Tamil fonts differ from phone to phone in shape, width and line height, which makes a single-column 360 px layout hard to keep stable. Loading fonts from a public font service would send every visitor's address to a third party and would fail without internet.

### Decision
The frontend depends on `@fontsource-variable/noto-sans` and `@fontsource-variable/noto-sans-tamil`. `main.tsx` imports them, and Vite copies the font files into the build, so FastAPI serves them from the same origin as the page.

### Alternatives considered
The phone's own fonts (no download, but uneven Tamil rendering); a public font service (no bundle cost, but a third-party request and no offline use).

### Consequences
Two more npm dependencies and extra font downloads on first load (the browser fetches only the script subsets a page uses, then caches them). The screen looks the same on every device, and the browser contacts no server other than the app itself.

## ADR-0014: WhatsApp voice-note contact as the main channel; web app as keyless demo

Date: 2026-11-29
Status: Accepted

### Context
ADR-0001 chose a web page over a WhatsApp bot. Since then the project owner weighed how the app is really used. Older users already live in WhatsApp: they send voice notes and forward messages every day. Typing a web address in the heat of the moment, with a scammer still on the line, is unrealistic. Some of ADR-0001's objections also turned out smaller for this build: Meta's WhatsApp Cloud API gives a free test number with up to 5 recipients, needs no business approval in test mode, and our checker is a rules-based, single-purpose bot rather than a general-purpose AI assistant. Two of ADR-0001's reasons still hold: the build must run with `docker compose up` and no keys at all, and WhatsApp needs keys; and per-message pricing for a production number is unresolved.

### Decision
This decision supersedes ADR-0001 in part. The main channel is a WhatsApp contact: the person saves "Cyber Thambi" as a contact, sends a voice note (or forwards or types a message), and gets back the Tamil verdict as a WhatsApp text, followed by a Tamil audio reply. The web app stays as the keyless demo and the backup channel: with no WhatsApp settings the app behaves exactly as before, and the webhook routes answer 404.

How it is built (details in the architecture's "WhatsApp channel" section):
- The same `scam_rules.check`, Tamil texts and Sarvam speech seam serve both channels. Rules, not a language model, still decide the verdict (ADR-0003).
- Meta signs every webhook call (`X-Hub-Signature-256`), and the server processes nothing unsigned, because anyone who found the address could otherwise spend the Sarvam credits.
- The webhook answers at once and handles the message in the background, because Meta retries slow webhooks. Repeat deliveries are skipped using an in-memory, bounded set of hashed message ids.
- The text verdict is sent first and the audio second, so the verdict never waits on speech synthesis.
- The audio reply is MP3, which WhatsApp accepts and Sarvam can return directly, so no audio conversion tool is needed.
- No new dependency: httpx, the standard library and FastAPI are enough.

### Alternatives considered
Keep the web app only (ADR-0001; rejected: it asks too much of the person at the worst moment). WhatsApp only (rejected: no keyless demo, and the app would depend entirely on one platform's approval). An Ogg/Opus "voice note" style reply (rejected for now: it is unconfirmed whether Sarvam's opus output comes in an Ogg container). A WhatsApp SDK or an audio converter (rejected: more dependencies for no gain).

### Consequences
Meta becomes a second external processor: it carries the person's messages and our replies. The phone number is used only to reply and is never stored or logged; ADR-0006 still holds. To receive webhooks, the laptop must be reachable from the internet through a tunnel, which also makes the web app reachable at the tunnel address while it runs. The temporary Meta access token expires after about 24 hours and must be renewed. Meta keeps discretion over its 2026 "AI provider" terms, and production numbers are charged per message; both stay open questions. If WhatsApp access is ever withdrawn, the web app still works.

## ADR-0015: No family number on the WhatsApp channel; ask the user to forward the reply

Date: 2026-11-29
Status: Accepted

### Context
On the web, the family member's name and number live in the browser's localStorage, so the server never sees them (ADR-0005, ADR-0006). A WhatsApp bot has no browser: offering a "call family" step would mean the server keeping each person's family number.

### Decision
The WhatsApp channel stores no family number. After the 1930 helpline line and the cyber-crime report link, every verdict reply adds a Tamil line asking the person to forward the message to their son or daughter now, then a line saying we do not keep their voice or their words. This keeps ADR-0006 unchanged.

### Alternatives considered
Storing a family number per sender (breaks the "we store nothing" promise and needs consent and retention rules); messaging the family automatically (needs that stored number, messages the bot would send first, and consent from the relative).

### Consequences
Nothing reaches the family unless the person forwards the reply, which WhatsApp makes one tap. The server keeps no per-person data, so there is nothing to protect, export or delete.
