import { test, expect, type Page } from "@playwright/test";
import path from "path";

const TEST_USER = {
  email: "obec-e2e@example.com",
  username: "obec_e2e_user",
  full_name: "OBEC E2E Tester",
  password: "TestPass123!",
  identifier: "obec_e2e_user",
};
let csrfToken: string | null = null;

// The backend enforces double-submit CSRF on state-changing requests
// (cookie + X-CSRF-Token header must match). Login/register responses carry
// csrf_token in the body AND set the sro_csrf_token cookie.
function authHeaders(token: string): Record<string, string> {
  return {
    Authorization: `Bearer ${token}`,
    ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}),
  };
}


async function loginViaUI(page: Page) {
  await page.goto("/login");
  await page.waitForSelector("#identifier", { state: "visible" });
  await page.fill("#identifier", TEST_USER.identifier);
  await page.fill("#password", TEST_USER.password);
  await page.getByRole("button", { name: /sign in/i }).click();
  await page.waitForURL(/\/(dashboard|plugins\/kru|documents)?$/, { timeout: 10000 });
}

async function ensureTestUser(request: any) {
  // Try to register; if user already exists, fall back to login
  const registerRes = await request.post("http://localhost:3000/api/v1/auth/register", {
    data: {
      email: TEST_USER.email,
      username: TEST_USER.username,
      full_name: TEST_USER.full_name,
      password: TEST_USER.password,
    },
  });
  if (registerRes.ok()) {
    const body = await registerRes.json();
    csrfToken = body.csrf_token || null;
    return body.access_token;
  }
  const loginRes = await request.post("http://localhost:3000/api/v1/auth/login", {
    data: { identifier: TEST_USER.identifier, password: TEST_USER.password },
  });
  expect(loginRes.ok()).toBeTruthy();
  const body = await loginRes.json();
  csrfToken = body.csrf_token || null;
  return body.access_token;
}

async function createCourse(request: any, token: string) {
  const res = await request.post("http://localhost:3000/api/v1/kru/academic-contexts", {
    headers: authHeaders(token),
    data: {
      name: "E2E ภาษาต่างประเทศ ป.2",
      academic_level: "primary",
      subject_area: "ภาษาต่างประเทศ",
      grade_level: 2,
      semester: "1",
      academic_year: "2567",
      class_size: 35,
    },
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.id || body.data?.id;
}

test.describe("OBEC Selector auto-fill", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaUI(page);
  });

  test("auto-fills indicators and emits no duplicate key warnings", async ({ page, request }) => {
    const token = await ensureTestUser(request);
    const courseId = await createCourse(request, token);

    // Collect React console warnings
    const warnings: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "warning" && msg.text().includes("key")) {
        warnings.push(msg.text());
      }
    });

    // Open workspace upload form
    await page.goto(`/plugins/kru/workspace?courseId=${courseId}`);
    await page.waitForLoadState("networkidle");

    // Upload the committed sample lesson plan
    const samplePath = path.join(process.cwd(), "frontend", "e2e", "fixtures", "sample-lesson-plan.txt");
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles(samplePath);

    // Wait for smart preview panel (scan complete)
    await expect(page.locator("text=พรีวิวข้อมูลจากเอกสาร")).toBeVisible({ timeout: 30000 });
    await page.waitForTimeout(1500);

    // Wait for OBEC selector to render
    await expect(page.locator("text=ผูกตัวชี้วัดหลักสูตร OBEC")).toBeVisible({ timeout: 10000 });

    // Verify auto-fill values
    const strandSelect = page.locator("label:has-text('สาระ') + select");
    const standardSelect = page.locator("label:has-text('มาตรฐาน') + select");
    await expect(strandSelect).not.toHaveValue("");
    await expect(standardSelect).not.toHaveValue("");

    // Check indicators are auto-selected (checkboxes with both numbers)
    const checkedIndicators = page.locator("input[type='checkbox']:checked");
    await expect(checkedIndicators).toHaveCount(2, { timeout: 5000 });

    // Assert no duplicate key warnings
    expect(warnings, `React key warnings: ${warnings.join("; ")}`).toHaveLength(0);
  });
});
