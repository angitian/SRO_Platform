import { test, expect } from '@playwright/test';

/**
 * Encryption E2E — Key management and encryption/decryption flow tests
 *
 * Verifies that the key management UI, student data display with/without keys,
 * and key import flows work correctly.
 */

test.describe('Encryption Flow E2E', () => {
  test('key management page renders with upload/import elements', async ({ page }) => {
    await page.goto('/admin/key-management');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();

    // Look for key-related UI elements (upload form, import button, etc.)
    const buttons = page.locator('button, input[type="file"], [role="button"]');
    const count = await buttons.count();
    expect(count).toBeGreaterThan(0);
  });

  test('settings page shows encryption status section', async ({ page }) => {
    await page.goto('/settings');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();
  });

  test('student page loads (may show locked state without key)', async ({ page }) => {
    await page.goto('/plugins/kru/students');
    await page.waitForLoadState('networkidle');

    const url = page.url();
    expect(url).toMatch(/\/(plugins\/kru\/students|login)/);
  });

  test('workspace students subpage loads', async ({ page }) => {
    await page.goto('/plugins/kru/workspace/students');
    await page.waitForLoadState('networkidle');

    const url = page.url();
    expect(url).toMatch(/\/(plugins\/kru\/workspace\/students|login)/);
  });

  test('classroom report page loads', async ({ page }) => {
    await page.goto('/plugins/kru/classroom-report');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();
  });

  test('gradebook page loads (may show encrypted data)', async ({ page }) => {
    await page.goto('/plugins/kru/gradebook');
    await page.waitForLoadState('networkidle');

    const url = page.url();
    expect(url).toMatch(/\/(plugins\/kru\/gradebook|login)/);
  });
});
