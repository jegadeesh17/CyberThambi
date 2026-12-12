# Cyber Thambi

A Tamil voice "is this real?" check for older people in Tamil Nadu: describe a worrying call or message out loud, and get a verdict in Tamil (or English on WhatsApp) with plain advice.

**Demo video:** https://youtu.be/jlGdkAqzQxI

## The problem

Older people are the easiest target for phone and message fraud: fake "digital arrest" calls, electricity-cut SMS, bank KYC and OTP requests. In 2025, senior citizens in India filed over 1 lakh financial cyber-fraud complaints. Free checking tools today are typed, English-first or simple number lookups. Most of the people being targeted are more comfortable speaking Tamil than typing.

## Features

- **One big mic button.** Describe the call or message in Tamil (Tanglish and English words are fine). Recording stops on its own after 25 seconds.
- **"What I heard".** The transcript is shown in an editable box. Fix any word and check again.
- **Typed or pasted input.** Paste a forwarded SMS or WhatsApp message instead of speaking.
- **A clear verdict.** Danger (red), Suspicious (amber) or Not sure (grey, never green), with a Tamil headline, the warning signs found, and plain advice such as "don't pay, don't share the OTP, don't install any app".
- **Spoken verdict (optional, off by default).** Set `SPOKEN_REPLY=true` to also hear the verdict: on the web after the text, and on WhatsApp as a voice reply to voice notes (typed messages never get audio). A reply takes about 4 seconds to synthesize (median 3.7 s, measured on 12 Dec 2026).
- **One-tap calls.** "Call family" dials a number an adult child sets up once, kept only in the browser. "Call 1930" dials the national cyber-fraud helpline.
- **Works with no keys.** Without a Sarvam key, typed input and the sample phrases still give full verdicts, and the mic explains that voice needs a key.
- **WhatsApp channel (optional).** Send a voice note or text to a WhatsApp number and get the verdict back in Tamil or English, following the language you used. On Danger, a second short message lists the warning signs so it can be forwarded to family. Greetings, photos, other languages and "I already paid" messages each get a fitting reply. The webhook can be hosted on Render; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Quick start

Prerequisites: Docker 24+ with Compose 2.24+.

```bash
git clone https://github.com/jegadeesh17/CyberThambi.git
cd CyberThambi
docker compose up --build
```

Open http://localhost:8000. No keys are needed: tap a sample phrase or type a message.

To turn on voice, copy `.env.example` to `.env`, fill in `SARVAM_API_KEY` (from https://dashboard.sarvam.ai), and run `docker compose up` again.

### Without Docker (development)

Prerequisites: Python 3.13, Node.js 24.

```bash
python -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash; use .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
npm --prefix frontend install
npm --prefix frontend run build
python -m uvicorn app.main:app --app-dir backend --port 8000
```

## Usage

1. Open http://localhost:8000 and tap OK on the one-line notice.
2. Tap the mic and say, for example: *"CBI-ல இருந்து கால் பண்ணாங்க, digital arrest-னு சொல்லி பணம் கட்ட சொல்றாங்க"* ("They called from CBI, said it's a digital arrest, and told me to pay money").
3. You see what the app heard, then a **Danger** verdict in Tamil with the warning signs (police or CBI pretext, digital arrest, urgent payment) and the advice.
4. Tap **Call family** or **Call 1930**.

Add `?demo=off` to the URL to hide the sample phrases.

## How the check works

The verdict comes from a deterministic rule module (`backend/app/scam_rules.py`), not from a language model. It looks for three groups of warning signs, in Tamil script, Tanglish and English, including common mis-hearings:

- **Asks:** pay money, share an OTP, install an app or a remote-access app, open a link, give ID details.
- **Pretexts:** police, CBI or customs, digital arrest, electricity (EB) cut, bank KYC, prizes, jobs, trading, refunds, traffic challans and more.
- **Pressure:** urgency, "stay on the call", "keep it secret", threats.

An ask together with a pretext or pressure sign, or a digital-arrest or remote-app sign on its own, gives **Danger**. So does a police or CBI story with "stay on the call" or "tell no one" (the digital-arrest pattern), and a caller asking for an OTP. A message that only warns about OTPs, such as a bank's "never share your OTP", is not treated as an OTP request. The advice names what the message asked for (a link, money, an OTP, an app, ID details). Any other sign gives **Suspicious**. No sign gives **Not sure**, with a line to ask family, because the app never calls anything "safe". Sarvam AI is used only to turn speech into text (and detect its language) and the verdict into speech. If Sarvam is slow, down or not configured, typed checks keep working with the same rules.

**What is never stored:** audio, transcripts, typed text and verdicts are kept in memory for one request only. There is no database, and they are never written to disk or logged. The family name and number stay in the browser's localStorage. On WhatsApp, the sender's number is used only as the reply address and is never stored or logged.

## Running tests

```bash
# Fast suite: lint, backend tests, frontend lint and tests
python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test

# Full suite: the fast suite plus the production build and the container build
python -m ruff check backend && python -m pytest -q -m "not slow" && npm --prefix frontend run lint && npm --prefix frontend run test && npm --prefix frontend run build && docker compose build

# One file
python -m pytest -q backend/tests/test_scam_rules.py
```

Tests marked `slow` call the live Sarvam API and are skipped without a key. The Playwright browser tests (`npm --prefix frontend run e2e`) need the backend running and serving the built frontend; they target `http://localhost:8000`, or the URL in `E2E_BASE_URL`. GitHub Actions runs the tests, builds and starts the container with no keys, and runs the Playwright browser tests on every push.

## Configuration

All variables are optional. With none set, the app runs in keyless typed mode.

| Variable | What it is for |
|---|---|
| `SARVAM_API_KEY` | Turns on voice input (and spoken verdicts when `SPOKEN_REPLY` is on) |
| `SARVAM_STT_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TTS_SPEAKER` | Override the default Sarvam models (`saarika:v2.5`, `bulbul:v3`) and voice (`kavitha`) |
| `SPOKEN_REPLY` | `true` also speaks the verdict aloud (web, and WhatsApp voice notes). Off by default |
| `LOG_LEVEL` | Root log level (default `INFO`) |
| `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp Cloud API sender credentials |
| `WHATSAPP_VERIFY_TOKEN` | Your own random string for the webhook handshake |
| `WHATSAPP_APP_SECRET` | Verifies Meta's webhook signatures |
| `WHATSAPP_GRAPH_VERSION` | Overrides the Graph API version (default `v23.0`) |
| `PUBLIC_HOST_SUFFIXES` | Host domains treated as public (a tunnel, or `onrender.com` on Render), which can reach only the WhatsApp webhook |

## Project structure

```
backend/app/main.py             routes, request validation, static file serving
backend/app/scam_rules.py       check(text) -> Verdict: the scam rules
backend/app/texts_ta.py         Tamil verdict strings and the bilingual WhatsApp replies
backend/app/texts_en.py         English verdict strings for WhatsApp
backend/app/reply_language.py   picks the WhatsApp reply language (Tamil or English)
backend/app/speech.py           speech-to-text and text-to-speech seam, Sarvam adapters
backend/app/config.py           settings from the environment
backend/app/whatsapp_client.py  WhatsApp Cloud API client
backend/app/whatsapp_bot.py     WhatsApp message handling
backend/tests/                  pytest suite (fakes for Sarvam and WhatsApp)
backend/eval/                   held-out messages, a digital-arrest development set and an accuracy report (python -m eval.run_eval, from backend/)
frontend/src/                   React + Vite app: components, hooks, API client, samples
frontend/e2e/                   Playwright browser tests (screenshots, layout, accessibility)
Dockerfile  docker-compose.yml  .env.example
```

## Documentation

- [docs/README.md](docs/README.md): index of the project documents
- [docs/SPEC.md](docs/SPEC.md): user journeys and acceptance criteria
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): stack, modules, API contract and test commands
- [docs/DECISIONS.md](docs/DECISIONS.md): architecture decision records
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): hosting the WhatsApp webhook on Render
- [PRIVACY.md](PRIVACY.md): what is and is not stored
- [CHANGELOG.md](CHANGELOG.md): what changed

## How this was built

Designed and built by jegadeesh17 with [SEA (Software Engineering Agents)](https://github.com/jegadeesh17/SoftwareEngineeringAgents), a multi-agent workflow for Claude Code, during the hackathon (27-30 November 2026). All code was written in this repository during that time. Wispr Flow dictation was used to write prompts and documents. I set the scope and approved every plan, and I reviewed and tested the result.

## License

Not yet licensed. Choose one at https://choosealicense.com
