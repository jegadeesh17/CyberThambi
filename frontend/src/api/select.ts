import { httpClient } from "./httpClient";
import { createMockClient } from "./mockClient";
import type { ApiClient } from "./types";

// While the backend is not wired in, the app defaults to the in-browser mock.
// Flip this constant to `false` when the real API becomes the default; the
// query flag and the Vite mode below keep working either way.
export const DEFAULT_TO_MOCK = true;

/**
 * Picks the API client.
 *  - `?mock=1`  always the mock
 *  - `?mock=0`  always the real HTTP client
 *  - otherwise the mock when Vite runs in `mock` mode or DEFAULT_TO_MOCK is set
 * In mock mode, `?voice=off` simulates a server without a speech key.
 */
export function chooseClient(search: string, mode: string): ApiClient {
  const params = new URLSearchParams(search);
  const flag = params.get("mock");
  const useMock = flag === "1" || (flag !== "0" && (mode === "mock" || DEFAULT_TO_MOCK));
  if (!useMock) return httpClient;
  return createMockClient({ voiceEnabled: params.get("voice") !== "off" });
}
