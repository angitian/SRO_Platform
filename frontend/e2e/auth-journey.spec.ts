import { test, expect } from '@playwright/test';

test.describe('Authentication Journey E2E', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display initial title and main element', async ({ page }) => {
    await expect(page).toHaveTitle(/SRO|App|Platform|KRU/i);
    const mainElement = page.locator('main, body').first();
    await expect(mainElement).toBeVisible();
  });

  test('should allow navigation to KRU workspace tab', async ({ page }) => {
    await page.goto('/plugins/kru/workspace');
    await page.waitForLoadState('networkidle');
    const header = page.locator('h1, h2, nav').first();
    await expect(header).toBeVisible();
  });
});
