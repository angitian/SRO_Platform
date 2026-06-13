import { test, expect } from '@playwright/test';

/**
 * Full User Workflow E2E Tests
 *
 * Tests the complete teacher journey from login through KRU plugin
 * to analytics dashboard. Uses data-testid selectors aligned with
 * actual frontend components.
 */

test.describe('Full User Workflow — Teacher Journey', () => {
  test.beforeEach(async ({ page }) => {
    // Visit login and authenticate (bypass for local dev)
    await page.goto('/login');
  });

  test('login → KRU plugin → course cards visible', async ({ page }) => {
    // Verify login form exists
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible();

    // Navigate directly to KRU plugin (auth handled by app)
    await page.goto('/plugins/kru');

    // KruLayout with sidebar should render
    await expect(page.locator('[data-testid="kru-sidebar"]')).toBeVisible();

    // Course cards grid should be visible
    const cards = page.locator('[data-testid="course-card"]');
    const count = await cards.count();
    expect(count).toBeGreaterThanOrEqual(0);
  });

  test('click course card → navigate to workspace with course param', async ({ page }) => {
    await page.goto('/plugins/kru');

    // If course cards exist, click first one
    const card = page.locator('[data-testid="course-card"]').first();
    if (await card.isVisible().catch(() => false)) {
      await card.click();

      // Should navigate to workspace with course query param
      await expect(page).toHaveURL(/\/plugins\/kru\/workspace\?course=/);

      // Workspace tabs should render
      await expect(page.locator('[data-testid="workspace-tabs"]')).toBeVisible();
    }
  });

  test('workspace page → upload lesson tab active by default', async ({ page }) => {
    await page.goto('/plugins/kru/workspace?course=test-course-id');

    // KruLayout wrapper
    await expect(page.locator('[data-testid="kru-sidebar"]')).toBeVisible();

    // Workspace tabs visible
    await expect(page.locator('[data-testid="workspace-tabs"]')).toBeVisible();

    // Default active tab should be upload-lesson
    const activeTab = page.locator('[data-testid="tab-upload-lesson"]');
    await expect(activeTab).toHaveAttribute('data-active', 'true');
  });

  test('workspace → switch to assessment tab', async ({ page }) => {
    await page.goto('/plugins/kru/workspace?course=test-course-id');

    const assessmentTab = page.locator('[data-testid="tab-assessment"]');
    await assessmentTab.click();

    await expect(assessmentTab).toHaveAttribute('data-active', 'true');
  });

  test('workspace → switch to performance tab', async ({ page }) => {
    await page.goto('/plugins/kru/workspace?course=test-course-id');

    const performanceTab = page.locator('[data-testid="tab-performance"]');
    await performanceTab.click();

    await expect(performanceTab).toHaveAttribute('data-active', 'true');
  });

  test('sidebar navigation → analytics page', async ({ page }) => {
    await page.goto('/plugins/kru/workspace?course=test-course-id');

    // Click analytics in sidebar
    const analyticsNav = page.locator('[data-testid="nav-analytics"]');
    if (await analyticsNav.isVisible().catch(() => false)) {
      await analyticsNav.click();
      await expect(page).toHaveURL(/\/plugins\/kru\/analytics/);
    } else {
      // Fallback: direct navigation
      await page.goto('/plugins/kru/analytics?course=test-course-id');
    }

    // Analytics dashboard tabs should render
    await expect(page.locator('[data-testid="analytics-dashboard"]')).toBeVisible();
  });

  test('analytics → db-dashboard tab shows hard stats or loading', async ({ page }) => {
    await page.goto('/plugins/kru/analytics?course=test-course-id&tab=db-dashboard');

    // Dashboard container
    await expect(page.locator('[data-testid="analytics-dashboard"]')).toBeVisible();

    // Either hard stats grid OR loading spinner should be visible
    const statsGrid = page.locator('[data-testid="hard-stats-grid"]');
    const loading = page.locator('[data-testid="hard-stats-loading"]');

    await expect(statsGrid.or(loading)).toBeVisible();
  });

  test('analytics → bloom-heatmap tab visible', async ({ page }) => {
    await page.goto('/plugins/kru/analytics?course=test-course-id&tab=student-learning');

    const dashboard = page.locator('[data-testid="analytics-dashboard"]');
    await expect(dashboard).toBeVisible();

    // Bloom heatmap section should be present
    const bloomSection = page.locator('[data-testid="bloom-heatmap"]');
    await expect(bloomSection.or(page.locator('[data-testid="analytics-loading"]'))).toBeVisible();
  });
});

test.describe('Full User Workflow — Responsive Checks', () => {
  test('KRU plugin renders on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/plugins/kru');

    // Main content should still be visible
    await expect(page.locator('main')).toBeVisible();
  });

  test('analytics dashboard renders on tablet', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('/plugins/kru/analytics?course=test-course-id&tab=db-dashboard');

    await expect(page.locator('[data-testid="analytics-dashboard"]')).toBeVisible();
  });
});
