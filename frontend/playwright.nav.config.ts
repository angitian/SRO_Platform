import { defineConfig, devices } from "@playwright/test";

// One-off config for sidebar + home E2E on port 3100 (3000 is the docker stack).
export default defineConfig({
  testDir: "./e2e",
  testMatch: /(sidebar|home-dashboard)\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  use: {
    baseURL: "http://localhost:3100",
    headless: true,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "npx next dev -p 3100",
    url: "http://localhost:3100",
    reuseExistingServer: true,
    timeout: 180_000,
  },
});
