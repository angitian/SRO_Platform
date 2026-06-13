import { test, expect } from '@playwright/test';

/**
 * RBAC E2E Tests
 *
 * Tests role-based access control using Playwright's request fixture
 * for direct API calls. Verifies 401/403 responses for unauthorized
 * access patterns.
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

test.describe('RBAC API Tests — Teacher Role', () => {
  test('teacher gets 403 when accessing admin endpoints', async ({ request }) => {
    const token = await loginAs(request, 'teacher@example.com', 'password');

    const response = await request.get(`${API_BASE}/admin/users`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(response.status()).toBe(403);
  });

  test('teacher gets 401 without auth header', async ({ request }) => {
    const response = await request.get(`${API_BASE}/kru/lesson-plans`);
    expect(response.status()).toBe(401);
  });

  test('teacher can access own lesson plans', async ({ request }) => {
    const token = await loginAs(request, 'teacher@example.com', 'password');

    const response = await request.get(`${API_BASE}/kru/lesson-plans`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    // Should succeed (200) or return empty list
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(Array.isArray(body.items ?? [])).toBe(true);
  });
});

test.describe('RBAC API Tests — School Admin Role', () => {
  test('school admin can access school data', async ({ request }) => {
    const token = await loginAs(request, 'school-admin@example.com', 'password');

    const response = await request.get(`${API_BASE}/kru/lesson-plans?school_mode=true`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(response.status()).toBe(200);
  });

  test('school admin cannot access admin endpoints', async ({ request }) => {
    const token = await loginAs(request, 'school-admin@example.com', 'password');

    const response = await request.get(`${API_BASE}/admin/users`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(response.status()).toBe(403);
  });
});

test.describe('RBAC API Tests — Admin Role', () => {
  test('admin can access admin endpoints', async ({ request }) => {
    const token = await loginAs(request, 'admin@example.com', 'password');

    const response = await request.get(`${API_BASE}/admin/users`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(response.status()).toBe(200);
  });

  test('admin can change user role', async ({ request }) => {
    const token = await loginAs(request, 'admin@example.com', 'password');

    const response = await request.put(
      `${API_BASE}/admin/users/teacher-id/role?role=school_admin`,
      { headers: { Authorization: `Bearer ${token}` } }
    );
    expect(response.status()).toBe(200);
  });
});

test.describe('RBAC Frontend Tests — UI Behavior', () => {
  test('sidebar shows correct nav items for teacher', async ({ page }) => {
    await page.goto('/plugins/kru');

    const sidebar = page.locator('[data-testid="kru-sidebar"]');
    await expect(sidebar).toBeVisible();

    // Teacher should see courses, workspace, analytics, reports
    await expect(sidebar.locator('text=จัดการวิชาเรียน')).toBeVisible();
    await expect(sidebar.locator('text=พื้นที่ทำงาน')).toBeVisible();
    await expect(sidebar.locator('text=วิเคราะห์ผลสัมฤทธิ์')).toBeVisible();
  });

  test('unauthenticated user redirected from workspace to login', async ({ page }) => {
    // In a real setup, unauthenticated users should be redirected
    await page.goto('/plugins/kru/workspace');

    // Should either redirect to login or show access denied
    const url = page.url();
    expect(url.includes('/login') || url.includes('/access-denied')).toBe(true);
  });
});
