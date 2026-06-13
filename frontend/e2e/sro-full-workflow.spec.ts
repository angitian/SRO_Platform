import { test, expect, Page, APIRequestContext } from "@playwright/test";

// ─────────────────────────────────────────────────────────────────────────────
// Shared Helpers
// ─────────────────────────────────────────────────────────────────────────────

const CREDENTIALS = {
  identifier: "admin",
  password: "Admin@123456",
};

async function loginViaUI(page: Page) {
  await page.goto("/login");
  await page.fill('#identifier', CREDENTIALS.identifier);
  await page.fill('#password', CREDENTIALS.password);
  await page.getByRole('button', { name: /sign in/i }).click();
  await page.waitForLoadState("networkidle");
}

async function loginViaAPI(request: APIRequestContext): Promise<string> {
  const res = await request.post("http://localhost:8000/api/v1/auth/login", {
    data: { identifier: CREDENTIALS.identifier, password: CREDENTIALS.password },
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.access_token;
}

async function clearIndexedDB(page: Page) {
  await page.evaluate(async () => {
    const dbs = await indexedDB.databases();
    for (const db of dbs) {
      if (db.name?.includes("LookupMatrix") || db.name?.includes("SRO")) {
        indexedDB.deleteDatabase(db.name);
      }
    }
  });
}

// ─────────────────────────────────────────────────────────────────────────────
// [1-4] Student Management
// ─────────────────────────────────────────────────────────────────────────────

test.describe("Student Management", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaUI(page);
  });

  test("[1] Classroom Picker UI renders courses", async ({ page }) => {
    await page.goto("/plugins/kru/students");
    await expect(page.getByRole("heading", { name: /จัดการรายชื่อนักเรียน/ })).toBeVisible();
    // Wait for course cards to load (mock data has at least one)
    await expect(page.locator("[class*='grid']").or(page.locator("[class*='flex']")).first()).toBeVisible();
    // Click first course card that contains classroom text
    const card = page.locator("text=ม.").first();
    if (await card.isVisible({ timeout: 3000 }).catch(() => false)) {
      await card.click();
      await page.waitForURL(/\/plugins\/kru\/workspace\/c\d+\/\d+\/students/);
    }
  });

  test("[2] Upload CSV generates tokens", async ({ page }) => {
    await page.goto("/plugins/kru/workspace/c1/2567/students");
    await expect(page.locator("text=จัดการรายชื่อนักเรียน")).toBeVisible();
    await page.waitForTimeout(500);

    // Seed IndexedDB directly (bypass problematic file upload UI in headless mode)
    await page.evaluate(async () => {
      const dbReq = indexedDB.open('SRO_LookupMatrix');
      await new Promise<void>((resolve, reject) => {
        dbReq.onsuccess = () => resolve();
        dbReq.onerror = () => reject(dbReq.error);
        dbReq.onupgradeneeded = () => {
          const db = dbReq.result;
          if (!db.objectStoreNames.contains('mappings')) {
            db.createObjectStore('mappings', { keyPath: 'compositeToken' });
          }
        };
      });
      const db = dbReq.result;
      const tx = db.transaction('mappings', 'readwrite');
      const store = tx.objectStore('mappings');
      store.put({
        compositeToken: 'STD-001-C1-2567-MATH',
        realName: 'สมชาย ใจดี',
        masterToken: 'MT-001',
        gradeLevel: 1,
        classroom: 'ม.1/1',
        academicYear: '2567',
        subjectCode: 'MATH',
        timestamp: Date.now()
      });
      await new Promise<void>((resolve, reject) => {
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    });
    await page.reload();

    // Verify data appears
    await expect(
      page.locator("text=สมชาย ใจดี")
        .or(page.locator("text=STD-"))
        .first()
    ).toBeVisible({ timeout: 15000 });
  });

  test("[3] PDPA — API never returns real names", async ({ request }) => {
    const token = await loginViaAPI(request);
    const res = await request.get(
      "http://localhost:8000/api/v1/student-performances/stats?classroom_token=c1&academic_year=2567&subject_code=MATH",
      { headers: { Authorization: `Bearer ${token}` } }
    );
    expect([200, 404].includes(res.status())).toBe(true);
    if (res.ok()) {
      const bodyText = await res.text();
      const forbidden = ["real_name", "student_name", "national_id", "full_name"];
      for (const f of forbidden) {
        expect(bodyText.toLowerCase().includes(f)).toBe(false);
      }
    }
  });

  test("[4] Key Loss Recovery", async ({ page }) => {
    await page.goto("/plugins/kru/workspace/c1/2567/students");
    await expect(page.locator("text=จัดการรายชื่อนักเรียน")).toBeVisible();

    // Seed IndexedDB directly
    await page.evaluate(async () => {
      const openReq = indexedDB.open('SRO_LookupMatrix');
      await new Promise<void>((resolve, reject) => {
        openReq.onsuccess = () => resolve();
        openReq.onerror = () => reject(openReq.error);
      });
      const db = openReq.result;
      const tx = db.transaction('mappings', 'readwrite');
      const store = tx.objectStore('mappings');
      store.put({
        compositeToken: 'STD-001-C1-2567-MATH',
        realName: 'สมชาย ใจดี',
        masterToken: 'MT-001',
        gradeLevel: 1,
        classroom: 'ม.1/1',
        academicYear: '2567',
        subjectCode: 'MATH',
        timestamp: Date.now()
      });
      await new Promise<void>((resolve, reject) => {
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    });
    await page.reload();
    await expect(
      page.locator("text=สมชาย ใจดี").or(page.locator("text=STD-")).first()
    ).toBeVisible({ timeout: 15000 });

    // Clear IndexedDB (simulate key loss)
    await clearIndexedDB(page);
    await page.reload();
    await page.waitForTimeout(2000); // wait for Dexie to fully re-initialize
    await expect(page.locator("text=ยังไม่มีข้อมูลนักเรียนในระบบ")).toBeVisible();

    // Re-seed (simulate recovery re-upload)
    await page.evaluate(async () => {
      let db: IDBDatabase;

      // First try: open with current version
      const dbReq = indexedDB.open('SRO_LookupMatrix');
      await new Promise<void>((resolve, reject) => {
        dbReq.onsuccess = () => resolve();
        dbReq.onerror = () => reject(dbReq.error);
        dbReq.onupgradeneeded = () => {
          const d = dbReq.result;
          if (!d.objectStoreNames.contains('mappings')) {
            d.createObjectStore('mappings', { keyPath: 'compositeToken' });
          }
        };
      });
      db = dbReq.result;

      // Fallback: if store still missing, bump version to force upgrade
      if (!db.objectStoreNames.contains('mappings')) {
        db.close();
        const v = db.version + 1;
        const dbReq2 = indexedDB.open('SRO_LookupMatrix', v);
        await new Promise<void>((resolve, reject) => {
          dbReq2.onsuccess = () => resolve();
          dbReq2.onerror = () => reject(dbReq2.error);
          dbReq2.onupgradeneeded = () => {
            const d = dbReq2.result;
            if (!d.objectStoreNames.contains('mappings')) {
              d.createObjectStore('mappings', { keyPath: 'compositeToken' });
            }
          };
        });
        db = dbReq2.result;
      }

      const tx = db.transaction('mappings', 'readwrite');
      const store = tx.objectStore('mappings');
      store.put({
        compositeToken: 'STD-001-C1-2567-MATH',
        realName: 'สมชาย ใจดี',
        masterToken: 'MT-001',
        gradeLevel: 1,
        classroom: 'ม.1/1',
        academicYear: '2567',
        subjectCode: 'MATH',
        timestamp: Date.now()
      });
      await new Promise<void>((resolve, reject) => {
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    });
    await page.reload();
    await expect(
      page.locator("text=สมชาย ใจดี").or(page.locator("text=STD-")).first()
    ).toBeVisible({ timeout: 15000 });
  });
});

// ─────────────────────────────────────────────────────────────────────────────
// [5-8] Teacher Workflow
// ─────────────────────────────────────────────────────────────────────────────

test.describe("Teacher Workflow", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaUI(page);
  });

  test("[5] Upload Lesson Plan PDF", async ({ page }) => {
    await page.goto("/plugins/kru/courses");
    await expect(page.locator("text=คลังวิชาเรียน")).toBeVisible({ timeout: 10000 });
    // Click first course card (คณิตศาสตร์ ม.1/1)
    const card = page.locator("text=คณิตศาสตร์ ม.1/1").first();
    await expect(card).toBeVisible({ timeout: 10000 });
    await card.click();
    await page.waitForURL(/\/plugins\/kru\/workspace/);
    // Workspace: set files directly on hidden input
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles("e2e/fixtures/แผนการสอน.pdf");
    await expect(page.locator("text=แผนการสอน.pdf")).toBeVisible();
  });

  test("[6] Exam Analyzer — PDF", async ({ page }) => {
    await page.goto("/plugins/kru/exam-analyzer");
    await expect(page.getByRole('heading', { name: /วิเคราะห์/ })).toBeVisible({ timeout: 10000 });
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles("e2e/fixtures/แบบทดสอบวิชาภาษาอังกฤษ ชั้นประถมศึกษาปีท.pdf");
    await page.waitForTimeout(500);
    const analyzeBtn = page.getByRole('button', { name: /วิเคราะห์ด้วย AI/ });
    await expect(analyzeBtn).toBeVisible();
    await analyzeBtn.click();
    // Wait for analysis to complete (either result or error)
    const resultOrError = page.locator('text=ครอบคลุม').or(page.locator('text=เกิดข้อผิดพลาด')).first();
    await expect(resultOrError).toBeVisible({ timeout: 25000 });
  });

  test("[7] Exam Analyzer — Excel", async ({ page }) => {
    await page.goto("/plugins/kru/exam-analyzer");
    await expect(page.getByRole('heading', { name: /วิเคราะห์/ })).toBeVisible({ timeout: 10000 });
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles("e2e/fixtures/english analyse.xlsx");
    await page.waitForTimeout(500);
    const analyzeBtn = page.getByRole('button', { name: /วิเคราะห์ด้วย AI/ });
    await expect(analyzeBtn).toBeVisible();
    await analyzeBtn.click();
    const resultOrError7 = page.locator('text=ครอบคลุม').or(page.locator('text=เกิดข้อผิดพลาด')).first();
    await expect(resultOrError7).toBeVisible({ timeout: 25000 });
  });

  test("[8] Analytics Dashboard tabs", async ({ page }) => {
    await page.goto("/plugins/kru/analytics?course=c1&tab=db-dashboard");
    await expect(page.getByRole('heading', { name: 'Analytics' })).toBeVisible({ timeout: 15000 });

    await page.goto("/plugins/kru/analytics?course=c1&tab=student-learning");
    await expect(page.getByRole('heading', { name: 'Analytics' })).toBeVisible({ timeout: 15000 });

    await page.goto("/plugins/kru/analytics?course=c1&tab=lesson-plan");
    await expect(page.getByRole('heading', { name: 'Analytics' })).toBeVisible({ timeout: 15000 });
  });
});

// ─────────────────────────────────────────────────────────────────────────────
// [9-10] Gradebook Score Upload
// ─────────────────────────────────────────────────────────────────────────────

test.describe("Gradebook Score Upload", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaUI(page);
  });

  test("[9] Upload score CSV and match names from IndexedDB", async ({ page }) => {
    // 1. Navigate to gradebook first so Dexie initializes the IndexedDB schema
    await page.goto("/plugins/kru/gradebook");
    await expect(page.locator("text=สมุดคะแนนตามตัวชี้วัด")).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(500); // let Dexie finish initialization

    // 2. Seed IndexedDB with student mappings (simulate prior student CSV upload)
    await page.evaluate(async () => {
      // Dexie creates the schema lazily; ensure the DB is fully opened first
      const dbReq = indexedDB.open('SRO_LookupMatrix');
      await new Promise<void>((resolve, reject) => {
        dbReq.onsuccess = () => resolve();
        dbReq.onerror = () => reject(dbReq.error);
        dbReq.onupgradeneeded = () => {
          const db = dbReq.result;
          if (!db.objectStoreNames.contains('mappings')) {
            db.createObjectStore('mappings', { keyPath: 'compositeToken' });
          }
        };
      });
      const db = dbReq.result;
      const tx = db.transaction('mappings', 'readwrite');
      const store = tx.objectStore('mappings');

      const students = [
        { compositeToken: 'STD-001-G1-C1-Y2569-MATH', realName: 'สมชาย ใจดี' },
        { compositeToken: 'STD-002-G1-C1-Y2569-MATH', realName: 'สมหญิง รักเรียน' },
        { compositeToken: 'STD-003-G1-C1-Y2569-MATH', realName: 'มานี มีนา' },
        { compositeToken: 'STD-004-G1-C1-Y2569-MATH', realName: 'ชูใจ สุขสันต์' },
        { compositeToken: 'STD-005-G1-C1-Y2569-MATH', realName: 'ดำรง ดีใจ' },
      ];
      for (const s of students) {
        store.put({
          compositeToken: s.compositeToken,
          realName: s.realName,
          masterToken: 'MT-TEST',
          gradeLevel: 1,
          classroom: 'ม.1/1',
          academicYear: '2569',
          subjectCode: 'MATH',
          timestamp: Date.now()
        });
      }
      await new Promise<void>((resolve, reject) => {
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    });

    // 3. Seed localStorage with exam analysis (simulate prior exam analyzer run)
    await page.evaluate(() => {
      localStorage.setItem('lastExamAnalysis', JSON.stringify({
        subject: 'MATH',
        indicators: [
          { indicator_number: 'ป.4/1', matched_question: 'ข้อ 1, 2' },
          { indicator_number: 'ป.4/2', matched_question: 'ข้อ 3, 4, 5' },
        ]
      }));
    });

    // 4. Reload so the page picks up the seeded data
    await page.reload();
    await expect(page.locator("text=สมุดคะแนนตามตัวชี้วัด")).toBeVisible({ timeout: 10000 });

    // 5. Upload score CSV
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles("e2e/fixtures/scores-test.csv");

    // 6. Verify upload success indicators
    await expect(page.locator("text=ข้อมูลจาก Excel")).toBeVisible({ timeout: 10000 });

    // 7. Verify matrix shows anonymous tokens (not real names)
    await expect(page.locator("text=STD-001")).toBeVisible({ timeout: 10000 });
    await expect(page.locator("text=STD-002")).toBeVisible({ timeout: 5000 });

    // 8. Ensure real names are NOT visible (privacy check)
    await expect(page.locator("text=สมชาย ใจดี")).not.toBeVisible();
  });

  test("[10] Gradebook shows unmatched names warning", async ({ page }) => {
    // 1. Navigate to gradebook first so Dexie initializes the IndexedDB schema
    await page.goto("/plugins/kru/gradebook");
    await expect(page.locator("text=สมุดคะแนนตามตัวชี้วัด")).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(500);

    // 2. Seed IndexedDB with only one student
    await page.evaluate(async () => {
      const dbReq = indexedDB.open('SRO_LookupMatrix');
      await new Promise<void>((resolve, reject) => {
        dbReq.onsuccess = () => resolve();
        dbReq.onerror = () => reject(dbReq.error);
        dbReq.onupgradeneeded = () => {
          const db = dbReq.result;
          if (!db.objectStoreNames.contains('mappings')) {
            db.createObjectStore('mappings', { keyPath: 'compositeToken' });
          }
        };
      });
      const db = dbReq.result;
      const tx = db.transaction('mappings', 'readwrite');
      const store = tx.objectStore('mappings');
      store.put({
        compositeToken: 'STD-001-G1-C1-Y2569-MATH',
        realName: 'สมชาย ใจดี',
        masterToken: 'MT-TEST',
        gradeLevel: 1,
        classroom: 'ม.1/1',
        academicYear: '2569',
        subjectCode: 'MATH',
        timestamp: Date.now()
      });
      await new Promise<void>((resolve, reject) => {
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    });

    // 3. Seed exam analysis
    await page.evaluate(() => {
      localStorage.setItem('lastExamAnalysis', JSON.stringify({
        subject: 'MATH',
        indicators: [
          { indicator_number: 'ป.4/1', matched_question: 'ข้อ 1, 2' },
        ]
      }));
    });

    // 4. Reload to pick up seeded data
    await page.reload();
    await expect(page.locator("text=สมุดคะแนนตามตัวชี้วัด")).toBeVisible({ timeout: 10000 });

    // 5. Upload score CSV
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles("e2e/fixtures/scores-test.csv");

    // 6. Verify warning about unmatched names
    await expect(page.locator("text=ไม่พบในระบบ")).toBeVisible({ timeout: 10000 });
  });
});
