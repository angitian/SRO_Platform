# 🛠️ แผนการแก้ไข Bug จาก Project Audit Report

**วันที่สร้าง:** 25 เมษายน 2026
**ขอบเขต:** แก้ไข 30 จุดที่พบใน `PROJECT_AUDIT_REPORT.md`
**ระยะเวลาประมาณ:** 3-5 วันทำการ (1 dev)

---

## 📅 ภาพรวม Roadmap

| Sprint | ระยะเวลา | เป้าหมาย | จำนวน Bug |
|--------|----------|---------|----------|
| **Sprint 1** | 0.5 วัน | Critical fixes - ให้ build/test รันได้ | 6 |
| **Sprint 2** | 1 วัน | Logic bugs - ความถูกต้องของระบบ | 5 |
| **Sprint 3** | 1 วัน | Security & Quality | 6 |
| **Sprint 4** | 1.5 วัน | Improvements (types, tests, monitoring) | 13 |

---

## 🔴 Sprint 1: Critical Fixes (Priority 1)

> **เป้าหมาย:** ให้โปรเจค build, test, และ deploy ได้

### Task 1.1: แก้ `jest.config.js` moduleNameMapper
**ไฟล์:** `frontend/jest.config.js`
**เวลา:** 5 นาที

**ขั้นตอน:**
1. เปิด `frontend/jest.config.js`
2. แก้ลำดับ moduleNameMapper - ย้าย `^@/(.*)$` ไปท้ายสุด และเปลี่ยน path เป็น `<rootDir>/$1`
```javascript
moduleNameMapper: {
  "^@/components/(.*)$": "<rootDir>/components/$1",
  "^@/lib/(.*)$": "<rootDir>/lib/$1",
  "^@/app/(.*)$": "<rootDir>/app/$1",
  "^@/(.*)$": "<rootDir>/$1",
}
```

**Verification:**
```bash
cd frontend && npm test
```
✅ Tests ต้อง resolve imports ได้

---

### Task 1.2: แก้ Syntax Error ใน E2E Test
**ไฟล์:** `frontend/e2e/dashboard.spec.ts:38`
**เวลา:** 2 นาที

**ขั้นตอน:**
1. แก้ `'input[type="file"]", "test.pdf"` → `'input[type="file"]', "test.pdf"`
2. สร้างไฟล์ fixture: `frontend/e2e/fixtures/test.pdf` (PDF เปล่า)
3. แก้ path ใน test เป็น `"./fixtures/test.pdf"`

**Verification:**
```bash
cd frontend && npx playwright test --list
```
✅ ต้อง list test ได้ไม่มี parse error

---

### Task 1.3: แก้ Duplicate Webpack Key ใน next.config.ts
**ไฟล์:** `frontend/next.config.ts`
**เวลา:** 5 นาที

**ขั้นตอน:**
1. ลบ spread `...(process.env.ANALYZE === "true" && { webpack: ... })`
2. รวม bundle analyzer logic เข้าใน webpack function หลัก
```typescript
webpack: (config) => {
  config.resolve.fallback = { ...config.resolve.fallback, fs: false };
  if (process.env.ANALYZE === "true") {
    const { BundleAnalyzerPlugin } = require("webpack-bundle-analyzer");
    config.plugins.push(new BundleAnalyzerPlugin({
      analyzerMode: "server",
      analyzerPort: 8888,
      openAnalyzer: true,
    }));
  }
  return config;
},
```
3. เพิ่ม `output: "standalone"` ใน config (สำหรับ Task 1.4)

**Verification:**
```bash
cd frontend && npm run build
ANALYZE=true npm run analyze
```

---

### Task 1.4: เพิ่ม `output: "standalone"` ให้ Dockerfile ใช้งานได้
**ไฟล์:** `frontend/next.config.ts`
**เวลา:** 1 นาที (ทำพร้อม Task 1.3)

**ขั้นตอน:** เพิ่มบรรทัด `output: "standalone",` ใน nextConfig

**Verification:**
```bash
cd frontend && npm run build
ls -la .next/standalone   # ต้องมีโฟลเดอร์
docker build -t sro-frontend ./frontend
```

---

### Task 1.5: แก้ docker-compose / nginx.conf Service Mismatch
**ไฟล์:** `docker-compose.yml`, `frontend/nginx.conf`
**เวลา:** 15 นาที

**ขั้นตอน (เลือก 1):**

**Option A:** ถ้ามี backend service อยู่แล้ว
- เพิ่ม backend service ใน `docker-compose.yml`:
```yaml
backend:
  build: ./backend
  container_name: sro-backend
  ports:
    - "8000:8000"
  environment:
    DATABASE_URL: postgresql://postgres:YOUR_PASSWORD_HERE@postgresql:5432/sro_app
  depends_on:
    postgresql:
      condition: service_healthy
  networks:
    - sro-network
```
- แก้ `nginx.conf` upstream: `server backend:8000;`

**Option B:** ถ้ายังไม่มี backend
- ลบ block `upstream postgresql_api` และ `location /api/` ออกจาก nginx.conf ชั่วคราว
- หรือ comment ออก พร้อม TODO

**Verification:**
```bash
docker-compose config    # validate yaml
docker-compose up -d
curl http://localhost/health
```

---

### Task 1.6: แก้ auth-store.test.ts
**ไฟล์:** `frontend/__tests__/store/auth-store.test.ts`
**เวลา:** 5 นาที

**ขั้นตอน:**
1. แก้ test ที่ใช้ `result.current.setState(...)` เป็น `useAuthStore.setState(...)`
2. แก้ชื่อ test description ให้ตรงกับเนื้อหา (`"should set error state"` แทน `"should set sidebar..."`)

```typescript
it("should set error state", () => {
  const { result } = renderHook(() => useAuthStore());
  act(() => {
    useAuthStore.setState({ error: "test error" });
  });
  expect(result.current.error).toBe("test error");
});
```

**Verification:**
```bash
npm test -- auth-store
```

---

## 🟠 Sprint 2: Logic Bugs (Priority 2)

### Task 2.1: แก้ Operator Precedence ใน Retry Logic
**ไฟล์:** `frontend/lib/api.ts:66`
**เวลา:** 2 นาที

**ขั้นตอน:** เพิ่มวงเล็บล้อม OR
```typescript
if (retries > 0 && (error.code === "ECONNABORTED" || error.code === "ECONNREFUSED")) {
```

**Test:**
- เขียน unit test mock axios error เพื่อยืนยันว่า retries=0 จะไม่ retry

---

### Task 2.2: แก้ cachedGet Dedup คืนค่าไม่สอดคล้อง
**ไฟล์:** `frontend/lib/api.ts:138-162`
**เวลา:** 10 นาที

**ขั้นตอน:**
```typescript
export const cachedGet = async (url: string, config?: any) => {
  const cacheKey = `${url}:${JSON.stringify(config?.params || {})}`;
  const cached = cache.get(cacheKey);
  if (cached && Date.now() - cached.timestamp < CACHE_TTL) {
    return cached.data;
  }

  const existingRequest = pendingRequests.get(cacheKey);
  if (existingRequest) return existingRequest;

  // เก็บ promise ที่ resolve เป็น .data ตั้งแต่ต้น
  const request = postgresApi.get(url, config).then((response) => {
    cache.set(cacheKey, { data: response.data, timestamp: Date.now() });
    return response.data;
  });
  pendingRequests.set(cacheKey, request);

  try {
    return await request;
  } finally {
    pendingRequests.delete(cacheKey);
  }
};
```

**Test:** เขียน test ยิง 2 requests ขนาน → ทั้งคู่ต้องได้ data shape เดียวกัน

---

### Task 2.3: แก้ WebSocket Reconnect ให้เคารพ Manual Disconnect
**ไฟล์:** `frontend/lib/websocket.ts:82-93`
**เวลา:** 5 นาที

**ขั้นตอน:**
```typescript
private attemptReconnect(): void {
  this.reconnectAttempts++;
  const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
  
  setTimeout(() => {
    if (this.isManualClose) return;  // เพิ่มการเช็ค
    this.connect().catch((error) => {
      console.error("Reconnection failed:", error);
    });
  }, delay);
}
```

---

### Task 2.4: Re-throw Errors ใน auth-store
**ไฟล์:** `frontend/lib/store/auth-store.ts`
**เวลา:** 10 นาที

**ขั้นตอน:** ในทุก catch block ของ login/register/refreshUser/logout เพิ่ม `throw error;` ต่อท้าย หลัง `set({ error })`

```typescript
} catch (error: any) {
  set({ error: error.message || "Login failed", isLoading: false });
  throw error;  // เพิ่ม
}
```

**Test:** เขียน test ที่ mock API fail แล้ว expect login() reject

---

### Task 2.5: Integrate Providers เข้า Root Layout
**ไฟล์:** `frontend/app/layout.tsx`
**เวลา:** 15 นาที

**ขั้นตอน:**
```tsx
import { LocaleProvider } from "@/lib/i18n/locale-provider";
import { FocusVisibleProvider } from "@/components/accessibility/focus-visible-provider";
import { SkipNavigation } from "@/components/accessibility/skip-navigation";
import { WebVitalsReporter } from "@/lib/performance/web-vitals";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="th">
      <body className="min-h-screen bg-background antialiased">
        <FocusVisibleProvider>
          <SkipNavigation />
          <LocaleProvider initialLocale="th">
            {children}
          </LocaleProvider>
          <WebVitalsReporter />
        </FocusVisibleProvider>
      </body>
    </html>
  );
}
```

**Note:** อาจต้องเพิ่ม `"use client"` ใน providers หรือสร้าง wrapper client component

**Verification:**
- เปิด DevTools → Console เช็คว่า WebVitals ส่ง metrics
- Tab navigation ต้องเห็น focus outline
- Skip link ปรากฏเมื่อกด Tab

---

## 🟡 Sprint 3: Security & Quality (Priority 3)

### Task 3.1: ลบ Password ออกจาก Repo
**ไฟล์:** `frontend/.env.production`, `.gitignore`
**เวลา:** 10 นาที

**ขั้นตอน:**
1. สร้าง `frontend/.env.production.example` (ไม่มี password)
2. เพิ่ม `frontend/.env.production` ใน `.gitignore`
3. `git rm --cached frontend/.env.production`
4. **สำคัญ:** rotate password จริง (ไม่ใช่ YOUR_PASSWORD_HERE อีกต่อไป) เพราะ leak ใน git history แล้ว
5. ใช้ Docker secrets / env file แยกใน production

```gitignore
# Environment files with secrets
**/.env.production
**/.env.local
```

---

### Task 3.2: ลบ DB Password ออกจาก Client Bundle
**ไฟล์:** `frontend/Dockerfile:22-25`
**เวลา:** 5 นาที

**ขั้นตอน:** ลบ ENV ที่มี prefix `NEXT_PUBLIC_POSTGRES_*` ออกจาก Dockerfile
- DB credentials ต้องอยู่ที่ backend เท่านั้น
- Frontend ติดต่อ backend API ผ่าน `NEXT_PUBLIC_API_URL` พอ

```dockerfile
# ลบทั้งหมดนี้:
# ENV NEXT_PUBLIC_POSTGRES_HOST=...
# ENV NEXT_PUBLIC_POSTGRES_PORT=...
# ENV NEXT_PUBLIC_POSTGRES_USER=...
# ENV NEXT_PUBLIC_POSTGRES_PASSWORD=...
```

---

### Task 3.3: เพิ่ม Error Boundary
**ไฟล์ใหม่:** `frontend/app/error.tsx`, `frontend/app/global-error.tsx`
**เวลา:** 20 นาที

**ขั้นตอน:** สร้างตาม Next.js App Router convention
```tsx
// app/error.tsx
"use client";
export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="p-8">
      <h2>เกิดข้อผิดพลาด</h2>
      <p>{error.message}</p>
      <button onClick={reset}>ลองอีกครั้ง</button>
    </div>
  );
}
```
- เพิ่ม `app/global-error.tsx` สำหรับ root errors
- Integrate กับ `errorTracker.captureError()` ใน performance/error-tracking.ts

---

### Task 3.4: Migrate Inline Media Queries เป็น Tailwind
**ไฟล์:** `frontend/components/layout/responsive-grid.tsx`, `responsive-container.tsx`, `responsive-typography.tsx`
**เวลา:** 30 นาที

**ขั้นตอน:** แทน inline `style={{...}}` ที่มี `@media` ด้วย Tailwind classes
```tsx
// ก่อน:
<div style={{ "@media (min-width: 640px)": { gridTemplateColumns: "..." } }}>

// หลัง:
<div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
```

**Verification:** ทดสอบใน Chrome DevTools responsive mode

---

### Task 3.5: ลด `any`, เพิ่ม Generic Types ใน API Layer
**ไฟล์:** `frontend/lib/api.ts`, `frontend/lib/api/*.ts`
**เวลา:** 1 ชั่วโมง

**ขั้นตอน:**
1. สร้าง `frontend/types/api.ts` รวบรวม response types
2. เปลี่ยน `apiClient.get(...)` เป็น `apiClient.get<Type>(...)`
3. เปลี่ยน `cachedGet` เป็น generic:
```typescript
export const cachedGet = async <T>(url: string, config?: any): Promise<T> => { ... }
```
4. แก้ error handler types: `error: AxiosError` แทน `error: any`

---

### Task 3.6: เพิ่ม Test Coverage ให้ครบ 70%
**โฟลเดอร์:** `frontend/__tests__/`
**เวลา:** 4-6 ชั่วโมง

**ขั้นตอน:**
1. เพิ่ม test สำหรับ:
   - `lib/api.ts` (cachedGet, retryRequest, error handler)
   - `lib/websocket.ts` (connect/disconnect/reconnect)
   - `lib/store/*` (project-store, ui-store, realtime-store)
   - `lib/performance/*` (memoize, cache, monitoring)
   - `lib/realtime/*` (sync-manager, notification-system)
   - Components: button, card, input, modal (อย่างน้อย UI components หลัก)
2. ตั้งเป้า branches/functions/lines ≥ 70%

```bash
npm run test:coverage
```

---

## 🟢 Sprint 4: Improvements (Priority 4)

### Task 4.1: Logger แทน console.log
**ไฟล์ใหม่:** `frontend/lib/logger.ts`
**เวลา:** 30 นาที

**ขั้นตอน:**
1. สร้าง logger wrapper:
```typescript
const isDev = process.env.NODE_ENV !== "production";
export const logger = {
  log: (...args: any[]) => isDev && console.log(...args),
  warn: (...args: any[]) => isDev && console.warn(...args),
  error: (...args: any[]) => {
    console.error(...args);
    // ส่งไป error tracking ใน production
  },
};
```
2. หา-แทน `console.log` ทั้ง 26 จุดเป็น `logger.log`
3. ตั้ง `compiler.removeConsole` ใน next.config.ts เป็น safety net

---

### Task 4.2: Auto Cleanup Cache Manager
**ไฟล์:** `frontend/lib/performance/cache.ts`
**เวลา:** 15 นาที

**ขั้นตอน:** เพิ่ม interval ใน constructor
```typescript
constructor(defaultTtl = 5 * 60 * 1000) {
  this.defaultTtl = defaultTtl;
  this.cleanupInterval = setInterval(() => this.cleanup(), 60000);
}

dispose(): void {
  clearInterval(this.cleanupInterval);
  this.cache.clear();
}
```

---

### Task 4.3: WebSocket Heartbeat
**ไฟล์:** `frontend/lib/websocket.ts`
**เวลา:** 30 นาที

**ขั้นตอน:**
1. เพิ่ม heartbeat ใน `onopen`:
```typescript
this.heartbeatInterval = setInterval(() => {
  if (this.ws?.readyState === WebSocket.OPEN) {
    this.send({ type: "ping", data: {}, timestamp: new Date().toISOString() });
  }
}, 30000);
```
2. ใน `onclose` clear interval
3. เพิ่ม pong timeout - ถ้า 10s ไม่ตอบ ให้ force close + reconnect

---

### Task 4.4: Rate Limiting / Debounce ฝั่ง Client
**ไฟล์ใหม่:** `frontend/lib/hooks/use-debounce.ts`
**เวลา:** 20 นาที

**ขั้นตอน:** สร้าง custom hooks `useDebounce`, `useThrottle` แล้วใช้กับ search inputs และ form submissions

---

### Task 4.5: เพิ่ม `target` ใน tsconfig
**ไฟล์:** `frontend/tsconfig.json`
**เวลา:** 2 นาที

```json
{
  "compilerOptions": {
    "target": "es2020",
    "forceConsistentCasingInFileNames": true,
    "noUncheckedIndexedAccess": true,
    // ...
  }
}
```

---

### Task 4.6: แก้ accessible-table.tsx headers attribute
**ไฟล์:** `frontend/components/accessibility/accessible-table.tsx`
**เวลา:** 15 นาที

**ขั้นตอน:** เพิ่ม `id` ให้ `<th>` แต่ละตัว และอ้าง `id` ใน `headers` attribute ของ `<td>` อย่างถูกต้อง

---

### Task 4.7: Convert Dynamic Imports → Static ใน auth-store
**ไฟล์:** `frontend/lib/store/auth-store.ts`
**เวลา:** 5 นาที

**ขั้นตอน:** ย้าย `import { authApi } from "../api/auth";` ไปด้านบนของไฟล์ ลบ dynamic imports ใน actions

---

### Task 4.8: Service Worker Registration
**ไฟล์ใหม่:** `frontend/components/service-worker-register.tsx`
**เวลา:** 15 นาที

**ขั้นตอน:**
```tsx
"use client";
import { useEffect } from "react";
export function ServiceWorkerRegister() {
  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js").catch(console.error);
    }
  }, []);
  return null;
}
```
แล้ว mount ใน root layout

---

### Task 4.9: แก้ Backup Service ใน docker-compose
**ไฟล์:** `docker-compose.yml`, `scripts/backup.sh`
**เวลา:** 30 นาที

**ขั้นตอน:**
1. เปลี่ยน image จาก `postgres:15-alpine` เป็น image ที่มี cron พร้อม
2. หรือเขียน entrypoint script ติดตั้ง crond แล้วเขียน crontab จาก `BACKUP_SCHEDULE`
3. หรือใช้ external scheduler (k8s CronJob, GitHub Actions)

---

### Task 4.10-4.13: Performance Monitoring, Logger Wiring, etc.
**เวลา:** 1 ชั่วโมงรวม

- Lazy init `performanceMonitor` (ไม่ผูก observers ตอน import)
- Mount `WebVitalsReporter` ใน layout (ทำใน Task 2.5)
- เพิ่ม error tracker initialization
- Performance budget ใน CI

---

## ✅ Definition of Done

แต่ละ Task ถือว่าเสร็จเมื่อ:
1. ✅ โค้ดแก้ไขแล้ว
2. ✅ มี unit test / E2E test ครอบคลุม (ถ้าเป็น logic bug)
3. ✅ `npm run lint` ผ่าน
4. ✅ `npm run build` ผ่าน
5. ✅ `npm test` ผ่าน
6. ✅ Update `PROJECT_AUDIT_REPORT.md` ทำเครื่องหมาย ✅ ที่ task ที่แก้แล้ว

---

## 🎯 Milestones & Checkpoints

| Milestone | เกณฑ์ |
|-----------|------|
| **M1: Build Green** | `npm run build` + `docker build` ผ่าน (Sprint 1) |
| **M2: Tests Green** | `npm test` + `npm run test:e2e` ผ่าน (Sprint 1+2) |
| **M3: Security Clean** | ไม่มี secrets ใน repo, no password leak (Sprint 3) |
| **M4: Coverage 70%+** | Jest coverage ≥ 70% (Sprint 3) |
| **M5: Production Ready** | Deploy ขึ้น staging ทำงานได้ครบ (Sprint 4) |

---

## 📋 Daily Tracking Template

ใช้ tracking ใน `progress.txt` หรือ issue tracker:

```
[ ] Task 1.1 - Jest moduleNameMapper       (5 min)
[ ] Task 1.2 - E2E syntax error            (2 min)
[ ] Task 1.3 - next.config webpack         (5 min)
[ ] Task 1.4 - output: standalone          (1 min)
[ ] Task 1.5 - docker-compose service      (15 min)
[ ] Task 1.6 - auth-store test             (5 min)
[ ] Task 2.1 - Operator precedence         (2 min)
[ ] Task 2.2 - cachedGet dedup             (10 min)
[ ] Task 2.3 - WS reconnect                (5 min)
[ ] Task 2.4 - Re-throw errors             (10 min)
[ ] Task 2.5 - Root layout providers       (15 min)
[ ] Task 3.1 - .env.production gitignore   (10 min)
[ ] Task 3.2 - Dockerfile ENV cleanup      (5 min)
[ ] Task 3.3 - Error Boundary              (20 min)
[ ] Task 3.4 - Tailwind responsive         (30 min)
[ ] Task 3.5 - API generic types           (60 min)
[ ] Task 3.6 - Test coverage 70%           (240+ min)
[ ] Task 4.1 - Logger                      (30 min)
[ ] Task 4.2 - Cache cleanup               (15 min)
[ ] Task 4.3 - WS heartbeat                (30 min)
[ ] Task 4.4 - Debounce hooks              (20 min)
[ ] Task 4.5 - tsconfig target             (2 min)
[ ] Task 4.6 - Table headers               (15 min)
[ ] Task 4.7 - Static imports              (5 min)
[ ] Task 4.8 - SW register                 (15 min)
[ ] Task 4.9 - Backup cron                 (30 min)
```

**รวมเวลา:** ~10-12 ชั่วโมง coding + 4-6 ชั่วโมง tests = ~2 วันทำงานเต็ม

---

## ⚠️ Risk & Mitigation

| Risk | Impact | Mitigation |
|------|--------|-----------|
| แก้ `cachedGet` แล้ว break existing callers | High | Grep หาทุกจุดที่ใช้ → เขียน migration test ก่อน |
| Root layout integrate providers แล้ว SSR error | Medium | ใช้ `"use client"` wrapper component |
| ลบ password จาก git history | High | ใช้ `git filter-repo` + force push + แจ้งทีม + rotate credentials |
| Docker build path เปลี่ยน (standalone) | Medium | ทดสอบ build ใน CI ก่อน merge |

---

**สถานะ:** 📝 Draft - พร้อมเริ่มดำเนินการ
**Next Action:** เริ่ม Sprint 1 Task 1.1
