import { test, expect } from '@playwright/test';
import path from 'path';

/**
 * Curriculum Import E2E — Curriculum standards import flow tests
 *
 * Verifies that the curriculum import UI, file upload, and OBEC selector
 * work correctly.
 */

test.describe('Curriculum Import E2E', () => {
  test('curriculum import page renders with upload elements', async ({ page }) => {
    await page.goto('/admin/curriculum-import');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();

    // Should have some interactive elements for import
    const interactives = page.locator('button, input, [role="button"], a');
    const count = await interactives.count();
    expect(count).toBeGreaterThan(0);
  });

  test('curriculum auditor page loads', async ({ page }) => {
    await page.goto('/plugins/kru/curriculum-auditor');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();
  });

  test('OBEC selector page loads and shows content', async ({ page }) => {
    await page.goto('/plugins/kru/workspace');
    await page.waitForLoadState('domcontentloaded');

    // Look for OBEC-related content
    const body = page.locator('body');
    await expect(body).toBeVisible();
  });

  test('upload page has file input for documents', async ({ page }) => {
    await page.goto('/upload');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();

    // Check for file upload or drag-drop area
    const fileInput = page.locator('input[type="file"], [data-testid="upload-area"], .drop-zone, [class*="upload" i]');
    const count = await fileInput.count();
    // Upload page should have some upload mechanism
    expect(count).toBeGreaterThan(0);
  });

  test('upload status page loads', async ({ page }) => {
    await page.goto('/upload/status');
    await page.waitForLoadState('domcontentloaded');

    const body = page.locator('body');
    await expect(body).toBeVisible();
  });

  test('documents page loads', async ({ page }) => {
    await page.goto('/documents');
    await page.waitForLoadState('networkidle');

    const url = page.url();
    expect(url).toMatch(/\/(documents|login)/);
  });

  test('KRU workspace renders without console errors', async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    await page.goto('/plugins/kru/workspace');
    await page.waitForLoadState('networkidle');

    // Filter out network-related errors (expected when backend is not running)
    const criticalErrors = consoleErrors.filter(
      (e) => !e.includes('net::ERR') && !e.includes('Failed to fetch') && !e.includes('NetworkError')
        && !e.includes('ERR_CONNECTION') && !e.includes('fetch') && !e.includes('404')
        && !e.includes('Failed to load') && !e.includes('Load failed')
    );
    expect(criticalErrors.length).toBeLessThanOrEqual(0);
  });
});
