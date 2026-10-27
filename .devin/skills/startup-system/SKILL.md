---
name: startup-system
description: ขั้นตอนการเริ่มรันระบบ SRO App (Frontend + Backend)
---

# ขั้นตอนการเริ่มรันระบบ SRO App

## สิ่งที่ต้องเตรียม
- Node.js >= 18.0.0
- Python 3.11+
- PostgreSQL (หรือใช้ Docker)

## วิธีรันระบบแบบ Local Development

### 1. เริ่มต้น Backend

```bash
# ไปที่โฟลเดอร์ backend
cd backend

# Activate virtual environment (venv มีอยู่แล้วที่ backend\venv)
backend\venv\Scripts\activate  # Windows
# หรือ source backend/venv/bin/activate  # Linux/Mac

# ติดตั้ง dependencies
pip install -r ../requirements.txt

# รัน backend server
# จำกัด --reload-dir เฉพาะเพื่อไม่ให้ reload ตอน SQLite WAL files
uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --host 0.0.0.0 --port 8000
```

Backend จะรันที่: http://localhost:8000
API Documentation: http://localhost:8000/docs

### 2. เริ่มต้น Frontend

**เนื่องจาก Next.js dev mode มีปัญหากับ static file generation แนะนำให้ใช้ production mode:**

```bash
# ไปที่โฟลเดอร์ frontend
cd frontend

# ติดตั้ง dependencies (ครั้งแรกเท่านั้น)
npm install --legacy-peer-deps

# รันใน production mode (แนะนำ)
npm run dev:prod

# หรือถ้าต้องการ dev mode (อาจมีปัญหา CSS ไม่โหลด)
npm run dev
```

Frontend จะรันที่: http://localhost:3000

### 3. เข้าใช้งานระบบ

เปิด browser ไปที่: http://localhost:3000

## วิธีรันระบบแบบ Docker

```bash
# รันทั้งหมด (Production mode)
docker-compose up -d

# รันแบบ Development mode
docker-compose -f docker-compose.dev.yml up -d
```

## การแก้ไขปัญหาที่พบบ่อย

### CSS ไม่โหลด / หน้าเว็บแสดงเป็น text ธรรมดา

**สาเหตุ:** Next.js dev mode ไม่สร้าง static files ใน `.next/static` folder

**วิธีแก้:**
1. ใช้ production mode แทน: `npm run dev:prod`
2. หรือล้าง cache: `npm run clean` แล้วรันใหม่
3. Hard refresh browser: Ctrl+Shift+R

### Port 3000 หรือ 8000 ถูกใช้งานอยู่

**วิธีแก้:**
```bash
# หยุด process ที่ใช้ port
# Windows
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:3000 | xargs kill -9
```

### Dependencies ไม่ติดตั้งสำเร็จ

**Frontend:**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install --legacy-peer-deps
```

**Backend:**
```bash
cd backend
# ถ้าต้องการสร้างใหม่ทั้งหมด
rm -rf venv
python -m venv venv
venv\Scripts\activate
pip install -r ../requirements.txt
```

## Script สำหรับรันระบบอัตโนมัติ

สร้างไฟล์ `start.bat` (Windows) หรือ `start.sh` (Linux/Mac):

**start.bat:**
```batch
@echo off
echo Starting SRO App System...

echo Starting Backend...
cd backend
start cmd /k "venv\Scripts\activate && uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --host 0.0.0.0 --port 8000"
cd ..

echo Starting Frontend...
cd frontend
start cmd /k "npm run dev:prod"
cd ..

echo System started!
echo Frontend: http://localhost:3000
echo Backend: http://localhost:8000
```

**start.sh:**
```bash
#!/bin/bash
echo "Starting SRO App System..."

echo "Starting Backend..."
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

echo "Starting Frontend..."
cd frontend
npm run dev:prod &
FRONTEND_PID=$!
cd ..

echo "System started!"
echo "Frontend: http://localhost:3000"
echo "Backend: http://localhost:8000"
echo "Press Ctrl+C to stop both servers"

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
```

## โหมดทำงานหลายรอบต่อเนื่อง (Token-Lean Iteration)

เมื่อแก้ไขหลายรอบติด ๆ กัน อย่าเริ่ม/หยุดระบบทุกรอบ — นี่คือต้นตอ token เสียที่ใหญ่ที่สุดอย่างหนึ่ง:

1. **เปิด server ค้างไว้ข้ามรอบ** — backend (uvicorn `--reload` อยู่แล้ว) และ frontend เปิดทิ้งไว้ระหว่าง session ทั้งหมด ไม่ต้อง `npm run dev:prod` ซ้ำทุกรอบ (`next build` กินเวลาหลายนาที + output เยอะ)
2. **`npm run build` ครั้งเดียวปลายงาน** — ระหว่าง iterate ใช้ dev server; สร้าง production build แค่ตอนจะ push/deploy (หรือปล่อยให้ CI ทำ)
3. **Playwright ใช้ server เดิม** — `playwright.config.ts` ตั้ง `reuseExistingServer: !isCI` อยู่แล้ว อย่า kill server ระหว่างรอบ e2e
4. **รอบที่แก้ UI ล้วน ๆ ไม่ต้องแตะ backend** — frontend dev server พอ; ไม่ต้องเปิด uvicorn เพิ่ม ไม่ต้องรัน pytest
5. **เช็ก server รันอยู่ก่อน start ใหม่** — `Get-NetTCPConnection -LocalPort 8000 -State Listen` / `:3000` (ดู AGENTS.md ข้อ 14 — uvicorn สองตัว port เดียว = data stale)

## สรุปคำสั่งหลัก

| การกระทำ | คำสั่ง |
|-----------|--------|
| รัน Frontend (Production) | `cd frontend && npm run dev:prod` |
| รัน Frontend (Development) | `cd frontend && npm run dev` |
| รัน Backend | `cd backend && uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system` |
| ล้าง Cache Frontend | `cd frontend && npm run clean` |
| Build Frontend | `cd frontend && npm run build` |
| รันทั้งหมด (Docker) | `docker-compose up -d` |
