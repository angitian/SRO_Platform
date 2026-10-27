import { defineConfig, devices } from "@playwright/test";

// Token-lean by default: locally run chromium + headless + line reporter only.
// CI (`process.env.CI`) runs the full browser matrix + html/junit reports.
const isCI = !!process.env.CI;

const projects = isCI
  ? [
      { name: "chromium", use: { ...devices["Desktop Chrome"] } },
      { name: "firefox", use: { ...devices["Desktop Firefox"] } },
      { name: "webkit", use: { ...devices["Desktop Safari"] } },
      { name: "Mobile Chrome", use: { ...devices["Pixel 5"] } },
      { name: "Mobile Safari", use: { ...devices["iPhone 12"] } },
    ]
  : [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }];

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: isCI,
  retries: isCI ? 2 : 0,
  workers: isCI ? 1 : 4,
  reporter: isCI
    ? [
        ["html"],
        ["junit", { outputFile: "test-results/junit.xml" }],
        ["list"],
      ]
    : [["line"]],
  timeout: 120_000,
  use: {
    baseURL: "http://localhost:3000",
    headless: true,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },

  projects,

  webServer: {
    command: "npm run dev",
    url: "http://localhost:3000",
    reuseExistingServer: !isCI,
  },
});
