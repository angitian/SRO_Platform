# Deployment Guide

## Prerequisites
- Docker and Docker Compose installed
- PostgreSQL database
- Domain name configured
- SSL certificate (optional but recommended)

## Environment Variables

Create `.env.production`:

```env
# Database
# หมายเหตุ: ต้องใช้ postgresql+asyncpg:// สำหรับ async SQLAlchemy (ไม่ใช่ postgresql://)
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/sro_app_v2
POSTGRES_USER=sro_user
POSTGRES_PASSWORD=secure_password
POSTGRES_DB=sro_app_v2

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Frontend
NEXT_PUBLIC_API_URL=https://your-domain.com/api

# Encryption (generate secure keys)
ENCRYPTION_MASTER_KEY=your-encryption-master-key

# Phase 2.1: Cookie Auth
COOKIE_SECURE=true
COOKIE_SAMESITE=lax

# Phase 2.2: CSRF
CSRF_SECRET=GENERATE_A_SECURE_SECRET_HERE

# Phase 2.3: Redis (rate limiting, caching)
REDIS_URL=redis://redis:6379/0

# Phase 3.1: Sentry (error tracking)
SENTRY_DSN=https://xxx@sentry.io/yyy
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0.1
NEXT_PUBLIC_SENTRY_DSN=https://xxx@sentry.io/yyy

# Google OAuth
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
```

## Deployment Steps

### 1. Build Docker Images
```bash
docker-compose -f docker-compose.yml build
```

### 2. Run Database Migrations
```bash
docker-compose run backend alembic upgrade head
```

### 3. Seed Initial Data
```bash
docker-compose run backend python scripts/seed_admin.py
```

### 4. Start Services
```bash
docker-compose -f docker-compose.yml up -d
```

### 5. Configure Nginx (optional)
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:3000;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
    }
}
```

### 6. Enable SSL (recommended)
```bash
certbot --nginx -d your-domain.com
```

## Monitoring

### Check Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Health Checks
```bash
curl https://your-domain.com/api/health
```

## Backup

### Database Backup
```bash
docker-compose exec db pg_dump -U sro_user sro_app_v2 > backup.sql
```

### Restore Backup
```bash
docker-compose exec -T db psql -U sro_user sro_app_v2 < backup.sql
```

## Rollback

If deployment fails:
```bash
docker-compose down
docker-compose -f docker-compose.yml up -d
# Or restore from backup
```

---

## Full Deployment Architecture

### Docker Compose Services

```yaml
# docker-compose.yml includes:
# - postgresql: Database (port 5432)
# - redis: Cache & rate limiter (port 6379)
# - backend: FastAPI app (port 8000)
# - frontend: Next.js app (port 3000)
# - nginx: Reverse proxy (port 80/443)
```

### Service Startup Order

1. **PostgreSQL** — must be healthy before backend starts
2. **Redis** — must be healthy before backend starts (rate limiter & cache)
3. **Backend** — runs migrations on startup, then serves API
4. **Frontend** — builds at runtime or uses prebuilt image
5. **Nginx** — routes `/api/*` to backend, everything else to frontend

### Health Check Endpoints

| Service | Endpoint | Expected |
|---|---|---|
| Backend | `GET /api/health` | `{"status": "ok"}` |
| Frontend | `GET /` | HTTP 200 |
| PostgreSQL | `pg_isready` | accepts connections |
| Redis | `redis-cli ping` | `PONG` |

### Pre-Deployment Checklist

- [ ] `.env.production` created with all required variables
- [ ] `COOKIE_SECURE=true` set (requires HTTPS)
- [ ] `CSRF_SECRET` set to a secure random value
- [ ] `REDIS_URL` points to Redis service
- [ ] `SENTRY_DSN` + `NEXT_PUBLIC_SENTRY_DSN` set (if using Sentry)
- [ ] `GEMINI_API_KEY` set (if using AI narrative features)
- [ ] SSL certificate obtained (Let's Encrypt or custom)
- [ ] Database migrations tested on staging
- [ ] Backup of production database created
- [ ] Rollback plan documented
- [ ] Monitoring alerts configured
- [ ] Domain DNS points to server

### Deployment Steps (Production)

```bash
# 1. SSH to production server
cd /opt/sro-app

# 2. Pull latest code
git pull origin main

# 3. Build images
docker-compose -f docker-compose.yml build --no-cache

# 4. Run migrations
docker-compose run --rm backend alembic upgrade head

# 5. Start services
docker-compose -f docker-compose.yml up -d

# 6. Wait for health checks
sleep 10
curl -f http://localhost:8000/api/health || echo "Backend not ready"
curl -f http://localhost:3000 || echo "Frontend not ready"

# 7. Verify nginx routing
curl -f http://localhost/api/health
curl -f http://localhost/
```

### Post-Deployment Verification

1. **Login test**: Can users log in?
2. **KRU Plugin test**: Does `/plugins/kru` load?
3. **Upload test**: Can teachers upload lesson plans?
4. **Analytics test**: Does hard-stats endpoint return data?
5. **RBAC test**: Are unauthorized requests blocked?

### Log Monitoring

```bash
# Real-time logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Error-only logs
docker-compose logs backend | grep ERROR
docker-compose logs backend | grep 500

# Database slow queries
docker-compose exec postgresql psql -U postgres -d sro_app -c "SELECT query, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"
```

### SSL Renewal (Let's Encrypt)

```bash
# Auto-renewal is configured via certbot
certbot renew --nginx

# Or manual renewal
certbot certonly --nginx -d your-domain.com
docker-compose restart nginx
```
