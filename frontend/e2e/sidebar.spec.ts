import { test, expect, type Page } from "@playwright/test";

/**
 * Unified Sidebar E2E (ux-ui-v2 §7.4 redesign — 4 กลุ่ม)
 * =========================================================
 * Verifies: 4 กลุ่ม render ตาม role · ModeSwitcher (STANDALONE ซ่อนกลุ่มบริหาร)
 * · admin/system items role-gated · header breadcrumb ไทย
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

async function injectAuth(page: Page, role: string = "school_admin", mode: "SCHOOL" | "STANDALONE" = "SCHOOL") {
  const user = { ...MOCK_USER, role };
  // NOTE: addInitScript รับ argument เดียว — ต้องส่ง object เดียว
  await page.addInitScript(
    (arg) => {
      const { u, m } = arg as { u: typeof MOCK_USER; m: "SCHOOL" | "STANDALONE" };
      localStorage.setItem("sro_user", JSON.stringify(u));
      localStorage.setItem(
        "kru_teacher_profile",
        JSON.stringify({ school_id: m === "SCHOOL" ? "school-1" : "" })
      );
      localStorage.setItem("auth-storage", JSON.stringify({ state: { user: u, isAuthenticated: true } }));
      localStorage.setItem("sro-app-auth", JSON.stringify({ state: { user: u, token: null, isAuthenticated: true } }));
      localStorage.setItem("sro-app-mode", m);
    },
    { u: user, m: mode }
  );
}

async function mockApi(page: Page, authUser: Record<string, unknown> = MOCK_USER) {
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: {} }));
  await page.route("**/api/v1/teacher-profile/me", (route) =>
    route.fulfill({ json: { is_profile_completed: true, school_id: "school-1" } })
  );
  await page.route("**/api/v1/kru/classrooms*", (route) =>
    route.fulfill({ json: { items: [{ id: "c1", name: "ม.1/1", grade_level: 7, semester: "1", academic_year: "2569" }] } })
  );
  await page.route("**/api/v1/kru/courses*", (route) =>
    route.fulfill({ json: { items: [] } })
  );
  // refreshUser() calls /auth/me — return the injected user so the store keeps the role
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: authUser }));
}

test.beforeEach(async ({ page }) => {
  await injectAuth(page);
  await mockApi(page, MOCK_USER);
});

test("sidebar: 4 กลุ่ม render for school_admin in SCHOOL mode", async ({ page }) => {
  await page.goto("/");
  for (const section of ["ประจำวัน", "จัดการเรียนรู้", "งานบริหาร & วิชาการ", "เครื่องมือทั้งหมด"]) {
    await expect(page.getByText(section).first()).toBeVisible();
  }
  // รายการสำคัญ
  await expect(page.getByRole("link", { name: /ภาพรวมวันนี้/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /ตารางสอนและสอนแทน/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /คลังแอปพลิเคชัน/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /ภารกิจวิชาการ & Telemetry/ })).toBeVisible();
});

test("sidebar: ModeSwitcher → STANDALONE hides School Operations group", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("งานบริหาร & วิชาการ").first()).toBeVisible();

  // เปิด ModeSwitcher (header) → เลือกโหมดอิสระ
  await page.getByRole("button", { name: /โหมดปัจจุบัน/ }).click();
  await page.getByRole("button", { name: /โหมดอิสระ/ }).click();

  // กลุ่มบริหารหาย + โหมดอิสระแสดงใน header
  await expect(page.getByText("งานบริหาร & วิชาการ")).toHaveCount(0);
  await expect(page.getByRole("button", { name: /โหมดปัจจุบัน/ })).toContainText("โหมดอิสระ");
  // กลุ่มอื่นยังอยู่
  await expect(page.getByText("ประจำวัน").first()).toBeVisible();
  await expect(page.getByText("เครื่องมือทั้งหมด").first()).toBeVisible();
});

test("sidebar: teacher role hides admin-only items", async ({ page }) => {
  const teacherUser = { ...MOCK_USER, role: "teacher" };
  await injectAuth(page, "teacher");
  await mockApi(page, teacherUser);
  await page.goto("/");
  await expect(page.getByText("จัดการเรียนรู้").first()).toBeVisible();
  await expect(page.getByText("ประจำวัน").first()).toBeVisible();
  // teacher ไม่เห็นเมนูผู้ดูแลระบบ
  await expect(page.getByRole("link", { name: /ภาพรวมระบบ/ })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /จัดตารางสอนกลาง/ })).toHaveCount(0);
  // แต่เห็น GovDoc (ในกลุ่มบริหาร — โหมด SCHOOL)
  await expect(page.getByRole("link", { name: /เอกสาร & คำสั่งราชการ/ })).toBeVisible();
});

test("header: back button + Thai breadcrumb on V2 pages", async ({ page }) => {
  await page.goto("/plugins/kru/timetable");
  await expect(page.getByRole("main").getByRole("heading", { name: /ตารางสอน/ })).toBeVisible();
  // breadcrumb chain Home > KRU Platform > ตารางสอน
  await expect(page.getByRole("link", { name: "KRU Platform", exact: true })).toBeVisible();
  // back button → KRU Platform
  await page.getByRole("link", { name: "ย้อนกลับ" }).click();
  await expect(page).toHaveURL(/\/plugins\/kru$/);
});

test("apps: App Directory page renders with filter tabs", async ({ page }) => {
  await page.goto("/apps");
  // heading มี 2 จุด (breadcrumb ใน header + ตัวหน้า) — scope ไป main
  await expect(page.getByRole("main").getByRole("heading", { name: "คลังแอปพลิเคชัน" })).toBeVisible();
  for (const tab of ["ทั้งหมด", "จัดการเรียนรู้", "ตารางและเวลา", "งานบริหาร", "เอกสาร/ราชการ"]) {
    await expect(page.getByRole("tab", { name: tab })).toBeVisible();
  }
  // การ์ดแอป render (FREE → ปุ่มเปิดใช้งาน)
  await expect(page.getByRole("main").getByRole("link", { name: /เปิดใช้งาน/ }).first()).toBeVisible();
});

test("role switcher: super admin switches role without re-login", async ({ page }) => {
  // admin (super admin) — เห็น RoleSwitcher
  const adminUser = { ...MOCK_USER, role: "admin" };
  await injectAuth(page, "admin");
  await mockApi(page, adminUser);
  await page.goto("/");

  // admin เห็นเมนูระบบ (ภาพรวมระบบ)
  await expect(page.getByRole("link", { name: /ภาพรวมระบบ/ })).toBeVisible();

  // เปิด RoleSwitcher → สลับเป็น teacher
  await page.getByRole("button", { name: /บทบาทที่แสดงผล/ }).click();
  await page.getByRole("button", { name: /ครูผู้สอน/ }).click();

  // chip "ทดสอบ: ครูผู้สอน" (accessible name = aria-label) + เมนู admin หาย + เมนูจัดตารางกลางหาย
  await expect(page.getByRole("button", { name: /บทบาทที่แสดงผล: ครูผู้สอน/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /ภาพรวมระบบ/ })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /จัดตารางสอนกลาง/ })).toHaveCount(0);

  // คืนบทบาทจริง → admin items กลับมา
  await page.getByRole("button", { name: /บทบาทที่แสดงผล: ครูผู้สอน/ }).click();
  await page.getByRole("button", { name: /คืนบทบาทจริง/ }).click();
  await expect(page.getByRole("link", { name: /ภาพรวมระบบ/ })).toBeVisible();
});

test("role switcher: non-admin does not see the switcher", async ({ page }) => {
  const teacherUser = { ...MOCK_USER, role: "teacher" };
  await injectAuth(page, "teacher");
  await mockApi(page, teacherUser);
  await page.goto("/");
  await expect(page.getByRole("button", { name: /บทบาทที่แสดงผล/ })).toHaveCount(0);
});

test("sidebar: admin section highlights only the current page", async ({ page }) => {
  // Regression: "ภาพรวมระบบ" (/admin) used to stay highlighted on every
  // /admin/* page because isActiveLink prefix-matched its href.
  await page.goto("/admin/usage");
  const nav = page.getByRole("navigation", { name: "เมนูหลัก" });
  const overview = nav.getByRole("link", { name: /ภาพรวมระบบ/ });
  const usage = nav.getByRole("link", { name: /การใช้งานและ Log/ });
  await expect(overview).toBeVisible();
  await expect(usage).toBeVisible();
  await expect(overview).not.toHaveClass(/bg-indigo-50/);
  await expect(usage).toHaveClass(/bg-indigo-50/);
});
