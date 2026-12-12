# Cyber Thambi: Product Specification

What Cyber Thambi does, for whom, and the testable criteria it must meet. Scope approved by the project owner on 2026-11-27; WhatsApp made the main channel on 2026-11-29 ([ADR-0014](DECISIONS.md#adr-0014-whatsapp-voice-note-contact-as-the-main-channel-web-app-as-keyless-demo)).

## 1. Summary

- **Vision:** after a worrying call or message, an older person sends a WhatsApp voice note in Tamil (Tanglish and English words included), or forwards the message, to a saved "Cyber Thambi" contact, and gets back a written verdict in Tamil or English, following the language they used ([ADR-0016](DECISIONS.md#adr-0016-english-replies-and-language-routing-on-whatsapp)), followed for a voice note by a spoken one when the optional spoken reply is on (`SPOKEN_REPLY`, off by default; [ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)): Danger / Suspicious / Not sure, with the warning signs found, plain advice, the 1930 cyber-crime helpline and a line asking them to forward the reply to family. The one-screen web app is the keyless demo and the backup channel, with a big mic button and one-tap buttons to call family or 1930. It is one narrow check, not a chatbot and not a full product.
- **Posture:** Prototype (hackathon build, 2026-11-27 to 2026-11-30). Runs locally with `docker compose up` at http://localhost:8000. The WhatsApp webhook is hosted on Render with Meta's test number, and only the webhook path is public; a laptop tunnel is the fallback ([ADR-0020](DECISIONS.md#adr-0020-hosting-the-whatsapp-webhook-on-render)).
- **Primary persona:** a Tamil-speaking person aged 60+ in Tamil Nadu, using an Android phone and WhatsApp every day, comfortable sending voice notes and forwarding messages but with low confidence typing. They have just had a call or message asking for money, an OTP, a "verification" or an app install.
- **Second user:** their adult child, who saves the "Cyber Thambi" contact on the parent's phone, receives replies the parent forwards, and on the web app sets the family number once.
- **Release scope:**
  - **M1:** the full web flow working with no secret keys: scam rules, API, one-screen UI, Docker. Speech is tested with fakes. The WhatsApp webhook's routing, signature check and de-duplication are tested with fakes.
  - **M2:** real Sarvam speech both ways (speech-to-text and text-to-speech), the WhatsApp check end to end, a real-user test with 2-3 older people, and polish.
  Each criterion below is tagged `[M1]` or `[M2]`.

### User-facing strings

Shown here in English. The Tamil wording lives in `backend/app/texts_ta.py` (verdict texts) and the frontend (screen texts) and is subject to the project owner's native review. Tests check the Tamil constant behind each id, not a translation.

| Id | English meaning |
|---|---|
| S-CONSENT | Your voice is turned into text to check it. We do not keep your voice or your words. |
| S-OK | OK |
| S-NO-KEY | Voice needs a Sarvam key (not set). Type instead. |
| S-CANT-HEAR | I couldn't hear. Please speak again or type. |
| S-MORE-DETAIL | Please tell a little more: who contacted you and what did they ask for? (wording is our assumption) |
| S-VOICE-DOWN | Voice is not working now. Please type. |
| S-NOT-SURE-LINE | If anyone asks for money, an OTP or an app install, stop and call family first. |
| S-ADVICE-CORE | Don't pay. Don't share an OTP. Don't install any app. |
| S-CALL-FAMILY | Call family |
| S-CALL-1930 | Call 1930 |
| S-REPORT | Report at cybercrime.gov.in |
| S-SET-FAMILY | Set family number |
| S-HEARD | What I heard |
| S-CHECK / S-CHECK-AGAIN | Check / Check again |
| S-EXAMPLES | Try an example |
| S-WA-HEARD | What I heard (prefix of the WhatsApp heard line) |
| S-WA-1930 | Call 1930, the cyber-crime helpline |
| S-WA-REPORT | Report at https://cybercrime.gov.in |
| S-WA-FORWARD | Forward this message to your son or daughter now. |
| S-WA-PRIVACY | We do not keep your voice or your words. |
| S-WA-MORE-DETAIL | Please tell a little more: who contacted you and what did they ask for? (wording is our assumption) |
| S-WA-CANT-HEAR | I couldn't hear. Please send the voice note again, or type the message. |
| S-WA-VOICE-DOWN | I couldn't process that voice note. Please send a shorter one (under 30 seconds), or type or forward the message. |
| S-WA-UNSUPPORTED | Please send a voice note, or forward the message you received. (Tamil and English) |
| S-WA-HEARD-FIX | If I heard it wrong, send another voice note or type the message. |
| S-WA-ALREADY-PAID | If you have already sent money, do this right now: call 1930, call your bank to block the account or payment, report at cybercrime.gov.in. |
| S-WA-FAMILY-CARD | Cyber Thambi: I got a call or message that looks like a scam. Warning signs: {up to two signs}. Please call me right now. |
| S-WA-WELCOME | I am Cyber Thambi: send me a voice note telling me who called and what they asked for. (Tamil and English) |
| S-WA-OFF-TOPIC | I cannot see a call or message in this. Tell me who contacted you and what they asked for. (Tamil and English; English only on an English reply) |
| S-WA-LANG-UNSUPPORTED | For now I understand Tamil and English. Please send the message in Tamil or English. (Tamil and English) |
| S-WA-MEDIA-TYPE-IT | I cannot read photos or files yet. Please type the message, or say what it says in a voice note. (Tamil and English) |

The S-WA strings are the `WA_*` constants in `backend/app/texts_ta.py`, with English versions of the verdict-reply strings in `backend/app/texts_en.py`; strings marked "Tamil and English" carry both languages in one message. The level words (`WA_LEVEL_LABELS`) reuse the meanings Danger, Suspicious and Not sure.

## 2. User journeys

### J1. First open
1. The user opens the app for the first time on this device.
2. A one-line consent notice (S-CONSENT) with one S-OK button is shown.
3. The user taps OK; the notice is gone and does not return on this device.

### J2. Voice check
1. The user taps the mic button (72 px or larger).
2. Recording starts; a visible timer counts up; recording auto-stops at 25 s.
3. The user taps the mic again to stop early.
4. The check runs at once on the heard text. "What I heard" (S-HEARD) shows the text in an editable box and stays visible.
5. The user may edit the text and tap S-CHECK-AGAIN, which re-runs the check on the edited text and, when the spoken reply is on, speaks the new verdict.

### J3. Typed check
1. The user types, or pastes a forwarded SMS or WhatsApp text, into the box.
2. The user taps S-CHECK and sees the verdict (J4).

### J4. Verdict
1. The text verdict appears first.
2. When the spoken reply is on (`SPOKEN_REPLY=true`; off by default), the Tamil spoken verdict plays automatically once, after the text is shown, and a replay button plays it again. When it is off, the text verdict stands alone.
3. The verdict shows: the level (Danger red, Suspicious amber, Not sure grey; never green), a one-line Tamil headline, the signs found as short Tamil chips, the advice lines, the S-CALL-FAMILY and S-CALL-1930 buttons, and a small S-REPORT link.

### J5. Family number
1. The adult child taps S-SET-FAMILY and enters a name and an Indian mobile number.
2. The app stores both in the browser's localStorage only.
3. Later, S-CALL-FAMILY dials that number. With no number set, S-CALL-FAMILY opens the setup instead.

### J6. Unclear input
1. A recording under 1 s, or one where no words are heard, shows S-CANT-HEAR.
2. Input of 1-2 words shows S-MORE-DETAIL.
3. A speech service error or a speech call over its time limit shows S-VOICE-DOWN; the typed path keeps working.

### J7. Sample phrases
1. A collapsible S-EXAMPLES row holds 4 sample Tamil/Tanglish descriptions: a digital-arrest call, an EB power-cut SMS, a bank KYC OTP request, and a harmless message from a relative.
2. Tapping one fills the box and runs the check.
3. With `?demo=off` in the URL the row is hidden (used for recording the demo).

### J8. WhatsApp check
Starts from the same rules and speech as J2-J4; the person never opens the web app.
1. The person opens the saved "Cyber Thambi" contact in WhatsApp and sends a voice note describing the call or message, or types it, or forwards the message they got.
2. The reply is in Tamil or English, following the person ([ADR-0016](DECISIONS.md#adr-0016-english-replies-and-language-routing-on-whatsapp)). For a voice note, English is used only when the detected language is English with probability 0.7 or more; when unsure, Tamil. For typed text, Tamil script or Tanglish words give Tamil, English function words give English, and anything else gives Tamil. Another language (detected at 0.7 or more, or another Indian script) gets only S-WA-LANG-UNSUPPORTED, with no verdict.
3. The text reply arrives first: a red, amber or grey circle with the level word in bold (never green), the one-line headline, S-WA-ALREADY-PAID when the message says money was already sent (see below), "What I heard" with the heard text so they can check it (plus S-WA-HEARD-FIX for a voice note), the signs found as a bulleted list, the advice as a numbered list, the 1930 helpline line, https://cybercrime.gov.in, S-WA-FORWARD and S-WA-PRIVACY.
4. S-WA-ALREADY-PAID appears when money was already sent and the verdict is Danger, or Suspicious for a reason other than an electricity-bill message alone (paying the electricity bill is routine).
5. On Danger, a second message follows: S-WA-FAMILY-CARD, short and ready to forward to a son or daughter, naming at most two warning signs and never quoting what was heard.
6. Only when the person sent a voice note and the spoken reply is on, an audio reply of the spoken verdict (Tamil, or English for an English reply) arrives after the text and the family card ([ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)). A typed or forwarded text never gets audio. If the audio cannot be made, the text stands on its own.
7. A greeting alone ("hi", "hello"; at most three words) gets only S-WA-WELCOME. A message that gives Not sure and mentions no call or message gets only S-WA-OFF-TOPIC.
8. If the input is 1 or 2 words, the reply also carries S-WA-MORE-DETAIL.
9. If no words are heard, the only reply is S-WA-CANT-HEAR. If speech fails, times out or the note is too long, the only reply is S-WA-VOICE-DOWN.
10. A photo, video or document gets S-WA-MEDIA-TYPE-IT ("type it or say it"). A reaction gets no reply. A sticker, location or other unsupported message gets S-WA-UNSUPPORTED.
11. To involve family, the person forwards the reply or the family card; the bot never messages anyone first.

## 3. Acceptance criteria

Numbered sequentially across the document. Each line is checkable by an automated test (pytest, Vitest or Playwright), using fake speech where noted.

### J1. First open
- AC-01 [M1] Given a device with no consent flag in localStorage, When the main screen loads, Then the S-CONSENT text and exactly one S-OK button are shown.
- AC-02 [M1] Given the consent notice is shown, When the user taps S-OK, Then the notice is hidden and a consent flag is written to localStorage.
- AC-03 [M1] Given the consent flag is set, When the page is reloaded, Then the consent notice is not shown.

### J2. Voice check
- AC-04 [M2] Given voice is enabled, When the user taps the mic, Then recording starts and a timer counting seconds is visible.
- AC-05 [M2] Given recording is in progress, When the timer reaches 25 s, Then recording stops automatically and the audio is sent to `POST /api/check`.
- AC-06 [M2] Given recording is in progress, When the user taps the mic again, Then recording stops and the audio is sent to `POST /api/check`.
- AC-07 [M1] Given a fake transcriber returning a phrase, When audio is posted to `POST /api/check`, Then the response `heard` equals that phrase and `verdict` equals `check(heard)`.
- AC-08 [M2] Given a voice check has returned, When the result is shown, Then the S-HEARD box contains the heard text, is editable, and stays visible with the verdict.
- AC-09 [M2] Given the heard text has been edited, When the user taps S-CHECK-AGAIN, Then the verdict is recomputed from the edited text and `POST /api/speak` is called with the new spoken text.
- AC-10 [M2] Given the owner's Sarvam key and a real Tamil recording on localhost, When the user completes a voice check, Then the heard text, the verdict and Tamil audio are all returned.

### J3. Typed check
- AC-11 [M1] Given text in the box, When the user taps S-CHECK, Then `POST /api/check` is sent with `text` only and the verdict is shown.
- AC-12 [M1] Given text pasted into the box, When the user taps S-CHECK, Then the pasted text is checked exactly as if typed.
- AC-13 [M1] Given an empty or whitespace-only box, When the user looks at S-CHECK, Then it is disabled and no request is sent.

### J4. Verdict
- AC-14 [M1] Given a check response, When it arrives, Then the text verdict is rendered in the DOM before any audio playback starts.
- AC-15 [M1] Given a verdict of each level, When it is shown, Then Danger uses a red style, Suspicious an amber style and Not sure a grey style, and no verdict uses green.
- AC-16 [M1] Given any verdict, When it is shown, Then the level, the one-line `headline_ta`, one chip per entry in `signs`, every `advice_ta` line, S-CALL-FAMILY, S-CALL-1930 (`href="tel:1930"`) and an S-REPORT link to `https://cybercrime.gov.in` are present.
- AC-17 [M2] Given `speak_enabled` is true, When the text verdict has rendered, Then the spoken verdict (from `audio_base64`, or from `POST /api/speak` when that is null) plays automatically once and a replay button replays it on tap. Given `speak_enabled` is false (the default), Then no audio plays and `POST /api/speak` is not called.
- AC-18 [M1] Given a response with `audio_base64: null`, When the verdict is shown, Then no audio plays, no replay button is shown, and the text verdict is complete.

### J5. Family number
- AC-19 [M1] Given the setup form, When a non-empty name and a mobile matching +91 followed by 10 digits starting 6-9 (spaces and a missing +91 prefix accepted, stored as `+91XXXXXXXXXX`) are saved, Then both are stored in localStorage.
- AC-20 [M1] Given the setup form, When a number with the wrong length, a first digit 0-5, or a non-Indian prefix is entered, Then saving is blocked and a short error is shown.
- AC-21 [M1] Given a saved family number, When S-CALL-FAMILY is shown, Then its link is `tel:+91XXXXXXXXXX` with the saved number and the family name is visible.
- AC-22 [M1] Given no saved family number, When the user taps S-CALL-FAMILY, Then the setup form opens instead of dialling.
- AC-23 [M1] Given any family-number save, When network requests are inspected, Then the name and number are never sent to the server.

### J6. Unclear input
- AC-24 [M2] Given a recording shorter than 1 s, When it stops, Then S-CANT-HEAR is shown and no request is sent.
- AC-25 [M1] Given a fake transcriber returning empty or whitespace-only text, When audio is posted, Then the response has `heard: ""`, `verdict: null` and `notice` equal to S-CANT-HEAR, with status 200.
- AC-26 [M1] Given input (typed or heard) of 1 or 2 whitespace-separated words, When it is checked, Then the response `notice` is S-MORE-DETAIL and the verdict is still returned and shown.
- AC-27 [M1] Given a fake transcriber that raises an error or exceeds 8 s, When audio is posted, Then the response is 200 with `verdict: null` and `notice` equal to S-VOICE-DOWN.
- AC-28 [M1] Given S-VOICE-DOWN was shown, When the user types text and taps S-CHECK, Then a full verdict is returned and shown.

### J7. Sample phrases
- AC-29 [M1] Given the main screen without `?demo=off`, When the user expands S-EXAMPLES, Then exactly 4 sample phrases are listed: digital arrest call, EB power-cut SMS, bank KYC OTP, harmless message from a relative.
- AC-30 [M1] Given the examples are expanded, When the user taps one, Then its text fills the box and the check runs without a further tap.
- AC-31 [M1] Given the samples are run through `check`, Then the digital-arrest sample is danger, the bank KYC OTP sample is danger, the EB power-cut sample is suspicious or danger, and the harmless sample is not_sure.
- AC-32 [M1] Given the URL contains `?demo=off`, When the main screen loads, Then the S-EXAMPLES row is not rendered.

### Keyless mode
- AC-33 [M1] Given no `SARVAM_API_KEY` and no `.env` file, When `docker compose up` runs on a fresh clone, Then the app starts and the main screen loads at http://localhost:8000.
- AC-34 [M1] Given no `SARVAM_API_KEY`, When `GET /api/config` is called, Then it returns `{"voice_enabled": false, "speak_enabled": false}`.
- AC-35 [M1] Given `voice_enabled` is false, When the main screen loads, Then the mic button shows S-NO-KEY and tapping it does not start recording.
- AC-36 [M1] Given no `SARVAM_API_KEY`, When a typed text or a sample phrase is checked, Then a full verdict is returned with `audio_base64: null`.
- AC-37 [M1] Given no `SARVAM_API_KEY`, When audio is posted to `POST /api/check` or text to `POST /api/speak`, Then the response is not a 5xx and carries S-NO-KEY (or S-VOICE-DOWN) as the notice, and the server keeps running.
- AC-38 [M1] Given a keyless container, When a typed sample is checked at 360 px width and at desktop width, Then a Danger verdict is shown in both (screenshots captured).

### Scam rules
`backend/app/scam_rules.py` exposes `check(text: str) -> Verdict`, pure, deterministic and standard-library only. A Verdict has `level` (danger | suspicious | not_sure), `rule_ids`, `signs` (Tamil labels), `headline_ta`, `advice_ta` (list) and `spoken_ta`.

- AC-39 [M1] Given input with mixed case, punctuation, and a cue written as a word stem inside a longer word, When `check` runs, Then the cue matches (case and punctuation are normalised; stems match as substrings).
- AC-40 [M1] Given each ASK cue (pay / send money / UPI / transfer; OTP / PIN / password / CVV; install an app / APK / AnyDesk / TeamViewer / screen share; click a link; share Aadhaar or bank details) written in Tamil script, Tanglish and English, When `check` runs, Then that cue's ASK rule id is in `rule_ids`.
- AC-41 [M1] Given each PRETEXT cue (police / CBI / customs / court / arrest / digital arrest / parcel or courier with drugs; EB / electricity / current bill / power cut tonight; bank / KYC / account or card blocked; prize / lottery / gift / you won; part-time job / task / like videos / deposit to start; trading / share market / double money / guaranteed returns; refund / sent by mistake, send it back; traffic challan file on WhatsApp; "we will recover your lost money" helpdesk) in all three scripts, When `check` runs, Then that cue's PRETEXT rule id is in `rule_ids`.
- AC-42 [M1] Given each PRESSURE cue (now / urgent / within 1 hour / today only / don't cut the call / don't tell anyone / keep it secret / or you will be arrested) in all three scripts, When `check` runs, Then that cue's PRESSURE rule id is in `rule_ids`.
- AC-43 [M1] Given input matching ASK plus PRETEXT, or ASK plus PRESSURE, When `check` runs, Then `level` is danger.
- AC-44 [M1] Given input matching only a digital-arrest cue, or only a remote-app cue (AnyDesk, TeamViewer, screen share), When `check` runs, Then `level` is danger.
- AC-45 [M1] Given input matching at least one cue group but not a danger condition (including PRETEXT plus PRESSURE without ASK, unless it is the digital-arrest pattern of AC-108), When `check` runs, Then `level` is suspicious. (Changed 2026-12-12.)
- AC-46 [M1] Given input matching no cue, When `check` runs, Then `level` is not_sure and `rule_ids` and `signs` are empty.
- AC-47 [M1] Given any verdict, When `advice_ta` is read, Then its last lines tell the user to call family and to call 1930.
- AC-48 [M1] Given a danger or suspicious verdict, When `advice_ta` is read, Then it holds one advice line per matched ask rule (at most two, in cue order) followed by a next-step warning unless money was asked for, or S-ADVICE-CORE when no ask rule matched ([ADR-0021](DECISIONS.md#adr-0021-specific-advice-per-ask)). (Changed 2026-12-12.)
- AC-49 [M1] Given a not_sure verdict, When `advice_ta` is read, Then it contains S-NOT-SURE-LINE.
- AC-50 [M1] Given every phrase in the test corpus, When `check` runs, Then no field of the verdict contains "safe" (any case), "பாதுகாப்பானது" or "paadhugaappu".
- AC-51 [M1] Given any input, When `check` runs, Then `spoken_ta` is a single paragraph of fewer than 400 characters.
- AC-52 [M1] Given the same input, When `check` runs twice (or in separate processes), Then the two verdicts are identical.
- AC-53 [M1] Given a corpus of at least 40 scam phrases covering every PRETEXT type in Tamil script, Tanglish and English, including deliberate speech-recognition errors (dropped letters, split or merged words, wrong vowels), When `check` runs, Then each phrase gets its expected level and every cue group is matched in all three scripts.
- AC-54 [M1] Given a corpus of at least 10 harmless phrases (family news, greetings, a relative asking about health), When `check` runs, Then none is danger.
- AC-55 [M1] Given `backend/app/scam_rules.py`, When its imports are inspected, Then it imports only the Python standard library and `texts_ta`, and makes no network or file access.

### API behaviour
- AC-56 [M1] Given the server is running, When `GET /api/health` is called, Then it returns 200.
- AC-57 [M1] Given a key is set, When `GET /api/config` is called, Then it returns `voice_enabled: true`, and `speak_enabled` is true only when `SPOKEN_REPLY` is on.
- AC-58 [M1] Given a multipart `POST /api/check` with only `text`, When it is processed, Then the text is trimmed and the response is 200 with `{heard, verdict, audio_base64, notice}`, where `heard` is the trimmed text.
- AC-59 [M1] Given a `POST /api/check` with neither `text` nor `audio`, or with an empty trimmed `text`, When it is processed, Then the response is 400.
- AC-60 [M1] Given a `POST /api/check` with both `text` and `audio`, When it is processed, Then the response is 400.
- AC-61 [M1] Given `text` longer than 2,000 characters after trimming, When it is posted, Then the response is 400; the frontend box limits input to 2,000 characters.
- AC-62 [M1] Given `audio` larger than 1 MB, When it is posted, Then the response is 413.
- AC-63 [M1] Given an `audio` part whose content type is not `audio/*`, When it is posted, Then the response is 400.
- AC-64 [M1] Given a fake synthesizer that raises an error or exceeds the 60 s text-to-speech budget, When a check runs, Then the response is 200 with the full verdict, `audio_base64: null` and `notice` equal to S-VOICE-DOWN.
- AC-65 [M1] Given `POST /api/speak` with `{text}`, When a fake synthesizer succeeds, Then audio bytes are returned; When it fails or times out, Then the response is not 5xx and the frontend shows S-VOICE-DOWN.
- AC-66 [M1] Given any unexpected exception inside a request handler, When the request completes, Then the status is not 500 and the body carries a notice.
- AC-67 [M1] Given an API error response, When the frontend receives it, Then it shows a notice on screen instead of a blank or broken screen.
- AC-68 [M2] Given the real Sarvam services, When speech-to-text exceeds 8 s or text-to-speech exceeds 60 s, Then the call is abandoned and S-VOICE-DOWN is the notice.

### Accessibility and layout
- AC-69 [M1] Given the main screen, When computed styles are read, Then all body and button text is 20 px or larger.
- AC-70 [M1] Given the main screen, When interactive elements are measured, Then every touch target is at least 56 x 56 px and the mic button at least 72 x 72 px.
- AC-71 [M1] Given the main screen and each verdict level, When an automated contrast check (axe) runs, Then there are no WCAG AA contrast violations.
- AC-72 [M1] Given the HTML document, When it loads, Then the root element has `lang="ta"`.
- AC-73 [M1] Given keyboard navigation, When each control receives focus, Then a visible focus indicator is shown.
- AC-74 [M1] Given a 360 px wide viewport, When the main screen and a verdict are shown, Then there is no horizontal scroll and no control is clipped.

### Privacy
- AC-75 [M1] Given any check, When the request completes, Then no audio, transcript or verdict input is stored on the server (no database, no file written; the container filesystem is unchanged apart from logs).
- AC-76 [M1] Given an audio check, When it is processed, Then the audio bytes are never written to disk and never appear in logs.
- AC-77 [M1] Given log output at every level during a test run of voice and typed checks, When it is searched, Then it contains only timings, rule ids and error class names, and none of the input text, heard text or audio.
- AC-78 [M1] Given the family name and number, When the app is used, Then they exist only in the browser's localStorage and never in any request body, URL or server log.

### J8. WhatsApp check
Tested through `handle_incoming` with a fake WhatsApp client, fake transcriber and fake synthesizer unless noted. "Sent" means a call on the WhatsApp client, always addressed to the sender's number.
- AC-79 [M2] Given a voice note and a transcriber returning a scam phrase, When it is handled, Then the first message sent is a text equal to `format_reply(check(heard), heard, notice, from_voice=True, lang=<reply language>)`, and no audio is sent before it. (Changed 2026-12-12.)
- AC-80 [M2] Given a verdict of any level, When `format_reply` builds the text, Then it contains, in order, the circle symbol and the bold (`*...*`) level word, the headline, S-WA-ALREADY-PAID when AC-118 applies, the S-WA-HEARD line with the heard text (followed by S-WA-HEARD-FIX for a voice note), one bullet per sign, every advice line numbered, S-WA-1930, the link `https://cybercrime.gov.in`, S-WA-FORWARD and S-WA-PRIVACY, all from the reply language's texts module. (Changed 2026-12-12.)
- AC-81 [M2] Given heard text over 300 characters or a long verdict, When `format_reply` runs, Then the heard line is cut to 300 characters and the whole text is under `whatsapp_reply_max_chars`.
- AC-82 [M2] Given `SPOKEN_REPLY` is on and a voice note whose text verdict (and, on Danger, family card) has been sent, When the audio step runs, Then `synthesize` is called with `verdict.spoken_ta` and `ta-IN` for a Tamil reply or `build_spoken_en(verdict)` and `en-IN` for an English reply, the result is uploaded with mime `audio/mpeg`, and `send_audio` is called with the returned media id. (Changed 2026-12-12.)
- AC-83 [M2] Given a typed or forwarded text message, with `SPOKEN_REPLY` on or off, When it is handled, Then no media is downloaded, the text is trimmed and cut to `max_text_chars`, the same text reply is sent as for a voice note heard as that text (without S-WA-HEARD-FIX), and the synthesizer, upload and `send_audio` are not called. (Changed 2026-12-12.)
- AC-84 [M2] Given a transcriber returning empty or whitespace-only text, When a voice note is handled, Then exactly one message is sent, S-WA-CANT-HEAR, and no verdict or audio is sent.
- AC-85 [M2] Given a transcriber that raises or exceeds `stt_timeout_s`, When a voice note is handled, Then exactly one message is sent, S-WA-VOICE-DOWN, and no verdict or audio is sent.
- AC-86 [M2] Given a voice note whose download fails or exceeds `whatsapp_max_audio_bytes`, When it is handled, Then the transcriber is not called and exactly one message is sent, S-WA-VOICE-DOWN.
- AC-87 [M2] Given S-WA-VOICE-DOWN, When its constant is read, Then it asks for a voice note under 30 seconds and offers typing or forwarding as the alternative.
- AC-88 [M2] Given an image, video or document message, When it is handled, Then exactly one message is sent, S-WA-MEDIA-TYPE-IT; Given a sticker, location or any other message type that is not audio, text, image, video, document or reaction, Then exactly one message is sent, S-WA-UNSUPPORTED; in both cases nothing is downloaded or checked. (Changed 2026-12-12.)
- AC-89 [M2] Given a typed or heard input of 1 or 2 whitespace-separated words, When it is handled, Then the text reply contains S-WA-MORE-DETAIL and still contains the full verdict.
- AC-90 [M2] Given a synthesizer that raises or exceeds `tts_timeout_s`, or an upload or `send_audio` that raises, When a message is handled, Then the text verdict has already been sent, nothing further is sent, and no exception leaves `handle_incoming`.
- AC-91 [M2] Given no `SARVAM_API_KEY`, When a text message is handled, Then the text verdict is sent and the synthesizer, upload and `send_audio` are not called.
- AC-92 [M2] Given no `SARVAM_API_KEY`, When a voice note is handled, Then exactly one message is sent, S-WA-VOICE-DOWN.
- AC-93 [M2] Given any `WhatsAppError` or unexpected exception during handling, When `handle_incoming` runs, Then it returns normally and logs only the exception class name.
- AC-94 [M2] Given a reply of every level and every S-WA constant, When their text is searched, Then none contains "safe" (any case), "பாதுகாப்பானது", "paadhugaappu" or a green symbol, and Danger uses a red circle, Suspicious an amber circle and Not sure a grey circle.
- AC-95 [M2] Given the owner's Sarvam and Meta test settings and a real Tamil voice note from a registered test phone, When it is sent to the contact with `SPOKEN_REPLY` on, Then the Tamil text verdict arrives first and a playable Tamil audio reply follows. (Changed 2026-12-12.)

### WhatsApp webhook
Tested through the FastAPI test client with the WhatsApp client and handler replaced by fakes.
- AC-96 [M1] Given WhatsApp is not configured, When `GET` or `POST /api/whatsapp/webhook` is called, Then the response is 404, nothing is handled, and `GET /api/config` still returns only `voice_enabled` and `speak_enabled`.
- AC-97 [M1] Given WhatsApp is configured, When `GET /api/whatsapp/webhook` has `hub.mode=subscribe` and `hub.verify_token` equal to the configured token, Then the response is 200 with `hub.challenge` as `text/plain`.
- AC-98 [M1] Given WhatsApp is configured, When the verify call has a wrong or missing token or another mode, Then the response is 403.
- AC-99 [M1] Given WhatsApp is configured, When a `POST` has no `X-Hub-Signature-256` header or one that is not `sha256=` plus the HMAC-SHA256 of the raw body under the app secret, Then the response is 403 and no message is scheduled or sent.
- AC-100 [M1] Given a correctly signed `POST` with one message, When it is received, Then the response is 200 `{"status": "ok"}` and the message is scheduled for background handling, not handled before the response.
- AC-101 [M1] Given a signed body with only status updates or malformed parts, When it is received, Then the response is 200 and nothing is scheduled or raised.
- AC-102 [M1] Given the same message id delivered twice, in one body or in separate signed requests, When both are received, Then the message is handled once and both responses are 200.
- AC-103 [M1] Given more than 1,000 distinct message ids received, When the de-duplication set is inspected, Then it holds at most 1,000 entries, all SHA-256 hashes, and no raw id, number or content.
- AC-104 [M1] Given a signed `POST` body larger than `max_body_bytes`, When it is received, Then the response is 413.

### WhatsApp privacy
- AC-105 [M2] Given log capture at DEBUG while voice-note, text and unsupported messages are handled, When the records are searched, Then none contains the sender's number, the message id, the media id, the message text, the transcript or audio bytes, and each message logs one `cyber_thambi` line with `channel=whatsapp`.
- AC-106 [M2] Given messages have been handled, When the server's files and in-memory state are inspected, Then no number, text, transcript or audio is stored; only hashed message ids remain.
- AC-107 [M2] Given a Graph API call that fails, When the `WhatsAppError` is inspected, Then it carries a short code and never the response body or the sender's number.

### WhatsApp language, follow-ups and rules
Added 2026-12-12. Rule criteria are tested through `check`; the others through `handle_incoming` with fakes, as for J8.
- AC-108 [M2] Given an authority word (police, CBI, customs, arrest, warrant) plus "stay on the call" or secrecy pressure and no money or OTP ask, When `check` runs, Then `level` is danger; Given "secretary" or "LIC policy" in place of those words, Then this rule does not apply ([ADR-0017](DECISIONS.md#adr-0017-digital-arrest-pattern-rule)).
- AC-109 [M2] Given an OTP ask with a word saying someone contacted the person ("called", "rang", "phoned", "caller", "call panni"), When `check` runs, Then `level` is danger; Given a call the person made ("I called the bank"), Then this rule does not apply ([ADR-0022](DECISIONS.md#adr-0022-a-caller-asking-for-an-otp-is-danger)).
- AC-110 [M2] Given a message that only warns about OTPs ("never share your OTP with anyone", "OTP solla vendam") with a bank or urgency word, no unnegated request and no caller named, When `check` runs, Then `ASK_OTP` is not in `rule_ids` and `level` is not danger; Given the same warning followed by a real ask ("but tell me the code now"), Then `ASK_OTP` is in `rule_ids`; Given a caller report with an OTP and "don't tell anyone" ("caller said don't tell anyone, I need the OTP now"), Then `ASK_OTP` is in `rule_ids` and `level` is danger ([ADR-0024](DECISIONS.md#adr-0024-a-message-that-only-warns-about-otps-is-not-an-otp-request)).
- AC-111 [M2] Given a voice note, When the transcriber reports English with probability 0.7 or more, Then the reply is English; When it reports English below 0.7, Tamil, or no language or probability, Then the reply is Tamil.
- AC-112 [M2] Given typed text, When it is in Tamil script, or in Latin script with a Tanglish word or ending, or matches no list, Then the reply is Tamil; When it is in Latin script with an English function word ("the", "my", "called", "asked") and no Tanglish marker, Then the reply is English.
- AC-113 [M2] Given a voice note detected as another language with probability 0.7 or more, or text in another Indian script, When it is handled, Then exactly one message is sent, S-WA-LANG-UNSUPPORTED (Tamil and English), and no verdict is sent.
- AC-114 [M2] Given a greeting of at most three words ("hi", "hello"), When it is handled, Then exactly one message is sent, S-WA-WELCOME.
- AC-115 [M2] Given a message whose verdict is not_sure and that mentions no call, message, request, bank or similar contact word, When it is handled, Then exactly one message is sent, S-WA-OFF-TOPIC (the Tamil-and-English version, or the English one for an English reply), and no verdict is sent.
- AC-116 [M2] Given a reaction message, When it is handled, Then nothing is sent.
- AC-117 [M2] Given an English reply of any level, When its text is read, Then the headline, signs, advice and fixed lines come from `texts_en`, and the advice has the same number of lines as the Tamil advice for the same verdict.
- AC-118 [M2] Given text saying money was already sent ("I paid", "sent Rs 5000", "transferred"), When the verdict is danger, or suspicious with any rule other than the electricity-bill pretext alone, Then S-WA-ALREADY-PAID (call 1930, call the bank, cybercrime.gov.in) comes right after the headline and before "What I heard".
- AC-119 [M2] Given text saying money was already sent with only the electricity-bill pretext matched, or a not_sure verdict, or a negated payment ("I have not paid"), When the reply is built, Then it does not contain S-WA-ALREADY-PAID.
- AC-120 [M2] Given a danger verdict, When it is handled, Then a second text follows the verdict, S-WA-FAMILY-CARD in the reply language, naming at most two signs and containing none of the heard text; Given a suspicious or not_sure verdict, Then no family card is sent.
- AC-121 [M2] Given `SPOKEN_REPLY` is off, When a voice note with a verdict is handled, Then only the text (and on danger the family card) is sent, and the synthesizer is not called ([ADR-0018](DECISIONS.md#adr-0018-spoken-reply-for-voice-notes-only)).

## 4. Non-goals

We will never:
- give a "safe" or green verdict, on any channel;
- store audio, transcripts, phone numbers or the family number on the server;
- read phone numbers or UPI IDs from speech and present them as facts;
- listen to live calls;
- send SMS or any automatic family alert;
- add a login;
- put an LLM in the verdict path (the verdict comes from deterministic rules).

On WhatsApp we will not:
- keep a family number; the person forwards the reply to family ([ADR-0015](DECISIONS.md#adr-0015-no-family-number-on-the-whatsapp-channel-ask-the-user-to-forward-the-reply));
- send any message the bot starts; it only replies to a message it received;
- join or answer group chats;
- use WhatsApp message templates, interactive buttons or lists.

Also out of scope for this build: no public web app (only the WhatsApp webhook is hosted), no user accounts or login, no work beyond M2.

### Added after scope

These were added during the build, are covered by tests, and do not change the journeys above:
- **Spoken reply switch:** `SPOKEN_REPLY` (off by default) turns the spoken verdict on for the web app and, on WhatsApp, for voice notes only (AC-82, AC-83, AC-121); `GET /api/config` reports it as `speak_enabled`.
- **Public host guard:** requests arriving through a public tunnel host (`PUBLIC_HOST_SUFFIXES`, default `trycloudflare.com`, `onrender.com` on the hosted service) can reach only the WhatsApp webhook.
- **Webhook log hygiene:** access-log lines for the webhook path are dropped, because its query holds the verify token, and WhatsApp delivery statuses are logged as codes only, without recipient data.
- **Media host allowlist:** voice notes are downloaded only from Meta's media hosts.
- **Held-out evaluation:** `backend/eval/` holds 54 labelled messages and a report of how the rules score them (from `backend/`: `python -m eval.run_eval`).

## 5. Open questions

- The Tamil wording of every string is a draft until the project owner's native review. Assumption: tests reference string constants, so wording changes do not break them.
- The exact S-MORE-DETAIL wording was not given. Assumption: the text in section 1, and the verdict is still shown with it (hiding a verdict for "OTP kettaanga" would be worse).
- Word count for the 1-2 word rule is whitespace-based, which is rough for agglutinative Tamil. Assumption: accepted for the prototype.
- "Suspicious if any one group matches" is read as "at least one group matches and no danger condition holds", so PRETEXT plus PRESSURE without ASK is suspicious, except the digital-arrest pattern (AC-108).
- "Remote-app cue" is read as AnyDesk, TeamViewer or screen share; a generic "install an app" or APK is ASK only and needs a second group for danger.
- Stem substring matching will raise false alarms on harmless text (for example "bank" in family news). Assumption: acceptable, because the lowest level is Not sure, never safe; the harmless corpus only has to avoid danger.
- Over-length text (AC-61) and non-audio uploads (AC-63) return 400; the limits were given but the status codes were not.
- Doing text-to-speech inside `POST /api/check` may delay the text verdict on the voice path. Assumption: if it does, the response returns `audio_base64: null` and the frontend calls `POST /api/speak`; the API contract stays the same.
- Sarvam acceptance of browser WebM/Opus audio, the exact request fields and Tamil accuracy for older voices are unconfirmed until the first live test in M2. If older-voice accuracy is poor, the flow stays and relies on editing "What I heard".
- With voice and the spoken reply enabled, typed checks also return spoken audio (AC-17 applies to both paths).
- "Too long" for a voice note has no measured duration: we do not decode audio. Assumption: a note is too long when it exceeds `whatsapp_max_audio_bytes` or Sarvam rejects it (its synchronous speech-to-text may refuse clips over about 30 s); both give S-WA-VOICE-DOWN (AC-85, AC-86).
- A failed voice-note download could be read as "send nothing". Assumption: it sends S-WA-VOICE-DOWN so the person is never left without a reply (AC-86).
- The S-WA-MORE-DETAIL wording was not given. Assumption: the same meaning as S-MORE-DETAIL.
- The audio reply is an MP3 audio message, not a native WhatsApp voice note; whether older users notice or mind the difference is unknown until the real-user test.
- Many J8 criteria tagged [M2] can also run with fakes; they are tagged [M2] because the WhatsApp channel ships in M2, while the webhook criteria guard the keyless build in M1.
- Meta's temporary access token expires after about 24 hours, and replies are allowed only within 24 hours of the person's message. Assumption: acceptable for the prototype; production pricing and Meta's terms for AI providers stay open.
