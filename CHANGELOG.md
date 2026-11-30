# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Text-to-speech uses Sarvam `bulbul:v3` with the `kavitha` voice; `bulbul:v2` has been retired.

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
