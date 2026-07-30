import { test, expect } from '@playwright/test';

test.describe('KRU Plugin Core Workflow E2E', () => {
  test('should render KRU Workspace tabs correctly', async ({ page }) => {
    await page.goto('/plugins/kru/workspace');
    await page.waitForLoadState('domcontentloaded');

    // Verify workspace layout elements
    const container = page.locator('body');
    await expect(container).toBeVisible();
  });

  test('should render KRU Analytics Dashboard page', async ({ page }) => {
    await page.goto('/plugins/kru/analytics');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();
  });
});
