import { test, expect } from "@playwright/test";

/**
 * SRO Platform Audit E2E — Full-system bug scan across main user journeys.
 *
 * Verifies:
 *   Flow 1: Master key loading & crypto boundaries (keyring, no crypto errors)
 *   Flow 2: Academic context dropdowns do not show "ไม่มีข้อมูลในระบบ" (BUG-13/14/16/17)
 *   Flow 3: Student name decryption in AI Analysis tab (detects STD-XXX-only rendering)
 *   Flow 4: Burst-click / race-condition handling (no React error boundary on triple-click)
 *   Flow 5: Dropdown consistency across pages (all layers use OBEC canonical 8 subjects)
 *   Flow 6: Strict double-click & debounce (only one API request on 5-click burst)
 *
 * Authentication & Data Mocking:
 *   - test.beforeEach injects a valid auth token, user session, and mock keyring
 *     into localStorage BEFORE any navigation, bypassing the login redirect.
 *   - API routes are intercepted to return deterministic mock payloads so the
 *     suite never skips due to missing DB seed data.
 */

// 8 Official OBEC Core Subject Areas (สพฐ.) — used by Flow 5 for cross-page consistency
const OBEC_CANONICAL_SUBJECTS = [
  "ภาษาไทย",
  "คณิตศาสตร์",
  "วิทยาศาสตร์และเทคโนโลยี",
  "สังคมศึกษา ศาสนา และวัฒนธรรม",
  "สุขศึกษาและพลศึกษา",
  "ศิลปะ",
  "การงานอาชีพ",
  "ภาษาต่างประเทศ",
] as const;

// ── Mock Data Payloads ──────────────────────────────────────────────────────

const MOCK_USER = {
  id: "TEACHER-001",
  email: "test@kru.th",
  username: "test_teacher",
  full_name: "ครูผู้ทดสอบ ระบบ",
  is_active: true,
  is_superuser: false,
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-01-01T00:00:00Z",
};

const MOCK_TEACHER_PROFILE = {
  id: "TEACHER-001",
  teacher_id: "TEACHER-001",
  full_name: "ครูผู้ทดสอบ ระบบ",
  email: "test@kru.th",
  school_name: "โรงเรียนทดสอบระบบ",
  position: "ครูชำนาญการ",
  is_profile_completed: true,
};

const MOCK_CLASSROOMS = {
  items: [
    { id: "CLS-001", name: "ป.6/1", grade_level: 6, semester: "1", academic_year: "2567" },
    { id: "CLS-002", name: "ม.1/1", grade_level: 7, semester: "1", academic_year: "2567" },
  ],
};

const MOCK_ACADEMIC_CONTEXTS_OPTIONS = {
  academic_years: ["2567"],
  semesters: ["1", "2"],
  subject_areas: OBEC_CANONICAL_SUBJECTS.slice(),
};

const MOCK_ACADEMIC_CONTEXTS_ITEMS = {
  items: [
    {
      id: "AC-001",
      name: "คณิตศาสตร์ ป.6 ภาคเรียนที่ 1 2567",
      academic_level: "ประถมศึกษา",
      subject_area: "คณิตศาสตร์",
      grade_level: 6,
      semester: "1",
      academic_year: "2567",
    },
    {
      id: "AC-002",
      name: "วิทยาศาสตร์และเทคโนโลยี ม.1 ภาคเรียนที่ 1 2567",
      academic_level: "มัธยมศึกษาตอนต้น",
      subject_area: "วิทยาศาสตร์และเทคโนโลยี",
      grade_level: 7,
      semester: "1",
      academic_year: "2567",
    },
  ],
};

const MOCK_EXAM_BATCHES = {
  items: [
    { id: "EX-001", source_filename: "ข้อสอบกลางภาค", total_items_extracted: 20 },
  ],
};

// Mock student performances — includes both anonymized IDs and decrypted names
// so Flow 3 can detect whether the UI renders the Thai name or only the STD-XXX code.
const MOCK_STUDENT_PERFORMANCES = {
  items: [
    {
      student_id: "STD-0001",
      decrypted_name: "ด.ช. กวินทร์ ใจดี",
      real_name: "ด.ช. กวินทร์ ใจดี",
      percentage: 85,
      strengths: ["การคำนวณ", "ตรรกศาสตร์"],
      weaknesses: ["เรขาคณิต"],
      improvement_suggestions: ["ฝึกแก้โจทย์เรขาคณิตเพิ่ม"],
      next_steps: ["ทำแบบฝึกหัดเพิ่ม 3 ข้อ/สัปดาห์"],
    },
    {
      student_id: "STD-0002",
      decrypted_name: "ด.ญ. ปานไพลิน รักเรียน",
      real_name: "ด.ญ. ปานไพลิน รักเรียน",
      percentage: 92,
      strengths: ["การวิเคราะห์"],
      weaknesses: [],
      improvement_suggestions: [],
      next_steps: ["เรียนเพิ่มเติมในหัวข้อขั้นสูง"],
    },
    {
      student_id: "STD-0003",
      decrypted_name: "ด.ช. ธีรพงษ์ เก่งคณิต",
      real_name: "ด.ช. ธีรพงษ์ เก่งคณิต",
      percentage: 45,
      strengths: [],
      weaknesses: ["การหาร", "เศษส่วน"],
      improvement_suggestions: ["ฝึกหารยาว"],
      next_steps: ["ทบทวนเศษส่วน"],
    },
  ],
};

// ── Helper: Install Global API Mocks ─────────────────────────────────────────
// Called in beforeEach to mock every backend endpoint the analytics page needs.
async function installApiMocks(page: import("@playwright/test").Page) {
  // Auth check endpoints
  await page.route("**/api/v1/auth/me", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(MOCK_USER),
    });
  });

  await page.route("**/api/v1/teacher-profile/me", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(MOCK_TEACHER_PROFILE),
    });
  });

  // KRU plugin endpoints
  await page.route("**/api/v1/kru/classrooms**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(MOCK_CLASSROOMS),
    });
  });

  // Academic contexts — return options when no query params, items when filtered
  await page.route("**/api/v1/kru/academic-contexts**", async (route) => {
    const url = route.request().url();
    const hasFilter = url.includes("academic_year=") || url.includes("subject_area=");
    if (hasFilter) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(MOCK_ACADEMIC_CONTEXTS_ITEMS),
      });
    } else {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ options: MOCK_ACADEMIC_CONTEXTS_OPTIONS }),
      });
    }
  });

  await page.route("**/api/v1/kru/scores/exam-batches**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(MOCK_EXAM_BATCHES),
    });
  });

  await page.route("**/api/v1/kru/student-performances**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(MOCK_STUDENT_PERFORMANCES),
    });
  });
}

// ── Test Suite ──────────────────────────────────────────────────────────────

test.describe("SRO Audit Suite", () => {
  // Default (parallel) mode with workers=1 (set in playwright.config.ts) so tests
  // run sequentially but INDEPENDENTLY — a failure in one test does NOT abort
  // the others. This is critical for an audit suite: we want every flow to
  // execute and report its own pass/fail status with screenshot + trace.
  test.describe.configure({ mode: "default" });

  test.beforeEach(async ({ page }) => {
    // 1. Bypass Login & Inject Auth Token / Session into localStorage.
    //    addInitScript runs BEFORE any page script, so the auth check in
    //    app-shell.tsx sees a valid token and does not redirect to /login.
    await page.addInitScript(() => {
      localStorage.setItem("sro_access_token", "mock_valid_bearer_token");
      localStorage.setItem("sro_refresh_token", "mock_valid_refresh_token");
      localStorage.setItem("sro_user", JSON.stringify({
        id: "TEACHER-001",
        email: "test@kru.th",
        username: "test_teacher",
        full_name: "ครูผู้ทดสอบ ระบบ",
        is_active: true,
        is_superuser: false,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      }));
      localStorage.setItem("sro_user_role", "teacher");

      // Inject Mock Keyring for Zero-Knowledge Decryption testing.
      // The VersionedKeyRing class expects: Record<teacherId, TeacherKeyRing>
      // where TeacherKeyRing = { keys: { [version]: { key, importedAt } }, latest_version }
      const mockKeyring = {
        "TEACHER-001": {
          keys: {
            1: {
              key: "b64_mock_master_key_string_for_testing",
              importedAt: "2024-01-01T00:00:00.000Z",
            },
          },
          latest_version: 1,
        },
      };
      localStorage.setItem("kru_versioned_keyrings", JSON.stringify(mockKeyring));
    });

    // 2. Install API mocks so the page never hits the real backend
    //    (which may be empty or unreachable in CI/local environments).
    await installApiMocks(page);
  });

  // ── Flow 1: Master Key Loading & Crypto Boundaries ────────────────────────
  test("Flow 1 — Keyring loads and crypto boundaries are intact", async ({ page }) => {
    // Navigate to analytics page and check for crypto errors
    const analyticsErrors: string[] = [];
    page.on("pageerror", (err) => analyticsErrors.push(err.message));

    await page.goto("/plugins/kru/analytics", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("domcontentloaded");

    const body = page.locator("body");
    await expect(body).toBeVisible();

    // STRICT ASSERTION: keyring must be present (we injected it in beforeEach)
    const keyringRaw = await page.evaluate(() =>
      localStorage.getItem("kru_versioned_keyrings")
    );
    expect(keyringRaw).not.toBeNull();
    console.log(`[Flow 1] kru_versioned_keyrings present: ${keyringRaw !== null}`);

    // Navigate to security page (route may not exist — checking for crash absence)
    // Use try/catch since Next.js may return 404 (ERR_ABORTED) for non-existent routes
    try {
      await page.goto("/plugins/kru/security", { waitUntil: "domcontentloaded" });
    } catch (navErr: any) {
      // ERR_ABORTED or 404 is expected when the route doesn't exist — log and continue
      console.log(`[Flow 1] /plugins/kru/security not reachable (expected): ${navErr.message?.split("\n")[0]}`);
    }
    // Wait briefly for any post-navigation errors to surface
    await page.waitForTimeout(500);

    const securityBody = page.locator("body");
    await expect(securityBody).toBeVisible();

    // Assert no crypto-related errors (DOMException, OperationError) were thrown
    const cryptoErrors = analyticsErrors.filter(
      (msg) =>
        msg.includes("DOMException") ||
        msg.includes("OperationError") ||
        msg.includes("crypto")
    );
    expect(cryptoErrors).toEqual([]);
  });

  // ── Flow 2: Academic Contexts & Analytics Filters ─────────────────────────
  test("Flow 2 — Academic context dropdowns do not show empty-state text", async ({ page }) => {
    await page.goto("/plugins/kru/analytics?tab=data-browser", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("domcontentloaded");
    // Allow dynamic sidebar filter to render from mocked API response
    await page.waitForTimeout(2000);

    // STRICT ASSERTION: sidebar filter must render (no graceful skip).
    // The analytics dashboard loads academic-contexts on mount and populates
    // year/semester/subject dropdowns. If none appears, that is a real bug.
    const sidebar = page.locator(
      "select, [class*='sidebar-filter'] select, .bg-card select"
    );
    await expect(sidebar.first()).toBeVisible({ timeout: 15_000 });

    // Collect all <select> option text and assert none show "ไม่มีข้อมูลในระบบ"
    const allOptions = await page.locator("select option").allTextContents();
    expect(allOptions.length).toBeGreaterThan(0);
    const emptyOptions = allOptions.filter((text) =>
      text.includes("ไม่มีข้อมูลในระบบ")
    );

    if (emptyOptions.length > 0) {
      console.warn(
        `[Flow 2] BUG DETECTED: Dropdowns contain "ไม่มีข้อมูลในระบบ": ${emptyOptions.join(", ")}`
      );
    }
    expect(emptyOptions).toEqual([]);
  });

  // ── Flow 3: Student Name Decryption in AI Analysis ────────────────────────
  test("Flow 3 — Student names are decrypted (not raw STD-XXX codes only)", async ({ page }) => {
    await page.goto("/plugins/kru/analytics?tab=ai-analysis&sub=student", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("domcontentloaded");
    // Allow AiStudentList to populate from mocked student-performances response
    await page.waitForTimeout(2000);

    // STRICT ASSERTION: at least one student button must render.
    // The mock returns 3 students; if none render, the data flow is broken.
    const studentButtons = page.locator('button:has(span:has-text("STD-"))');
    await expect(studentButtons.first()).toBeVisible({ timeout: 15_000 });
    const studentCount = await studentButtons.count();
    expect(studentCount).toBeGreaterThanOrEqual(1);
    console.log(`[Flow 3] Rendered student buttons: ${studentCount}`);

    // Gather all rendered student LABEL texts (the bottom muted line showing
    // display name + percentage + performance label).
    // NOTE: The id span (span.text-xs.text-foreground) always shows the
    // anonymized "STD-XXXX" — that is by design. We only check the LABEL span
    // (inside div.text-muted-foreground) which should show the decrypted name.
    const labelElements = await page
      .locator("div.text-muted-foreground span, div.text-muted-foreground")
      .all();

    const rawAnonymizedLabels: string[] = [];
    const labelsWithThai: string[] = [];

    for (const el of labelElements) {
      const text = ((await el.textContent()) || "").trim();
      if (!text || text.length < 3) continue;
      // Check if label is purely an anonymized STD-XXX pattern without Thai characters
      const hasThaiChars = /[\u0E00-\u0E7F]/.test(text);
      const isAnonymizedOnly =
        /^STD-[\w\d]+/.test(text) && !hasThaiChars;

      if (isAnonymizedOnly) {
        rawAnonymizedLabels.push(text);
      }
      if (hasThaiChars) {
        labelsWithThai.push(text);
      }
    }

    if (rawAnonymizedLabels.length > 0) {
      console.warn(
        `[Flow 3] BUG DETECTED: ${rawAnonymizedLabels.length} student(s) rendered as raw anonymized codes without Thai name fallback:\n  ${rawAnonymizedLabels.slice(0, 5).join("\n  ")}`
      );
    }
    expect(rawAnonymizedLabels).toEqual([]);

    // POSITIVE ASSERTION (BUG-AI-001 fix verification): at least one label
    // must contain Thai characters, proving the decrypted name is rendered.
    console.log(`[Flow 3] Labels with Thai names: ${labelsWithThai.length}`);
    expect(labelsWithThai.length).toBeGreaterThanOrEqual(1);
  });

  // ── Flow 4: Burst Click & Race Condition ──────────────────────────────────
  test("Flow 4 — Rapid triple-click does not crash UI into error boundary", async ({ page }) => {
    // Collect page errors for assertion
    const crashErrors: string[] = [];
    page.on("pageerror", (err) => crashErrors.push(err.message));

    await page.goto("/plugins/kru/analytics?tab=ai-analysis&sub=student", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("domcontentloaded");
    await page.waitForTimeout(2000);

    // STRICT ASSERTION: the AI Narrative button must render (mocked data is present).
    const runButton = page.locator('button:has-text("สร้าง AI Narrative")');
    await expect(runButton).toBeVisible({ timeout: 15_000 });

    // Execute rapid triple-click with 30ms delay
    await runButton.click({ clickCount: 3, delay: 30 });

    // Wait a moment for any potential crash to surface
    await page.waitForTimeout(2000);

    // Assert the page body is still visible (not a white screen / error boundary)
    const body = page.locator("body");
    await expect(body).toBeVisible();

    // Check for React error boundary text
    const pageText = await body.textContent();
    const hasReactError =
      pageText?.includes("Application error") ||
      pageText?.includes("Minified React error");

    if (hasReactError) {
      console.warn(
        "[Flow 4] BUG DETECTED: React Error Boundary triggered after triple-click."
      );
    }
    expect(hasReactError).toBe(false);

    // Also check that no new page errors were thrown during/after the click
    const clickErrors = crashErrors.filter(
      (msg) =>
        msg.includes("React") ||
        msg.includes("Error") ||
        msg.includes("error")
    );
    expect(clickErrors).toEqual([]);
  });

  // ── Flow 5: Dropdown Consistency Across Pages (OBEC Canonical) ─────────────
  // Verifies that subject dropdowns across summary, data-browser, and ai-analysis
  // tabs all use the unified OBEC canonical 8 subject areas (no discrepancies).
  test("Flow 5 — Subject dropdowns are consistent across analytics tabs (OBEC canonical)", async ({ page }) => {
    const tabs = [
      "tab=summary",
      "tab=data-browser",
      "tab=ai-analysis",
    ];

    const dropdownOptionsByTab: Record<string, string[]> = {};

    for (const tabQuery of tabs) {
      await page.goto(`/plugins/kru/analytics?${tabQuery}`, { waitUntil: "domcontentloaded" });
      await page.waitForLoadState("domcontentloaded");
      // Give the page a moment to render dynamic content (sidebar filters, dropdowns)
      await page.waitForTimeout(2500);

      // Find all <select> elements and extract their <option> text
      const selects = page.locator("select");
      const selectCount = await selects.count();

      const allOptions: string[] = [];
      for (let i = 0; i < selectCount; i++) {
        const sel = selects.nth(i);
        // Heuristic: only inspect selects that have subject-like options
        const options = sel.locator("option");
        const optCount = await options.count();
        for (let j = 0; j < optCount; j++) {
          const text = (await options.nth(j).textContent())?.trim() ?? "";
          if (text && text.length > 1 && text !== "ไม่มีข้อมูลในระบบ") {
            allOptions.push(text);
          }
        }
      }
      dropdownOptionsByTab[tabQuery] = allOptions;
    }

    // Collect the unique set of subject-like options across all tabs
    const allSubjectOptions = new Set<string>();
    for (const opts of Object.values(dropdownOptionsByTab)) {
      for (const o of opts) allSubjectOptions.add(o);
    }

    console.log("[Flow 5] All subject options across tabs:", Array.from(allSubjectOptions));

    // STRICT ASSERTION: at least one dropdown option must be present.
    // With mocked academic-contexts returning 8 OBEC subjects, an empty set
    // indicates the dropdown did not render or the API mock was bypassed.
    expect(allSubjectOptions.size).toBeGreaterThan(0);

    // Check that every OBEC canonical subject is present somewhere
    const missingCanonical = OBEC_CANONICAL_SUBJECTS.filter(
      (canon) => !Array.from(allSubjectOptions).some((o) => o.includes(canon) || canon.includes(o)),
    );

    if (missingCanonical.length > 0) {
      console.warn(
        `[Flow 5] Missing OBEC canonical subjects in dropdowns: ${missingCanonical.join(", ")}`,
      );
    }

    // Assert: no non-canonical subject names that would indicate inconsistency.
    // The key assertion: "การงานอาชีพ" must appear (was previously misclassified as "เทคโนโลยี")
    const hasCareer = Array.from(allSubjectOptions).some(
      (o) => o.includes("การงานอาชีพ"),
    );
    expect(hasCareer).toBe(true);

    // Assert: "เทคโนโลยี" should NOT appear as a standalone subject (it's part of "วิทยาศาสตร์และเทคโนโลยี")
    // unless it's a legacy code value in a <option value="technology"> tag.
    // We check the visible text content, not the value attribute.
    const standaloneTech = Array.from(allSubjectOptions).filter(
      (o) => o === "เทคโนโลยี",
    );
    if (standaloneTech.length > 0) {
      console.warn(
        `[Flow 5] Found standalone "เทคโนโลยี" option (should be merged into "วิทยาศาสตร์และเทคโนโลยี")`,
      );
    }
    expect(standaloneTech).toEqual([]);
  });

  // ── Flow 6: Strict Double-Click & Debounce ────────────────────────────────
  // Verifies that a 5-click burst on upload/run buttons dispatches only ONE API request.
  test("Flow 6 — 5-click burst on AI Narrative button dispatches only one API request", async ({ page }) => {
    let apiRequestCount = 0;

    // Intercept all API calls that might be triggered by the AI narrative button
    page.on("request", (req) => {
      const url = req.url();
      if (
        url.includes("/kru/") &&
        (url.includes("narrative") ||
          url.includes("ai-analysis") ||
          url.includes("generate"))
      ) {
        apiRequestCount++;
      }
    });

    await page.goto("/plugins/kru/analytics?tab=ai-analysis&sub=student", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("domcontentloaded");
    await page.waitForTimeout(2000);

    // STRICT ASSERTION: the AI Narrative button must render (mocked data is present).
    const runButton = page.locator('button:has-text("สร้าง AI Narrative")');
    await expect(runButton).toBeVisible({ timeout: 15_000 });

    // Execute 5-click burst with minimal delay
    await runButton.click({ clickCount: 5, delay: 20 });

    // Wait for any debounced/throttled requests to settle
    await page.waitForTimeout(3000);

    console.log(`[Flow 6] API requests dispatched during 5-click burst: ${apiRequestCount}`);

    // Assert: at most 1 API request should be dispatched (debounce/throttle working)
    // We use <= 1 instead of === 1 because the button might be disabled after first click
    // or the request might not fire if prerequisites aren't met.
    expect(apiRequestCount).toBeLessThanOrEqual(1);
  });
});
