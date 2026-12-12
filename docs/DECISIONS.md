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
| [ADR-0014](#adr-0014-whatsapp-voice-note-contact-as-the-main-channel-web-app-as-keyless-demo) | WhatsApp voice-note contact as the main channel; web app as keyless demo | Superseded in part by ADR-0016 and ADR-0018 | 2026-11-29 |
| [ADR-0015](#adr-0015-no-family-number-on-the-whatsapp-channel-ask-the-user-to-forward-the-reply) | No family number on the WhatsApp channel; ask the user to forward the reply | Accepted | 2026-11-29 |
| [ADR-0016](#adr-0016-english-replies-and-language-routing-on-whatsapp) | English replies and language routing on WhatsApp | Accepted | 2026-12-12 |
| [ADR-0017](#adr-0017-digital-arrest-pattern-rule) | Digital-arrest pattern rule | Accepted | 2026-12-12 |
| [ADR-0018](#adr-0018-spoken-reply-for-voice-notes-only) | Spoken reply for voice notes only | Accepted | 2026-12-12 |
| [ADR-0019](#adr-0019-speech-to-text-model-is-a-setting) | Speech-to-text model is a setting | Accepted | 2026-12-12 |
| [ADR-0020](#adr-0020-hosting-the-whatsapp-webhook-on-render) | Hosting the WhatsApp webhook on Render | Accepted | 2026-12-12 |
| [ADR-0021](#adr-0021-specific-advice-per-ask) | Specific advice per ask | Accepted | 2026-12-12 |
| [ADR-0022](#adr-0022-a-caller-asking-for-an-otp-is-danger) | A caller asking for an OTP is Danger | Accepted | 2026-12-12 |
| [ADR-0023](#adr-0023-real-bank-sms-are-not-recognised) | Real bank SMS are not recognised | Accepted | 2026-12-12 |
| [ADR-0024](#adr-0024-a-message-that-only-warns-about-otps-is-not-an-otp-request) | A message that only warns about OTPs is not an OTP request | Accepted | 2026-12-12 |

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
Status: Superseded in part by ADR-0016 (reply language) and ADR-0018 (when audio is sent)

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

## ADR-0016: English replies and language routing on WhatsApp

Date: 2026-12-12
Status: Accepted

### Context
ADR-0014 answered every WhatsApp message in Tamil. Some people retell the call in English, and a few write or speak in another Indian language. The scam rules already read Tamil script, Tanglish and English, so only the reply language was the problem. Sarvam's speech-to-text can detect the spoken language and say how sure it is.

### Decision
This decision supersedes ADR-0014 in part: the verdict reply is in Tamil or English. `backend/app/reply_language.py` picks the language and has no dependencies beyond the standard library.
- **Voice notes** are transcribed with language detection. English needs a detection probability of at least 0.7. Another language detected at 0.7 or more counts as unsupported. Anything less sure, or with no language or probability, gets Tamil.
- **Typed text** is routed by script and word lists: Tamil script gives Tamil; another Indian script gives unsupported; Latin text with a romanised-Tamil word or ending gives Tamil; Latin text with an English function word ("the", "my", "called", "asked") gives English; anything else gives Tamil.
- **Unsupported languages** get one short reply in Tamil and English saying we understand Tamil and English for now. No verdict is given, because the rules only read Tamil, Tanglish and English.
- The same `scam_rules.check` decides the verdict in both languages. English wording lives in `backend/app/texts_en.py`, and the same advice builder serves both languages, so both replies have the same lines.

### Alternatives considered
Tamil only (ADR-0014; rejected: an English speaker gets a reply they may not read). Asking the person to choose a language (rejected: an extra step at the worst moment). A language-identification library (rejected: a new dependency, when the speech provider already returns the language and short text needs only script and word checks).

### Consequences
When unsure, the bot falls back to Tamil, the language of the main audience. A Latin-script message with one English function word and no known Tanglish word gets English, so the Tanglish word list decides the edge cases and is tested. Each WhatsApp log line adds the reply language, the detected language code and its probability; it still holds no message content. Adding a language means a new texts module, a routing change and its tests.

## ADR-0017: Digital-arrest pattern rule

Date: 2026-12-12
Status: Accepted

### Context
A "digital arrest" call tells a police, CBI or customs story and orders the person to stay on the call and tell no one, often long before any money is asked for. Our level logic needed an ask plus a story for Danger, so these calls scored Suspicious: on the held-out set, 0 of 3 digital-arrest items were Danger. Marking more single phrases as Danger on their own was tried first and dropped, because those phrases also appear in harmless messages.

### Decision
The project owner chose a level rule: an authority story plus "stay on the call" or secrecy pressure is Danger, even with no money or OTP ask. The authority check uses its own narrow list of whole words (police, CBI, customs, arrest, warrant, narcotics and similar, plus Tamil-script forms), not the police cue, whose substring stems also match "customer", "policy" and parcel talk. "Secret" counts only as a whole word, so "secretary" does not. Before the change we wrote a 10-item development set (`backend/eval/dev_digital_arrest.json`, 5 scams and 5 harmless look-alikes), and a test checks that its scams are Danger and its harmless items are not.

### Alternatives considered
More solo-Danger phrases (rejected: false Danger on harmless text). Leaving these calls at Suspicious (rejected: the most damaging scam would get the weaker warning). Waiting for a money ask (rejected: by then the person may already be isolated on the call).

### Consequences
Held-out digital-arrest items went from 0 of 3 to 3 of 3 Danger. Held-out totals: scams flagged stayed at 33 of 36 (Danger rose from 22 to 25), and harmless items flagged stayed at 8 of 18. On the development set, 5 of 5 scams are Danger and 0 of 5 harmless items are. Caveat: we studied why the 3 held-out items failed, so they are no longer fully held out; the development set, written before the change, is the cleaner check. The police cue now matches its Latin stems as whole words, so "LIC policy premium" no longer reads as police. A genuine official who asks for secrecy on a call will also get Danger, which we accept (ADR-0004).

## ADR-0018: Spoken reply for voice notes only

Date: 2026-12-12
Status: Accepted

### Context
ADR-0010's 2026-11-30 update turned the spoken reply off by default, because Sarvam text-to-speech then took 30-60 seconds. On 2026-12-12 we measured it again: 3.6-4.5 seconds, median 3.7 seconds, for a 300-character Tamil verdict. A person who sends a voice note may find listening easier than reading; a person who typed a message can read.

### Decision
This decision supersedes ADR-0014 in part: audio is not sent after every verdict. `SPOKEN_REPLY` stays an environment switch, off in code, and the project owner turns it on for the hosted bot. With it on, WhatsApp sends a spoken reply only when the person sent a voice note, after the text verdict and the family card. Typed and forwarded messages never get audio. An English reply is spoken with the English voice code (`en-IN`). `inline_tts`, the ADR-0010 switch for audio inside `/api/check`, stays off and is deliberately not read from the environment.

### Alternatives considered
Audio for every message (rejected: typed messages do not need it and each reply costs money). Keeping audio off (rejected: speech is now fast enough, and listening helps the people who speak to the bot). Audio before text (rejected: the text verdict must never wait on synthesis).

### Consequences
A voice note gets its audio a few seconds after the text. Each spoken reply raises our estimated cost of a voice check from about ₹0.35 to about ₹1.5. If synthesis fails or times out, the person still has the text verdict and nothing more is sent. The web app's `/api/speak` follows the same switch.

## ADR-0019: Speech-to-text model is a setting

Date: 2026-12-12
Status: Accepted

### Context
The speech-to-text model is `saarika:v2.5`, verified against the live API on 2026-11-30. Sarvam has since marked it deprecated. It still works today.

### Decision
The model name stays a setting (`SARVAM_STT_MODEL`, default `saarika:v2.5`), not a code constant. Sarvam's Saaras v4 was tested on 2026-12-12 and works, so the switch is one environment variable with no code change. We keep the current default until it stops working or the replacement has been measured as carefully.

### Alternatives considered
Switching the default now (rejected for now: our accuracy and latency figures were measured with the current model). Hard-coding the model (rejected: a retirement would need a code change and a redeploy).

### Consequences
If Sarvam retires the model before the setting is changed, voice notes fail with the "could not handle that voice note" reply while typed messages keep working. After a switch, the WhatsApp language detection (ADR-0016) and the speech accuracy should be checked again.

## ADR-0020: Hosting the WhatsApp webhook on Render

Date: 2026-12-12
Status: Accepted

### Context
Meta must reach the webhook over the internet. Until now that meant a laptop running a quick tunnel, whose address changes on every restart, so the Meta callback had to be registered again each time and the bot was down whenever the laptop was off. The details of the hosted service are in [the deployment guide](DEPLOYMENT.md).

### Decision
The webhook runs on a free Render Web Service with the Docker runtime, built from the repository's `Dockerfile` and deployed automatically on every push to `main`. `PUBLIC_HOST_SUFFIXES` is set to `onrender.com`, so the public-host guard answers 404 to every path except the exact webhook path: the web app and its API stay off the internet. `PORT` is `8000`, matching the Dockerfile. An external monitor requests the webhook every 5 minutes to keep the instance awake. The laptop with a `cloudflared` quick tunnel remains the fallback.

### Alternatives considered
The laptop tunnel only (rejected: the bot is down when the laptop is, and the callback changes on every restart). A paid always-on instance (not needed for the current number of users; the free plan costs nothing).

### Consequences
The bot has a stable address. The free plan spins down after 15 minutes without traffic, and the first request after that takes about a minute; it also caps instance hours and memory, Render may restart it at any time, and Render says it is not for production. The guard is the only thing hiding the web app on Render: if `PUBLIC_HOST_SUFFIXES` is missing, the web app is served publicly, so every deploy is checked. A push to `main` goes live, so `main` must stay releasable. Render runs the code that handles messages, in memory only; nothing is stored (ADR-0006 still holds).

## ADR-0021: Specific advice per ask

Date: 2026-12-12
Status: Accepted

### Context
Every risky verdict gave the same three-part advice (do not send money, do not tell the OTP, do not install an app). In phone testing it felt generic, and a message that only sent a link got advice about money.

### Decision
The advice names what the message asked for. Each ask rule has one advice line (`ADVICE_BY_RULE`); a verdict shows at most two, in cue order, then a line warning about the scammer's usual next step, unless money was already asked for. A Danger or Suspicious verdict with no specific ask, such as a story alone, gets the general advice. Not sure keeps its own line. Every verdict still ends with the family and 1930 lines. One function, `advice_lines`, builds the lines for both Tamil and English.

### Alternatives considered
Keeping the general advice (rejected: it reads as boilerplate and can be wrong for the ask). One line per matched sign of every kind (rejected: replies too long for a phone screen).

### Consequences
Replies are more specific and still short. A new ask rule needs a Tamil and an English advice line; a test checks both modules have the same keys.

## ADR-0022: A caller asking for an OTP is Danger

Date: 2026-12-12
Status: Accepted

### Context
"Someone called and asked me to share my OTP" scored Suspicious, because an OTP ask with no story or pressure word did not reach Danger. A stranger on the phone asking for an OTP is a scam in practice.

### Decision
An OTP ask together with a word saying someone contacted the person ("called", "rang", "phoned", "caller", Tanglish "call panni", Tamil "அழைத்") is Danger. Calls the person made ("I called the bank", "naan call panni kettaen") do not count.

### Alternatives considered
Making every OTP mention Danger (rejected: "your OTP is 1234" delivery messages and warnings would all become Danger). Leaving it at Suspicious (rejected: too weak for the most common bank-impersonation script).

### Consequences
The rule depends on the OTP ask being a real ask, not a warning; ADR-0024 covers that. A forwarded SMS asking for an OTP with no call word stays at the level the other rules give.

## ADR-0023: Real bank SMS are not recognised

Date: 2026-12-12
Status: Accepted

### Context
In phone testing, real bank messages (a debit alert, an OTP delivery SMS) scored Danger. We tried a rule that recognised bank notifications and lowered them to Not sure. Two versions were dropped, because each also lowered fake bank alerts.

### Decision
No rule lowers a verdict because a message looks like a bank notification. A rule that lowers a verdict needs a reliable positive signal, and the only reliable proof that an SMS came from a bank is its sender ID (such as AX-HDFCBK), which is lost when the text is copied or forwarded into WhatsApp. We over-warn instead.

### Alternatives considered
Recognising bank wording (rejected: scammers copy the same wording, so fakes would be reassured). Asking the person for the sender ID (possible later; it adds a step).

### Consequences
A real bank SMS can get Danger or Suspicious, and the person is asked to double-check with family. That costs a phone call; reassuring a fake could cost savings. Reading the sender ID stays a possible future step.

## ADR-0024: A message that only warns about OTPs is not an OTP request

Date: 2026-12-12
Status: Accepted

### Context
Banks and family members often write "never share your OTP with anyone". The OTP cue matched these warnings as an OTP ask, and combined with a bank or urgency word they scored Danger. The warning check that existed covered only part of the level logic, and in Tanglish a later "don't tell anyone" verb ("yaarukum sollaadheenga") could cancel an earlier real ask ("OTP sollunga").

### Decision
When the OTP cue matches but the message only warns (a negated request such as "do not share", "never tell", "solla vendam", "சொல்லாதீர்கள்") and has no unnegated request or ask verb, and the message names no caller (no call word, as in a forwarded bank SMS), the OTP ask is removed before any level rule runs. A message that names a caller keeps the OTP ask, because a scammer's own "don't tell anyone" line reads like a warning; the caller rule (ADR-0022) still does not fire on warning-only wording. A Tanglish negated verb negates only itself, so an earlier positive ask still counts.

### Alternatives considered
Removing the OTP cue's Danger combinations (rejected: real OTP asks with a bank story would drop to Suspicious). Checking warnings only inside the caller rule (rejected: the same warnings caused Danger through the other combinations). Removing the OTP ask from every warning-only message, including caller reports (rejected: "caller said don't tell anyone, I need the OTP now" and similar real reports fell from Danger to Suspicious).

### Consequences
On the held-out set, harmless items scored Danger fell from 2 to 0, and no scam changed level. A message that warns and also asks ("never share your OTP... but tell me the code now") still counts as an ask, and so does any warning-style message that names a caller.
