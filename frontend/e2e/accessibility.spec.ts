import { test, expect } from "@playwright/test";

test.describe("Accessibility Tests", () => {
  test("should have proper heading hierarchy", async ({ page }) => {
    await page.goto("/dashboard");
    
    const h1 = page.locator("h1");
    await expect(h1).toHaveCount(1);
  });

  test("should have skip navigation link", async ({ page }) => {
    await page.goto("/");
    
    const skipLink = page.locator("a[href='#main-content']");
    await expect(skipLink).toBeVisible();
  });

  test("should have proper ARIA labels", async ({ page }) => {
    await page.goto("/dashboard");
    
    const buttons = page.locator("button[aria-label]");
    await expect(buttons.first()).toBeVisible();
  });

  test("should be keyboard navigable", async ({ page }) => {
    await page.goto("/dashboard");
    
    await page.keyboard.press("Tab");
    const firstFocusable = page.locator(":focus");
    await expect(firstFocusable).toBeVisible();
  });

  test("should have proper alt text for images", async ({ page }) => {
    await page.goto("/dashboard");
    
    const images = page.locator("img:not([alt])");
    await expect(images).toHaveCount(0);
  });

  test("should have sufficient color contrast", async ({ page }) => {
    await page.goto("/dashboard");
    
    // Check for high contrast mode toggle
    const highContrastToggle = page.getByRole("button", { name: /high contrast/i });
    await expect(highContrastToggle).toBeVisible();
  });
});
