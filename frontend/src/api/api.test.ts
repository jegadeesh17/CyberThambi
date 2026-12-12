import { afterEach, describe, expect, it, vi } from "vitest";
import samples from "../samples.json";
import { httpClient } from "./httpClient";
import { createMockClient } from "./mockClient";
import { chooseClient, DEFAULT_TO_MOCK } from "./select";
import type { CheckResult } from "./types";

const fast = { latencyMs: 0 };

function levelOf(result: CheckResult) {
  return result.verdict?.level;
}

describe("mock client", () => {
  it("AC-31 gives the sample phrases their expected levels", async () => {
    const client = createMockClient(fast);
    const levels = await Promise.all(samples.map((s) => client.checkText(s.text).then(levelOf)));
    expect(levels).toEqual(["danger", "suspicious", "danger", "not_sure"]);
  });

  it("returns contract-shaped results with no 'safe' wording in any verdict", async () => {
    const client = createMockClient(fast);
    for (const sample of samples) {
      const result = await client.checkText(sample.text);
      expect(Object.keys(result).sort()).toEqual(["audio_base64", "heard", "notice", "verdict"]);
      expect(JSON.stringify(result.verdict).toLowerCase()).not.toContain("safe");
    }
  });

  it("AC-26 flags one or two words with more_detail but still returns a verdict", async () => {
    const result = await createMockClient(fast).checkText("OTP kettanga");
    expect(result.notice).toBe("more_detail");
    expect(result.verdict).not.toBeNull();
  });

  it("walks the recordings through every notice code", async () => {
    const client = createMockClient(fast);
    const results: CheckResult[] = [];
    for (let i = 0; i < 6; i += 1) results.push(await client.checkAudio(new Blob(["x"])));
    expect(results.map((r) => r.notice)).toEqual([
      null,
      null,
      null,
      "cant_hear",
      "more_detail",
      "voice_down",
    ]);
    expect(results.slice(0, 3).map(levelOf)).toEqual(["danger", "suspicious", "not_sure"]);
    expect(results[3].verdict).toBeNull();
  });

  it("AC-34 and AC-36 and AC-37 keyless mode reports voice off, returns no audio and answers with no_key", async () => {
    const client = createMockClient({ ...fast, voiceEnabled: false });
    expect(await client.getConfig()).toEqual({ voice_enabled: false, speak_enabled: false });
    expect((await client.checkText("CBI digital arrest anuppunga")).audio_base64).toBeNull();
    expect((await client.checkAudio(new Blob(["x"]))).notice).toBe("no_key");
    expect((await client.speak("x")).notice).toBe("no_key");
  });

  it("speaks nothing by default: speak_enabled is false and checks return no audio", async () => {
    const client = createMockClient(fast);
    expect(await client.getConfig()).toEqual({ voice_enabled: true, speak_enabled: false });
    const result = await client.checkText("CBI digital arrest anuppunga");
    expect(result.audio_base64).toBeNull();
    expect(result.notice).toBeNull();
    expect((await client.speak("x")).notice).toBeNull();
  });

  it("returns audio and reports speak_enabled when speaking is switched on", async () => {
    const client = createMockClient({ ...fast, speakEnabled: true });
    expect(await client.getConfig()).toEqual({ voice_enabled: true, speak_enabled: true });
    expect((await client.checkText("CBI digital arrest anuppunga")).audio_base64).toEqual(expect.any(String));
    expect((await client.speak("x")).audio_base64).toEqual(expect.any(String));
  });

  it("answers voice_down with a verdict and no audio on request", async () => {
    const result = await createMockClient({ ...fast, speakEnabled: true }).checkText("one [voice-down] two three");
    expect(result.notice).toBe("voice_down");
    expect(result.audio_base64).toBeNull();
    expect(result.verdict).not.toBeNull();
  });
});

describe("client selection", () => {
  it("uses the mock for ?mock=1 and ?voice=off turns voice off in it", async () => {
    const client = chooseClient("?mock=1&voice=off", "development");
    expect(client).not.toBe(httpClient);
    expect(await client.getConfig()).toEqual({ voice_enabled: false, speak_enabled: false });
  });

  it("turns the spoken verdict on in the mock only with ?speak=on", async () => {
    expect((await chooseClient("?mock=1", "development").getConfig()).speak_enabled).toBe(false);
    expect((await chooseClient("?mock=1&speak=on", "development").getConfig()).speak_enabled).toBe(true);
  });

  it("uses the real client for ?mock=0", () => {
    expect(chooseClient("?mock=0", "development")).toBe(httpClient);
  });

  it("uses the real client by default and the mock only when asked", () => {
    expect(DEFAULT_TO_MOCK).toBe(false);
    expect(chooseClient("", "production")).toBe(httpClient);
    expect(chooseClient("", "development")).toBe(httpClient);
    expect(chooseClient("", "mock")).not.toBe(httpClient);
    expect(chooseClient("?mock=1", "production")).not.toBe(httpClient);
  });
});

describe("http client", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("AC-67 turns a failed request into the error notice instead of throwing", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    expect(await httpClient.checkText("hello there friend")).toEqual({
      heard: "",
      verdict: null,
      audio_base64: null,
      notice: "error",
    });
    expect(await httpClient.getConfig()).toEqual({ voice_enabled: false, speak_enabled: false });
  });

  it("reads speak_enabled from /api/config and treats a missing field as false", async () => {
    const reply = (body: object) => vi.fn().mockResolvedValue(new Response(JSON.stringify(body)));
    vi.stubGlobal("fetch", reply({ voice_enabled: true, speak_enabled: true }));
    expect(await httpClient.getConfig()).toEqual({ voice_enabled: true, speak_enabled: true });
    vi.stubGlobal("fetch", reply({ voice_enabled: true }));
    expect(await httpClient.getConfig()).toEqual({ voice_enabled: true, speak_enabled: false });
    vi.stubGlobal("fetch", reply({ voice_enabled: true, speak_enabled: "yes" }));
    expect((await httpClient.getConfig()).speak_enabled).toBe(false);
  });

  it("turns a non-2xx response into the error notice", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 400 })));
    expect((await httpClient.checkText("hello")).notice).toBe("error");
  });

  it("AC-11 posts text only, as multipart field 'text'", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ heard: "hi there you", verdict: null, audio_base64: null, notice: null })),
      );
    vi.stubGlobal("fetch", fetchMock);
    await httpClient.checkText("hi there you");
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/check");
    const body = init.body as FormData;
    expect([...body.keys()]).toEqual(["text"]);
  });
});

describe("structure", () => {
  it("only api/httpClient.ts calls fetch", () => {
    const sources = import.meta.glob(["../**/*.ts", "../**/*.tsx", "!../**/*.test.*"], {
      query: "?raw",
      import: "default",
      eager: true,
    }) as Record<string, string>;
    const offenders = Object.entries(sources)
      .filter(([path, code]) => /\bfetch\s*\(/.test(code) && !path.endsWith("/api/httpClient.ts") && !path.endsWith("./httpClient.ts"))
      .map(([path]) => path);
    expect(offenders).toEqual([]);
  });

  it("the API layer never reads browser storage, so family data cannot enter a request", () => {
    const sources = import.meta.glob(["../api/*.ts", "!../**/*.test.*"], {
      query: "?raw",
      import: "default",
      eager: true,
    }) as Record<string, string>;
    for (const code of Object.values(sources)) expect(code).not.toMatch(/lib\/storage|localStorage/);
  });
});
