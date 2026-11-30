import type { ApiClient, AppConfig, CheckResult, NoticeCode, SpeakResult } from "./types";
import { ERROR_RESULT } from "./types";

// The only module in the app that calls `fetch`. It never throws: network
// failures and non-2xx responses become the `error` notice, so the screen
// always has something to show.

const NOTICE_CODES: readonly string[] = [
  "no_key",
  "cant_hear",
  "more_detail",
  "voice_down",
  "error",
];

function asNotice(value: unknown): NoticeCode | null {
  if (value === null || value === undefined) return null;
  return typeof value === "string" && NOTICE_CODES.includes(value) ? (value as NoticeCode) : "error";
}

async function postCheck(body: FormData): Promise<CheckResult> {
  try {
    const response = await fetch("/api/check", { method: "POST", body });
    if (!response.ok) return ERROR_RESULT;
    const data = (await response.json()) as Partial<CheckResult>;
    return {
      heard: typeof data.heard === "string" ? data.heard : "",
      verdict: data.verdict ?? null,
      audio_base64: typeof data.audio_base64 === "string" ? data.audio_base64 : null,
      notice: asNotice(data.notice),
    };
  } catch {
    return ERROR_RESULT;
  }
}

export const httpClient: ApiClient = {
  async getConfig(): Promise<AppConfig> {
    try {
      const response = await fetch("/api/config");
      if (!response.ok) return { voice_enabled: false, speak_enabled: false };
      const data = (await response.json()) as Partial<AppConfig>;
      return {
        voice_enabled: data.voice_enabled === true,
        speak_enabled: data.speak_enabled === true,
      };
    } catch {
      return { voice_enabled: false, speak_enabled: false };
    }
  },

  checkText(text: string): Promise<CheckResult> {
    const body = new FormData();
    body.append("text", text);
    return postCheck(body);
  },

  checkAudio(audio: Blob): Promise<CheckResult> {
    const body = new FormData();
    body.append("audio", audio, "voice.webm");
    return postCheck(body);
  },

  async speak(text: string): Promise<SpeakResult> {
    try {
      const response = await fetch("/api/speak", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!response.ok) return { audio_base64: null, notice: "error" };
      const data = (await response.json()) as Partial<SpeakResult>;
      return {
        audio_base64: typeof data.audio_base64 === "string" ? data.audio_base64 : null,
        notice: asNotice(data.notice),
      };
    } catch {
      return { audio_base64: null, notice: "error" };
    }
  },
};
