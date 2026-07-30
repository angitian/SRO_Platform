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

### 1. Clone Repository

```bash
git clone <repository-url>
cd SRO_app_V2
```

### 2. สร้างไฟล์ .env

```bash
# คัดลอกไฟล์ .env.example
cp .env.example .env

# แก้ไขไฟล์ .env ตามความต้องการ
nano .env  # หรือใช้ text editor อื่น
```

### 3. ตั้งค่า Environment Variables ที่สำคัญ

แก้ไขไฟล์ `.env` ดังนี้:

```env
# Database Settings
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD_HERE@postgresql:5432/sro_app
DATABASE_HOST=postgresql
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=YOUR_PASSWORD_HERE
DATABASE_NAME=sro_app

# Security Settings
SECRET_KEY=your-secret-key-change-in-production

# AI Model API Keys (ถ้ามี)
OPENAI_API_KEY=your-openai-api-key-here
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Application Settings
DEBUG=false
LOG_LEVEL=INFO
```

**หมายเหตุ**: ค่าด้านบนคือค่าเริ่มต้นจาก docker-compose.yml สามารถเปลี่ยนแปลงได้ตามความเหมาะสม

---

## การสร้างและรัน Docker Containers

### ขั้นตอนที่ 1: สร้าง Docker Images

```bash
# เข้าไปในโฟลเดอร์ project
cd c:\Users\admin\Downloads\Project\SRO_app_V2

# สร้าง images สำหรับทุก services
docker-compose build
```

**คำอธิบาย**:
- คำสั่งนี้จะสร้าง Docker images สำหรับ backend และ frontend
- ใช้เวลาประมาณ 5-15 นาที ขึ้นอยู่กับความเร็วอินเทอร์เน็ตและสเป็คเครื่อง

### ขั้นตอนที่ 2: เริ่มระบบ (Start Services)

```bash
# เริ่มทุก services ใน background
docker-compose up -d
```

**คำอธิบาย**:
- `-d` = detached mode (รันใน background)
- จะเริ่ม services ทั้งหมด: postgresql, backend, frontend, nginx, postgresql-backup
- Services จะเริ่มตามลำดับ dependency (postgresql → backend → frontend → nginx)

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

| Service | Port | Description |
|---------|------|-------------|
| Frontend (Nginx) | 80 | HTTP access |
| Frontend (Nginx) | 443 | HTTPS access |
| Backend API | 8000 | FastAPI backend |
| Frontend (Direct) | 3000 | Next.js frontend |
| PostgreSQL | 5432 | Database |

### เข้าถึง Application

1. **เข้าถึงผ่าน Web Browser**
   ```
   http://localhost
   หรือ
   http://localhost:80
   ```

2. **เข้าถึง Backend API โดยตรง**
   ```
   http://localhost:8000
   http://localhost:8000/docs  (Swagger UI)
   http://localhost:8000/health  (Health check)
   ```

3. **เข้าถึง Frontend โดยตรง**
   ```
   http://localhost:3000
   ```

### เข้าถึง Database

```bash
# เข้าถึง PostgreSQL container
docker-compose exec postgresql psql -U postgres -d sro_app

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
# Backup database
docker-compose exec postgresql pg_dump -U postgres sro_app > backup.sql

# Restore database
docker-compose exec -T postgresql psql -U postgres sro_app < backup.sql

# Backup จาก volume
docker run --rm -v sro_app_v2_postgresql_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz /data
```

---

## เคล็ดลับเพิ่มเติม

### ตรวจสอบสุขภาพระบบ (Health Check)

```bash
# ตรวจสอบ health endpoint
curl http://localhost:8000/health

# ตรวจสอบสถานะ containers
docker-compose ps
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
docker-compose up -d

# หยุดระบบ
docker-compose stop

# รีสตาร์ทระบบ
docker-compose restart

# ดูสถานะ
docker-compose ps

# ดู logs
docker-compose logs -f

# สร้างใหม่
docker-compose up -d --build

# ลบ containers
docker-compose down

# ลบทุกอย่าง
docker-compose down -v
```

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
