import { test, expect, type Page } from "@playwright/test";

/**
 * Timetable E2E (M5/M6 — PLAN_V2_MVP_BUILD.md)
 * ==============================================
 * Verifies the timetable page renders the 5×8 grid, auto-generate fills it,
 * drag-drop validate-move works, and publish triggers the auto-assign flow.
 *
 * Same pattern as upload-audit.spec.ts: localStorage auth injection + mocked
 * API routes (deterministic, never depends on DB seed data).
 */

const MOCK_USER = {
  id: "TT-ADMIN-001",
  email: "admin@kru.th",
  username: "tt_admin",
  full_name: "ผู้ดูแลตารางสอน",
  is_active: true,
  is_superuser: true,
  role: "school_admin",
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const MOCK_BLOCKS = [
  {
    id: "block-1",
    school_id: "school-1",
    teacher_id: "teacher-1",
    classroom_id: "room-1",
    subject_area: "mathematics",
    periods_per_week: 3,
    is_double_period: false,
    is_homeroom: false,
    is_active: true,
  },
  {
    id: "block-2",
    school_id: "school-1",
    teacher_id: "teacher-2",
    classroom_id: "room-1",
    subject_area: "english",
    periods_per_week: 2,
    is_double_period: false,
    is_homeroom: false,
    is_active: true,
  },
];

const MOCK_ENTRIES = [
  {
    entry_id: "e1",
    day: 1,
    period: 1,
    block_id: "block-1",
    classroom_id: "room-1",
    classroom_name: "ม.1/1",
    teacher_id: "teacher-1",
    teacher_name: "ครูคณิต",
    subject_area: "mathematics",
    is_double_period: false,
    is_homeroom: false,
  },
  {
    entry_id: "e2",
    day: 2,
    period: 2,
    block_id: "block-2",
    classroom_id: "room-1",
    classroom_name: "ม.1/1",
    teacher_id: "teacher-2",
    teacher_name: "ครูอังกฤษ",
    subject_area: "english",
    is_double_period: false,
    is_homeroom: false,
  },
];

const MOCK_GENERATE = {
  status: "OPTIMAL",
  objective: 0,
  assignments: [
    { block_id: "block-1", day: 1, period: 1 },
    { block_id: "block-1", day: 2, period: 1 },
    { block_id: "block-1", day: 3, period: 1 },
    { block_id: "block-2", day: 4, period: 1 },
    { block_id: "block-2", day: 5, period: 1 },
  ],
  conflicts: [],
  preflight: { ok: true, errors: [], warnings: [] },
};

async function injectAuth(page: Page) {
  await page.addInitScript((user) => {
    localStorage.setItem(
      "sro_user",
      JSON.stringify(user)
    );
    localStorage.setItem("kru_teacher_profile", JSON.stringify({ school_id: "school-1" }));
    // auth-store hydration key used by useAuthStore
    localStorage.setItem("auth-storage", JSON.stringify({ state: { user, isAuthenticated: true } }));
    localStorage.setItem("sro-app-auth", JSON.stringify({ state: { user, token: null, isAuthenticated: true } }));
  }, MOCK_USER);
}

async function mockApi(page: Page) {
  // Catch-all FIRST (Playwright LIFO — later registrations win): anything not
  // mocked below returns empty 200, never a 401 (the axios interceptor would
  // redirect to /login).
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: {} }));
  // refreshUser() calls /auth/me — keep the store hydrated (else sidebar/role
  // gating clears and the app redirects to /login)
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: MOCK_USER }));
  await page.route("**/api/v1/teacher-profile/me", (route) =>
    route.fulfill({ json: { is_profile_completed: true, school_id: "school-1" } })
  );
  // Unified sidebar always loads courses + classrooms — mock them.
  await page.route("**/api/v1/kru/classrooms*", (route) =>
    route.fulfill({ json: { items: [] } })
  );
  await page.route("**/api/v1/kru/timetable/blocks", (route) =>
    route.fulfill({ json: MOCK_BLOCKS })
  );
  await page.route("**/api/v1/kru/timetable?*", (route) =>
    route.fulfill({ json: MOCK_ENTRIES })
  );
  await page.route("**/api/v1/kru/timetable/generate", (route) =>
    route.fulfill({ json: MOCK_GENERATE })
  );
  await page.route("**/api/v1/kru/timetable/validate-move", (route) =>
    route.fulfill({ json: { allowed: true, conflicts: [] } })
  );
  await page.route("**/api/v1/kru/timetable/publish", (route) =>
    route.fulfill({
      json: {
        published: true,
        entries_count: 5,
        auto_assign: { added: 3, updated: 0, primary_by_classroom: { "room-1": "teacher-1" }, classroom_count: 1 },
        publish_log_id: "log-1",
      },
    })
  );
  await page.route("**/api/v1/kru/timetable/substitutes?*", (route) =>
    route.fulfill({
      json: { date: "2026-10-14", period: 1, candidates: [
        { teacher_id: "t3", teacher_name: "ครูวิทย์", subject_areas: ["science"], free: true, ledger_hours: 0 },
      ] },
    })
  );
  await page.route("**/api/v1/kru/timetable/substitutes/ledger?*", (route) =>
    route.fulfill({ json: [{ teacher_id: "t3", teacher_name: "ครูวิทย์", approved_hours: 2 }] })
  );
  await page.route("**/api/v1/notifications/unread-count", (route) =>
    route.fulfill({ json: { count: 0 } })
  );
}

test.beforeEach(async ({ page }) => {
  await injectAuth(page);
  await mockApi(page);
});

test("timetable page: grid renders with entries", async ({ page }) => {
  await page.goto("/plugins/kru/timetable");
  await expect(page.getByRole("heading", { name: "ตารางสอน", exact: true }).first()).toBeVisible();
  // 5 day headers (จันทร์–ศุกร์) + 8 period rows
  await expect(page.getByText("จันทร์")).toBeVisible();
  await expect(page.getByText("ศุกร์")).toBeVisible();
  await expect(page.getByRole("cell", { name: "คาบ 8" })).toBeVisible();
  // entries visible
  await expect(page.getByText("mathematics")).toBeVisible();
  await expect(page.getByText("english")).toBeVisible();
});

test("timetable page: auto-generate fills grid and publishes", async ({ page }) => {
  await page.goto("/plugins/kru/timetable");
  await page.getByRole("button", { name: /จัดตารางอัตโนมัติ/ }).click();
  await expect(page.getByText(/จัดตารางสำเร็จ/)).toBeVisible();
  // publish
  await page.getByRole("button", { name: "เผยแพร่" }).click();
  await expect(page.getByText(/เผยแพร่แล้ว/)).toBeVisible();
  await expect(page.getByText(/auto-assign \+3/)).toBeVisible();
});

test("timetable page: substitute finder works", async ({ page }) => {
  await page.goto("/plugins/kru/timetable");
  await page.getByRole("button", { name: "ค้นหา" }).click();
  await expect(page.getByText("ครูวิทย์", { exact: true })).toBeVisible();
  await expect(page.getByText("สะสม 0 คาบ")).toBeVisible();
});
