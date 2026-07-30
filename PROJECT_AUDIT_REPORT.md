# 📋 รายงานการตรวจสอบโปรเจค SRO App V2

**วันที่ตรวจสอบ:** 25 เมษายน 2026
**ขอบเขต:** Frontend (Next.js 14) + Deployment Configuration
**สถานะ:** พบ Bug และจุดที่ต้องปรับปรุงหลายจุด

---

## 🔴 Bug ระดับวิกฤติ (Critical Bugs - ทำให้รันไม่ได้)

### 1. `jest.config.js` - moduleNameMapper ผิดลำดับและชี้ path ผิด
**ไฟล์:** `frontend/jest.config.js:10-15`

```javascript
moduleNameMapper: {
  "^@/(.*)$": "<rootDir>/src/$1",           // ❌ ผิด - ไม่มีโฟลเดอร์ src
  "^@/components/(.*)$": "<rootDir>/components/$1",  // ❌ ไม่ทำงาน - pattern แรก match ไปแล้ว
  "^@/lib/(.*)$": "<rootDir>/lib/$1",
  "^@/app/(.*)$": "<rootDir>/app/$1",
}
```

**ปัญหา:**
- Jest ใช้ `moduleNameMapper` ตามลำดับ — pattern แรก `^@/(.*)$` จะ match ทุก import เช่น `@/lib/api` → จะถูก map เป็น `<rootDir>/src/lib/api` ซึ่งไม่มีอยู่
- ทำให้ unit test ทั้งหมดรันไม่ผ่าน

**แนวทางแก้:**
```javascript
moduleNameMapper: {
  "^@/components/(.*)$": "<rootDir>/components/$1",
  "^@/lib/(.*)$": "<rootDir>/lib/$1",
  "^@/app/(.*)$": "<rootDir>/app/$1",
  "^@/(.*)$": "<rootDir>/$1",  // fallback สุดท้าย
}
```

---

### 2. `e2e/dashboard.spec.ts` - Syntax Error
**ไฟล์:** `frontend/e2e/dashboard.spec.ts:38`

```typescript
await page.setInputFiles('input[type="file"]", "test.pdf");
//                                          ^^ quote ไม่ครบ
```

**ปัญหา:** มี syntax error ทำให้ Playwright compile ไฟล์นี้ไม่ได้ — E2E test ทั้งไฟล์รันไม่ได้

**แนวทางแก้:**
```typescript
await page.setInputFiles('input[type="file"]', "test.pdf");
```

---

### 3. `next.config.ts` - Duplicate `webpack` Key
**ไฟล์:** `frontend/next.config.ts:33-60`

```typescript
webpack: (config) => {
  config.resolve.fallback = { ...config.resolve.fallback, fs: false };
  return config;
},
// ...
...(process.env.ANALYZE === "true" && {
  webpack: (config) => {  // ❌ ทับ key แรก
    const { BundleAnalyzerPlugin } = require("webpack-bundle-analyzer");
    config.plugins.push(new BundleAnalyzerPlugin({ ... }));
    return config;
  },
}),
```

**ปัญหา:**
- เมื่อ `ANALYZE=true` webpack ตัวที่สองจะทับตัวแรก — ทำให้ fs fallback หาย → build อาจ error เมื่อใช้ lib ที่อ้าง `fs`
- Bundle analyzer ไม่รวม fs fallback ด้วย

**แนวทางแก้:** รวมใน webpack function เดียว
```typescript
webpack: (config) => {
  config.resolve.fallback = { ...config.resolve.fallback, fs: false };
  if (process.env.ANALYZE === "true") {
    const { BundleAnalyzerPlugin } = require("webpack-bundle-analyzer");
    config.plugins.push(new BundleAnalyzerPlugin({ analyzerMode: "server", analyzerPort: 8888 }));
  }
  return config;
},
```

---

### 4. `Dockerfile` - ขาด `output: "standalone"` ใน next.config.ts
**ไฟล์:** `frontend/Dockerfile:45-46`

```dockerfile
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
```

**ปัญหา:** Dockerfile คาดหวัง `.next/standalone/` แต่ `next.config.ts` ไม่ได้ตั้งค่า `output: "standalone"` → Docker build จะ fail ที่ step COPY เพราะไม่มีโฟลเดอร์นี้

**แนวทางแก้:** เพิ่มใน `next.config.ts`
```typescript
output: "standalone",
```

---

### 5. `docker-compose.yml` + `nginx.conf` - Service Mismatch
**ไฟล์:** `frontend/nginx.conf:8`, `docker-compose.yml`

```nginx
upstream postgresql_api {
    server postgresql-api:8000;   # ❌ ไม่มี service ชื่อนี้ใน docker-compose
}
```

**ปัญหา:** Nginx upstream ชี้ไป `postgresql-api:8000` แต่ docker-compose ไม่ได้ define service นี้ → Nginx start ไม่ได้หรือ proxy fail ทันทีที่มี request /api/*

**แนวทางแก้:** เพิ่ม backend API service ใน docker-compose หรือเปลี่ยน upstream ไปชี้ service ที่มีอยู่จริง

---

### 6. `__tests__/store/auth-store.test.ts` - เรียก method ที่ไม่มี
**ไฟล์:** `frontend/__tests__/store/auth-store.test.ts:36-44`

```typescript
it("should set sidebar open state", () => {
  const { result } = renderHook(() => useAuthStore());
  act(() => {
    result.current.setState({ error: "test error" });  // ❌ AuthState ไม่มี setState
  });
  expect(result.current.error).toBe("test error");
});
```

**ปัญหา:**
- `AuthState` interface ไม่ได้ define `setState`
- ชื่อ test `"should set sidebar open state"` ไม่ตรงกับเนื้อหาที่ทดสอบ error state
- Test นี้ fail แน่นอน

**แนวทางแก้:** ใช้ `useAuthStore.setState({ error: "test error" })` (static method ของ Zustand)

---

## 🟠 Bug ระดับสูง (High Severity - Logic Bugs)

### 7. `api.ts` - Operator Precedence ใน Retry Logic
**ไฟล์:** `frontend/lib/api.ts:66`

```typescript
if (retries > 0 && error.code === "ECONNABORTED" || error.code === "ECONNREFUSED") {
```

**ปัญหา:** Operator precedence ทำให้เป็น `(retries > 0 && a) || b`
- ถ้า `error.code === "ECONNREFUSED"` → retry ไม่จำกัดครั้ง (ไม่สนใจ `retries`)
- `retries` จะลดลงไปติดลบเรื่อยๆ → infinite loop/stack overflow

**แนวทางแก้:**
```typescript
if (retries > 0 && (error.code === "ECONNABORTED" || error.code === "ECONNREFUSED")) {
```

---

### 8. `api.ts` - `cachedGet` Deduplication คืนค่าไม่สอดคล้อง
**ไฟล์:** `frontend/lib/api.ts:138-162`

```typescript
const request = postgresApi.get(url, config);
pendingRequests.set(cacheKey, request);  // เก็บ AxiosResponse promise
// ...
const response = await request;
return response.data;  // caller แรกได้ response.data
// แต่ caller ที่ dedup ใน if (existingRequest) return existingRequest  
// จะได้ AxiosResponse เต็ม ไม่ใช่ .data
```

**ปัญหา:** caller แรกได้ `response.data`, caller ที่ถูก dedup ได้ full `AxiosResponse` object → shape ต่างกัน

**แนวทางแก้:** เก็บ promise ที่ resolve เป็น `.data` ลงใน `pendingRequests`
```typescript
const request = postgresApi.get(url, config).then(r => r.data);
pendingRequests.set(cacheKey, request);
try {
  return await request;
} finally {
  pendingRequests.delete(cacheKey);
}
```

---

### 9. `websocket.ts` - Reconnect ไม่เคารพ Manual Disconnect
**ไฟล์:** `frontend/lib/websocket.ts:82-93`

```typescript
private attemptReconnect(): void {
  this.reconnectAttempts++;
  const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
  setTimeout(() => {
    this.connect().catch(...);  // ❌ ไม่เช็ค isManualClose
  }, delay);
}
```

**ปัญหา:** ถ้าผู้ใช้เรียก `disconnect()` ระหว่างรอ setTimeout → setTimeout ยังยิง connect() อยู่ดี เพราะ connect() ตั้ง `isManualClose = false`

**แนวทางแก้:**
```typescript
setTimeout(() => {
  if (this.isManualClose) return;
  this.connect().catch(...);
}, delay);
```

---

### 10. `auth-store.ts` - Login/Register กลืน Error
**ไฟล์:** `frontend/lib/store/auth-store.ts:28-48, 69-89`

```typescript
login: async (email, password) => {
  try {
    // ...
  } catch (error: any) {
    set({ error: error.message, isLoading: false });
    // ❌ ไม่ throw ต่อ
  }
}
```

**ปัญหา:** Caller (UI component) เรียก `await login(...)` แล้วดู state อย่างเดียว ไม่สามารถ `try/catch` ได้ — ต้อง subscribe state เพื่อรู้ว่า fail (UX ไม่ดี)

**แนวทางแก้:** `throw error` หลัง `set({ error })` เพื่อให้ caller เลือกจัดการได้

---

### 11. `app/layout.tsx` - ไม่ได้ Integrate Providers ที่สร้างไว้
**ไฟล์:** `frontend/app/layout.tsx`

```tsx
<html lang="en">  {/* ❌ hardcoded แม้มี i18n */}
  <body>
    {children}  {/* ❌ ไม่มี LocaleProvider, FocusVisibleProvider, SkipNavigation, WebVitalsReporter */}
  </body>
</html>
```

**ปัญหา:** สร้างระบบ i18n / accessibility / monitoring ครบแล้ว แต่ไม่ได้ผูกเข้า root layout → ฟีเจอร์เหล่านี้จะไม่ทำงานจริง

**แนวทางแก้:**
```tsx
<html lang="th">
  <body>
    <FocusVisibleProvider />
    <SkipNavigation />
    <LocaleProvider>{children}</LocaleProvider>
    <WebVitalsReporter />
  </body>
</html>
```

---

## 🟡 Bug ระดับกลาง (Medium Severity)

### 12. `auth-store.ts` - Dynamic Import ทุกครั้งที่ Action ถูกเรียก
**ไฟล์:** `frontend/lib/store/auth-store.ts:31, 54, 72, 93`

```typescript
const { authApi } = await import("../api/auth");
```

**ปัญหา:** ใช้ dynamic import ใน action ทำให้ bundle import ซ้ำ ไม่ได้ประโยชน์อะไร (ไม่ใช่ SSR context เพราะ store ใช้ client-side เท่านั้น)

**แนวทางแก้:** ใช้ static import ปกติที่บนไฟล์

---

### 13. `docker-compose.yml` - postgresql-backup Service Cron ไม่ครบ
**ไฟล์:** `docker-compose.yml:114`

```yaml
command: /bin/sh -c "chmod +x /backup.sh && crond -f"
```

**ปัญหา:**
- postgres:15-alpine image ไม่มี cron daemon พร้อมใช้งาน
- `BACKUP_SCHEDULE` env var ไม่ถูกนำไปเขียน crontab
- Backup จะไม่รันอัตโนมัติ

**แนวทางแก้:** ใช้ image ที่มี cron (เช่น `alpine:latest` + install postgresql-client + setup crontab) หรือใช้ external scheduler

---

### 14. `setInputFiles` ใน E2E ทดสอบอัพโหลดไฟล์ที่ไม่มีจริง
**ไฟล์:** `frontend/e2e/dashboard.spec.ts:38`

**ปัญหา:** `test.pdf` ไม่มีอยู่ในโปรเจค — แม้แก้ syntax แล้ว test ก็ fail เพราะหาไฟล์ไม่เจอ

**แนวทางแก้:** เพิ่ม fixture file ใน `e2e/fixtures/test.pdf` และใช้ path ให้ถูก

---

### 15. `accessible-table.tsx` - ใช้ `headers` attribute ผิด
**ไฟล์:** `frontend/components/accessibility/accessible-table.tsx`

**ปัญหา:** `headers` HTML attribute ใน `<td>` ต้องชี้ไป `id` ของ `<th>` — แต่ `<th>` ไม่ได้กำหนด `id` ทำให้ attribute ไม่มีประโยชน์และอาจทำให้ screen reader อ่านผิด

**แนวทางแก้:** เพิ่ม `id` ให้ `<th>` ที่สอดคล้องกัน

---

### 16. `cache.ts` + `memoize.ts` - ใช้ iterator โดยไม่ตรวจ TS target
**ไฟล์:** `frontend/lib/performance/cache.ts:53`

**ปัญหา:** tsconfig ไม่ได้ระบุ `target` ชัดเจน — ขึ้นอยู่กับ default (`ES5`?) → iterator บน `Map.entries()` อาจ lint error (เห็นใน log)

**แนวทางแก้:** กำหนด `"target": "es2020"` หรือใส่ `"downlevelIteration": true` ใน tsconfig

---

### 17. `tsconfig.json` - ขาด Config สำคัญ
**ไฟล์:** `frontend/tsconfig.json`

**ที่ขาด:**
- `"target"` ไม่ระบุ → default เป็น ES3/ES5
- `"forceConsistentCasingInFileNames": true`
- ไม่มี `"noUncheckedIndexedAccess"` สำหรับ strict typing ของ array/object access

---

## 🟢 จุดที่ควรปรับปรุง (Improvements)

### 18. ใช้ `any` เยอะเกินไป
พบ `any` กระจายทั่ว 16 ไฟล์ใน `lib/` รวมถึง:
- `api.ts` - error handler, response types
- `store/*` - action parameters
- `realtime/*` - event data
- `i18n/utils.ts` - translation types

**ผลกระทบ:** เสียประโยชน์ของ TypeScript, Bug จะหลุดได้ง่าย

**แนวทาง:** ใช้ `unknown` + type guards หรือสร้าง proper types / Zod schemas

---

### 19. ไม่มี Error Boundary
ไม่พบ React Error Boundary component ในโปรเจค → เมื่อ component error จะทำให้ทั้งหน้าพัง

**แนวทาง:** เพิ่ม `app/error.tsx` และ `app/global-error.tsx` ตาม Next.js App Router convention

---

### 20. Console Logs เหลืออยู่ใน Production
พบ 26 `console.log/error/warn` ใน production code (`lib/`) — ไม่ควรไปถึง production

**แนวทาง:**
- ใช้ logger lib (pino, winston) หรือ wrapper ที่ปิดได้ตาม env
- ตั้ง `compiler.removeConsole` ใน `next.config.ts` สำหรับ production

---

### 21. Performance Monitoring ไม่ได้เปิดใช้งาน
- `performanceMonitor` singleton สร้างไว้ใน `monitoring.ts` แต่ import instance ทันทีที่ module โหลด → setup observers ก่อน DOM พร้อม อาจพลาด metrics
- `WebVitalsReporter` component ไม่ได้ถูก mount ใน layout

**แนวทาง:** lazy init + mount ใน root layout

---

### 22. ไม่มี API Response Types ที่ Type-Safe
`apiClient.get(...)` return `Promise<AxiosResponse<any>>` — ทั้งระบบ API ไม่มี generic types

**แนวทาง:**
```typescript
list: () => apiClient.get<Agent[]>("/api/v1/agents"),
```

---

### 23. `.env.production` Commit เข้า Repo พร้อม Password
**ไฟล์:** `frontend/.env.production`

```
POSTGRES_PASSWORD=YOUR_PASSWORD_HERE
```

**ปัญหา:** Commit password จริงเข้า git = security risk

**แนวทาง:**
- ใช้ `.env.production.example` เก็บ template
- ใช้ secret manager (Docker secrets, Vault, AWS Secrets Manager) ใน production
- เพิ่ม `.env.production` เข้า `.gitignore`

---

### 24. Tests มีความครอบคลุมต่ำ
ไฟล์ tests ใน `__tests__/` และ `e2e/` มีแค่ตัวอย่างน้อยมาก ไม่ครอบคลุม:
- Components ส่วนใหญ่ (77 components แต่มี test 1 ตัว)
- Hooks, realtime modules, performance utilities
- Error scenarios, edge cases

**แนวทาง:** สร้าง test ให้ถึง 70-80% coverage ตาม jest.config threshold

---

### 25. ไม่มี Rate Limiting / Request Throttling ฝั่ง Client
API client ไม่มีกันการยิง request ซ้ำเร็วเกินไป ถ้าผู้ใช้กดปุ่มรัวๆ → DoS ฝั่ง backend

**แนวทาง:** เพิ่ม debounce/throttle ใน API layer หรือใน hook ที่ใช้งาน

---

### 26. WebSocket ขาด Heartbeat / Ping-Pong
`websocket.ts` ไม่มีกลไกตรวจสอบ connection alive → อาจไม่รู้ตัวว่า connection ตายจริงๆ บน network ไม่ดี

**แนวทาง:** ส่ง ping ทุก 30s + ถ้าไม่ได้ pong กลับในเวลากำหนด ให้ reconnect

---

### 27. `cache.ts` ไม่มี Auto-Cleanup
`CacheManager` มี method `cleanup()` แต่ไม่ได้เรียกอัตโนมัติ → memory leak ถ้าใช้นาน

**แนวทาง:** ตั้ง `setInterval(cleanup, 60000)` ใน constructor + expose `dispose()`

---

### 28. Responsive Components ใช้ Inline Style JSX Object
**ไฟล์:** `frontend/components/layout/responsive-grid.tsx`, `responsive-container.tsx`

```typescript
const gridStyle = {
  "@media (min-width: 640px)": { ... }  // ❌ inline style ไม่รองรับ media query
};
```

**ปัญหา:** React inline style (`style` prop) ไม่ support `@media` queries — พวกนี้จะถูก ignore หมด → responsive ไม่ทำงาน

**แนวทาง:** ใช้ Tailwind responsive classes (`grid-cols-1 md:grid-cols-2 lg:grid-cols-3`) แทน inline style

---

### 29. Service Worker ไม่ได้ถูก Register
มี `public/sw.js` แต่ไม่พบโค้ด `navigator.serviceWorker.register(...)` ใน app → Service Worker ไม่ถูกใช้งานจริง

**แนวทาง:** เพิ่ม registration ใน client component ที่ mount ตอน app load

---

### 30. Docker Image Security - Hardcoded ENV ใน Dockerfile
**ไฟล์:** `frontend/Dockerfile:22-25`

```dockerfile
ENV NEXT_PUBLIC_POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-YOUR_PASSWORD_HERE}
```

**ปัญหา:**
- Prefix `NEXT_PUBLIC_*` ทำให้ password ถูก inline เข้า client bundle → leak!
- DB password ไม่ควรไปถึง browser

**แนวทาง:** DB credentials อยู่ที่ backend เท่านั้น — frontend เรียกผ่าน API ไม่ต้องรู้ credentials

---

## 📊 สรุปตามระดับความรุนแรง

| ระดับ | จำนวน | ตัวอย่าง |
|------|------|---------|
| 🔴 Critical | 6 | Jest config, Dockerfile, Syntax error, docker-compose mismatch |
| 🟠 High | 5 | Retry logic, cachedGet dedup, WebSocket reconnect, error swallowing, providers ไม่ integrate |
| 🟡 Medium | 6 | Dynamic imports, backup cron, tsconfig, accessibility attributes |
| 🟢 Improvements | 13 | Type safety, Error Boundary, logging, tests coverage, security |

**รวม: 30 จุดที่ต้องแก้ไข**

---

## 🎯 ลำดับความสำคัญในการแก้ไข

### Priority 1 (ต้องแก้ทันที เพื่อให้รันได้):
1. แก้ syntax error `dashboard.spec.ts:38`
2. แก้ `jest.config.js` moduleNameMapper
3. แก้ `next.config.ts` duplicate webpack key
4. เพิ่ม `output: "standalone"` ใน next.config.ts
5. แก้ `postgresql-api` service ใน nginx/docker-compose
6. แก้ `auth-store.test.ts` ใช้ setState ผิด

### Priority 2 (Logic bugs ต้องรีบแก้):
7. แก้ operator precedence ใน retry logic
8. แก้ cachedGet dedup คืนค่าไม่สอดคล้อง
9. แก้ WebSocket reconnect
10. Re-throw errors ใน auth-store
11. Integrate providers ใน root layout

### Priority 3 (ปรับปรุง quality):
12. ลบ `.env.production` ที่มี password ออกจาก repo
13. ลบ `NEXT_PUBLIC_POSTGRES_PASSWORD` ออกจาก Dockerfile
14. เพิ่ม Error Boundary
15. Migrate inline media queries เป็น Tailwind classes
16. ลด `any`, เพิ่ม types
17. เพิ่ม test coverage

### Priority 4 (Nice to have):
18. Logger แทน console.log
19. Auto cleanup cache
20. WebSocket heartbeat
21. Rate limiting

---

## 📝 สิ่งที่ทำได้ดีแล้ว (Positive Notes)

- ✅ โครงสร้างโฟลเดอร์ modular และชัดเจน
- ✅ มีการแยก layer: API / Store / Realtime / i18n / Performance
- ✅ ใช้ Zustand พร้อม persist middleware ถูกหลัก
- ✅ Docker multi-stage build
- ✅ Testing infrastructure (Jest + Playwright) พร้อม
- ✅ CI/CD workflow มี test + build + deploy + rollback
- ✅ Accessibility components ครบ (skip nav, focus trap, screen reader)
- ✅ Thai localization พร้อม Buddhist calendar และ Baht text

---

**รายงานโดย:** Cascade AI Code Audit
**Next Step:** แก้ Priority 1 ก่อน จากนั้นค่อยๆ ไล่ Priority 2-4
