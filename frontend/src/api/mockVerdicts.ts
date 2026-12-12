// Canned verdict content for the mock adapter. The rules here are a tiny
// keyword stub so every state can be reached by hand. The real verdicts come
// from the backend rules. The Tamil wording is a draft awaiting the project
// owner's native review.

import type { Level, Verdict } from "./types";

interface Cue {
  id: string;
  sign: string; // Tamil chip label
  pattern: RegExp;
}

const ASK: Cue[] = [
  { id: "ASK_OTP", sign: "OTP கேட்கிறார்கள்", pattern: /otp|ஓடிபி|\bpin\b|cvv|password/i },
  {
    id: "ASK_PAY",
    sign: "பணம் கேட்கிறார்கள்",
    pattern: /anuppu|அனுப்பு|\bpay\b|upi|transfer|ரூபாய்|rupee/i,
  },
];

const PRETEXT: Cue[] = [
  {
    id: "PRETEXT_DIGITAL_ARREST",
    sign: "போலீஸ் / கைது என்று பயமுறுத்துகிறார்கள்",
    pattern: /digital arrest|cbi|police|போலீஸ்|கைது|customs/i,
  },
  {
    id: "PRETEXT_BANK_KYC",
    sign: "வங்கி / KYC என்று சொல்கிறார்கள்",
    pattern: /\bkyc\b|bank|வங்கி|account block|blocked/i,
  },
  {
    id: "PRETEXT_EB",
    sign: "மின் கட்டணம் என்று சொல்கிறார்கள்",
    pattern: /\beb\b|electricity|மின்/i,
  },
];

const PRESSURE: Cue[] = [
  {
    id: "PRESSURE_URGENT",
    sign: "அவசரப்படுத்துகிறார்கள்",
    pattern: /urgent|immediately|இப்போவே|உடனே|இன்று இரவு|கட் பண்ணாதீங்க|சொல்லாதீங்க/i,
  },
];

const REMOTE_APP: Cue = {
  id: "ASK_REMOTE_APP",
  sign: "ஆப் இன்ஸ்டால் / திரை பகிர்வு கேட்கிறார்கள்",
  pattern: /anydesk|teamviewer|screen share|apk/i,
};

const ADVICE_CORE = "பணம் செலுத்தாதீர்கள். OTP சொல்லாதீர்கள். எந்த ஆப்பையும் இன்ஸ்டால் செய்யாதீர்கள்.";
const CALL_FAMILY_LINE = "அழைப்பை நிறுத்திவிட்டு, முதலில் குடும்பத்தினரை அழையுங்கள்.";
const CALL_1930_LINE = "1930 சைபர் குற்ற உதவி எண்ணையும் அழையுங்கள்.";
const NOT_SURE_LINE =
  "யாராவது பணம், OTP அல்லது ஆப் இன்ஸ்டால் கேட்டால், நிறுத்தி முதலில் குடும்பத்தினரை அழையுங்கள்.";

const HEADLINE: Record<Level, string> = {
  danger: "இது மோசடி போலத் தெரிகிறது. பணம் அனுப்பாதீர்கள்.",
  suspicious: "இதில் சந்தேகம் இருக்கிறது. அவசரப்பட வேண்டாம்.",
  not_sure: "இதை என்னால் உறுதியாகச் சொல்ல முடியவில்லை.",
};

const SPOKEN: Record<Level, string> = {
  danger:
    "கவனம்! இது மோசடி போலத் தெரிகிறது. பணம் அனுப்பாதீர்கள், OTP சொல்லாதீர்கள், எந்த ஆப்பையும் இன்ஸ்டால் செய்யாதீர்கள். முதலில் குடும்பத்தினரை அழையுங்கள். 1930-க்கும் அழைக்கலாம்.",
  suspicious:
    "இதில் சந்தேகம் இருக்கிறது. அவசரப்பட வேண்டாம். பணம், OTP, ஆப் எதுவும் கொடுக்காதீர்கள். முதலில் குடும்பத்தினரை அழையுங்கள். 1930-க்கும் அழைக்கலாம்.",
  not_sure:
    "இதை என்னால் உறுதியாகச் சொல்ல முடியவில்லை. யாராவது பணம், OTP அல்லது ஆப் கேட்டால், நிறுத்தி முதலில் குடும்பத்தினரை அழையுங்கள்.",
};

function matched(cues: Cue[], text: string): Cue[] {
  return cues.filter((cue) => cue.pattern.test(text));
}

export function mockVerdictFor(text: string): Verdict {
  const ask = matched(ASK, text);
  const pretext = matched(PRETEXT, text);
  const pressure = matched(PRESSURE, text);
  const remote = REMOTE_APP.pattern.test(text) ? [REMOTE_APP] : [];
  const arrest = pretext.some((cue) => cue.id === "PRETEXT_DIGITAL_ARREST");

  const all = [...ask, ...pretext, ...pressure, ...remote];

  let level: Level = "not_sure";
  if (all.length > 0) level = "suspicious";
  if (
    (ask.length > 0 && (pretext.length > 0 || pressure.length > 0)) ||
    arrest ||
    remote.length > 0
  ) {
    level = "danger";
  }

  const advice =
    level === "not_sure"
      ? [NOT_SURE_LINE, CALL_FAMILY_LINE, CALL_1930_LINE]
      : [ADVICE_CORE, CALL_FAMILY_LINE, CALL_1930_LINE];

  return {
    level,
    rule_ids: all.map((cue) => cue.id),
    signs: all.map((cue) => cue.sign),
    headline_ta: HEADLINE[level],
    advice_ta: advice,
    spoken_ta: SPOKEN[level],
  };
}

export function wordCount(text: string): number {
  const trimmed = text.trim();
  return trimmed === "" ? 0 : trimmed.split(/\s+/).length;
}
