# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Text-to-speech uses Sarvam `bulbul:v3` with the `kavitha` voice; `bulbul:v2` has been retired.
- WhatsApp replies follow the sender's language: Tamil or English, with Tamil when unsure and a short bilingual reply for other languages.
- Advice names what the message asked for (a link, money, an OTP, an app or ID details) and warns about the scammer's next step.
- Spoken replies on WhatsApp are sent only for voice notes, never for typed messages; a reply now takes about 4 seconds to synthesize.
- The public-host guard matches host suffixes on a domain boundary and lets only the exact webhook path through.
- The Docker image no longer contains the backend tests or the evaluation data.
- The speech, API and WhatsApp modules share their speech-call and webhook-parsing code instead of repeating it.

### Added

- Scam rule module that gives a Danger, Suspicious or Not sure verdict from Tamil, Tanglish and English text, with Tamil warning signs and advice.
- `/api/check` for typed or recorded input and `/api/speak` for the spoken verdict, with Sarvam speech-to-text and text-to-speech behind one seam.
- Keyless mode: with no Sarvam key, typed checks and sample phrases give full verdicts and the mic explains that voice needs a key.
- One-screen web app: big mic button, editable "What I heard" box, verdict card, spoken verdict with replay, family number setup, and one-tap "Call family" and "Call 1930" buttons.
- Four sample phrases, hidden with `?demo=off`.
- `SPOKEN_REPLY` setting: the spoken Tamil reply is off by default on the web and WhatsApp, because text-to-speech currently takes 30-60 seconds; voice input stays on.
- WhatsApp channel: a signed webhook that checks Tamil voice notes and text messages and replies with the Tamil verdict.
- Tunnel guard: requests arriving through a public tunnel host can reach only the WhatsApp webhook.
- One-container Docker setup served on localhost:8000.
- GitHub Actions workflow that runs the tests, builds and starts the container with no keys, and runs the browser tests.
- WhatsApp: a welcome reply to greetings, a bilingual prompt for messages with no call or message in them, a "type it or say it" reply to photos and documents, and urgent steps (1930, the bank, cybercrime.gov.in) first when the sender says money was already paid.
- WhatsApp family card: on Danger, a second short message lists the warning signs, never the message itself, so it can be forwarded to family.
- Digital-arrest pattern: a police, CBI or customs story with "stay on the call" or "tell no one" is Danger even without a money request, checked against a development set written before the change.
- A caller asking for an OTP is Danger, in Tamil, Tanglish and English.
- Hosting guide for running the WhatsApp webhook on Render.

### Fixed

- A real bank OTP SMS or a bank's "never share your OTP" warning no longer scores Danger: a message that only warns about OTPs and names no caller is not treated as a request for one.
- The WhatsApp off-topic reply has an English line, so short English messages such as "ok" get a reply the sender can read.
- Mock verdicts used in demo mode use the current rule ids, and the mock spoken-verdict call reports no notice when speaking is simply turned off.
