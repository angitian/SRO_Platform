# Development & Production Workflow

คู่มือการรัน SRO App V2 ในโหมด **Development** (โฟลเดอร์นี้, uvicorn + npm run dev) และ **Production** (โฟลเดอร์แยก, docker compose + HTTPS)

---

## 1. Development (โฟลเดอร์นี้)

รัน backend (uvicorn hot-reload) + frontend (Next.js dev) + PostgreSQL dev บนเครื่อง

### 1.1 สิ่งที่ต้องมี

| เครื่องมือ | เวอร์ชัน | หมายเหตุ |
|-----------|---------|---------|
| Python | 3.11+ | `python --version` |
| Node.js | 18+ | `node --version` |
| Docker | 24+ | สำหรับ PostgreSQL dev container |
| npm | 10+ | มากับ Node.js |

### 1.2 ติดตั้งครั้งแรก

```powershell
# 1. ติดตั้ง Python dependencies
pip install -r requirements.txt

# 2. ติดตั้ง frontend dependencies
cd frontend
npm install
cd ..

# 3. สร้าง backend/.env (ถ้ายังไม่มี)
Copy-Item backend/.env.example backend/.env
# แก้ค่าใน backend/.env ตามต้องการ (default ใช้ได้กับ dev)

# 4. สร้าง frontend/.env.local (ถ้ายังไม่มี)
Copy-Item frontend/.env.local.example frontend/.env.local
```

### 1.3 รัน dev stack

```powershell
# วิธีที่ 1: รันครบทีเดียว (เปิด 3 windows)
pwsh scripts/dev.ps1

# วิธีที่ 2: รันทีละตัว (terminal แยก)
pwsh scripts/dev-db.ps1        # PostgreSQL dev (port 5432)
pwsh scripts/dev-backend.ps1   # uvicorn (port 8000)
pwsh scripts/dev-frontend.ps1  # Next.js dev (port 3000)
```

บน macOS/Linux:
```bash
bash scripts/dev.sh
# หรือทีละตัว
bash scripts/dev-db.sh
bash scripts/dev-backend.sh
bash scripts/dev-frontend.sh
```

### 1.4 ทดสอบ

| URL | สิ่งที่ต้องเห็น |
|-----|---------------|
| http://localhost:8000/health | `{"status":"healthy"}` |
| http://localhost:3000 | หน้า login |
| http://localhost:3000/api/v1/curriculum/obec/strands?subject=geography&year=2560 | JSON strands |

### 1.5 หยุด dev stack

```powershell
# ปิด backend/frontend windows
# หยุด PostgreSQL dev
docker stop sro-postgresql-dev

# ลบ container (ถ้าต้องการรีสตาร์ทใหม่)
docker rm -f sro-postgresql-dev
```

### 1.6 การทำงานของ API proxy ใน dev

```
Browser → http://localhost:3000/api/v1/...
         ↓ Next.js rewrites (next.config.js)
         → http://localhost:8000/api/v1/...
         ↓ uvicorn
         → FastAPI backend
```

- `frontend/.env.local`: `NEXT_PUBLIC_API_URL=` (ว่าง) → client ใช้ relative path `/api/v1/...`
- `next.config.js` rewrites: `/api/:path*` → `${BACKEND_URL || http://localhost:8000}/api/:path*`
- ไม่ต้องตั้ง CORS เพิ่ม เพราะ browser เห็น same-origin (localhost:3000)

---

## 2. Google Login ใน dev

### 2.1 Google Cloud Console setup (ทำครั้งเดียว)

1. ไปที่ [Google Cloud Console](https://console.cloud.google.com/) → APIs & Services → Credentials
2. เลือก OAuth 2.0 Client ID ที่ใช้ (ปัจจุบัน: `384275097861-...`)
3. ใน **Authorized JavaScript origins** เพิ่ม:
   - `http://localhost:3000` (dev หลัก)
   - `http://localhost:3001` (ถ้าใช้ port อื่น)
   - `https://app.kru-platform.com` (production)
4. บันทึก

### 2.2 ค่าที่ต้องตรงกัน

| ไฟล์ | ค่า | หมายเหตุ |
|------|-----|---------|
| `frontend/.env.local` | `NEXT_PUBLIC_GOOGLE_CLIENT_ID=384275097861-...` | ฝังใน client bundle |
| `backend/.env` | `GOOGLE_CLIENT_ID=384275097861-...` | ใช้ verify token |
| `backend/.env` | `COOKIE_SECURE=false` | dev ใช้ HTTP → cookie ไม่ Secure |

### 2.3 ทำไม Google login ถึงพังใน production ตอนทดสอบ

| อาการ | สาเหตุ | ทางแก้ |
|-------|--------|-------|
| `origin_mismatch` | origin ของหน้าเว็บไม่อยู่ใน Google Console | เพิ่ม origin ใน Authorized JavaScript origins |
| CSP `connect-src` block | `NEXT_PUBLIC_API_URL` ฝังค่าผิด → cross-origin fetch | ตั้งค่าว่าง → relative path |
| Cookie ไม่ถูกบันทึก | `COOKIE_SECURE=true` แต่เข้า HTTP | dev: `false`, prod: `true` (HTTPS) |
| cert mismatch | nginx ใช้ cert ของ domain จริง แต่เข้า `https://localhost` | ใช้ domain จริง หรือสร้าง self-signed cert สำหรับ localhost |

---

## 3. Production (โฟลเดอร์แยก)

### 3.1 หลักการ

- **แยกโฟลเดอร์** จาก dev เพื่อไม่ให้ `.env.production` และ cert ปนกับ dev
- ใช้ **docker compose** ทั้ง stack (nginx + frontend + backend + postgresql + redis)
- nginx เป็น reverse proxy เดียว บังคับ HTTPS

### 3.2 ตั้งค่า production

```powershell
# 1. สร้างโฟลเดอร์ production (แยกจาก dev)
# เช่น C:\Users\admin\Downloads\Project\SRO_app_V2_prod
# หรือบน server: /opt/sro-app-v2

# 2. clone/copy โค้ดไปโฟลเดอร์ production
git clone <repo> SRO_app_V2_prod
# หรือ
Copy-Item -Recurse SRO_app_V2 SRO_app_V2_prod

# 3. วาง SSL certificates
# ใส่ไฟล์ใน frontend/ssl/
#   fullchain.pem  (certificate + intermediate)
#   privkey.pem    (private key)
# สำหรับ domain ที่จะใช้ (เช่น app.kru-platform.com)

# 4. สร้าง .env.production
Copy-Item .env.production.example .env.production
# แก้ค่าสำคัญ:
#   POSTGRES_PASSWORD=<strong password>
#   POSTGRES_ADMIN_PASSWORD=<strong password>
#   SECRET_KEY=<generate: python -c "import secrets; print(secrets.token_hex(32))">
#   BETA_DOMAIN=app.kru-platform.com (ต้องตรงกับ cert)
#   COOKIE_SECURE=true
#   GOOGLE_CLIENT_ID=<real client id>
#   REDIS_PASSWORD=<strong password>
```

### 3.3 รัน production stack

```powershell
cd SRO_app_V2_prod

# Build images
docker compose --env-file .env.production build

# Start all services
docker compose --env-file .env.production up -d

# ตรวจสอบ
docker compose --env-file .env.production ps
curl -sk https://localhost/health
```

### 3.4 Seed OBEC curriculum (ครั้งแรก)

```powershell
# Copy SQLite DB เข้า backend container
docker cp obec/obec_curriculum.db sro-backend:/app/obec/obec_curriculum.db

# Run seed script
docker exec sro-backend python /app/backend/app/migrations/seed_obec_curriculum.py
```

### 3.5 หยุด/อัปเดต production

```powershell
# หยุด
docker compose --env-file .env.production down

# Rebuild หลังแก้โค้ด
docker compose --env-file .env.production build
docker compose --env-file .env.production up -d --no-deps frontend backend

# ดู logs
docker compose --env-file .env.production logs -f backend
docker compose --env-file .env.production logs -f frontend
docker compose --env-file .env.production logs -f nginx
```

---

## 4. สรุป config ที่แยก dev/prod

| ค่า | Dev | Prod |
|-----|-----|------|
| `COOKIE_SECURE` | `false` | `true` |
| `DEBUG` | `true` | `false` |
| `DATABASE_URL` | `postgresql+asyncpg://sro_user:sro_dev_password@localhost:5432/sro_app_dev` | `postgresql+asyncpg://sro_user:${POSTGRES_PASSWORD}@postgresql:5432/sro_app` |
| `NEXT_PUBLIC_API_URL` | (ว่าง → relative) | (ว่าง → relative ผ่าน nginx) |
| `BACKEND_URL` | `http://localhost:8000` | `http://backend:8000` (docker network) |
| Protocol | HTTP | HTTPS (nginx + cert) |
| Google Console origins | `http://localhost:3000` | `https://app.kru-platform.com` |

---

## 5. ไฟล์ scripts ที่สร้าง

| ไฟล์ | หน้าที่ |
|------|---------|
| `scripts/dev-db.ps1` / `.sh` | รัน PostgreSQL dev container (port 5432) |
| `scripts/dev-backend.ps1` / `.sh` | รัน uvicorn hot-reload (port 8000) |
| `scripts/dev-frontend.ps1` / `.sh` | รัน Next.js dev (port 3000) |
| `scripts/dev.ps1` / `.sh` | รันครบทั้ง 3 ตัว |
