import { test, expect, type Page } from "@playwright/test";

/**
 * Home Dashboard E2E (TodayCockpit — ux-ui-v2 §7)
 * ================================================
 * Verifies the new landing page renders 3 zones:
 * Zone 1 ตารางวันนี้ (timeline) · Zone 2 งานด่วน (3 urgency groups)
 * Zone 3 Pacing Radar (school_admin) / สอนแทน+สัปดาห์ (teacher)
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

const today = new Date().toISOString().slice(0, 10);

async function injectAuth(page: Page, role: string = "school_admin") {
  const user = { ...MOCK_USER, role };
  await page.addInitScript((u) => {
    localStorage.setItem("sro_user", JSON.stringify(u));
    localStorage.setItem("kru_teacher_profile", JSON.stringify({ school_id: "school-1" }));
    localStorage.setItem("auth-storage", JSON.stringify({ state: { user: u, isAuthenticated: true } }));
    localStorage.setItem("sro-app-auth", JSON.stringify({ state: { user: u, token: null, isAuthenticated: true } }));
    localStorage.setItem("sro-app-mode", "SCHOOL");
  }, user);
}

async function mockApi(page: Page, authUser: Record<string, unknown> = MOCK_USER) {
  // Safety net FIRST (Playwright matches routes LIFO — later registrations win):
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: {} }));
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: authUser }));
  await page.route("**/api/v1/teacher-profile/me", (route) =>
    route.fulfill({ json: { is_profile_completed: true, school_id: "school-1" } })
  );

  // Daily schedule (enriched contract): 3 slots — คณิตศาสตร์, อังกฤษ (สอนแทน), วิทย์ (ถูกงด)
  await page.route("**/api/v1/kru/calendar/daily?*", (route) => {
    const url = new URL(route.request().url());
    if (url.searchParams.get("date") === today) {
      return route.fulfill({
        json: [
          { id: "s1", date: today, period: 1, class_id: "c1", classroom_name: "ม.1/1", subject_id: "mathematics", room_id: "221", assigned_teacher_id: "t1", assigned_teacher_name: "ครูสมชาย", actual_teacher_id: null, actual_teacher_name: null, operational_status: "SCHEDULED", attendance_checked: false },
          { id: "s2", date: today, period: 2, class_id: "c2", classroom_name: "ม.1/2", subject_id: "foreign_language", room_id: null, assigned_teacher_id: "t2", assigned_teacher_name: "ครูสมศรี", actual_teacher_id: "t9", actual_teacher_name: "ครูน้องใหม่", operational_status: "SUBSTITUTED", attendance_checked: false },
          { id: "s3", date: today, period: 3, class_id: "c3", classroom_name: "ม.2/1", subject_id: "science", room_id: "SCI", assigned_teacher_id: "t3", assigned_teacher_name: "ครูวิทย์", actual_teacher_id: null, actual_teacher_name: null, operational_status: "SUPPRESSED_BY_EVENT", attendance_checked: false },
        ],
      });
    }
    return route.fulfill({ json: [] });
  });

  // Tasks: 1 overdue + 1 due today + 1 upcoming
  await page.route("**/api/v1/kru/calendar/tasks?*", (route) =>
    route.fulfill({
      json: [
        { id: "task-1", title: "ส่ง blueprint ข้อสอบ", task_category: "EXAM_PREP", due_datetime: new Date(Date.now() - 2 * 86400000).toISOString(), is_completed: false },
        { id: "task-2", title: "ส่ง ปพ.5", task_category: "PP5_SUBMISSION", due_datetime: new Date(Date.now() + 2 * 3600000).toISOString(), is_completed: false },
        { id: "task-3", title: "รายงานโครงการ", task_category: "PROJECT_REPORT", due_datetime: new Date(Date.now() + 3 * 86400000).toISOString(), is_completed: false },
      ],
    })
  );

  await page.route("**/api/v1/kru/calendar/events*", (route) =>
    route.fulfill({
      json: [
        { id: "ev-1", title: "ไหว้ครู", event_type: "ACTIVITY", start_date: today, end_date: today, start_period_num: 1, end_period_num: 3, affects_teaching: true, affected_grade_levels: null },
      ],
    })
  );

  await page.route("**/api/v1/kru/calendar/pacing?*", (route) =>
    route.fulfill({
      json: {
        academic_year: "2569",
        term: "1",
        risk_radar: [
          { tracker_id: "tr-1", class_id: "c3", subject_id: "science", scheduled: 20, lost: 6, taught: 12, made_up: 1, mandated: 40, pacing_status: "AT_RISK_HOURS" },
          { tracker_id: "tr-2", class_id: "c1", subject_id: "mathematics", scheduled: 22, lost: 2, taught: 22, made_up: 0, mandated: 40, pacing_status: "ON_TRACK" },
        ],
      },
    })
  );

  await page.route("**/api/v1/kru/classrooms*", (route) =>
    route.fulfill({ json: { items: [{ id: "c1", name: "ม.1/1", grade_level: 7, semester: "1", academic_year: "2569" }, { id: "c3", name: "ม.2/1", grade_level: 8, semester: "1", academic_year: "2569" }] } })
  );

  await page.route("**/api/v1/kru/timetable/substitutes/ledger*", (route) =>
    route.fulfill({ json: [{ teacher_id: "t1", teacher_name: "ครูสมชาย", approved_hours: 4 }] })
  );

  await page.route("**/api/v1/notifications/unread-count", (route) =>
    route.fulfill({ json: { count: 2 } })
  );
}

test.beforeEach(async ({ page }) => {
  await injectAuth(page);
  await mockApi(page);
});

test("cockpit: 3 zones render with real data (school_admin)", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("main").getByRole("heading", { name: "ภาพรวมวันนี้", exact: true })).toBeVisible();

  // Zone 1 — timeline: คณิตศาสตร์ ม.1/1 + สอนแทน amber + ถูกงด
  await expect(page.getByText("ตารางวันนี้", { exact: true })).toBeVisible();
  await expect(page.getByText("คณิตศาสตร์", { exact: true })).toBeVisible();
  await expect(page.getByText("ม.1/1", { exact: true })).toBeVisible();
  await expect(page.getByText("สอนแทน", { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/แทนโดย ครูน้องใหม่/)).toBeVisible();
  await expect(page.getByText(/ถูกงดเนื่องจาก: ไหว้ครู/)).toBeVisible();

  // Zone 2 — tasks: 3 groups
  await expect(page.getByText("งานด่วน", { exact: true })).toBeVisible();
  await expect(page.getByText("🚨 งานค้างส่ง")).toBeVisible();
  await expect(page.getByText("ส่ง blueprint ข้อสอบ")).toBeVisible();
  await expect(page.getByText("📌 ต้องส่งวันนี้")).toBeVisible();
  await expect(page.getByText("⏳ ล่วงหน้า 7 วัน")).toBeVisible();

  // Zone 3 — pacing radar (school_admin)
  await expect(page.getByText("Pacing Telemetry — ชั่วโมงสอน")).toBeVisible();
  await expect(page.getByText("วิกฤตชั่วโมง")).toBeVisible();
});

test("cockpit: teacher variant shows substitute hours + horizon strip", async ({ page }) => {
  const teacherUser = { ...MOCK_USER, role: "teacher" };
  await injectAuth(page, "teacher");
  await mockApi(page, teacherUser);
  await page.goto("/");

  await expect(page.getByRole("main").getByRole("heading", { name: "ภาพรวมวันนี้", exact: true })).toBeVisible();
  // Zone 3 — teacher view: สอนแทนสะสม + สัปดาห์ข้างหน้า
  await expect(page.getByText("สอนแทน & สัปดาห์ข้างหน้า")).toBeVisible();
  await expect(page.getByText(/สอนแทนสะสม 4 คาบ/)).toBeVisible();
  // กิจกรรมวันนี้เห็นทั้งใน timeline (ถูกงด) และแถบสัปดาห์
  await expect(page.getByText(/ถูกงดเนื่องจาก: ไหว้ครู/)).toBeVisible();
  await expect(page.getByText(/งด 1 คาบ/).first()).toBeVisible();
});

test("cockpit: complete task ticks and refreshes", async ({ page }) => {
  await page.goto("/");
  const completeBtn = page.getByRole("button", { name: /ทำเครื่องหมายเสร็จ: ส่ง ปพ.5/ });
  await expect(completeBtn).toBeVisible();
  await completeBtn.click();
  await expect(page.getByText("ส่ง ปพ.5")).toBeVisible();
});
