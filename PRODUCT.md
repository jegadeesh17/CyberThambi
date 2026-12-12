# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
React 19 + Vite + TypeScript frontend, served by a FastAPI backend from one Docker container (decided by the project owner; see `docs/ARCHITECTURE.md`).

## Users
- **Primary:** Tamil speakers aged 60+ in Tamil Nadu, on an Android phone, with low confidence typing. They speak Tamil fluently (mixing in Tanglish and English words), rarely type it, and many use large font settings.
- **Their moment:** just after a worrying call or message asking for money, an OTP, a "verification" or an app install. They are often anxious, and the caller may still be pressuring them.
- **Secondary:** their adult child, who sets up the family number on the parent's phone.

## Product Purpose
Cyber Thambi ("younger brother") is a Tamil voice "is this real?" check. The person presses one big button and describes the call or message in their own words, or pastes the message. The app shows what it heard (editable), then gives a written Tamil verdict (spoken too, when the optional spoken reply is on), Danger, Suspicious or Not sure, with the warning signs found, plain advice and one-tap buttons to call family or the 1930 cyber-crime helpline. Success: the person stops before paying, sharing an OTP or installing an app, and calls someone they trust. The main channel is a saved WhatsApp contact that takes a voice note or a forwarded message and replies in the chat; the web app is the keyless demo and the backup.

## Positioning
Free scam tools are typed, English-first or phone-number lookups. Cyber Thambi takes a spoken Tamil description of what happened and answers in plain Tamil, judging the shape of the request (an ask, a pretext, pressure) rather than a number.

## Operating Context
- Used on a phone, alone, right after the call or message, sometimes while the scammer is still on the line or texting.
- A forwarded SMS or WhatsApp text gets in by paste.
- Demonstrated to hackathon judges in a 3-minute screen recording that must make sense without narration.

## Capabilities and Constraints
- One screen, one core flow. A check, not a chatbot: no conversation threads.
- Verdicts are Danger, Suspicious or Not sure. Never "safe" and never green.
- Works fully without a speech key (typed input and sample phrases); voice needs a Sarvam key.
- Nothing about the user is stored on the server; the family number lives only in the browser.
- No login, no automatic alerts, no listening to live calls.

## Brand Commitments
- Name: Cyber Thambi.
- Voice: calm, warm, direct, like a trusted younger family member. Not a bank, not the police. Short everyday spoken Tamil, no jargon, no blame.
- Must not look like a bank, a government site or WhatsApp.
- No green, ticks, "verified" badges or anything that implies safety.
- Visual approach: a plain, conventional mobile app layout, played straight and well (chosen by the project owner over themed directions). The craft bar is a well-made modern Android app; the look borrows warm paper, dark ink and one indigo accent from the owner's earlier reference, with no theme or metaphor.

## Evidence on Hand
- No testimonials, users or partner logos exist. Do not invent any.
- Real-user test results will come from 2-3 older relatives; none yet.

## Product Principles
1. One thing at a time: a worried person should never have to choose between many options.
2. Never reassure falsely: when unsure, send them to family, not to "it's fine".
3. Tamil first, spoken first; typing is the fallback, not the default.
4. The action matters more than the explanation: calling family or 1930 is always one tap away.

## Accessibility & Inclusion
- Older eyes and hands: body text 20 px or more, touch targets 56 px or more, mic 72 px or more.
- WCAG 2.2 AA contrast; colour is never the only cue for a verdict.
- `lang="ta"`, visible focus, usable at 360 px width.
