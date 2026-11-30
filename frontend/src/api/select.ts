import { httpClient } from "./httpClient";
import { createMockClient } from "./mockClient";
import type { ApiClient } from "./types";

// The app talks to the real backend by default. `?mock=1` and Vite's
// `--mode mock` still select the in-browser mock for demos and frontend-only work.
export const DEFAULT_TO_MOCK = false;

/**
 * Picks the API client.
 *  - `?mock=1`  always the mock
 *  - `?mock=0`  always the real HTTP client
 *  - otherwise the mock when Vite runs in `mock` mode or DEFAULT_TO_MOCK is set
 * In mock mode, `?voice=off` simulates a server without a speech key and
 * `?speak=on` turns on the spoken verdict, which is off by default.
 */
export function chooseClient(search: string, mode: string): ApiClient {
  const params = new URLSearchParams(search);
  const flag = params.get("mock");
  const useMock = flag === "1" || (flag !== "0" && (mode === "mock" || DEFAULT_TO_MOCK));
  if (!useMock) return httpClient;
  return createMockClient({
    voiceEnabled: params.get("voice") !== "off",
    speakEnabled: params.get("speak") === "on",
  });
}
