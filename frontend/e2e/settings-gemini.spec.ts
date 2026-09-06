import { test, expect, type Page } from "@playwright/test";

/**
 * Settings — Gemini provider selection E2E
 * ==========================================
 *
 * Verifies the AI provider selector on /settings offers Gemini and that
 * switching to it auto-fills the default model (gemini-2.5-flash-lite).
 *
 * Runs against the real stack via the Next.js proxy (:3000) — requires the
 * Docker E2E stack (fresh seeded admin: admin@sro.app / POSTGRES_ADMIN_PASSWORD).
 */

const ADMIN = {
  identifier: "admin@sro.app",
  password: process.env.POSTGRES_ADMIN_PASSWORD || "7gZ53ULfs3FbRmbnX_3KEyEf",
};

async function loginViaUI(page: Page) {
  await page.goto("/login");
  await page.waitForSelector("#identifier", { state: "visible" });
  await page.fill("#identifier", ADMIN.identifier);
  await page.fill("#password", ADMIN.password);
  await page.getByRole("button", { name: /sign in/i }).click();
  await page.waitForURL(/\/(dashboard|plugins\/kru|documents)?$/, { timeout: 10000 });
}

test.describe("Settings — Gemini provider", () => {
  test("shows Gemini as a provider option on /settings", async ({ page }) => {
    await loginViaUI(page);
    await page.goto("/settings");
    await page.waitForLoadState("domcontentloaded");

    // If the user has no plugin config yet, the empty state offers an
    // "Add KRU AI configuration" button — click it to create the card.
    const addBtn = page.getByRole("button", { name: /Add KRU AI configuration/i });
    if (await addBtn.isVisible().catch(() => false)) {
      await addBtn.click();
    }

    // The KRU plugin card must render a Gemini provider button
    const geminiBtn = page.getByRole("button", { name: "gemini", exact: true });
    await expect(geminiBtn).toBeVisible({ timeout: 10000 });
  });

  test("switching provider to Gemini auto-fills the default model", async ({ page }) => {
    await loginViaUI(page);
    await page.goto("/settings");
    await page.waitForLoadState("domcontentloaded");

    const addBtn = page.getByRole("button", { name: /Add KRU AI configuration/i });
    if (await addBtn.isVisible().catch(() => false)) {
      await addBtn.click();
    }

    const geminiBtn = page.getByRole("button", { name: "gemini", exact: true });
    await expect(geminiBtn).toBeVisible({ timeout: 10000 });

    // Pick a non-gemini provider first so the switch is observable
    const ollamaBtn = page.getByRole("button", { name: "ollama", exact: true });
    if (await ollamaBtn.isVisible().catch(() => false)) {
      await ollamaBtn.click();
      await expect(page.locator('input[placeholder="llama3.2:3b"]')).toHaveValue("llama3.2:3b", { timeout: 10000 });
    }

    await geminiBtn.click();

    // Auto-set model should become gemini-2.5-flash-lite
    const modelInput = page.locator('input[placeholder="llama3.2:3b"]');
    await expect(modelInput).toHaveValue("gemini-2.5-flash-lite", { timeout: 10000 });
  });
});
