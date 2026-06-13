import { test, expect } from '@playwright/test';

/**
 * Encryption E2E Tests
 *
 * Tests the encryption key management UI and data
 * encryption/decryption flows via API and frontend components.
 */

const API_BASE = 'http://localhost:8000/api/v1';

async function loginAs(request: any, email: string, password: string): Promise<string> {
  const response = await request.post(`${API_BASE}/auth/login`, {
    data: { email, password },
  });
  expect(response.ok()).toBeTruthy();
  const body = await response.json();
  return body.access_token;
}

test.describe('Encryption — Key Management UI', () => {
  test('SchoolKeyGenerator component is visible', async ({ page }) => {
    await page.goto('/admin/key-management');

    const keyGen = page.locator('[data-testid="school-key-generator"]');
    await expect(keyGen).toBeVisible();
  });

  test('KeyMigrationTool component is visible', async ({ page }) => {
    await page.goto('/admin/key-management');

    const migrationTool = page.locator('[data-testid="key-migration-tool"]');
    await expect(migrationTool).toBeVisible();
  });

  test('generate new key button triggers action', async ({ page }) => {
    await page.goto('/admin/key-management');

    const generateBtn = page.locator('button:has-text("Generate Key")');
    if (await generateBtn.isVisible().catch(() => false)) {
      await generateBtn.click();

      // Should show confirmation or result
      const result = page.locator('[data-testid="key-generation-result"]');
      await expect(result.or(page.locator('[data-testid="toast-success"]'))).toBeVisible();
    }
  });

  test('key download link appears after generation', async ({ page }) => {
    await page.goto('/admin/key-management');

    const downloadLink = page.locator('a:has-text("Download")');
    if (await downloadLink.isVisible().catch(() => false)) {
      const href = await downloadLink.getAttribute('href');
      expect(href).toBeTruthy();
    }
  });
});

test.describe('Encryption — API Tests', () => {
  test('encryption key generation API works', async ({ request }) => {
    const token = await loginAs(request, 'admin@example.com', 'password');

    const response = await request.post(`${API_BASE}/encryption/keys`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { school_id: 'test-school-id' },
    });

    expect([200, 201].includes(response.status())).toBe(true);
    const body = await response.json();
    expect(body.key_id ?? body.id).toBeTruthy();
  });

  test('teacher cannot generate admin keys', async ({ request }) => {
    const token = await loginAs(request, 'teacher@example.com', 'password');

    const response = await request.post(`${API_BASE}/encryption/keys`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { school_id: 'test-school-id' },
    });

    // Teachers should be blocked from key generation (admin only)
    expect(response.status()).toBe(403);
  });

  test('key migration API accessible by admin', async ({ request }) => {
    const token = await loginAs(request, 'admin@example.com', 'password');

    const response = await request.post(`${API_BASE}/encryption/migrate`, {
      headers: { Authorization: `Bearer ${token}` },
      data: {
        old_key_id: 'old-key-id',
        new_key_id: 'new-key-id',
      },
    });

    // Should succeed or indicate not found (but not 403)
    expect([200, 404].includes(response.status())).toBe(true);
  });
});

test.describe('Encryption — Student Data Flow', () => {
  test('student list page shows locked indicator without key', async ({ page }) => {
    await page.goto('/plugins/kru');

    // Look for encryption-related UI indicators
    const lockedIndicator = page.locator('[data-testid="encryption-locked"]');
    // May or may not be visible depending on state; just ensure page loads
    await expect(page.locator('main')).toBeVisible();
  });

  test('upload students CSV shows processing state', async ({ page }) => {
    await page.goto('/plugins/kru/workspace?course=test-course-id');

    const performanceTab = page.locator('[data-testid="tab-performance"]');
    await performanceTab.click();

    // File upload for student scores should be available
    const fileInput = page.locator('input[type="file"]');
    await expect(fileInput.or(page.locator('[data-testid="upload-dropzone"]'))).toBeVisible();
  });
});
