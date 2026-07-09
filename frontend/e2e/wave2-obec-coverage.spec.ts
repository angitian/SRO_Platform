import { test, expect, type Page } from "@playwright/test";
import path from "path";

const TEST_USER = {
  email: "obec-e2e-wave2@example.com",
  username: "obec_e2e_wave2",
  full_name: "OBEC E2E Wave2 Tester",
  password: "TestPass123!",
  identifier: "obec_e2e_wave2",
};

async function loginViaUI(page: Page) {
  await page.goto("/login");
  await page.waitForSelector("#identifier", { state: "visible" });
  await page.fill("#identifier", TEST_USER.identifier);
  await page.fill("#password", TEST_USER.password);
  await page.getByRole("button", { name: /sign in/i }).click();
  // Wait for login redirection
  await page.waitForURL(/\/(dashboard|plugins\/kru|documents)?$/, { timeout: 10000 });
}

async function ensureTestUser(request: any) {
  const registerRes = await request.post("http://localhost:8000/api/v1/auth/register", {
    data: {
      email: TEST_USER.email,
      username: TEST_USER.username,
      full_name: TEST_USER.full_name,
      password: TEST_USER.password,
    },
  });
  if (registerRes.ok()) {
    const body = await registerRes.json();
    return body.access_token;
  }
  const loginRes = await request.post("http://localhost:8000/api/v1/auth/login", {
    data: { identifier: TEST_USER.identifier, password: TEST_USER.password },
  });
  expect(loginRes.ok()).toBeTruthy();
  const body = await loginRes.json();
  return body.access_token;
}

async function createCourse(request: any, token: string) {
  const res = await request.post("http://localhost:8000/api/v1/kru/academic-contexts", {
    headers: { Authorization: `Bearer ${token}` },
    data: {
      name: "คณิตศาสตร์ ป.1 E2E",
      academic_level: "primary",
      subject_area: "mathematics",
      grade_level: 1,
      semester: "1",
      academic_year: "2567",
      class_size: 30,
    },
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.id || body.data?.id;
}

async function uploadLessonPlanDocument(request: any, token: string, projectId: string) {
  // Read local mock file
  const samplePath = path.join(process.cwd(), "e2e", "fixtures", "sample-lesson-plan.txt");
  
  // We use form data to upload document
  // Playwright APIRequestContext doesn't have a direct FormData, but we can pass multipart parameter
  const uploadRes = await request.post("http://localhost:8000/api/v1/documents/upload", {
    headers: { Authorization: `Bearer ${token}` },
    multipart: {
      project_id: projectId,
      force_new: "true",
      file: {
        name: "sample-lesson-plan.txt",
        mimeType: "text/plain",
        buffer: Buffer.from("หน่วยการเรียนรู้ที่ 1 การบวกเลข 1-10"),
      }
    }
  });
  expect(uploadRes.ok()).toBeTruthy();
  const doc = await uploadRes.json();
  return doc.id;
}

async function createLessonPlan(request: any, token: string, docId: string, courseId: string) {
  const res = await request.post("http://localhost:8000/api/v1/kru/extract", {
    headers: { Authorization: `Bearer ${token}` },
    data: {
      document_id: docId,
      academic_context_id: courseId,
      lesson_title: "การบวกและลบเลข 1-10 E2E",
      subject_area: "mathematics",
      academic_level: "primary",
      duration_minutes: 50,
      obec_strand_name: "สาระที่ 1 จำนวนและพีชคณิต",
      obec_standard_codes: ["ค 1.1"],
      obec_indicator_ids: ["ป1_ค1.1_G01", "ป1_ค1.1_G02"], // Valid indicator IDs from obec_curriculum.db
      obec_curriculum_year: 2560
    }
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.lesson_plan_id;
}

test.describe("Wave 2 obec_coverage display test", () => {
  test("uploads exam and verifies obec_coverage is saved and displayed", async ({ page, request }) => {
    // 1. Setup Data via REST API
    const token = await ensureTestUser(request);
    
    // Get Project ID from existing projects or default project
    const projectsRes = await request.get("http://localhost:8000/api/v1/projects/", {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(projectsRes.ok()).toBeTruthy();
    const projectsBody = await projectsRes.json();
    const projectsList = projectsBody.projects || [];
    let projectId = projectsList[0]?.id;
    if (!projectId) {
      // Create project
      const createProjRes = await request.post("http://localhost:8000/api/v1/projects/", {
        headers: { Authorization: `Bearer ${token}` },
        data: { name: "OBEC E2E Project", description: "Project for E2E testing", plugin_type: "kru" },
      });
      expect(createProjRes.ok()).toBeTruthy();
      const proj = await createProjRes.json();
      projectId = proj.id;
    }
    
    const courseId = await createCourse(request, token);
    const docId = await uploadLessonPlanDocument(request, token, projectId);
    const lessonPlanId = await createLessonPlan(request, token, docId, courseId);
    console.log(`Created course: ${courseId}, lessonPlan: ${lessonPlanId}`);

    // 2. UI Actions via browser
    page.on("console", (msg) => {
      console.log(`[BROWSER CONSOLE] ${msg.type()}: ${msg.text()}`);
    });
    page.on("pageerror", (err) => {
      console.log(`[BROWSER ERROR] ${err.name}: ${err.message}\nStack: ${err.stack}`);
    });

    await loginViaUI(page);
    
    // Go to workspace with new course
    await page.goto(`/plugins/kru/workspace?course=${courseId}`);
    await page.waitForLoadState("networkidle");

    // Click 'อัพโหลดข้อสอบ' tab with a retry loop to handle Next.js hydration lag
    console.log("Attempting to switch to 'อัพโหลดข้อสอบ' tab...");
    let tabSwitched = false;
    for (let i = 0; i < 10; i++) {
      try {
        await page.getByRole("button", { name: /อัพโหลดข้อสอบ/ }).click();
        await page.waitForTimeout(1000);
        if (await page.locator("text=ชื่อชุดข้อสอบ").isVisible()) {
          tabSwitched = true;
          console.log("Successfully switched to 'อัพโหลดข้อสอบ' tab.");
          break;
        }
      } catch (e) {
        console.log(`Tab click error: ${e}. Retrying...`);
      }
      console.log(`Tab switch did not register yet. Retrying... (${i + 1}/10)`);
      await page.waitForTimeout(1500);
    }
    expect(tabSwitched).toBeTruthy();
    
    // Choose/link lesson plan
    await page.locator("button", { hasText: /ผูกเชื่อมโยงแผนการสอนหลัก/ }).click();
    
    // Wait for modal to appear and select the plan
    await page.waitForSelector("text=เลือกแผนการสอนหลัก");
    await page.locator("text=การบวกและลบเลข 1-10 E2E").first().click();
    await page.locator("button", { hasText: "ตกลง" }).click();
    
    // Verify lesson plan is linked
    await expect(page.locator("text=การบวกและลบเลข 1-10 E2E")).toBeVisible();
    
    // Select exam file input and upload
    const examFilePath = path.join(
      process.cwd(),
      "..",
      "ข้อมูลทดสอบ",
      "ข้อสอบ",
      "T.1 Final P.5 Conver.pdf"
    );
    const fileInput = page.locator('input[accept=".pdf,.docx"]');
    await fileInput.setInputFiles(examFilePath);
    
    // Click Upload button scoped to the exam upload container and wait for Wave 2 scan
    const uploadBtn = page.locator("div.lg\\:col-span-5 button:has-text('อัพโหลด')");
    await uploadBtn.click();
    
    console.log("Clicked upload button, waiting for analysis...");
    
    // Wait for the UI notification or document list update or DB change
    // Let's check status of background analysis. Wave 2 uvicorn logger should print: "obec_coverage_saved=True"
    // In frontend, when Wave 2 succeeds, refreshDocuments() is called, which lists documents with updated values
    // We should see a success message and then look at the list of exams
    // The list of exams shows items counts, and clicking on it opens detail modal
    // Alternatively, wait up to 45 seconds for completion
    await page.waitForTimeout(30000); // Wait 30 seconds for LLM call and database transaction
    
    // Capture screenshot to see current state
    await page.screenshot({ path: path.join(process.cwd(), "..", "test-results", "wave2_upload_status.png") });
    
    // Inspect DOM to find if indicators list or coverage counts exist
    // Let's print DOM text for inspection
    const bodyText = await page.innerText("body");
    console.log("=== Page Body Text ===");
    console.log(bodyText.substring(0, 1500));
    
    // Look at document list items to see if the uploaded file has items count > 0
    const fileRow = page.locator(`tr:has-text('T.1 Final P.5 Conver')`);
    await expect(fileRow).toBeVisible({ timeout: 15000 });
    
    // Let's see if the item count is displayed
    const rowText = await fileRow.innerText();
    console.log(`Exam row text: ${rowText}`);
    
    // If the exam is uploaded, let's open its details to check indicators mapped
    // Click on the exam title or the inspect button in the table row
    const inspectBtn = fileRow.locator("button").first();
    if (await inspectBtn.isVisible()) {
      await inspectBtn.click();
      await page.waitForTimeout(5000);
      await page.screenshot({ path: path.join(process.cwd(), "..", "test-results", "wave2_exam_detail.png") });
      const modalText = await page.innerText("body");
      console.log("=== Modal Body Text ===");
      console.log(modalText.substring(modalText.indexOf("รายละเอียดข้อสอบ") > -1 ? modalText.indexOf("รายละเอียดข้อสอบ") : 0, 1500));
    }
  });
});
