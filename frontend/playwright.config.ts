import { defineConfig, devices } from "@playwright/test";

// Browser checks run against the real backend, which serves the built
// frontend from `frontend/dist`. Start it first (see `docs/ARCHITECTURE.md`,
// "Test commands"); this config deliberately does not launch a server.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: [["list"]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8000",
    trace: "retain-on-failure",
    locale: "ta-IN",
  },
  projects: [
    {
      name: "phone-360",
      use: { ...devices["Desktop Chrome"], viewport: { width: 360, height: 800 } },
    },
    {
      name: "desktop-1280",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } },
    },
  ],
});
