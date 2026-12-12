import { makeChimeBase64 } from "./mockAudio";
import { mockVerdictFor, wordCount } from "./mockVerdicts";
import type { ApiClient, CheckResult, NoticeCode, SpeakResult } from "./types";

// In-browser stand-in for the HTTP API, used by the tests and by the
// clickable prototype. It returns the same shapes as `api/httpClient.ts`.
//
// Ways to reach every state by hand:
//  - Typed text: the keyword stub decides danger, suspicious or not sure.
//    One or two words give the `more_detail` notice together with a verdict.
//  - Typed text containing "[voice-down]" returns a verdict with no audio and
//    the `voice_down` notice; "[error]" returns the `error` notice.
//  - Recordings: each recording returns the next canned transcript, cycling
//    through danger, suspicious, not sure, silence (`cant_hear`), two words
//    (`more_detail`) and a speech failure (`voice_down`).
//  - `voiceEnabled: false` (the `?voice=off` flag) is keyless mode.
//  - `speakEnabled: true` (the `?speak=on` flag) turns on the spoken verdict;
//    it is off by default, as on the shipped server.

export interface MockOptions {
  voiceEnabled?: boolean;
  /** Spoken verdicts; off unless asked for, and never on without voice. */
  speakEnabled?: boolean;
  /** Pretend network delay in milliseconds. */
  latencyMs?: number;
}

const RECORDING_SCRIPT: { heard: string; notice: NoticeCode | null }[] = [
  {
    heard:
      "CBI officer பேசுறேன். உங்க parcel-ல drugs இருக்கு, digital arrest பண்ணியிருக்கோம். போனை கட் பண்ணாதீங்க. இப்போவே பணம் அனுப்புங்க.",
    notice: null,
  },
  {
    heard: "உங்கள் EB bill பாக்கி இருக்கு, இன்று இரவு மின் இணைப்பு துண்டிக்கப்படும் என்று SMS வந்தது.",
    notice: null,
  },
  {
    heard: "அம்மா, நான் தான் பேசுறேன். வாரக்கடைசியில வீட்டுக்கு வரேன். உடம்பு எப்படி இருக்கு?",
    notice: null,
  },
  { heard: "", notice: "cant_hear" },
  { heard: "OTP கேட்டாங்க", notice: "more_detail" },
  { heard: "", notice: "voice_down" },
];

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function createMockClient(options: MockOptions = {}): ApiClient {
  const voiceEnabled = options.voiceEnabled ?? true;
  const speakEnabled = voiceEnabled && (options.speakEnabled ?? false);
  const latencyMs = options.latencyMs ?? 700;
  const chime = makeChimeBase64();
  let recordings = 0;

  function resultFor(heard: string, forcedNotice: NoticeCode | null = null): CheckResult {
    const text = heard.trim();
    if (text.includes("[error]")) {
      return { heard: "", verdict: null, audio_base64: null, notice: "error" };
    }
    const verdict = mockVerdictFor(text);
    let notice: NoticeCode | null = forcedNotice;
    let audio: string | null = speakEnabled ? chime : null;
    if (speakEnabled && text.includes("[voice-down]")) {
      notice = "voice_down";
      audio = null;
    } else if (wordCount(text) <= 2 && notice === null) {
      notice = "more_detail";
    }
    return { heard: text, verdict, audio_base64: audio, notice };
  }

  return {
    async getConfig() {
      await delay(latencyMs / 4);
      return { voice_enabled: voiceEnabled, speak_enabled: speakEnabled };
    },

    async checkText(text) {
      await delay(latencyMs);
      return resultFor(text);
    },

    async checkAudio() {
      await delay(latencyMs);
      if (!voiceEnabled) {
        return { heard: "", verdict: null, audio_base64: null, notice: "no_key" };
      }
      const step = RECORDING_SCRIPT[recordings % RECORDING_SCRIPT.length];
      recordings += 1;
      if (step.heard === "") {
        return { heard: "", verdict: null, audio_base64: null, notice: step.notice };
      }
      return resultFor(step.heard, step.notice);
    },

    async speak(): Promise<SpeakResult> {
      await delay(latencyMs / 2);
      if (!voiceEnabled) return { audio_base64: null, notice: "no_key" };
      if (!speakEnabled) return { audio_base64: null, notice: null };
      return { audio_base64: chime, notice: null };
    },
  };
}
