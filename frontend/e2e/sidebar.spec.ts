import { test, expect, type Page } from "@playwright/test";

/**
 * Unified Sidebar E2E (ux-ui-v2 §7.4 redesign)
 * ==============================================
 * Verifies: 6 หมวด render ตาม role · หน้าที่เคยเข้า sidebar ไม่ได้
 * (analytics / classroom-report) ปรากฏ · header มีปุ่มย้อนกลับ + breadcrumb ไทย
 */

const MOCK_USER = {
  id: "SA-001",
  email: "sa@demo.school",
  username: "schooladmin",
  full_name: "หัวหน้าฝ่ายวิชาการ",
  is_active: true,
  is_superuser: false,
  role: "school_admin",
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

async function injectAuth(page: Page, role: string = "school_admin") {
  const user = { ...MOCK_USER, role };
  await page.addInitScript((u) => {
    localStorage.setItem("sro_user", JSON.stringify(u));
    localStorage.setItem("kru_teacher_profile", JSON.stringify({ school_id: "school-1" }));
    localStorage.setItem("auth-storage", JSON.stringify({ state: { user: u, isAuthenticated: true } }));
    localStorage.setItem("sro-app-auth", JSON.stringify({ state: { user: u, token: null, isAuthenticated: true } }));
  }, user);
}

async function mockApi(page: Page, authUser: Record<string, unknown> = MOCK_USER) {
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: {} }));
  await page.route("**/api/v1/teacher-profile/me", (route) =>
    route.fulfill({ json: { is_profile_completed: true, school_id: "school-1" } })
  );
  await page.route("**/api/v1/kru/classrooms*", (route) =>
    route.fulfill({ json: { items: [{ id: "c1", name: "ม.1/1", grade_level: 7, semester: "1", academic_year: "2569" }] } })
  );
  // refreshUser() calls /auth/me — return the injected user so the store keeps the role
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: authUser }));
}

test.beforeEach(async ({ page }) => {
  await injectAuth(page);
  await mockApi(page, MOCK_USER);
});

test("sidebar: 6 หมวด render for school_admin", async ({ page }) => {
  await page.goto("/");
  for (const section of ["ภาพรวม", "งานวันนี้", "การจัดการเรียนรู้", "วิชาการ/บริหาร", "ระบบ", "แพลตฟอร์ม/งานวิจัย"]) {
    await expect(page.getByText(section).first()).toBeVisible();
  }
});

test("sidebar: pages previously missing are now reachable", async ({ page }) => {
  await page.goto("/");
  // วิเคราะห์ผล (analytics) + รายงานห้องเรียน — เดิมไม่เคยอยู่ใน sidebar
  await expect(page.getByRole("button", { name: /วิเคราะห์ผลการเรียนรู้/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /รายงานห้องเรียน/ })).toBeVisible();
  // ตารางสอน/Mission Control/GovDoc (หมวด ②)
  await expect(page.getByRole("link", { name: /ตารางสอน/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /Mission Control/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /GovDoc/ })).toBeVisible();
});

test("sidebar: teacher role hides วิชาการ/บริหาร + ระบบ", async ({ page }) => {
  const teacherUser = { ...MOCK_USER, role: "teacher" };
  await injectAuth(page, "teacher");
  await mockApi(page, teacherUser);
  await page.goto("/");
  await expect(page.getByText("การจัดการเรียนรู้").first()).toBeVisible();
  await expect(page.getByText("งานวันนี้").first()).toBeVisible();
  // teacher ไม่เห็นหมวด ④/⑤
  await expect(page.getByText("วิชาการ/บริหาร")).toHaveCount(0);
  await expect(page.getByText("ระบบ", { exact: true })).toHaveCount(0);
});

test("header: back button + Thai breadcrumb on V2 pages", async ({ page }) => {
  await page.goto("/plugins/kru/timetable");
  await expect(page.getByRole("heading", { name: "ตารางสอน", exact: true })).toBeVisible();
  // breadcrumb chain Home > KRU Platform > ตารางสอน
  await expect(page.getByRole("link", { name: "KRU Platform", exact: true })).toBeVisible();
  // back button → KRU Platform
  await page.getByRole("link", { name: "ย้อนกลับ" }).click();
  await expect(page).toHaveURL(/\/plugins\/kru$/);
});

test("header: analytics page breadcrumb + back", async ({ page }) => {
  await page.goto("/plugins/kru/analytics?tab=overview");
  await expect(page.getByRole("heading", { name: "วิเคราะห์ผลการเรียนรู้", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "ย้อนกลับ" }).click();
  await expect(page).toHaveURL(/\/plugins\/kru$/);
});
