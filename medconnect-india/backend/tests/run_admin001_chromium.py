"""ADMIN-001-FIX: Real Chromium Playwright E2E against isolated FastAPI + Vite + PostgreSQL 18.4."""

from __future__ import annotations

import asyncio
from contextlib import ExitStack
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND_VITE = ROOT / "frontend-vite"
FRONTEND_NEXT = ROOT / "frontend"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_http(url: str, proc: subprocess.Popen, timeout_s: int = 45) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Process exited early ({proc.returncode}) before {url} became ready")
        try:
            with urlopen(url, timeout=1.5) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Timed out waiting for {url}")


def stop_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def run_e2e() -> None:
    pg_bin = os.environ.get("PG_BINDIR")
    pg_ctl = shutil.which("pg_ctl", path=pg_bin)
    initdb = shutil.which("initdb", path=pg_bin)
    psql = shutil.which("psql", path=pg_bin)
    if not pg_ctl or not initdb or not psql:
        raise SystemExit("PostgreSQL server utilities (pg_ctl, initdb, psql) not found")

    with tempfile.TemporaryDirectory(prefix="aarogen-admin001-e2e-") as temp:
        folder = Path(temp)
        data = folder / "pgdata"
        pwfile = folder / "init-password"
        passwords = {
            r: secrets.token_hex(24)
            for r in (
                "fixture_admin",
                "medconnect_migrator",
                "medconnect_app_user",
                "aarogen_auth_reader",
                "aarogen_notification_worker",
            )
        }
        pwfile.write_text(passwords["fixture_admin"], encoding="ascii")
        try:
            subprocess.run(
                [
                    initdb,
                    "-D",
                    str(data),
                    "-U",
                    "fixture_admin",
                    "-A",
                    "scram-sha-256",
                    "--encoding=UTF8",
                    "--locale=C",
                    "--pwfile",
                    str(pwfile),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        finally:
            pwfile.unlink(missing_ok=True)

        db_port = free_port()
        subprocess.run(
            [
                pg_ctl,
                "-D",
                str(data),
                "-l",
                str(folder / "postgres.log"),
                "-o",
                f"-h 127.0.0.1 -p {db_port}",
                "-w",
                "start",
            ],
            check=True,
        )
        try:
            db_name = "aarogen_auth004_test"
            conn_info = dict(
                host="127.0.0.1",
                port=db_port,
                user="fixture_admin",
                password=passwords["fixture_admin"],
            )
            with psycopg.connect(**conn_info, dbname="postgres", autocommit=True) as db:
                db.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        sql.Identifier(db_name), sql.Identifier("fixture_admin")
                    )
                )

            pg_dir = ROOT / "infrastructure/docker/postgres"
            pg_init_sql = (
                (pg_dir / "init-db.sh")
                .read_text(encoding="utf-8")
                .split("<<'SQL'\n", 1)[1]
                .split("\nSQL", 1)[0]
            ) + "\n" + (pg_dir / "integration-roles.sql").read_text(encoding="utf-8")
            env_psql = os.environ | dict(
                PGPASSWORD=passwords["fixture_admin"],
                POSTGRES_DB=db_name,
                POSTGRES_APP_PASSWORD=passwords["medconnect_app_user"],
                POSTGRES_MIGRATOR_PASSWORD=passwords["medconnect_migrator"],
                POSTGRES_READER_PASSWORD=passwords["aarogen_auth_reader"],
                POSTGRES_WORKER_PASSWORD=passwords["aarogen_notification_worker"],
            )
            subprocess.run(
                [psql, "-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin", "-d", db_name, "-v", "ON_ERROR_STOP=1"],
                input=pg_init_sql,
                text=True,
                env=env_psql,
                check=True,
                stdout=subprocess.DEVNULL,
            )

            migrator_url = (
                f"postgresql+psycopg://medconnect_migrator:{passwords['medconnect_migrator']}"
                f"@127.0.0.1:{db_port}/{db_name}"
            )
            app_url = (
                f"postgresql+psycopg://medconnect_app_user:{passwords['medconnect_app_user']}"
                f"@127.0.0.1:{db_port}/{db_name}"
            )
            backend_env = os.environ.copy()
            backend_env.update(
                ENVIRONMENT="testing",
                DATABASE_URL=app_url,
                MIGRATION_DATABASE_URL=migrator_url,
                POSTGRES_DB=db_name,
                SECRET_KEY=secrets.token_hex(40),
                OTP_PEPPER=secrets.token_hex(40),
                JWT_SECRET=secrets.token_hex(32),
                CSRF_SECRET=secrets.token_hex(32),
                BLIND_INDEX_HMAC_SECRET=secrets.token_hex(32),
                HEALTH_ID_HMAC_SECRET=secrets.token_hex(32),
                ENCRYPTION_MASTER_KEY=secrets.token_hex(32),
                SMS_PROVIDER="mock",
                INTEGRATION_JOB="TEST_ONLY",
                INTEGRATION_READER_GRANTS=str(ROOT / "backend-nest/prisma/auth-reader-grants.sql"),
            )
            subprocess.run(
                [sys.executable, "-m", "app.integration_migrate"],
                cwd=BACKEND,
                env=backend_env,
                check=True,
            )

            # Seed synthetic Admin (with TOTP MFA) and ordinary Patient in disposable DB
            seed_code = """
import asyncio, os, sys
from app.core.database import AsyncSessionLocal
from app.core.mfa import encrypt_totp_secret, generate_totp_secret
from app.core.security import hash_password
from app.models.user import User
from app.models.laboratory import Laboratory
from sqlalchemy import text

async def main():
    secret = generate_totp_secret()
    async with AsyncSessionLocal() as db:
        async with db.begin():
            granter = User(
                email="adm.granter.e2e@example.in",
                password_hash=hash_password("AdminPass123!"),
                full_name="Root Provisioner",
                is_active=True,
                is_platform_admin=True,
            )
            admin = User(
                email="adm.e2e@example.in",
                password_hash=hash_password("AdminPass123!"),
                full_name="Platform Admin E2E",
                is_active=True,
                is_platform_admin=True,
            )
            patient = User(
                email="pat.e2e@example.in",
                password_hash=hash_password("PatientPass123!"),
                full_name="Patient E2E",
                is_active=True,
                is_platform_admin=False,
            )
            lab = Laboratory(
                name="E2E Pending Lab",
                code="E2ELAB1",
                license_number="LIC-E2E-001",
                is_active=False,
            )
            doc_applicant = User(
                email="doc.app.e2e@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Dr Applicant E2E",
                is_doctor=True,
                is_doctor_verified=False,
                is_active=True,
                is_platform_admin=False,
            )
            db.add_all([granter, admin, patient, lab, doc_applicant])
            await db.flush()
            await db.execute(
                text(
                    "INSERT INTO admin_lab_verifications (laboratory_id, submitted_by, status, evidence_ref) "
                    "VALUES (:lid, :sub, 'PENDING', 'NABL-CERT-E2E-1')"
                ),
                {"lid": lab.id, "sub": granter.id},
            )
            await db.execute(
                text(
                    "INSERT INTO admin_doctor_verifications (doctor_user_id, submitted_by, nmc_registration_ref, status) "
                    "VALUES (:did, :did, 'NMC-E2E-9988', 'PENDING')"
                ),
                {"did": doc_applicant.id},
            )
            await db.execute(
                text(
                    "INSERT INTO admin_support_tickets (requester_user_id, requester_role, category, priority, subject, status) "
                    "VALUES (:pid, 'PATIENT', 'BILLING', 'NORMAL', 'E2E Support Ticket', 'OPEN')"
                ),
                {"pid": patient.id},
            )
            await db.execute(
                text(
                    "INSERT INTO admin_privacy_requests (subject_user_id, request_type, reason, status) "
                    "VALUES (:pid, 'EXPORT', 'E2E data export request', 'PENDING')"
                ),
                {"pid": patient.id},
            )
            await db.execute(
                text(
                    "INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled) "
                    "VALUES (:uid, :sec, true)"
                ),
                {"uid": str(admin.id), "sec": encrypt_totp_secret(secret)},
            )
            for cap in (
                "PLATFORM_OVERVIEW",
                "LAB_VERIFICATION",
                "DOCTOR_VERIFICATION",
                "USER_MANAGEMENT",
                "FINANCE_OVERSIGHT",
                "SUPPORT_OPERATIONS",
                "PRIVACY_GOVERNANCE",
                "SECURITY_OPERATIONS",
                "AUDIT_REVIEW",
                "SYSTEM_HEALTH",
            ):
                await db.execute(
                    text(
                        "INSERT INTO admin_role_grants (user_id, capability, granted_by, reason) "
                        "VALUES (:u, :cap, :g, 'ADMIN-001 Chromium E2E')"
                    ),
                    {"u": str(admin.id), "cap": cap, "g": str(granter.id)},
                )
    print(f"TOTP_SECRET={secret}")

if sys.platform == "win32":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
else:
    asyncio.run(main())
"""
            seed_res = subprocess.run(
                [sys.executable, "-c", seed_code],
                cwd=BACKEND,
                env=backend_env,
                capture_output=True,
                text=True,
            )
            if seed_res.returncode != 0:
                raise RuntimeError(f"Seed failed ({seed_res.returncode}):\nSTDOUT:\n{seed_res.stdout}\nSTDERR:\n{seed_res.stderr}")
            totp_secret = ""
            for line in seed_res.stdout.splitlines():
                if line.startswith("TOTP_SECRET="):
                    totp_secret = line.split("=", 1)[1].strip()
            assert totp_secret, "Failed to seed TOTP secret"

            api_port = free_port()
            web_port = free_port()
            api_origin = f"http://127.0.0.1:{api_port}"
            web_origin = f"http://127.0.0.1:{web_port}"

            launch_api = (
                "import asyncio,sys,uvicorn; from app.main import app; "
                f"s=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port={api_port},access_log=False)); "
                "asyncio.run(s.serve(),loop_factory=asyncio.SelectorEventLoop) if sys.platform=='win32' else asyncio.run(s.serve())"
            )
            vite_env = os.environ.copy()
            vite_env["VITE_API_INTERNAL_URL"] = api_origin
            vite_env["NODE_PATH"] = str(FRONTEND_NEXT / "node_modules")

            with ExitStack() as stack:
                api_log = stack.enter_context((folder / "api.log").open("w", encoding="utf-8"))
                web_log = stack.enter_context((folder / "web.log").open("w", encoding="utf-8"))
                api_proc = subprocess.Popen(
                    [sys.executable, "-c", launch_api],
                    cwd=BACKEND,
                    env=backend_env,
                    stdout=api_log,
                    stderr=api_log,
                )
                stack.callback(stop_proc, api_proc)
                wait_http(f"{api_origin}/api/v1/openapi.json", api_proc)

                web_proc = subprocess.Popen(
                    [
                        "node",
                        "node_modules/vite/bin/vite.js",
                        "--mode",
                        "lab002",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(web_port),
                        "--strictPort",
                    ],
                    cwd=FRONTEND_VITE,
                    env=vite_env,
                    stdout=web_log,
                    stderr=web_log,
                )
                stack.callback(stop_proc, web_proc)
                wait_http(f"{web_origin}/login", web_proc)

                import base64, hashlib, hmac, struct

                def totp_now(secret_b32: str) -> str:
                    key = base64.b32decode(secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8))
                    msg = struct.pack(">Q", int(time.time()) // 30)
                    digest = hmac.new(key, msg, hashlib.sha1).digest()
                    offset = digest[-1] & 0x0F
                    code = (struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
                    return f"{code:06d}"

                totp_code = totp_now(totp_secret)
                playwright_script = folder / "admin_e2e.mjs"
                playwright_script.write_text(
                    """
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_PATH);

const web = process.env.E2E_WEB;
const totpCode = process.env.E2E_TOTP;

const browser = await chromium.launch({ headless: true });
try {
  // 1. Unauthenticated /admin -> /login
  const anonCtx = await browser.newContext();
  const anonPage = await anonCtx.newPage();
  await anonPage.goto(`${web}/admin`, { waitUntil: 'networkidle' });
  if (!anonPage.url().includes('/login')) {
    throw new Error(`Expected unauthenticated /admin redirect to /login, got ${anonPage.url()}`);
  }
  await anonCtx.close();

  // 2. Ordinary patient login -> /patient/billing works, /admin is denied/redirected
  const patCtx = await browser.newContext();
  const patPage = await patCtx.newPage();
  await patPage.goto(`${web}/login`, { waitUntil: 'networkidle' });
  await patPage.fill('#login-email', 'pat.e2e@example.in');
  await patPage.fill('#login-password', 'PatientPass123!');
  await patPage.click('button[type="submit"]');
  await patPage.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 15000 });
  await patPage.goto(`${web}/patient/billing`, { waitUntil: 'networkidle' });
  await patPage.waitForSelector('text=/Billing|Invoices|Receipts/i', { timeout: 10000 });
  await patPage.goto(`${web}/admin`, { waitUntil: 'networkidle' });
  if (patPage.url().endsWith('/admin')) {
    const bodyText = await patPage.textContent('body');
    if (bodyText && bodyText.includes('Platform Operations')) {
      throw new Error('Ordinary patient was able to view Platform Operations on /admin!');
    }
  }
  await patCtx.close();

  // 3. Platform Admin login + MFA verify -> /admin, /admin/laboratories, /admin/finance, /admin/security, /admin/health
  const admCtx = await browser.newContext();
  const admPage = await admCtx.newPage();
  const pageErrors = [];
  admPage.on('pageerror', (err) => pageErrors.push(err.message));

  await admPage.goto(`${web}/login`, { waitUntil: 'networkidle' });
  await admPage.fill('#login-email', 'adm.e2e@example.in');
  await admPage.fill('#login-password', 'AdminPass123!');
  await admPage.click('button[type="submit"]');
  await admPage.waitForTimeout(1000);

  // Verify TOTP MFA on session cookie via browser context
  const cookies = await admCtx.cookies();
  const csrf = cookies.find((c) => c.name === 'csrf_token')?.value || '';
  const mfaRes = await admCtx.request.post(`${web}/api/v1/auth/mfa/verify`, {
    headers: { 'X-CSRF-Token': csrf, 'Content-Type': 'application/json' },
    data: { code: totpCode },
  });
  if (mfaRes.status() !== 200) {
    throw new Error(`Admin MFA verify failed with status ${mfaRes.status()}: ${await mfaRes.text()}`);
  }

  // Verify Lab Application: Request Info -> Approve via actual UI buttons
  await admPage.goto(`${web}/admin/laboratories`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E Pending Lab', { timeout: 10000 });
  await admPage.click('button:has-text("Request Info")');
  await admPage.waitForSelector('text=Info Requested recorded.', { timeout: 10000 });
  await admPage.click('button:has-text("Approve")');
  await admPage.waitForSelector('text=Approve Lab recorded.', { timeout: 10000 });

  // Verify Doctor Verification via UI
  await admPage.goto(`${web}/admin/doctors`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=Dr Applicant E2E', { timeout: 10000 });
  await admPage.click('button:has-text("Verify Doctor")');
  await admPage.waitForSelector('text=Verify Doctor recorded.', { timeout: 10000 });

  // Verify Support Ticket Resolve via UI
  await admPage.goto(`${web}/admin/support`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E Support Ticket', { timeout: 10000 });
  await admPage.click('button:has-text("Resolve")');
  await admPage.waitForSelector('text=Resolve Ticket recorded.', { timeout: 10000 });

  // Verify Privacy Request Approve via UI
  await admPage.goto(`${web}/admin/privacy`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E data export request', { timeout: 10000 });
  await admPage.click('button:has-text("Approve Request")');
  await admPage.waitForSelector('text=Approve Privacy Request recorded.', { timeout: 10000 });

  // Verify Finance, Audit Log, and System Health views
  for (const [path, expected] of [
    ['/admin', /Platform Operations|Overview/i],
    ['/admin/finance', /Platform Financial Oversight/i],
    ['/admin/security', /LAB_VERIFICATION_APPROVED/i],
    ['/admin/health', /System & Provider Health/i],
  ]) {
    await admPage.goto(`${web}${path}`, { waitUntil: 'networkidle' });
    await admPage.waitForSelector(`text=${expected}`, { timeout: 10000 });
  }
  if (pageErrors.length > 0) {
    throw new Error(`Admin portal page errors: ${pageErrors.join('; ')}`);
  }
  await admCtx.close();
  console.log('CHROMIUM_ADMIN001_E2E_PASS');
} finally {
  await browser.close();
}
""",
                    encoding="utf-8",
                )
                pw_env = os.environ.copy()
                pw_env["PW_PATH"] = str(FRONTEND_NEXT / "node_modules/playwright/index.js")
                pw_env["E2E_WEB"] = web_origin
                pw_env["E2E_TOTP"] = totp_code
                subprocess.run(
                    ["node", str(playwright_script)],
                    cwd=FRONTEND_VITE,
                    env=pw_env,
                    check=True,
                )
                with psycopg.connect(**conn_info, dbname=db_name) as db_chk:
                    assert db_chk.execute("SELECT is_active FROM laboratories WHERE code='E2ELAB1'").fetchone()[0] is True
                    assert db_chk.execute("SELECT status FROM admin_lab_verifications LIMIT 1").fetchone()[0] == "APPROVED"
                    assert db_chk.execute("SELECT is_doctor_verified FROM users WHERE email='doc.app.e2e@example.in'").fetchone()[0] is True
                    assert db_chk.execute("SELECT status FROM admin_support_tickets LIMIT 1").fetchone()[0] == "RESOLVED"
                    assert db_chk.execute("SELECT status FROM admin_privacy_requests LIMIT 1").fetchone()[0] == "APPROVED"
                print("CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS")
        finally:
            subprocess.run([pg_ctl, "-D", str(data), "-m", "fast", "-w", "stop"], check=True)


if __name__ == "__main__":
    run_e2e()
