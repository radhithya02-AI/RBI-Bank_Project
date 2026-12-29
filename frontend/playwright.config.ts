/** Browser tests run against the built website, served by the real API with an empty temporary database. */
import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const PORT = 8123;
// The config is loaded again in every worker, so the folder name is kept in the environment.
process.env.E2E_FOLDER ??= mkdtempSync(join(tmpdir(), "fraud-claims-"));

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  workers: 4,
  timeout: 45_000,
  expect: { timeout: 15_000 },
  reporter: "list",
  use: { baseURL: `http://127.0.0.1:${PORT}`, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"] } },
  ],
  webServer: {
    command: `../.venv/bin/uvicorn app.api.main:app --port ${PORT}`,
    cwd: "../backend",
    url: `http://127.0.0.1:${PORT}/api/health`,
    env: { DATABASE_URL: `sqlite:///${join(process.env.E2E_FOLDER, "e2e.db")}`, LLM_API_KEY: "", RATE_LIMIT_PER_MINUTE: "100000" },
    timeout: 60_000,
  },
});
