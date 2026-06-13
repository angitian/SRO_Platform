import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/dashboard");
  });

  test("should display dashboard title", async ({ page }) => {
    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
  });

  test("should display navigation menu", async ({ page }) => {
    await expect(page.getByRole("navigation")).toBeVisible();
  });

  test("should navigate to documents page", async ({ page }) => {
    await page.click("text=Documents");
    await expect(page).toHaveURL(/\/documents/);
  });

  test("should display statistics cards", async ({ page }) => {
    await expect(page.locator('[data-testid="stats-card"]').first()).toBeVisible();
  });

  test("should be responsive on mobile", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await expect(page.getByRole("button", { name: /menu/i })).toBeVisible();
  });
});

test.describe("User Flow: Upload Document", () => {
  test("should complete document upload flow", async ({ page }) => {
    await page.goto("/dashboard");
    await page.click("text=Upload");
    
    // Fill upload form
    await page.fill('input[name="name"]', "Test Document");
    await page.setInputFiles('input[type="file"]', "./fixtures/test.pdf");
    await page.click("button[type=submit]");

    // Verify upload success
    await expect(page.getByText(/upload/i)).toBeVisible();
  });
});
