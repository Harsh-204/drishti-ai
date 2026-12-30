import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
export default defineConfig({
  testDir: "tests",
  workers: 1,
  timeout: 160000,
  expect: { timeout: 30000 },
  use: {
    baseURL: "http://127.0.0.1:8173",
    reducedMotion: "reduce",
    launchOptions: {
      executablePath: existsSync("/usr/bin/chromium")
        ? "/usr/bin/chromium"
        : undefined,
      args: [
        "--use-fake-device-for-media-stream",
        "--use-fake-ui-for-media-stream",
      ],
    },
  },
  webServer: {
    cwd: "../backend",
    command: "uv run uvicorn app.main:app --port 8173 --no-access-log",
    url: "http://127.0.0.1:8173/health",
    env: {
      DATABASE_URL: "sqlite:///../.runtime/browser-" + Date.now() + ".db",
      ENVIRONMENT: "development",
      BUCKET: "",
      SPEECH: "off",
      GEMINI_API_KEY: "",
    },
    timeout: 90000,
  },
});
