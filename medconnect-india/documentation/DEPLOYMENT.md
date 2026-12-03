# MedConnect India — Production Deployment & Operations Runbook

This runbook provides complete, production-grade instructions for deploying, managing, monitoring, backing up, and restoring the containerized **MedConnect India** platform on Windows PowerShell and Linux environments.

---

## 1. Architecture Overview

MedConnect India uses a defense-in-depth, dual-network container topology:

```
[ Client Traffic (HTTPS:443 / HTTP:80) ]
                   │
                   ▼
       ┌────────────────────────┐
       │     Nginx Proxy        │ (Ports 80/443 exposed)
       └───────────┬────────────┘
                   │  [public_net: Bridge Network]
        ┌──────────┴──────────┐
        ▼                     ▼
┌───────────────┐     ┌───────────────┐
│ Next.js App   │     │ FastAPI Core  │ (Port 8000 internal)
│ (Port 3000)   │     └───────┬───────┘
└───────────────┘             │  [internal_db_net: Isolated Network]
                              ▼
                      ┌───────────────┐
                      │ PostgreSQL 16 │ (Port 5432 internal only)
                      └───────────────┘
```

### Key Security Controls:
1. **Zero Host Database Exposure:** PostgreSQL is connected solely to `internal_db_net` without publishing ports on the host.
2. **Three-Tier Database Role Separation:**
   - `medconnect_admin`: Superuser used strictly during first-time initialization to install `uuid-ossp` and `pgcrypto`.
   - `medconnect_migrator`: DDL schema owner that runs Alembic migrations.
   - `medconnect_app_user`: DML only (`SELECT`, `INSERT`, `UPDATE`, `DELETE`), strictly `NOSUPERUSER` and `NOBYPASSRLS`.
3. **Non-Root Execution:** All application containers run as unprivileged users (`UID 10001` for backend, `UID 1001` for frontend).
4. **Nginx Edge Security:** TLS 1.2/1.3 termination, rate limiting, request size limits (15MB), HSTS, and Content-Security-Policy (CSP).

---

## 2. Prerequisites

1. **Docker Engine & Docker Compose:** Docker Desktop for Windows or Docker Engine 24+ on Linux.
2. **OpenSSL:** Available in system PATH for generating development TLS certificates.
3. **PowerShell 5.1+ / PowerShell Core 7+:** For Windows administrative scripts.

---

## 3. Step-by-Step Deployment Guide (Windows PowerShell)

### Step 3.1: Environment File Configuration
Copy `.env.example` to `.env` and generate cryptographically secure random secrets:

```powershell
# Navigate to project root
cd "D:\minor project\Abhi\medconnect-india"

# Copy template
Copy-Item .env.example .env

# Generate random 256-bit secrets via OpenSSL
$SecretKey = openssl rand -hex 32
$AdminPw = openssl rand -hex 16
$MigratorPw = openssl rand -hex 16
$AppPw = openssl rand -hex 16

# Replace secrets in .env
(Get-Content .env) `
    -replace 'replace_with_64_character_hex_key_generated_via_openssl', $SecretKey `
    -replace 'replace_with_strong_admin_password_random_32_chars', $AdminPw `
    -replace 'replace_with_strong_migrator_password_random_32_chars', $MigratorPw `
    -replace 'replace_with_strong_app_user_password_random_32_chars', $AppPw |
    Set-Content .env
```

### Step 3.2: Generate Development TLS Certificates
Generate self-signed SSL/TLS certificates for local HTTPS termination:

```powershell
# Execute certificate generator script
& "infrastructure\docker\nginx\generate-certs.ps1"
```
*Note: For production, mount official CA certificates (e.g., Let's Encrypt / DigiCert) into `infrastructure/docker/nginx/certs/medconnect.crt` and `medconnect.key`.*

### Step 3.3: Build & Start Container Stack
Build multi-stage Docker images and launch the services in detached mode:

```powershell
docker compose -f infrastructure/docker/docker-compose.yml up -d --build
```

### Step 3.4: Verify Service Health & Container Status
Check health statuses across all 4 services:

```powershell
docker compose -f infrastructure/docker/docker-compose.yml ps
```
*All services (`postgres`, `backend`, `frontend`, `nginx`) should report `healthy`.*

### Step 3.5: Run In-Container Alembic Migrations (If Not Auto-Applied)
```powershell
docker compose -f infrastructure/docker/docker-compose.yml exec backend alembic upgrade head
```

### Step 3.6: Verify Database Row-Level Security (RLS) in Container
Confirm that all 10 tenant-owned tables enforce RLS:

```powershell
docker compose -f infrastructure/docker/docker-compose.yml exec postgres psql -U medconnect_admin -d medconnect_db -c "
SELECT relname, relrowsecurity, relforcerowsecurity 
FROM pg_class 
WHERE relname IN ('lab_patient_records', 'test_catalog', 'test_orders', 'samples', 'test_results', 'diagnostic_reports', 'reagent_items', 'reagent_lots', 'qc_lots', 'qc_runs')
ORDER BY relname;
"
```
*Expected: All tables must show `relrowsecurity: t` and `relforcerowsecurity: t`.*

---

## 4. Operational Runbook & Maintenance

### A. Live Container Logs
```powershell
# Follow all container logs
docker compose -f infrastructure/docker/docker-compose.yml logs -f

# Follow backend API logs
docker compose -f infrastructure/docker/docker-compose.yml logs -f backend

# Follow Nginx access & error logs
docker compose -f infrastructure/docker/docker-compose.yml logs -f nginx
```

### B. Run Automated Test Suite Inside Container
Execute the complete 28-test security and clinical suite inside the running backend container:

```powershell
docker compose -f infrastructure/docker/docker-compose.yml exec backend python -m pytest -v
```

### C. Automated Database Backup (Zero-Downtime)
```powershell
$BackupDate = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = "backup_medconnect_$BackupDate.sql.gz"

docker compose -f infrastructure/docker/docker-compose.yml exec -T postgres `
    pg_dump -U medconnect_admin -d medconnect_db --clean --if-exists | gzip > $BackupFile

Write-Host "Backup created: $BackupFile"
```

### D. Database Restore from Backup
```powershell
$BackupFile = "backup_medconnect_YYYYMMDD_HHMMSS.sql.gz"

gunzip -c $BackupFile | docker compose -f infrastructure/docker/docker-compose.yml exec -T postgres `
    psql -U medconnect_admin -d medconnect_db
```

### E. Graceful Shutdown & Teardown
```powershell
# Stop containers without removing persistent data volumes:
docker compose -f infrastructure/docker/docker-compose.yml down

# Stop containers AND purge persistent volumes (DESTRUCTIVE - Development only):
docker compose -f infrastructure/docker/docker-compose.yml down -v
```

---

## 5. Production Let's Encrypt TLS Provisioning

For a public cloud deployment (AWS EC2, Azure VM, DigitalOcean):
1. Point your domain DNS `A` records (e.g. `api.medconnect.in`, `app.medconnect.in`) to the public IP.
2. Run Certbot in standalone or webroot mode:
   ```bash
   certbot certonly --webroot -w /var/www/certbot \
       -d app.medconnect.in \
       --email ops@medconnect.in --agree-tos --no-eff-email
   ```
3. Mount the issued certificate into the Nginx container:
   - Certificate: `/etc/letsencrypt/live/app.medconnect.in/fullchain.pem` -> `/etc/nginx/certs/medconnect.crt`
   - Private Key: `/etc/letsencrypt/live/app.medconnect.in/privkey.pem` -> `/etc/nginx/certs/medconnect.key`
4. HSTS and TLS 1.3 in `nginx.conf` will automatically provide an A+ SSL Labs rating.
