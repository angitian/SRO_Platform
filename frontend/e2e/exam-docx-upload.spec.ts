import { test, expect, type Page } from "@playwright/test";

/**
 * DOCX Exam Upload + HITL Review E2E
 * ==================================
 *
 * Verifies the DOCX exam ingestion path end-to-end with mocked API:
 *   1. A .docx file (fixtures/exam.docx) is picked on the assessment tab.
 *   2. scan-assessment (wave-1) + scan-assessment-wave2 are intercepted to
 *      return deterministic payloads (as if the DOCX parser ran server-side).
 *   3. The HITL review editor (ExamItemReviewEditor) appears with per-question
 *      editable boxes after wave-2, and the save/finalize actions are wired.
 */

const MOCK_USER = {
  id: "TEACHER-001",
  email: "test@kru.th",
  username: "test_teacher",
  full_name: "ครูผู้ทดสอบ ระบบ",
  is_active: true,
  is_superuser: false,
};

const WAVE2_EXAM_ITEMS = [
  {
    id: "item-001",
    question_no: 1,
    question_body: "The snake is ______________ than the dog.",
    question_type_v2: "MULTIPLE_CHOICE",
    choices: ["a. more dangerous", "b. most dangerous", "c. dangerouser", "d. dangerousier"],
    bloom_level: "understand",
    difficulty_label: "easy",
  },
  {
    id: "item-002",
    question_no: 2,
    question_body: "Which sentence uses the adjective 'tall' correctly?",
    question_type_v2: "MULTIPLE_CHOICE",
    choices: ["a. grandfather is tallest", "b. most tall", "c. tallest than", "d. tall than"],
    bloom_level: "understand",
    difficulty_label: "medium",
  },
];

async function injectAuthAndKeyring(page: Page) {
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
    }));
    localStorage.setItem("sro_user_role", "teacher");
    localStorage.setItem("kru_versioned_keyrings", JSON.stringify({
      current_encryption_key: {
        id: "k1",
        algorithm: "AES-GCM",
        key: btoa("mock-key-32-bytes-long!!"),
        version: 1,
        created_at: "2024-01-01T00:00:00Z",
      },
      key_versions: [{ id: "k1", version: 1, created_at: "2024-01-01T00:00:00Z" }],
      latest_version: 1,
    }));
  });
}

test.describe("DOCX exam upload + HITL review", () => {
  test.beforeEach(async ({ page }) => {
    await injectAuthAndKeyring(page);
  });

  test("wave-1 scan → wave-2 → editable review boxes appear and save/finalize are wired", async ({ page }) => {
    let wave1Called = false;
    let wave2Called = false;

    // Intercept scan endpoints
    await page.route("**/kru/scan-assessment**", async (route) => {
      const url = route.request().url();
      if (url.includes("scan-assessment-wave2")) {
        wave2Called = true;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            exam_items: WAVE2_EXAM_ITEMS,
            total_items_extracted: 2,
            saved_to_db: 0,
            batch_id: "batch-001",
            obec_coverage: { covered: 1, partial: 0, missing: 0, total: 1 },
          }),
        });
        return;
      }
      wave1Called = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          subject_area: "foreign_language",
          grade_label: "ป.5",
          academic_year: "2567",
          semester: "2",
          exam_title: "Final P.5 English",
          total_items: 2,
          wave_used: 1,
          overall_confidence: 0.9,
          missing_fields: [],
          curriculum_alignment: {},
          is_exam_file: true,
          message: "ok",
          exam_items: [],
        }),
      });
    });

    // Intercept document upload (used by the save path when saved_to_db=0)
    await page.route("**/documents/upload", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ id: "doc-001" }),
      })
    );

    // ProfileGuard calls /teacher-profile/me on every KRU page — mock a
    // completed profile so the guard does not redirect to /profile.
    await page.route("**/teacher-profile/me", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ is_profile_completed: true, school_id: "S-001" }),
      })
    );
    await page.route("**/kru/assessment-items/bulk", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ saved: 2, total: 2, errors: [] }),
      })
    );
    await page.route("**/kru/assessment-items/batch-finalize-review", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ updated: 2, requested: 2 }),
      })
    );

    await page.goto("/plugins/kru/workspace?course=AC-001", { waitUntil: "domcontentloaded" });

    // Pick the .docx fixture on the exam upload panel
    const fileInput = page.locator('input[type="file"][accept*=".docx"]');
    await fileInput.first().setInputFiles("e2e/fixtures/exam.docx");

    // Wave-1 scan should have been called with the .docx file
    await expect.poll(() => wave1Called).toBe(true);

    // Trigger wave-2 by clicking the analyze button (if present) — otherwise
    // the panel auto-runs on file select; assert the editor appears either way.
    const wave2Btn = page.getByRole("button", { name: /wave ?2|วิเคราะห์|สกัด/i }).first();
    if (await wave2Btn.isVisible().catch(() => false)) {
      await wave2Btn.click();
    }

    await expect.poll(() => wave2Called, { timeout: 10000 }).toBe(true);

    // HITL review editor: batch-level box + per-question boxes
    await expect(page.getByText("ข้อมูลชุดข้อสอบ (แก้ไขได้)")).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("The snake is")).toBeVisible();
    await expect(page.getByText("Which sentence uses the adjective")).toBeVisible();

    // Save + finalize buttons are wired (click save; doc upload + bulk mocked)
    await page.getByRole("button", { name: "บันทึกการแก้ไข" }).click();
    await expect(page.getByText(/บันทึกการแก้ไขข้อสอบสำเร็จ/)).toBeVisible({ timeout: 10000 });

    // Finalize → batch finalize called
    await page.getByRole("button", { name: /ผ่านการตรวจสอบ/ }).click();
    await expect(page.getByText(/ผ่านการตรวจสอบแล้ว/)).toBeVisible({ timeout: 10000 });
  });
});
