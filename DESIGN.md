---
name: Cyber Thambi
description: A plain, well-made phone app on warm paper with dark ink and one indigo accent; a Tamil "is this real?" check, not a chat.
colors:
  paper: "#faf6ee"
  surface: "#fffdf8"
  surface-sunk: "#f0e9db"
  ink: "#2b2520"
  ink-soft: "#5c5348"
  line: "#d9cfbd"
  line-strong: "#8a7f70"
  accent: "#3b3ba8"
  accent-strong: "#2c2c85"
  accent-ink: "#ffffff"
  accent-tint: "#e8e7f6"
  danger: "#b3261e"
  suspicious: "#f0ad1f"
  not-sure: "#585d66"
typography:
  body:
    fontFamily: "Noto Sans Variable, Noto Sans Tamil Variable, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 400
    lineHeight: 1.6
  title:
    fontFamily: "Noto Sans Variable, Noto Sans Tamil Variable, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.5
  verdict-level:
    fontFamily: "Noto Sans Variable, Noto Sans Tamil Variable, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 700
    lineHeight: 1.3
rounded:
  sm: "8px"
  md: "12px"
  lg: "20px"
  pill: "999px"
spacing:
  s-1: "4px"
  s-2: "8px"
  s-3: "12px"
  s-4: "16px"
  s-5: "24px"
  s-6: "32px"
  s-7: "48px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.md}"
    height: "56px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "56px"
  mic-button:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.pill}"
    size: "80px"
---

# Design System: Cyber Thambi

## Overview

A plain, conventional phone app, played straight and well: warm paper ground, dark warm ink, one indigo accent. It is a check, not a chat: one screen, one thing at a time, for a worried Tamil speaker aged 60+ who has just had a suspicious call or message. Tamil comes first (`lang="ta"`, Noto Sans Tamil), voice first, typing as the fallback. It must not resemble a bank, a government site or WhatsApp, and it carries no theme or metaphor.

**Key characteristics:** large and calm (20 px body, 56 px targets, 80 px mic); indigo marks the mic and primary actions and nothing else; the verdict is the only coloured surface and each level has an icon and a word; flat, with shadows only on the floating mic and the bottom sheet.

## Colors

Neutrals are tinted toward the warm paper hue; there is no pure grey, black or white except the on-accent white. Values are defined once in `:root` in `frontend/src/styles.css`.

### Neutral
- `paper`: page and dock. `surface`: cards, inputs, sheets. `surface-sunk`: notices, chips, disabled controls.
- `ink`: text. `ink-soft`: intro, hints, disabled text.
- `line`: decorative card borders. `line-strong`: input and chip borders (control boundaries).

### Primary
- `accent`: mic, primary buttons. `accent-strong`: hover, focus ring, link and ghost text. `accent-tint`: ghost fill, hover wash, recording halo, selection.

### Verdict levels
- `danger` (white text), `suspicious` (ink text), `not-sure` (white text). Danger red also marks form field errors.

### Contrast (WCAG ratios, computed from the values above)
- ink on paper / surface / sunk: 14.0 / 14.9 / 12.5. ink-soft on paper / surface / sunk: 7.0 / 7.4 / 6.2.
- white on accent / accent-strong: 8.8 / 11.6. accent-strong on paper / accent-tint: 10.8 / 9.5.
- white on danger: 6.5. white on not-sure: 6.6. ink on suspicious: 7.7. danger on surface (field errors): 6.4.
- line-strong on paper / surface (control boundary, needs 3:1): 3.6 / 3.9.

**The No Green Rule.** No green, tick, shield or "verified" badge anywhere. Nothing may imply safety.
**The Neutral Notice Rule.** Notices (voice down, could not hear, no key) use sunk fill and a strong line, never red or amber, so they cannot be mistaken for a verdict.

## Typography

One family, Noto Sans Variable with Noto Sans Tamil Variable for Tamil, then system-ui. Three weights: 400, 600, 700. Scale from a 20 px base, ratio about 1.2.

- **Verdict level** (700, 1.875rem, 1.3): the verdict word in the banner.
- **Title** (600-700, 1.5rem, 1.4-1.5): brand name, verdict headline, sheet titles (headline uses `text-wrap: balance`).
- **Body** (400, 1.25rem, 1.6): everything else; labels and buttons at 600, h3 at 700. The timer uses tabular figures. Left aligned, no uppercase.

## Layout

Single column, mobile first, `max-width: 40rem` centred, 16 px side padding (24 px from 40rem up). Works down to 360 px with no horizontal scroll; the header wraps. Spacing is a 4 px scale; gaps inside a group are 8-12 px, between groups 16-24 px. The main column gets bottom padding equal to the dock height (112 px, 184 px when the keyless message fills it) so nothing hides behind the mic. Sheets rise from the bottom on phones and centre (max 32rem) from 40rem. `100dvh` and `env(safe-area-inset-bottom)` are respected.

## Elevation & Depth

Flat by default. Cards are a 1 px line on `surface`. Two shadows only: the floating mic (`0 2px 4px` plus `0 8px 20px -6px`, ink at 18% and 30%) and the bottom sheet (`0 -4px 24px`, ink at 18%) over a 55% ink scrim. No blur, glass or glow.

## Shapes

Gently rounded: 8 px (small), 12 px (buttons, fields, notices), 20 px (cards, verdict, sheet top), pill (sign chips). The mic is a circle. Input borders are 2 px `line-strong`; secondary buttons 2 px ink.

## Components

All controls: 56 px minimum height, visible focus (3 px `accent-strong` outline, 3 px offset, never removed), 150 ms colour transitions.

- **Consent notice:** bottom sheet over a scrim, page behind is inert. One Tamil sentence and a full-width primary "OK" button that takes focus. No close control or Escape: it must be answered, once per device.
- **Input card:** `surface` card, 20 px radius, visible label "What I heard / type here", textarea (min 8.5rem, vertical resize, 2 px border) and a block primary button "Check" / "Check again". Disabled: sunk fill, soft ink, not-allowed cursor, while a check runs.
- **Examples row:** a text-style toggle (indigo, chevron rotates 180 degrees, `aria-expanded`) opening a list of full-width 56 px bordered rows; hover border turns indigo; disabled during a check. Hidden with `?demo=off`.
- **Verdict card:** 20 px card with a coloured banner (36 px icon + verdict word), then Tamil headline, replay-audio ghost button, call buttons, sign chips ("What to watch for"), numbered advice, and a small external link to cybercrime.gov.in (56 px target). The card takes focus on arrival and fades up 8 px over 220 ms.
  - Danger: red banner, white text. Suspicious: amber, ink text. Not sure: slate, white text. Each has its own icon and word.
  - The written verdict shows first; while the spoken one loads, a soft speaker "loading" line stands in for the replay button.
- **Notice banner:** `role="status"`, info icon, sunk fill, 1 px line-strong border, 12 px radius. Neutral for every notice.
- **Call buttons:** two stacked full-width buttons. "Call family" is primary, with the family name beneath when set, or "set up first" and a tap opens the family dialog when not. "Call 1930" is secondary (ink border), `tel:` link. Both carry a phone icon.
- **Family setup dialog:** bottom sheet with name and mobile fields, each with a visible label, soft hint, 56 px input with 2 px border. Validated on submit; an invalid field gets a danger border plus an error line in danger red, 600 weight, `aria-invalid` set, and the user's input is kept. Actions: primary save, secondary cancel; Escape closes.
- **Mic button:** 80 px indigo circle in a fixed bottom dock (paper, top line). States:
  - Idle: mic icon, status line "tap to speak".
  - Recording: ink fill, stop icon, indigo-tint halo ring, timer "0:07 / 0:25".
  - Sending, or config still loading: disabled look; status says "sending" or stays empty.
  - Disabled / no key: sunk fill, ink-soft icon, inset 2 px ring, not-allowed cursor, `aria-disabled`, and the "Voice needs a Sarvam key, type instead" line beside it. Typed input and examples still work.
- **Motion:** one moment of motion: the verdict arriving (fade and 8 px rise, 220 ms, ease-out). Feedback transitions are 150 ms on colour and the examples chevron. Only opacity and transform animate. Under `prefers-reduced-motion: reduce` all durations collapse to near zero.

## Do's and Don'ts

### Do:
- **Do** pair every verdict colour with its icon and word, and keep the verdict word at 1.875rem.
- **Do** keep body text at 20 px or more, targets at 56 px or more, the mic at 80 px, text at 4.5:1 or better, and every colour a token in `:root`.
- **Do** keep one primary action per view, with call-family and 1930 one tap from the verdict.

### Don't:
- **Don't** use green, ticks, shields or the word "safe" for any state, including "Not sure".
- **Don't** use chat bubbles, threads or avatars (a check, not a conversation), gradients, glass, glow, blobs, decorative or looping animation, or emoji as icons (one inline stroke icon set, 2 px stroke).
- **Don't** render notices or errors in a verdict colour, or use red or amber for anything but the verdict and form errors.
- **Don't** imitate a bank, a government site or WhatsApp, and never invent users, testimonials or logos.
