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
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.mfa import encrypt_totp_secret, generate_totp_secret
from app.core.security import hash_password
from app.models.user import User
from app.models.laboratory import Laboratory
from sqlalchemy import text

async def main():
    secret = generate_totp_secret()
    manager_secret = generate_totp_secret()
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
            manager = User(
                email="manager.e2e@example.in",
                full_name="Limited Manager E2E",
                password_hash=hash_password(os.environ["TEST_ONLY_MANAGER_PASSWORD"]),
                is_active=True,
                is_platform_admin=True,
            )
            db.add_all([granter, admin, patient, lab, doc_applicant, manager])
            await db.flush()
            await db.execute(
                text("INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled) "
                     "VALUES (:uid, :sec, true)"),
                {"uid": str(manager.id), "sec": encrypt_totp_secret(manager_secret)},
            )
            await db.execute(
                text("INSERT INTO admin_role_grants (user_id, capability, granted_by, reason) "
                     "VALUES (:u, 'USER_MANAGEMENT', :g, 'TEST ONLY limited manager')"),
                {"u": str(manager.id), "g": str(granter.id)},
            )
            await set_tenant_context(db, lab.id)
            site = await db.scalar(text(
                "INSERT INTO branch_sandbox.laboratory_branches "
                "(id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at) "
                "VALUES (gen_random_uuid(), :lab, 'E2E1', 'TEST ONLY Site', 'INACTIVE', 'TEST ONLY', false, 1, now()) RETURNING id"
            ), {"lab": lab.id})
            await db.execute(text(
                "INSERT INTO admin_branch_verifications (id,laboratory_id,branch_id,submitted_by,status,evidence_ref) "
                "VALUES (gen_random_uuid(), :lab, :site, :applicant, 'PENDING','TEST ONLY site')"
            ), {"lab": lab.id, "site": site, "applicant": patient.id})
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
                "BRANCH_VERIFICATION",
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
    print(f"MANAGER_TOTP={manager_secret}")

if sys.platform == "win32":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
else:
    asyncio.run(main())
"""
            manager_password = secrets.token_urlsafe(24) + "aZ8!"
            seed_res = subprocess.run(
                [sys.executable, "-c", seed_code],
                cwd=BACKEND,
                env={**backend_env, "TEST_ONLY_MANAGER_PASSWORD": manager_password},
                capture_output=True,
                text=True,
            )
            if seed_res.returncode != 0:
                raise RuntimeError(f"Administrative fixture setup failed ({seed_res.returncode})")
            totp_secret = manager_totp = ""
            for line in seed_res.stdout.splitlines():
                if line.startswith("TOTP_SECRET="):
                    totp_secret = line.split("=", 1)[1].strip()
                elif line.startswith("MANAGER_TOTP="):
                    manager_totp = line.split("=", 1)[1].strip()
            assert totp_secret and manager_totp and manager_totp != totp_secret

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

                playwright_script = folder / "admin_e2e.mjs"
                playwright_script.write_text(
                    """
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_PATH);

const web = process.env.E2E_WEB;
import { createInterface } from 'node:readline/promises';

const browser = await chromium.launch({ headless: true });
try {
  // 1. Unauthenticated /admin -> /login
  const anonCtx = await browser.newContext();
  const anonPage = await anonCtx.newPage();
  await anonPage.goto(`${web}/admin`, { waitUntil: 'networkidle' });
  await anonPage.waitForURL(u => u.pathname === '/login');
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
  // Keep the ordinary session for a server-side negative approval check.

  // 3. Platform Admin login + MFA verify -> /admin, /admin/laboratories, /admin/finance, /admin/security, /admin/health
  const admCtx = await browser.newContext();
  const admPage = await admCtx.newPage();
  const pageErrors = [];
  admPage.on('pageerror', (err) => pageErrors.push(err.message));

  await admPage.goto(`${web}/login`, { waitUntil: 'networkidle' });
  await admPage.fill('#login-email', 'adm.e2e@example.in');
  await admPage.fill('#login-password', 'AdminPass123!');
  const loginResponse = admPage.waitForResponse(r =>
    r.request().method() === 'POST' && new URL(r.url()).pathname.endsWith('/auth/login'));
  await admPage.click('button[type="submit"]');
  if (!(await loginResponse).ok()) throw new Error('Admin login failed');
  const prompt = createInterface({ input: process.stdin });
  const nextCode = prompt.question('');
  console.log('TEST_ONLY_MFA_READY');
  const totpCode = await nextCode;

  // Verify TOTP MFA on session cookie via browser context
  const cookies = await admCtx.cookies();
  const csrf = cookies.find((c) => c.name === 'csrf_token')?.value || '';
  const mfaRes = await admCtx.request.post(`${web}/api/v1/auth/mfa/verify`, {
    headers: { 'X-CSRF-Token': csrf, 'Content-Type': 'application/json' },
    data: { code: totpCode },
  });
  if (mfaRes.status() !== 200) {
    throw new Error(`Admin MFA verify failed with status ${mfaRes.status()}`);
  }

  admPage.on('dialog', async dialog => {
    if (dialog.type() === 'confirm' && dialog.message().includes('TEST ONLY')) await dialog.accept();
    else await dialog.dismiss();
  });
  const reason = async (root = admPage) =>
    root.getByLabel("Decision or audit reason").fill("TEST ONLY independent decision");
  // Verify Lab Application: Request Info -> Approve via actual UI buttons
  await admPage.goto(`${web}/admin/laboratories`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E Pending Lab', { timeout: 10000 });
  await reason();
  await admPage.click('button:has-text("Request Info")');
  await admPage.waitForSelector('text=Info Requested recorded.', { timeout: 10000 });
  await reason();
  await admPage.click('button:has-text("Approve")');
  await admPage.waitForSelector('text=Approve Lab recorded.', { timeout: 10000 });

  // Verify Doctor Verification via UI
  await admPage.goto(`${web}/admin/doctors`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=Dr Applicant E2E', { timeout: 10000 });
  await reason();
  await admPage.click('button:has-text("Verify Doctor")');
  await admPage.waitForSelector('text=Verify Doctor recorded.', { timeout: 10000 });

  // Verify Support Ticket Resolve via UI
  await admPage.goto(`${web}/admin/support`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E Support Ticket', { timeout: 10000 });
  await reason();
  await admPage.click('button:has-text("Resolve")');
  await admPage.waitForSelector('text=Resolve Ticket recorded.', { timeout: 10000 });

  // Verify Privacy Request Approve via UI
  await admPage.goto(`${web}/admin/privacy`, { waitUntil: 'networkidle' });
  await admPage.waitForSelector('text=E2E data export request', { timeout: 10000 });
  await reason();
  await admPage.click('button:has-text("Approve Request")');
  await admPage.waitForSelector('text=Approve Privacy Request recorded.', { timeout: 10000 });

  await admPage.goto(web+'/admin/branches');
  await reason();
  const application = await admPage.locator('[data-admin-row]').getAttribute('data-admin-row');
  if (!application || !/^[a-f0-9-]{36}$/.test(application)) throw Error('Missing branch application');
  const decisionUrl = web+'/api/v1/admin/branches/applications/'+application+'/decide';
  const ordinaryCsrf = (await patCtx.cookies()).find(c=>c.name==='csrf_token')?.value;
  if (!ordinaryCsrf) throw Error('Ordinary test session unavailable');
  const forbidden = await patCtx.request.post(decisionUrl,{
    headers: {'X-CSRF-Token':ordinaryCsrf, 'Origin': web},
    data: {action:'APPROVED',decision_note:'TEST ONLY unauthorized decision'},
  });
  if (forbidden.status() !== 403) throw Error('Unauthorised branch approval returned '+forbidden.status());
  await patCtx.close();
  const stale = await admCtx.newPage();
  stale.on('dialog', async dialog=>{
    if (dialog.type()==='confirm' && dialog.message().includes('TEST ONLY')) await dialog.accept();
    else await dialog.dismiss();
  });
  await stale.goto(web+'/admin/branches');
  await reason(stale);
  await stale.getByRole('button',{name:'Approve Branch'}).waitFor();
  await admPage.getByRole('button',{name:'Approve Branch'}).click();
  await admPage.getByText('Approve Branch recorded.').waitFor();
  await admPage.getByText('APPROVED',{exact:true}).waitFor();
  const duplicate = stale.waitForResponse(r=>r.url()===decisionUrl && r.request().method()==='POST');
  await stale.getByRole('button',{name:'Approve Branch'}).click();
  if ((await duplicate).status() !== 409) throw Error('Stale branch approval accepted');
  await stale.close();
  console.log('CHROMIUM_ADMIN001_FORBIDDEN_AND_STALE_PASS');
  await admPage.goto(web+'/admin/users');
  await admPage.getByPlaceholder('Search records...').fill('Patient E2E');
  const row = name => admPage.locator('[data-admin-row]').filter({hasText:name});
  for (const [label,notice] of [['Revoke Sessions','Revoke Sessions'],['Suspend','Suspend User'],['Reinstate','Reinstate User']]) {
    const target = row('Patient E2E');
    await reason(target);
    await target.getByRole('button',{name:label,exact:true}).click();
    await admPage.getByText(notice+' recorded.').waitFor();
  }
  await admPage.getByPlaceholder('Search records...').fill('');
  const self = row('Platform Admin E2E');
  await reason(self);
  const selfReply = admPage.waitForResponse(r=>r.url().includes('/admin/users/') &&
    r.url().endsWith('/status') && r.request().method()==='POST');
  await self.getByRole('button',{name:'Suspend',exact:true}).click();
  if ((await selfReply).status() !== 403) throw Error('Administrator self suspension accepted');
  await admPage.goto(web+'/admin/users');
  console.log('CHROMIUM_ADMIN001_PROTECTED_SELF_PASS');
  for (const [name,deny] of [['Platform Admin E2E',true],['Root Provisioner',false]]) {
    const target = row(name);
    await reason(target);
    await target.getByLabel('Administrative capability').selectOption('SYSTEM_HEALTH');
    const reply = admPage.waitForResponse(r=>r.url().endsWith('/admin/grants') && r.request().method()==='POST');
    await target.getByRole('button',{name:'Grant capability'}).click();
    if ((await reply).status() !== (deny?403:200)) throw Error('Grant authorization mismatch');
    if (deny) await admPage.locator('[role=alert]').first().waitFor();
    else await admPage.getByText('Grant capability recorded.').waitFor();
  }
  await admPage.goto(web+'/admin/grants');
  const grant = row('Root Provisioner').filter({hasText:'SYSTEM_HEALTH'});
  await reason(grant);
  await grant.getByRole('button',{name:'Revoke Grant'}).click();
  await admPage.getByText('Revoke Capability recorded.').waitFor();
  console.log('CHROMIUM_BRANCH_USER_GRANT_PASS');

  // Independent MFA-authenticated user manager with no security grant.
  const limitedCtx = await browser.newContext();
  const limited = await limitedCtx.newPage();
  limited.on('pageerror', err => pageErrors.push(err.message));
  limited.on('dialog', async dialog => {
    if (dialog.type() === 'confirm' && dialog.message().includes('TEST ONLY')) await dialog.accept();
    else await dialog.dismiss();
  });
  await limited.goto(web+'/login', {waitUntil:'networkidle'});
  await limited.fill('#login-email', 'manager.e2e@example.in');
  await limited.fill('#login-password', process.env.TEST_ONLY_MANAGER_PASSWORD);
  const limitedLogin = limited.waitForResponse(r => r.url().endsWith('/auth/login') &&
    r.request().method() === 'POST');
  await limited.click('button[type="submit"]');
  if (!(await limitedLogin).ok()) throw Error('Limited manager login failed');
  const nextManagerCode = prompt.question('');
  console.log('TEST_ONLY_MANAGER_MFA_READY');
  const managerCode = await nextManagerCode;
  prompt.close();
  const managerCsrf = (await limitedCtx.cookies()).find(c => c.name === 'csrf_token')?.value;
  const managerMfa = await limitedCtx.request.post(web+'/api/v1/auth/mfa/verify', {
    headers: {'X-CSRF-Token':managerCsrf}, data: {code:managerCode},
  });
  if (managerMfa.status() !== 200) throw Error('Limited manager MFA failed');
  for (const [label, suffix] of [['Suspend','/status'], ['Revoke Sessions','/revoke-sessions']]) {
    await limited.goto(web+'/admin/users');
    const target = limited.locator('[data-admin-row]').filter({hasText:'Platform Admin E2E'});
    await reason(target);
    const reply = limited.waitForResponse(r => r.url().includes('/admin/users/') &&
      r.url().endsWith(suffix) && r.request().method() === 'POST');
    await target.getByRole('button',{name:label,exact:true}).click();
    if ((await reply).status() !== 403) throw Error('Protected administrator operation accepted');
    await limited.locator('[role=alert]').first().waitFor();
  }
  await limitedCtx.close();
  console.log('CHROMIUM_ADMIN001_PROTECTED_PEER_PASS');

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
                pw_env["TEST_ONLY_MANAGER_PASSWORD"] = manager_password
                # Supply a fresh proof only after the real browser login completes.
                with subprocess.Popen(
                    ["node", str(playwright_script)], cwd=FRONTEND_VITE, env=pw_env,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                ) as browser:
                    supplied = set()
                    factors = {"TEST_ONLY_MFA_READY": totp_secret, "TEST_ONLY_MANAGER_MFA_READY": manager_totp}
                    for line in browser.stdout:
                        marker = line.strip()
                        if marker in factors and marker not in supplied:
                            supplied.add(marker)
                            print(totp_now(factors[marker]), file=browser.stdin, flush=True)
                            if supplied == factors.keys():
                                browser.stdin.close()
                        else:
                            print(line, end="")
                    if browser.wait(timeout=15) or supplied != factors.keys():
                        raise AssertionError("Chromium admin acceptance failed")
                with psycopg.connect(**conn_info, dbname=db_name) as db_chk:
                    assert db_chk.execute("SELECT is_active FROM users WHERE full_name='Platform Admin E2E'").fetchall()==[(True,)]
                    def check_protected_admin(connection):
                        assert connection.execute("""SELECT u.is_active, bool_and(NOT s.is_revoked)
                            FROM users u JOIN user_sessions s ON s.user_id=u.id
                            WHERE u.full_name='Platform Admin E2E' GROUP BY u.id""").fetchall() == [(True, True)]
                        assert connection.execute("""SELECT g.capability FROM admin_role_grants g
                            JOIN users u ON u.id=g.user_id WHERE u.full_name='Limited Manager E2E'
                            AND g.revoked_at IS NULL""").fetchall() == [('USER_MANAGEMENT',)]
                        assert connection.execute("""SELECT actor.full_name, a.action, a.outcome
                            FROM admin_audit_logs a JOIN users actor ON actor.id=a.actor_id
                            JOIN users target ON target.id::text=a.target_id
                            WHERE target.full_name='Platform Admin E2E' AND a.target_type='USER'
                            AND a.action IN ('ADMIN_USER_STATUS_DENIED','ADMIN_SESSION_REVOCATION_DENIED')
                            ORDER BY actor.full_name, a.action""").fetchall() == [
                                ('Limited Manager E2E', 'ADMIN_SESSION_REVOCATION_DENIED', 'DENIED'),
                                ('Limited Manager E2E', 'ADMIN_USER_STATUS_DENIED', 'DENIED'),
                                ('Platform Admin E2E', 'ADMIN_USER_STATUS_DENIED', 'DENIED'),
                            ], "Protected administrator denials missing from audit"

                    check_protected_admin(db_chk)
                    assert db_chk.execute("SELECT is_active FROM laboratories WHERE code='E2ELAB1'").fetchone()[0] is True
                    assert db_chk.execute("SELECT status FROM admin_lab_verifications LIMIT 1").fetchone()[0] == "APPROVED"
                    assert db_chk.execute("SELECT is_doctor_verified FROM users WHERE email='doc.app.e2e@example.in'").fetchone()[0] is True
                    assert db_chk.execute("SELECT status FROM admin_support_tickets LIMIT 1").fetchone()[0] == "RESOLVED"
                    assert db_chk.execute("SELECT status FROM admin_privacy_requests LIMIT 1").fetchone()[0] == "APPROVED"
                    # Verifying the site must not implicitly activate a closed branch.
                    assert db_chk.execute("""SELECT b.site_verified,b.status,v.status
                        FROM branch_sandbox.laboratory_branches b JOIN admin_branch_verifications v
                        ON v.branch_id=b.id AND v.laboratory_id=b.laboratory_id WHERE b.code='E2E1'""").fetchall() == [(True,'INACTIVE','APPROVED')]
                    assert db_chk.execute("""SELECT u.is_active,bool_and(s.is_revoked) FROM users u
                        JOIN user_sessions s ON s.user_id=u.id WHERE u.full_name='Patient E2E'
                        GROUP BY u.id""").fetchall() == [(True,True)]
                    assert db_chk.execute("""SELECT g.revoked_at IS NOT NULL AND g.revoked_by=g.granted_by
                        FROM admin_role_grants g JOIN users u ON u.id=g.user_id
                        WHERE u.full_name='Root Provisioner' AND g.capability='SYSTEM_HEALTH'""").fetchall()==[(True,)]
                    assert db_chk.execute("""SELECT count(DISTINCT action) FROM admin_audit_logs WHERE action IN
                        ('USER_SUSPENDED','USER_REINSTATED','ADMIN_USER_SESSIONS_REVOKED',
                        'ADMIN_SELF_ESCALATION_DENIED','ADMIN_CAPABILITY_REVOKED')""").fetchone()==(5,)
                    audit = db_chk.execute(
                        "SELECT to_jsonb(a)::text FROM admin_audit_logs a ORDER BY a.id"
                    ).fetchall()
                print("CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS")
                # The loopback fixture owns a brand-new cluster. Restore into a second
                # database there and check provenance, denied decisions and branch state.
                dump = shutil.which("pg_dump", path=pg_bin)
                restore = shutil.which("pg_restore", path=pg_bin)
                assert dump and restore and audit
                archive = folder / "test-only-admin.dump"
                local = ["-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin"]
                subprocess.run([dump, *local, "-Fc", "-d", db_name, "-f", str(archive)],
                               env=env_psql, check=True, timeout=150)
                with psycopg.connect(**conn_info, dbname="postgres", autocommit=True) as db:
                    db.execute("CREATE DATABASE native_admin_replay TEMPLATE template0")
                subprocess.run([restore, *local, "--single-transaction", "--exit-on-error",
                                "-d", "native_admin_replay", str(archive)],
                               env=env_psql, check=True, timeout=150)
                with psycopg.connect(**conn_info, dbname="native_admin_replay") as replay:
                    check_protected_admin(replay)
                    assert replay.execute(
                        "SELECT to_jsonb(a)::text FROM admin_audit_logs a ORDER BY a.id"
                    ).fetchall() == audit
                    assert replay.execute("""SELECT a.outcome,u.full_name FROM admin_audit_logs a
                        JOIN users u ON u.id=a.actor_id WHERE a.action='ADMIN_SELF_ESCALATION_DENIED'
                        """).fetchall() == [("DENIED", "Platform Admin E2E")]
                    assert replay.execute("""SELECT b.site_verified,b.status,v.status,u.full_name
                        FROM branch_sandbox.laboratory_branches b JOIN admin_branch_verifications v
                        ON v.branch_id=b.id AND v.laboratory_id=b.laboratory_id
                        JOIN users u ON u.id=v.reviewed_by WHERE b.code='E2E1'
                        """).fetchall() == [(True,'INACTIVE','APPROVED','Platform Admin E2E')]
                print("CHROMIUM_ADMIN001_RESTORE_PASS")
        finally:
            subprocess.run([pg_ctl, "-D", str(data), "-m", "fast", "-w", "stop"], check=True)


if __name__ == "__main__":
    run_e2e()
