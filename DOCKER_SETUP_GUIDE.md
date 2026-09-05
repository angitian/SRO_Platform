# คู่มือการรัน Docker และเริ่มระบบ SRO App V2

## สารบัญ

1. [ข้อกำหนดเบื้องต้น](#ข้อกำหนดเบื้องต้น)
2. [การติดตั้ง Docker](#การติดตั้ง-docker)
3. [การตั้งค่า Environment Variables](#การตั้งค่า-environment-variables)
4. [การสร้างและรัน Docker Containers](#การสร้างและรัน-docker-containers)
5. [การเข้าถึงระบบ](#การเข้าถึงระบบ)
6. [การจัดการ Docker Containers](#การจัดการ-docker-containers)
7. [การแก้ปัญหาที่พบบ่อย](#การแก้ปัญหาที่พบบ่อย)

---

## ข้อกำหนดเบื้องต้น

### ระบบที่รองรับ
- **OS**: Windows 10/11, macOS, Linux (Ubuntu 20.04+)
- **RAM**: ขั้นต่ำ 8GB (แนะนำ 16GB)
- **Disk Space**: ขั้นต่ำ 20GB
- **CPU**: 2 cores ขึ้นไป

### Software ที่ต้องใช้
- Docker Desktop หรือ Docker Engine
- Docker Compose
- Git (สำหรับ clone repository)

---

## การติดตั้ง Docker

### บน Windows

1. **ดาวน์โหลด Docker Desktop**
   ```bash
   เข้าเว็บ: https://www.docker.com/products/docker-desktop/
   ดาวน์โหลดและติดตั้ง Docker Desktop for Windows
   ```

2. **เปิดใช้งาน WSL 2** (ถ้ายังไม่เปิด)
   ```powershell
   # เปิด PowerShell ในฐานะ Administrator
   wsl --install
   ```

3. **รีสตาร์ทเครื่องและเปิด Docker Desktop**

4. **ตรวจสอบการติดตั้ง**
   ```powershell
   docker --version
   docker-compose --version
   ```

### บน macOS

1. **ดาวน์โหลด Docker Desktop**
   ```bash
   เข้าเว็บ: https://www.docker.com/products/docker-desktop/
   ดาวน์โหลดและติดตั้ง Docker Desktop for Mac
   ```

2. **เปิด Docker Desktop และรอให้เริ่มทำงาน**

3. **ตรวจสอบการติดตั้ง**
   ```bash
   docker --version
   docker-compose --version
   ```

### บน Linux (Ubuntu)

1. **ติดตั้ง Docker**
   ```bash
   # อัปเดต package index
   sudo apt-get update

   # ติดตั้ง dependencies
   sudo apt-get install -y \
       ca-certificates \
       curl \
       gnupg \
       lsb-release

   # เพิ่ม Docker's official GPG key
   sudo mkdir -p /etc/apt/keyrings
   curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

   # เพิ่ม Docker repository
   echo \
     "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
     $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

   # ติดตั้ง Docker Engine
   sudo apt-get update
   sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
   ```

2. **เพิ่ม user ให้อยู่ใน docker group**
   ```bash
   sudo usermod -aG docker $USER
   newgrp docker
   ```

3. **ตรวจสอบการติดตั้ง**
   ```bash
   docker --version
   docker compose version
   ```

---

## การตั้งค่า Environment Variables

> **สำคัญ (Closed Beta)**: Production stack อ่านค่าจาก `.env.production` เท่านั้น
> และต้องรัน compose ด้วย `--env-file .env.production` (เพราะ `${VAR}` interpolation
> อ่านจาก env-file ส่วน `env_file:` ใน compose ใช้ตอน runtime)

### 1. Clone Repository

```bash
git clone <repository-url>
cd SRO_app_V2
```

### 2. สร้างไฟล์ .env.production (แนะนำ: ใช้สคริปต์ generate)

```powershell
# Windows — generate secrets + .env.production อัตโนมัติ
powershell -ExecutionPolicy Bypass -File scripts\create-env-production.ps1
```

```bash
# Linux — คัดลอกจาก example แล้วกรอกค่าจริง (หรือเขียนสคริปต์เทียบเท่า)
cp .env.production.example .env.production
nano .env.production
```

ตัวแปรที่ **ต้องตั้งค่า** (compose จะ error ถ้าไม่มี):

| Variable | คำอธิบาย |
|----------|----------|
| `POSTGRES_PASSWORD` | รหัสผ่าน PostgreSQL |
| `POSTGRES_ADMIN_PASSWORD` | รหัสผ่านบัญชี admin เริ่มต้น (`admin@sro.app`) — ใช้ตอน seed ครั้งแรก ≥12 ตัวอักษร |
| `SECRET_KEY` | JWT signing key ≥32 ตัวอักษร |
| `REDIS_PASSWORD` | รหัสผ่าน Redis |
| `BETA_DOMAIN` | Domain จริง (เช่น `beta.kru-platform.com`) — ใช้ใน nginx `server_name` + CSP |

ตัวแปรอื่นที่แนะนำ: `CSRF_SECRET`, `PLATFORM_MASTER_SALT`, `GOOGLE_CLIENT_ID`,
`GOOGLE_CLIENT_SECRET`, `SENTRY_DSN`

**หมายเหตุ**: `.env.production` ถูก gitignore — ห้าม commit ไฟล์นี้เด็ดขาด

### 3. วาง TLS Certificate (จำเป็นสำหรับ nginx)

```bash
# วางไฟล์ cert ลงใน frontend/ssl/ (ไฟล์นี้ถูก gitignore)
mkdir -p frontend/ssl
cp /path/to/fullchain.pem frontend/ssl/fullchain.pem
cp /path/to/privkey.pem   frontend/ssl/privkey.pem
chmod 600 frontend/ssl/privkey.pem
```

- ใช้ cert จริงจาก Let's Encrypt/CA สำหรับ beta
- ถ้าต้องการทดสอบในเครื่องสามารถทำ self-signed ได้:
  ```bash
  openssl req -x509 -nodes -newkey rsa:2048 -days 30 \
    -keyout frontend/ssl/privkey.pem -out frontend/ssl/fullchain.pem \
    -subj "/CN=localhost"
  ```

---

## การสร้างและรัน Docker Containers

> คำสั่งทุกคำสั่งด้านล่างใช้ `docker compose --env-file .env.production` —
> ตัวแปร `${VAR}` ใน compose จะ interpolate จาก `.env.production`

### ขั้นตอนที่ 1: สร้าง Docker Images

```bash
# เข้าไปในโฟลเดอร์ project
cd c:\Users\admin\Downloads\Project\SRO_app_V2

# สร้าง images สำหรับทุก services (docker compose = syntax ใหม่)
docker compose --env-file .env.production build
```

**คำอธิบาย**:
- คำสั่งนี้จะสร้าง Docker images สำหรับ backend และ frontend
- `.dockerignore` ที่ root จะกรอง `backend/venv`, `backend/uploads`, ไฟล์ `.db`
  และ secrets ออกจาก build context — อย่าลบไฟล์นี้
- ใช้เวลาประมาณ 5-15 นาที ขึ้นอยู่กับความเร็วอินเทอร์เน็ตและสเป็คเครื่อง

### ขั้นตอนที่ 2: เริ่มระบบ (Start Services)

```bash
# เริ่มทุก services ใน background
docker compose --env-file .env.production up -d
```

**คำอธิบาย**:
- `-d` = detached mode (รันใน background)
- จะเริ่ม services ทั้งหมด: postgresql, backend, frontend, nginx, postgresql-backup
- Services จะเริ่มตามลำดับ dependency (postgresql → backend → frontend → nginx)
- ถ้า error `Set ... in .env.production` แปลว่าตัวแปร env ยังไม่ครบ — ดูหัวข้อ
  "การตั้งค่า Environment Variables"
- ครั้งแรก volume ใหม่: `02-seed-admin.sh` จะสร้างบัญชี `admin@sro.app` ด้วย
  รหัสจาก `POSTGRES_ADMIN_PASSWORD` (ไม่ใช่รหัส default ที่ฝังตายตัวอีกต่อไป)

### ขั้นตอนที่ 3: ตรวจสอบสถานะ Services

```bash
# ดูสถานะทุก containers
docker-compose ps

# ดู logs ของทุก services
docker-compose logs -f

# ดู logs ของ service เฉพาะ
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgresql
```

### ขั้นตอนที่ 4: รัน Database Migrations (ถ้าจำเป็น)

```bash
# เข้าไปใน backend container
docker-compose exec backend bash

# รัน migrations
cd backend
alembic upgrade head

# ออกจาก container
exit
```

---

## การเข้าถึงระบบ

### Ports ที่ใช้งาน

| Service | Port (Host) | Description |
|---------|-------------|-------------|
| Nginx | 80 | HTTP → redirect ไป HTTPS |
| Nginx | 443 | HTTPS access (ทางเข้าเดียวของระบบ) |
| Backend API | — (internal เท่านั้น) | ไม่ expose สู่ host แล้ว — เข้าผ่าน nginx เท่านั้น |
| Frontend (Next.js) | — (internal เท่านั้น) | ไม่ expose สู่ host แล้ว |
| PostgreSQL | — (internal เท่านั้น) | ไม่ expose สู่ host แล้ว |

> **Security (Closed Beta)**: มีเพียงพอร์ต 80/443 ที่เปิดสู่ภายนอก
> Swagger `/docs` และ `/metrics` ของ backend **ไม่สามารถเข้าถึงจากนอกเครือข่าย** ได้อีกต่อไป

### เข้าถึง Application

1. **เข้าถึงผ่าน Web Browser**
   ```
   https://beta.kru-platform.com        (ตาม BETA_DOMAIN ที่ตั้งไว้)
   https://beta.kru-platform.com/health  (nginx health check)
   https://beta.kru-platform.com/health/api  (backend health ผ่าน proxy)
   ```

2. **เข้าถึง Database (จากใน container เท่านั้น)**

```bash
# เข้าถึง PostgreSQL container
docker compose --env-file .env.production exec postgresql psql -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-sro_app}

# คำสั่งพื้นฐานใน psql
\l                    # แสดง databases
\dt                   # แสดง tables
\q                    # ออกจาก psql
```

---

## การจัดการ Docker Containers

### หยุดระบบ (Stop Services)

```bash
# หยุดทุก services
docker-compose stop

# หยุด service เฉพาะ
docker-compose stop backend
docker-compose stop frontend
```

### เริ่มระบบใหม่ (Start Services)

```bash
# เริ่มทุก services
docker-compose start

# เริ่ม service เฉพาะ
docker-compose start backend
```

### รีสตาร์ทระบบ (Restart Services)

```bash
# รีสตาร์ททุก services
docker-compose restart

# รีสตาร์ท service เฉพาะ
docker-compose restart backend
```

### หยุดและลบ Containers (Down)

```bash
# หยุดและลบ containers แต่เก็บ volumes
docker-compose down

# หยุดและลบ containers และ volumes (ข้อมูลจะหาย!)
docker-compose down -v
```

### สร้างและรันใหม่ (Rebuild)

```bash
# สร้าง images ใหม่และรัน
docker-compose up -d --build

# สร้าง images ใหม่โดยไม่ใช้ cache
docker-compose build --no-cache
docker-compose up -d
```

### ดูข้อมูล Containers

```bash
# ดู containers ทั้งหมด
docker ps -a

# ดู resource usage
docker stats

# ดู disk usage
docker system df
```

### ลบ images และ data ที่ไม่ใช้งาน

```bash
# ลบ images ที่ไม่ใช้งาน
docker image prune -a

# ลบ volumes ที่ไม่ใช้งาน
docker volume prune

# ลบทุกอย่างที่ไม่ใช้งาน
docker system prune -a
```

---

## การแก้ปัญหาที่พบบ่อย

### 1. Port ถูกใช้งานอยู่ (Port already in use)

**ปัญหา**: เกิด error "port is already allocated"

**วิธีแก้**:
```bash
# ตรวจสอบว่า port ถูกใช้โดย process อะไร
# Windows
netstat -ano | findstr :80
netstat -ano | findstr :5432

# หยุด process ที่ใช้ port
taskkill /PID <PID> /F

# หรือเปลี่ยน port ใน docker-compose.yml
```

### 2. Container ไม่สามารถเชื่อมต่อ Database ได้

**ปัญหา**: Backend ไม่สามารถเชื่อมต่อ PostgreSQL

**วิธีแก้**:
```bash
# ตรวจสอบสถานะ postgresql container
docker-compose ps postgresql

# ดู logs ของ postgresql
docker-compose logs postgresql

# ตรวจสอบว่า postgresql healthy หรือยัง
docker-compose ps

# รอให้ postgresql healthy ก่อนเริ่ม backend
docker-compose up -d postgresql
# รอประมาณ 30 วินาที
docker-compose up -d backend
```

### 3. Build ล้มเหลว (Build failed)

**ปัญหา**: Docker build ล้มเหลว

**วิธีแก้**:
```bash
# ลบ cache และสร้างใหม่
docker-compose build --no-cache

# ตรวจสอบ Dockerfile และ dependencies
# ตรวจสอบว่ามีไฟล์ที่จำเป็นครบถ้วน
```

### 4. Out of memory

**ปัญหา**: เครื่องมี memory ไม่เพียงพอ

**วิธีแก้**:
```bash
# ปรับแต่ง Docker Desktop memory limit
# Docker Desktop > Settings > Resources > Memory
# เพิ่ม memory เป็นอย่างน้อย 8GB

# หรือรัน services ทีละตัว
docker-compose up -d postgresql
docker-compose up -d backend
docker-compose up -d frontend
```

### 5. Permission denied (Linux)

**ปัญหา**: Permission denied เมื่อรัน docker

**วิธีแก้**:
```bash
# เพิ่ม user ให้อยู่ใน docker group
sudo usermod -aG docker $USER
newgrp docker

# หรือใช้ sudo
sudo docker-compose up -d
```

### 6. Database connection timeout

**ปัญหา**: Connection timeout เมื่อเชื่อมต่อ database

**วิธีแก้**:
```bash
# ตรวจสอบว่า postgresql container รันอยู่
docker-compose ps postgresql

# รอให้ postgresql พร้อมใช้งาน (ประมาณ 30-60 วินาที)
docker-compose logs -f postgresql

# ตรวจสอบ healthcheck
docker inspect sro-postgresql | grep -A 10 Health
```

### 7. Frontend ไม่สามารถเชื่อมต่อ Backend ได้

**ปัญญหา**: CORS error หรือ connection refused

**วิธีแก้**:
```bash
# ตรวจสอบ environment variables ใน docker-compose.yml
# ตรวจสอบ NEXT_PUBLIC_API_URL และ BACKEND_URL

# ดู logs ของ frontend
docker-compose logs frontend

# ตรวจสอบว่า backend รันอยู่
docker-compose ps backend
```

### 8. ดู Logs และ Debug

```bash
# ดู logs ทั้งหมด
docker-compose logs

# ดู logs แบบ real-time
docker-compose logs -f

# ดู logs ของ service เฉพาะ
docker-compose logs -f backend

# ดู logs ย้อนหลัง 100 บรรทัด
docker-compose logs --tail=100

# ดู logs ตั้งแต่เวลาที่กำหนด
docker-compose logs --since="2024-01-01T00:00:00"
```

### 9. เข้าไปใน Container (Shell access)

```bash
# เข้าไปใน backend container
docker-compose exec backend bash

# เข้าไปใน postgresql container
docker-compose exec postgresql sh

# เข้าไปใน frontend container
docker-compose exec frontend sh
```

### 10. Backup และ Restore Database

```bash
# Backup database (ใช้ POSTGRES_USER ที่ตั้งไว้ใน .env.production)
docker compose --env-file .env.production exec postgresql pg_dump -U ${POSTGRES_USER:-postgres} ${POSTGRES_DB:-sro_app} > backup.sql

# Restore database
docker compose --env-file .env.production exec -T postgresql psql -U ${POSTGRES_USER:-postgres} ${POSTGRES_DB:-sro_app} < backup.sql

# Backup จาก volume
docker run --rm -v sro_app_v2_postgresql_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz /data
```

> มี service `postgresql-backup` ใน compose รันอัตโนมัติทุกวัน 02:00 (เก็บ 7 วัน)

---

## เคล็ดลับเพิ่มเติม

### ตรวจสอบสุขภาพระบบ (Health Check)

```bash
# ตรวจสอบสถานะ containers
docker compose --env-file .env.production ps

# ตรวจสอบ health ผ่าน nginx (backend + DB status)
curl -k https://beta.kru-platform.com/health/api
```

### ดู Resource Usage

```bash
# ดู CPU, Memory, Disk I/O ของ containers
docker stats

# ดู disk usage ของ Docker
docker system df
```

### ล้างข้อมูลทดสอบ (Clean slate)

```bash
# หยุดและลบทุกอย่างรวม volumes
docker-compose down -v

# ลบ images ทั้งหมด
docker rmi $(docker images -q)

# เริ่มใหม่
docker-compose up -d --build
```

### ตั้งค่า Auto-restart

Services ใน docker-compose.yml มีการตั้งค่า `restart: unless-stopped` อยู่แล้ว
ซึ่งจะทำให้ containers เริ่มอัตโนมัติเมื่อ:
- Docker daemon เริ่มทำงาน
- System reboot
- Container crash

---

## สรุปคำสั่งที่ใช้บ่อย

```bash
# เริ่มระบบ
docker compose --env-file .env.production up -d

# หยุดระบบ
docker compose --env-file .env.production stop

# รีสตาร์ทระบบ
docker compose --env-file .env.production restart

# ดูสถานะ
docker compose --env-file .env.production ps

# ดู logs
docker compose --env-file .env.production logs -f

# สร้างใหม่
docker compose --env-file .env.production up -d --build

# ลบ containers
docker compose --env-file .env.production down

# ลบทุกอย่าง (ข้อมูล database หาย!)
docker compose --env-file .env.production down -v
```

---

## Checklist ก่อนเปิด Closed Beta

- [ ] สร้าง `.env.production` (ใช้ `scripts/create-env-production.ps1`) และตั้ง `BETA_DOMAIN`
- [ ] วาง TLS cert จริงใน `frontend/ssl/` (`fullchain.pem` + `privkey.pem`)
- [ ] DNS A record ชี้ไปยัง VPS และ `docker compose --env-file .env.production up -d` ครบทุก service healthy
- [ ] ทดสอบ login ด้วย `admin@sro.app` + `POSTGRES_ADMIN_PASSWORD`
  (รหัส default เดิม `Admin@123456` ถูกถอดออกแล้ว — ไม่ควร login ได้)
- [ ] ทดสอบ `https://<domain>/health/api` → healthy
- [ ] ตรวจว่า `https://<domain>:8000` และ `:3000` และ `:5432` ไม่เปิด (มีแต่ 80/443)
- [ ] ตั้งค่า `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` ถ้าใช้ Google login
- [ ] ทดสอบ E2E ผ่าน proxy (rule 8): `http://<domain>/api/v1/...` ผ่าน nginx

---

## ข้อมูลเพิ่มเติม

- **Docker Documentation**: https://docs.docker.com/
- **Docker Compose Documentation**: https://docs.docker.com/compose/
- **Project Documentation**: ดูในโฟลเดอร์ `docs/`

---

**หมายเหตุสำคัญ**: 
- อย่าลบ volumes ด้วยคำสั่ง `docker-compose down -v` ถ้าไม่แน่ใจ เพราะข้อมูล database จะหายไป
- ควร backup database ก่อนทำการเปลี่ยนแปลงขนาดใหญ่
- ใน production ควรเปลี่ยน passwords และ secret keys จากค่าเริ่มต้น
