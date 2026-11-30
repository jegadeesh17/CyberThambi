// Mirrors the JSON shapes of the HTTP API.

export type Level = "danger" | "suspicious" | "not_sure";

export type NoticeCode = "no_key" | "cant_hear" | "more_detail" | "voice_down" | "error";

export interface Verdict {
  level: Level;
  rule_ids: string[];
  signs: string[];
  headline_ta: string;
  advice_ta: string[];
  spoken_ta: string;
}

export interface CheckResult {
  heard: string;
  verdict: Verdict | null;
  audio_base64: string | null;
  notice: NoticeCode | null;
}

export interface SpeakResult {
  audio_base64: string | null;
  notice: NoticeCode | null;
}

export interface AppConfig {
  voice_enabled: boolean;
  /** The server speaks verdicts aloud. Absent on an older server, which means false. */
  speak_enabled: boolean;
}

export interface ApiClient {
  /** On failure resolves to `{ voice_enabled: false, speak_enabled: false }`. */
  getConfig(): Promise<AppConfig>;
  /** Multipart field "text". Never rejects. */
  checkText(text: string): Promise<CheckResult>;
  /** Multipart field "audio", file "voice.webm". Never rejects. */
  checkAudio(audio: Blob): Promise<CheckResult>;
  /** Never rejects. */
  speak(text: string): Promise<SpeakResult>;
}

export const ERROR_RESULT: CheckResult = {
  heard: "",
  verdict: null,
  audio_base64: null,
  notice: "error",
};
