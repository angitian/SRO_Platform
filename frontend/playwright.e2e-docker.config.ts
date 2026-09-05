import { defineConfig, devices } from "@playwright/test";
import base from "./playwright.config";

/**
 * E2E config for the Docker stack (prod-like, via Next.js proxy at :3000).
 *
 * Usage:
 *   1. Start the stack:
 *      docker compose -f docker-compose.yml -f docker-compose.e2e.yml \
 *        --env-file .env.production up -d --build postgresql redis backend frontend
 *   2. Run (from frontend/):
 *      npx playwright test --config playwright.e2e-docker.config.ts
 *
 * Differences from the base config:
 *   - webServer is disabled — the Docker stack already serves :3000.
 *   - headless (scripted run; flip to false to watch the clicks).
 *   - chromium only (the browser installed on the dev machine).
 */
export default defineConfig({
  ...base,
  webServer: undefined,
  use: {
    ...base.use,
    baseURL: "http://localhost:3000",
    headless: true,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
