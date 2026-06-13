import { test, expect } from "@playwright/test";

const viewports = [
  { name: "Mobile", width: 375, height: 667 },
  { name: "Tablet", width: 768, height: 1024 },
  { name: "Desktop", width: 1024, height: 768 },
  { name: "Large Desktop", width: 1280, height: 800 },
  { name: "Ultra Wide", width: 1920, height: 1080 },
];

test.describe("Responsive Design", () => {
  viewports.forEach(({ name, width, height }) => {
    test(`should display correctly on ${name}`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await page.goto("/dashboard");

      // Check main content is visible
      await expect(page.getByRole("main")).toBeVisible();

      // Check navigation is accessible
      if (width < 768) {
        // Mobile should have hamburger menu
        await expect(page.getByRole("button", { name: /menu/i })).toBeVisible();
      } else {
        // Desktop should have visible navigation
        await expect(page.getByRole("navigation")).toBeVisible();
      }
    });
  });

  test("should adapt layout on resize", async ({ page }) => {
    await page.goto("/dashboard");
    
    // Start with desktop
    await page.setViewportSize({ width: 1024, height: 768 });
    await expect(page.getByRole("navigation")).toBeVisible();

    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });
    await expect(page.getByRole("button", { name: /menu/i })).toBeVisible();

    // Resize back to desktop
    await page.setViewportSize({ width: 1024, height: 768 });
    await expect(page.getByRole("navigation")).toBeVisible();
  });

  test("should have readable text on mobile", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto("/dashboard");

    const bodyText = await page.locator("body").textContent();
    expect(bodyText).toBeTruthy();
  });
});
