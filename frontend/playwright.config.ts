import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

const backend = path.join(__dirname, "..", "backend");
const python = process.platform === "win32" ? ".venv\\Scripts\\python" : ".venv/bin/python";

/** Build first (npm run build:test). Everything runs locally against a stand-in for Supabase. */
export default defineConfig({
  testDir: "e2e",
  globalTeardown: "./e2e/stop.ts",
  // One at a time, so the tests also run well on a computer with 8 GB of memory.
  workers: 1,
  timeout: 30_000,
  use: { baseURL: "http://localhost:3009", ...devices["Desktop Chrome"], channel: "chrome" },
  webServer: [
    {
      command: `${python} -m tests.e2e_server`,
      cwd: backend,
      url: "http://127.0.0.1:8009/health",
      timeout: 60_000,
    },
    {
      command: "npx next start -p 3009",
      url: "http://localhost:3009",
      timeout: 60_000,
      env: {
        BUILD_FOLDER: ".next-test",
        SUPABASE_URL: "http://127.0.0.1:54329",
        SUPABASE_PUBLISHABLE_KEY: "sb_publishable_test",
        SITE_URL: "http://localhost:3009",
        API_URL: "http://127.0.0.1:8009",
        AUTH_EMAIL_MODE: "link",
      },
    },
  ],
});
