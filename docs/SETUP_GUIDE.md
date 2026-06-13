# SRO App - Setup & Installation Guide

## Table of Contents
- [Prerequisites](#prerequisites)
- [Docker Setup (Recommended)](#docker-setup-recommended)
- [Local Development Setup](#local-development-setup)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

- **Docker** >= 20.10
- **Docker Compose** >= 2.0
- **Git**

### Optional (for local development)

- **Node.js** >= 18.0.0
- **Python** >= 3.10
- **PostgreSQL** >= 15

---

## Docker Setup (Recommended)

This is the recommended method for production and easy local testing.

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/sro-app.git
cd sro-app
```

### Step 2: Configure Environment Variables

Create `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database Configuration
POSTGRES_DB=sro_app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here

# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# Application Configuration
NODE_ENV=production
```

**⚠️ Security Warning:** Change `POSTGRES_PASSWORD` to a strong password before deploying to production.

### Step 3: Build and Start Services

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Check service status
docker-compose ps
```

### Step 4: Access the Application

Once all services are running:

- **Frontend**: http://localhost (via Nginx)
- **Frontend (direct)**: http://localhost:3000
- **PostgreSQL**: localhost:5432

### Step 5: Initial Setup

1. Open http://localhost in your browser
2. Register a new user account
3. Complete the initial setup wizard

---

## Local Development Setup

Use this method if you want to develop locally without Docker.

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/sro-app.git
cd sro-app
```

### Step 2: Install PostgreSQL

**Windows:**
```bash
# Download and install from https://www.postgresql.org/download/windows/
# Or use Chocolatey
choco install postgresql
```

**macOS:**
```bash
# Using Homebrew
brew install postgresql@15
brew services start postgresql@15
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start
```

### Step 3: Create Database

```bash
# Connect to PostgreSQL
psql -U postgres

# In PostgreSQL prompt
CREATE DATABASE sro_app;
\q
```

### Step 4: Install Frontend Dependencies

```bash
cd frontend
npm install
```

### Step 5: Configure Frontend Environment

```bash
# Create .env.local file
cp .env.example .env.local
```

Edit `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=sro_app
```

### Step 6: Install Backend Dependencies (if applicable)

```bash
cd backend
pip install -r requirements.txt
```

### Step 7: Start Development Servers

**Terminal 1 - Frontend:**
```bash
cd frontend
npm run dev
```

Frontend will be available at http://localhost:3000

**Terminal 2 - Backend (if applicable):**
```bash
cd backend
python run.py
```

Backend will be available at http://localhost:8000

---

## Verification

### Check Docker Services

```bash
docker-compose ps
```

Expected output:
```
NAME                  STATUS
sro-postgresql        Up (healthy)
sro-frontend          Up
sro-nginx             Up
sro-postgresql-backup Up
```

### Check Application Health

1. Open http://localhost in your browser
2. You should see the login page
3. Test registration and login functionality

### Check Database Connection

```bash
# Using Docker
docker exec -it sro-postgresql psql -U postgres -d sro_app -c "SELECT version();"

# Using local PostgreSQL
psql -U postgres -d sro_app -c "SELECT version();"
```

---

## Docker Commands Reference

### Starting Services

```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d postgresql

# Start with build
docker-compose up -d --build
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Stop specific service
docker-compose stop frontend
```

### Viewing Logs

```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs postgresql

# Follow logs in real-time
docker-compose logs -f
```

### Managing Volumes

```bash
# List volumes
docker volume ls

# Remove specific volume
docker volume rm sro-app_postgresql_data

# Backup database volume
docker run --rm -v sro-app_postgresql_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres-backup.tar.gz /data
```

### Rebuilding Services

```bash
# Rebuild specific service
docker-compose build frontend

# Rebuild and restart
docker-compose up -d --build frontend

# Force rebuild without cache
docker-compose build --no-cache frontend
```

---

## Troubleshooting

### Port Already in Use

**Problem:** Port 3000, 5432, or 80 is already in use.

**Solution:**
```bash
# Find process using the port
# Windows
netstat -ano | findstr :3000

# macOS/Linux
lsof -i :3000

# Kill the process or change the port in docker-compose.yml
```

### Database Connection Failed

**Problem:** Frontend cannot connect to PostgreSQL.

**Solution:**
```bash
# Check PostgreSQL status
docker-compose ps postgresql

# View PostgreSQL logs
docker-compose logs postgresql

# Restart PostgreSQL
docker-compose restart postgresql

# Check if database was created
docker exec -it sro-postgresql psql -U postgres -d sro_app -c "\dt"
```

### Frontend Build Failed

**Problem:** Frontend container fails to build.

**Solution:**
```bash
# Check build logs
docker-compose logs frontend

# Rebuild without cache
docker-compose build --no-cache frontend

# Check if node_modules are properly installed
docker exec -it sro-frontend npm install
```

### Container Keeps Restarting

**Problem:** Container is in restart loop.

**Solution:**
```bash
# Check container logs
docker-compose logs <service-name>

# Check resource usage
docker stats

# Increase memory limits in docker-compose.yml if needed
```

### Permission Issues (Linux)

**Problem:** Permission denied errors on Linux.

**Solution:**
```bash
# Fix permissions for volumes
sudo chown -R $USER:$USER ./frontend
sudo chown -R $USER:$USER ./scripts
```

### Nginx Configuration Errors

**Problem:** Nginx fails to start or proxy errors.

**Solution:**
```bash
# Check nginx configuration syntax
docker exec sro-nginx nginx -t

# View nginx logs
docker-compose logs nginx

# Check if nginx.conf is properly mounted
docker exec sro-nginx cat /etc/nginx/nginx.conf
```

### Backup Service Not Working

**Problem:** Backup service not creating backups.

**Solution:**
```bash
# Check backup service logs
docker-compose logs postgresql-backup

# Verify backup script permissions
docker exec sro-postgresql-backup ls -la /backup.sh

# Manually test backup
docker exec sro-postgresql-backup /backup.sh
```

---

## Production Deployment

### Security Checklist

Before deploying to production:

- [ ] Change all default passwords
- [ ] Use environment variables for secrets
- [ ] Enable HTTPS (SSL certificates)
- [ ] Configure firewall rules
- [ ] Set up regular backups
- [ ] Enable monitoring and logging
- [ ] Review and update nginx.conf for production
- [ ] Remove or secure development tools

### Environment Variables for Production

```env
# Database
POSTGRES_PASSWORD=<strong_password>

# Application
NODE_ENV=production
NEXT_PUBLIC_API_URL=https://your-domain.com
NEXT_PUBLIC_WS_URL=wss://your-domain.com/ws

# SSL/TLS (configure in nginx.conf)
SSL_CERT_PATH=/etc/nginx/ssl/cert.pem
SSL_KEY_PATH=/etc/nginx/ssl/key.pem
```

### SSL Certificate Setup

```bash
# Create SSL directory
mkdir -p frontend/ssl

# Copy your certificates
cp your-cert.pem frontend/ssl/cert.pem
cp your-key.pem frontend/ssl/key.pem

# Update nginx.conf to use SSL
```

### Scaling Services

```bash
# Scale frontend to multiple instances
docker-compose up -d --scale frontend=3

# Update nginx.conf for load balancing
```

---

## Maintenance

### Regular Maintenance Tasks

**Daily:**
- Check service health
- Review error logs
- Verify backup completion

**Weekly:**
- Review storage usage
- Check performance metrics
- Update dependencies if needed

**Monthly:**
- Test backup restoration
- Review security logs
- Update SSL certificates (if needed)

### Updating the Application

```bash
# Pull latest changes
git pull origin main

# Rebuild and restart
docker-compose down
docker-compose pull
docker-compose up -d --build
```

---

## Support

For additional help:
- Email: support@sro-app.com
- Documentation: `/docs/`
- Issues: GitHub Issues
