import { test, expect, type Page } from "@playwright/test";

/**
 * Home Dashboard E2E (Role Dashboard — ux-ui-v2 §7)
 * ==================================================
 * Verifies the role-based landing page renders the 4 "ภาพรวมวันนี้" cards
 * with real API payloads (mocked deterministically).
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
  // Safety net FIRST (Playwright matches routes LIFO — later registrations win):
  // any API call not mocked below must NOT 401 (the axios interceptor would
  // redirect to /login). Return an empty 200.
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: {} }));
  // refreshUser() calls /auth/me — return the injected user so the store keeps the role
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: authUser }));
  await page.route("**/api/v1/teacher-profile/me", (route) =>
    route.fulfill({ json: { is_profile_completed: true, school_id: "school-1" } })
  );
  const today = new Date().toISOString().slice(0, 10);
  await page.route(`**/api/v1/kru/calendar/daily?*`, (route) => {
    const url = new URL(route.request().url());
    if (url.searchParams.get("date") === today) {
      return route.fulfill({
        json: [
          { id: "s1", date: today, period: 1, class_id: "c1", subject_id: "mathematics", assigned_teacher_id: "t1", operational_status: "SCHEDULED", attendance_checked: false },
          { id: "s2", date: today, period: 2, class_id: "c2", subject_id: "english", assigned_teacher_id: "t2", operational_status: "SCHEDULED", attendance_checked: false },
          { id: "s3", date: today, period: 3, class_id: "c3", subject_id: "science", assigned_teacher_id: "t3", operational_status: "SUPPRESSED_BY_EVENT", attendance_checked: false },
        ],
      });
    }
    return route.fulfill({ json: [] });
  });
  await page.route("**/api/v1/kru/calendar/tasks?*", (route) =>
    route.fulfill({
      json: [
        { id: "task-1", title: "ส่ง ปพ.5", task_category: "PP5_SUBMISSION", due_datetime: new Date(Date.now() + 2 * 86400000).toISOString(), is_completed: false },
      ],
    })
  );
  await page.route("**/api/v1/kru/timetable/substitutes/ledger*", (route) =>
    route.fulfill({ json: [{ teacher_id: "t1", teacher_name: "ครูสมชาย", approved_hours: 4 }] })
  );
  await page.route("**/api/v1/kru/calendar/events*", (route) =>
    route.fulfill({
      json: [
        { id: "ev-1", title: "ไหว้ครู", event_type: "CEREMONY", start_date: new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 10), end_date: "", affects_teaching: true },
      ],
    })
  );
  await page.route("**/api/v1/notifications/unread-count", (route) =>
    route.fulfill({ json: { count: 2 } })
  );
}

test.beforeEach(async ({ page }) => {
  await injectAuth(page);
  await mockApi(page);
});

test("home dashboard: 4 summary cards render with data", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("สวัสดี, หัวหน้าฝ่ายวิชาการ")).toBeVisible();
  await expect(page.getByRole("heading", { name: "ภาพรวมวันนี้", exact: true })).toBeVisible();

  // ตารางวันนี้: 3 slots
  await expect(page.getByText("3", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("คาบวันนี้")).toBeVisible();

  // งานด่วน: 1 task + due-soon warning
  await expect(page.getByText("งานค้าง")).toBeVisible();
  await expect(page.getByText(/รายการใกล้ครบกำหนด/)).toBeVisible();

  // สอนแทนสะสม
  await expect(page.getByText("ชั่วโมงสอนแทนสะสม (โรงเรียน)")).toBeVisible();
  await expect(page.getByText("4", { exact: true }).first()).toBeVisible();

  // กิจกรรมถัดไป
  await expect(page.getByText("กิจกรรมถัดไป")).toBeVisible();
  await expect(page.getByText("ไหว้ครู")).toBeVisible();
});

test("home dashboard: quick actions show for school_admin", async ({ page }) => {
  await page.goto("/");
  const quick = page.locator("section").filter({ hasText: "ทางลัด" });
  await expect(quick.getByText("Mission Control", { exact: true })).toBeVisible();
  await expect(quick.getByText("ตารางสอน", { exact: true })).toBeVisible();
  await expect(quick.getByText("GovDoc", { exact: true })).toBeVisible();
});

test("home dashboard: teacher role hides manage actions", async ({ page }) => {
  const teacherUser = { ...MOCK_USER, role: "teacher" };
  await injectAuth(page, "teacher");
  await mockApi(page, teacherUser);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "ภาพรวมวันนี้", exact: true })).toBeVisible();
  // Quick Actions (dashboard): teacher sees no manage-only cards (ตารางสอน/
  // GovDoc are school_admin actions). The unified sidebar DOES show them for
  // teacher — scope the assertion to the quick-actions section.
  const quickActions = page.locator("section").filter({ hasText: "ทางลัด" });
  await expect(quickActions.getByText("ตารางสอน", { exact: true })).toHaveCount(0);
  await expect(quickActions.getByText("GovDoc", { exact: true })).toHaveCount(0);
  await expect(page.getByText("ชั่วโมงสอนแทนสะสม (ฉัน)")).toBeVisible();
});

test("sidebar: Workspace Selector reachable from home", async ({ page }) => {
  await page.goto("/");
  // home-mode sidebar shows the Workspace Selector link
  const selector = page.getByRole("link", { name: /Workspace Selector/ }).first();
  await expect(selector).toBeVisible();
  await selector.click();
  await expect(page).toHaveURL(/\/legacy/);
  await expect(page.getByText(/ระบบเดิม \/ Legacy Workspaces/)).toBeVisible();
});

test("sidebar: unified — one sidebar regardless of activePlugin", async ({ page }) => {
  // activePlugin no longer switches the nav: the unified role-based sidebar
  // renders the same sections whether or not a plugin was selected before.
  await page.addInitScript(() => {
    localStorage.setItem("sro-app-ui", JSON.stringify({ state: { activePlugin: "kru" }, version: 0 }));
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "ภาพรวมวันนี้", exact: true })).toBeVisible();
  // หมวด ① + ② render for school_admin in the SAME sidebar
  await expect(page.getByRole("link", { name: /Workspace Selector/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /ตารางสอน/ }).first()).toBeVisible();
  // หมวด ③ items are in the unified sidebar too (no plugin-mode hiding)
  await expect(page.getByRole("button", { name: /วิเคราะห์ผลการเรียนรู้/ })).toBeVisible();
});
