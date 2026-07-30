# วิธีรันระบบแบบ Local Development (ไม่ใช้ Docker สำหรับ Backend/Frontend)

## ข้อดี
- **เร็วขึ้นมาก** - Hot reload ทำงานในระดับมิลลิวินาที
- ไม่มี overhead จาก file sharing ผ่าน VM
- Debug ง่ายขึ้นเพราะรันบน host ตรงๆ

## สิ่งที่ต้องการ
- Python 3.11+ และ Node.js 18+
- Docker (สำหรับ PostgreSQL เท่านั้น)

---

## ขั้นตอน

### 1. เปิด PostgreSQL ใน Docker เท่านั้น

```powershell
# หยุด containers ทั้งหมดก่อน (ถ้ามีรันอยู่)
docker-compose -f docker-compose.dev.yml down

# เปิดเฉพาะ PostgreSQL
docker-compose -f docker-compose.dev.yml up -d postgresql
```

ตรวจสอบว่า PostgreSQL ทำงาน:
```powershell
docker ps
# ควรเห็น sro-postgresql-dev ทำงานอยู่
```

---

### 2. ตั้งค่า Environment Variables สำหรับ Backend

สร้างไฟล์ `backend/.env` (ถ้ายังไม่มี):

```env
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD_HERE@localhost:5432/sro_app
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=YOUR_PASSWORD_HERE
DATABASE_NAME=sro_app
SECRET_KEY=sro-app-secret-key-change-in-production
DEBUG=true
LOG_LEVEL=DEBUG
```

---

### 3. ติดตั้ง Dependencies สำหรับ Backend

```powershell
cd backend

# สร้าง virtual environment (ถ้ายังไม่มี)
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# ติดตั้ง dependencies
pip install -r ../requirements.txt
```

---

### 4. รัน Backend แบบ Local

```powershell
cd backend
.\venv\Scripts\activate

# รัน FastAPI ด้วย uvicorn (auto-reload)
# จำกัด --reload-dir เฉพาะเพื่อไม่ให้ reload ตอน SQLite WAL files
uvicorn main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --host 0.0.0.0 --port 8000
```

Backend จะทำงานที่: `http://localhost:8000`

---

### 5. ตั้งค่า Environment Variables สำหรับ Frontend

สร้างไฟล์ `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

### 6. ติดตั้ง Dependencies สำหรับ Frontend

```powershell
cd frontend

# ติดตั้ง dependencies
npm install
```

---

### 7. รัน Frontend แบบ Local

```powershell
cd frontend

# รัน Next.js ด้วย Turbo (เร็วกว่าปกติ)
npm run dev -- --turbo
```

Frontend จะทำงานที่: `http://localhost:3000`

---

## การใช้งานร่วมกัน

เมื่อรันแบบนี้:
- **PostgreSQL**: รันใน Docker (localhost:5432)
- **Backend**: รันบน host (localhost:8000)
- **Frontend**: รันบน host (localhost:3000)

ทั้งหมดคุยกันผ่าน localhost โดยตรง ไม่ผ่าน Docker network

---

## การหยุดระบบ

```powershell
# หยุด Backend: กด Ctrl+C ใน terminal

# หยุด Frontend: กด Ctrl+C ใน terminal

# หยุด PostgreSQL
docker-compose -f docker-compose.dev.yml down
```

---

## การกลับไปใช้ Docker ทั้งหมด

```powershell
# หยุด backend/frontend ที่รันบน host ก่อน (Ctrl+C)

# รัน Docker ทั้งหมด
docker-compose -f docker-compose.dev.yml up -d
```

---

## แก้ปัญหาที่พบบ่อย

### ปัญหา: เชื่อมต่อ PostgreSQL ไม่ได้
- ตรวจสอบว่า PostgreSQL container ทำงานอยู่: `docker ps`
- ตรวจสอบ port: `netstat -an | findstr 5432`
- ลอง ping: `docker exec sro-postgresql-dev pg_isready -U postgres`

### ปัญหา: Frontend เชื่อมต่อ Backend ไม่ได้
- ตรวจสอบ `frontend/.env.local` ว่า `NEXT_PUBLIC_API_URL=http://localhost:8000`
- ตรวจสอบว่า Backend ทำงานอยู่: เปิด browser ไปที่ `http://localhost:8000/docs`

### ปัญหา: Hot reload ไม่ทำงาน
- Backend: ตรวจสอบว่ารันด้วย `--reload` flag
- Frontend: ตรวจสอบว่ารันด้วย `--turbo` flag
