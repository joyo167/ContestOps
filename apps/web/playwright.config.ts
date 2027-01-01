import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  workers: 1,
  projects: (["chromium", "firefox", "webkit"] as const).map((browserName) => ({
    name: browserName,
    use: { browserName },
  })),
  timeout: 25000,
  use: {
    baseURL: "http://127.0.0.1:5174",
    reducedMotion: "reduce",
    trace: "retain-on-failure",
    viewport: { width: 1280, height: 800 },
  },
  webServer: [
    {
      command: ".venv/bin/python -m apps.worker.main",
      cwd: "../..",
      env: { CONTESTOPS_DB: "contestops_test" },
      wait: { stdout: /Worker ready/ },
      gracefulShutdown: { signal: "SIGTERM", timeout: 5000 },
    },
    {
      command:
        "../../.venv/bin/python -m uvicorn apps.api.main:app --app-dir ../.. --host 127.0.0.1 --port 8174 --no-access-log",
      env: { CONTESTOPS_DB: "contestops_test" },
      url: "http://127.0.0.1:8174/api/v1/ready",
      stderr: "pipe",
    },
    {
      command: "vite --host 127.0.0.1 --port 5174 --strictPort --mode e2e",
      url: "http://127.0.0.1:5174",
    },
  ],
});
