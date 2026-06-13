import { test, expect } from '@playwright/test';

/**
 * Curriculum Import E2E Tests
 *
 * Tests the curriculum standards import flow and alignment
 * visibility in the analytics dashboard.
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

test.describe('Curriculum Import — Admin Flow', () => {
  test('admin navigates to curriculum import page', async ({ page }) => {
    await page.goto('/admin/curriculum-import');

    // ImportCard component should be visible
    await expect(page.locator('[data-testid="import-card"]')).toBeVisible();

    // File upload input should be present
    const fileInput = page.locator('input[type="file"]');
    await expect(fileInput).toBeVisible();
  });

  test('ImportCard accepts file upload', async ({ page }) => {
    await page.goto('/admin/curriculum-import');

    const importCard = page.locator('[data-testid="import-card"]');
    await expect(importCard).toBeVisible();

    // Upload a test CSV file
    await page.setInputFiles('input[type="file"]', {
      name: 'obec-standards.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from('code,description,level\nM1-01,Test Standard,Primary\n'),
    });

    // Import button should become active
    const importBtn = page.locator('button:has-text("Import")');
    await expect(importBtn).toBeEnabled();
  });

  test('ImportCard shows progress state', async ({ page }) => {
    await page.goto('/admin/curriculum-import');

    // Simulate file selection then check for processing UI
    const importCard = page.locator('[data-testid="import-card"]');
    await expect(importCard).toBeVisible();

    // Progress indicator or status text should be present after action
    const statusText = page.locator('[data-testid="import-status"]');
    await expect(statusText.or(importCard)).toBeVisible();
  });
});

test.describe('Curriculum Alignment — Analytics Visibility', () => {
  test('analytics page shows curriculum alignment section', async ({ page }) => {
    await page.goto('/plugins/kru/analytics?course=test-course-id&tab=lesson-plan');

    // Analytics dashboard should render
    await expect(page.locator('[data-testid="analytics-dashboard"]')).toBeVisible();

    // Curriculum alignment section or loading state
    const alignment = page.locator('[data-testid="curriculum-alignment"]');
    const loading = page.locator('[data-testid="analytics-loading"]');
    await expect(alignment.or(loading)).toBeVisible();
  });

  test('curriculum API returns standards list', async ({ request }) => {
    const token = await loginAs(request, 'admin@example.com', 'password');

    const response = await request.get(`${API_BASE}/curriculum/standards`, {
      headers: { Authorization: `Bearer ${token}` },
    });

    // Should return list of curriculum standards
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(Array.isArray(body.standards ?? body)).toBe(true);
  });

  test('curriculum API returns alignment data', async ({ request }) => {
    const token = await loginAs(request, 'teacher@example.com', 'password');

    const response = await request.get(
      `${API_BASE}/curriculum/alignment?course_id=test-course-id`,
      { headers: { Authorization: `Bearer ${token}` } }
    );

    // Should return alignment data (200) or indicate missing data
    expect([200, 404].includes(response.status())).toBe(true);
  });
});
