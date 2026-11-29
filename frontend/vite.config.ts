import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

// `/api` is proxied to the FastAPI process so the browser sees one origin,
// exactly as it does inside the container.
export default defineConfig({
  // Pin the root so `npm --prefix frontend ...` behaves like running inside frontend/.
  root: fileURLToPath(new URL(".", import.meta.url)),
  plugins: [react()],
  server: {
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    globals: false,
    exclude: ["e2e/**", "node_modules/**", "dist/**"],
    css: false,
  },
});
