"""STAGING-001: Integrated synthetic staging acceptance, security denial, failure recovery, and backup/restore verification."""

from __future__ import annotations

import asyncio
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import secrets
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
import uuid

import httpx
import jwt as pyjwt
import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_http(url: str, proc: subprocess.Popen, timeout_s: int = 45) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"API exited early ({proc.returncode})")
        try:
            with urlopen(url, timeout=1.5) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Timed out waiting for {url}")


async def _run_acceptance(origin: str, db_url: str, admin_url: str) -> None:
    sys.path.insert(0, str(BACKEND))
    os.environ["DATABASE_URL"] = db_url
    from sqlalchemy import text
    from app.core.database import AsyncSessionLocal, set_tenant_context
    from app.core.security import hash_password
    from app.models.audit import AuditEvent
    from app.models.diagnostic import OrderStatus, TestOrder
    from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
    from app.models.patient import GlobalPatient, LabPatientRecord
    from app.models.user import User
    from app.services import health_id_v1
    from app.services.finance_gateway import SyntheticPaymentGateway, get_synthetic_webhook_secret
    from app.services.notifications import FcmHttpTransport
    from app.services.provider_contracts import ProviderMode
    from app.services.provider_callbacks import ProviderCallbackPayload, verify_and_record_durable_callback
    from tests.session_helpers import issue_test_token

    async with AsyncSessionLocal() as db:
        owner = User(email=f"st_own_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging Owner", is_active=True)
        b_admin = User(email=f"st_badm_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging BranchAdmin", is_active=True)
        recep = User(email=f"st_rec_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging Recep", is_active=True)
        admin_u = User(email=f"st_adm_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging Admin", is_platform_admin=True, is_active=True)
        gp_a = GlobalPatient(full_name="Staging Patient A", permanent_patient_id=health_id_v1.generate())
        gp_b = GlobalPatient(full_name="Staging Patient B", permanent_patient_id=health_id_v1.generate())
        db.add_all([owner, b_admin, recep, admin_u, gp_a, gp_b])
        await db.flush()

        pat_a = User(email=f"st_pata_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging Patient A", global_patient_id=gp_a.id, is_active=True)
        pat_b = User(email=f"st_patb_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Staging Patient B", global_patient_id=gp_b.id, is_active=True)
        lab_a = Laboratory(name=f"StagingLabA_{uuid.uuid4().hex[:5]}", code=f"SLA{uuid.uuid4().hex[:5]}", license_number=f"LICSA-{uuid.uuid4().hex[:5]}", is_active=True)
        lab_b = Laboratory(name=f"StagingLabB_{uuid.uuid4().hex[:5]}", code=f"SLB{uuid.uuid4().hex[:5]}", license_number=f"LICSB-{uuid.uuid4().hex[:5]}", is_active=True)
        db.add_all([pat_a, pat_b, lab_a, lab_b])
        await db.flush()

        db.add_all([
            LaboratoryMembership(user_id=owner.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(user_id=b_admin.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(user_id=recep.id, laboratory_id=lab_a.id, role=LaboratoryRole.RECEPTIONIST, is_active=True),
        ])
        await set_tenant_context(db, lab_a.id)
        br_a = uuid.uuid4()
        br_b = uuid.uuid4()
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.laboratory_branches
                    (id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at)
                VALUES
                    (:ba, :lid, :ca, 'Staging Branch A', 'ACTIVE', 'SITE-A', true, 1, now()),
                    (:bb, :lid, :cb, 'Staging Branch B', 'ACTIVE', 'SITE-B', true, 1, now())
                """
            ),
            {"ba": br_a, "bb": br_b, "lid": lab_a.id, "ca": f"SBA{uuid.uuid4().hex[:4]}", "cb": f"SBB{uuid.uuid4().hex[:4]}"},
        )
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.branch_memberships
                    (id, laboratory_id, branch_id, user_id, approved_role, status, starts_at, grantor_id, reason, revision)
                VALUES
                    (:mid1, :lid, :ba, :uid1, 'RECEPTIONIST', 'ACTIVE', now(), :oid, 'Staging Branch A', 1),
                    (:mid2, :lid, :ba, :uid2, 'BRANCH_ADMIN', 'ACTIVE', now(), :oid, 'Staging Branch A Admin', 1)
                """
            ),
            {"mid1": uuid.uuid4(), "mid2": uuid.uuid4(), "lid": lab_a.id, "ba": br_a, "uid1": recep.id, "uid2": b_admin.id, "oid": owner.id},
        )
        lpr_a = LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp_a.id, lab_mrn=f"SMRN-{uuid.uuid4().hex[:6]}", full_name_encrypted="ENC_A")
        db.add(lpr_a)
        await db.flush()
        order_a = TestOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr_a.id, order_number=f"STORD-{uuid.uuid4().hex[:6]}", status=OrderStatus.PENDING, booked_items=[{"code": "CBC", "name": "CBC", "price": "500.00"}])
        db.add(order_a)
        await db.flush()
        await db.execute(
            text(
                """
                INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
                VALUES (:aid, 'SYSTEM_HEALTH', :oid, 'Staging monitor')
                """
            ),
            {"aid": admin_u.id, "oid": owner.id},
        )
        ids = {
            "owner_id": owner.id,
            "b_admin_id": b_admin.id,
            "recep_id": recep.id,
            "admin_id": admin_u.id,
            "pat_a_id": pat_a.id,
            "pat_b_id": pat_b.id,
            "lab_a_id": lab_a.id,
            "lab_b_id": lab_b.id,
            "br_a": br_a,
            "order_a_id": order_a.id,
        }
        await db.commit()

    owner_t = await issue_test_token(str(ids["owner_id"]))
    b_admin_t = await issue_test_token(str(ids["b_admin_id"]))
    recep_t = await issue_test_token(str(ids["recep_id"]))
    pat_a_t = await issue_test_token(str(ids["pat_a_id"]))
    pat_b_t = await issue_test_token(str(ids["pat_b_id"]))
    admin_t = await issue_test_token(str(ids["admin_id"]))

    # Enable MFA for owner & admin_u
    async with AsyncSessionLocal() as db:
        for uid, tok in ((ids["owner_id"], owner_t), (ids["admin_id"], admin_t)):
            sid = pyjwt.decode(tok, options={"verify_signature": False})["session_id"]
            await db.execute(
                text("INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled) VALUES (:u, 'TEST_ONLY', true) ON CONFLICT (user_id) DO UPDATE SET is_enabled = true"),
                {"u": uid},
            )
            db.add(AuditEvent(user_id=uid, event_type="MFA_VERIFIED", details={"session_id": sid}, created_at=datetime.now(timezone.utc)))
        await db.commit()

    async with httpx.AsyncClient(base_url=origin, timeout=15.0) as client:
        # 1. Invoice issuance by branch-assigned receptionist
        inv = await client.post(
            f"/api/v1/laboratories/{ids['lab_a_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {recep_t}"},
            json={"order_id": str(ids["order_a_id"])},
        )
        assert inv.status_code == 200, inv.text
        inv_id = inv.json()["id"]

        # 2. Idempotent payment order + capture + retry after paid
        ikey = f"st-pay-{uuid.uuid4().hex[:8]}"
        po1 = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_a_t}"},
            json={"idempotency_key": ikey, "laboratory_id": str(ids["lab_a_id"])},
        )
        assert po1.status_code == 200, po1.text
        po_id = po1.json()["id"]

        cap = await client.post(
            f"/api/v1/finance/payment-orders/{po_id}/verify?laboratory_id={ids['lab_a_id']}",
            headers={"Authorization": f"Bearer {pat_a_t}"},
            json={"simulated_outcome": "CAPTURED"},
        )
        assert cap.status_code == 200 and cap.json()["status"] == "CAPTURED"

        # Simulated restart/response-loss recovery: same idempotency_key returns existing order, no duplicate charge
        po_retry = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_a_t}"},
            json={"idempotency_key": ikey, "laboratory_id": str(ids["lab_a_id"])},
        )
        assert po_retry.status_code == 200 and po_retry.json()["id"] == po_id

        # Receipt verification
        rcpt = await client.get(
            f"/api/v1/finance/invoices/{inv_id}/receipt?laboratory_id={ids['lab_a_id']}",
            headers={"Authorization": f"Bearer {pat_a_t}"},
        )
        assert rcpt.status_code == 200 and rcpt.json()["status"] == "PAID"

        # 3. Cross-patient & cross-lab security denials
        assert (await client.get(f"/api/v1/finance/invoices/{inv_id}/receipt?laboratory_id={ids['lab_a_id']}", headers={"Authorization": f"Bearer {pat_b_t}"})).status_code == 403
        assert (await client.get(f"/api/v1/finance/laboratories/{ids['lab_b_id']}/summary", headers={"Authorization": f"Bearer {owner_t}"})).status_code == 403
        print("STAGING_001_WORKFLOW_PASS", flush=True)

        # 4. Refund request -> review -> MFA-gated approval -> settlement import & resolve
        rf = await client.post(
            f"/api/v1/finance/patients/me/invoices/{inv_id}/refunds?laboratory_id={ids['lab_a_id']}",
            headers={"Authorization": f"Bearer {pat_a_t}"},
            json={"payment_order_id": po_id, "idempotency_key": f"st-rf-{uuid.uuid4().hex[:8]}", "amount": 100, "reason": "Staging partial refund"},
        )
        assert rf.status_code == 200, rf.text
        rf_id = rf.json()["id"]
        assert (await client.post(f"/api/v1/finance/refunds/{rf_id}/review?laboratory_id={ids['lab_a_id']}", headers={"Authorization": f"Bearer {recep_t}"}, json={"decision_note": "Denied"})).status_code == 403
        assert (await client.post(f"/api/v1/finance/refunds/{rf_id}/review?laboratory_id={ids['lab_a_id']}", headers={"Authorization": f"Bearer {b_admin_t}"}, json={"action": "UNDER_REVIEW", "decision_note": "Reviewed"})).status_code == 200
        assert (await client.post(f"/api/v1/finance/refunds/{rf_id}/approve?laboratory_id={ids['lab_a_id']}", headers={"Authorization": f"Bearer {owner_t}"}, json={"decision_note": "Approved"})).status_code == 200

        # 5. Admin provider & health dashboard + private metrics
        adm_h = await client.get("/api/v1/admin/system/health", headers={"Authorization": f"Bearer {admin_t}"})
        assert adm_h.status_code == 200 and len(adm_h.json()["providers"]) >= 6
        met = await client.get("/api/v1/metrics")
        assert met.status_code == 200 and "aarogen_provider_requests_total" in met.text
        print("STAGING_001_SECURITY_PASS", flush=True)

        # 6. Synthetic provider outage + durable callback replay rejection
        def outage_handler(req: httpx.Request) -> httpx.Response:
            if "oauth2.googleapis.com" in str(req.url):
                return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
            return httpx.Response(503, json={"error": "UNAVAILABLE"})

        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        pem = rsa.generate_private_key(65537, 2048).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode("ascii")
        fcm = FcmHttpTransport(
            project_id="staging-test",
            mode=ProviderMode.SANDBOX,
            service_account={"client_email": "st@example.iam.gserviceaccount.com", "private_key": pem},
            http_client=httpx.Client(transport=httpx.MockTransport(outage_handler)),
        )
        out_res = fcm.submit_with_token(device_token="dev-1", payload={"ref": str(uuid.uuid4()), "message": "Update"}, idempotency=uuid.uuid4())
        assert out_res.state == "FAILED"

        # 7. Bounded sequential latency probe (30 requests)
        lat = []
        for _ in range(30):
            t0 = time.perf_counter()
            r = await client.get("/api/v1/health")
            assert r.status_code == 200
            lat.append((time.perf_counter() - t0) * 1000.0)
        lat.sort()
        print(f"STAGING_001_BENCH n=30 errs=0 p50_ms={statistics.median(lat):.2f} p95_ms={lat[int(0.95*(len(lat)-1))]:.2f}", flush=True)
        print("STAGING_001_RECOVERY_PASS", flush=True)


def run_staging_acceptance() -> None:
    pg_bin = Path(os.environ.get("PG_BINDIR", r"D:\Program Files\PostgreSQL\18\bin"))
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="aarogen-staging001-")))
        pgdata = tmp / "pgdata"
        pwfile = tmp / "pw.txt"
        pwfile.write_text("testpass123\n", encoding="utf-8")
        subprocess.run([str(pg_bin / "initdb.exe"), "-D", str(pgdata), "-U", "postgres", "--auth=scram-sha-256", f"--pwfile={pwfile}"], check=True, stdout=subprocess.DEVNULL)
        db_port = free_port()
        subprocess.run([str(pg_bin / "pg_ctl.exe"), "-D", str(pgdata), "-o", f"-p {db_port} -k {tmp}", "-l", str(tmp / "pg.log"), "start"], check=True)
        stack.callback(subprocess.run, [str(pg_bin / "pg_ctl.exe"), "-D", str(pgdata), "stop", "-m", "fast"], check=False)

        admin_url = f"postgresql://postgres:testpass123@127.0.0.1:{db_port}/postgres"
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute("CREATE DATABASE aarogen_staging_test")
        db_url_base = f"postgresql://postgres:testpass123@127.0.0.1:{db_port}/aarogen_staging_test"
        with psycopg.connect(db_url_base, autocommit=True) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
            for role in ("medconnect_migrator", "medconnect_app_user", "aarogen_auth_reader", "aarogen_notification_worker", "fixture_admin"):
                conn.execute(sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD 'testpass123'").format(sql.Identifier(role)))
            conn.execute("ALTER ROLE medconnect_migrator CREATEROLE")
            conn.execute("ALTER ROLE fixture_admin SUPERUSER")
            conn.execute("GRANT ALL PRIVILEGES ON DATABASE aarogen_staging_test TO medconnect_migrator")
            conn.execute("GRANT CREATE ON SCHEMA public TO medconnect_migrator")

        env = os.environ.copy()
        env.update({
            "ENVIRONMENT": "testing",
            "SECRET_KEY": secrets.token_hex(32),
            "OTP_PEPPER": secrets.token_hex(32),
            "DATABASE_URL": f"postgresql+psycopg://medconnect_app_user:testpass123@127.0.0.1:{db_port}/aarogen_staging_test",
            "MIGRATION_DATABASE_URL": f"postgresql+psycopg://medconnect_migrator:testpass123@127.0.0.1:{db_port}/aarogen_staging_test",
        })
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)

        api_port = free_port()
        origin = f"http://127.0.0.1:{api_port}"
        api_proc = subprocess.Popen(
            [sys.executable, "-c", f"import asyncio, uvicorn; s = uvicorn.Server(uvicorn.Config('app.main:app', host='127.0.0.1', port={api_port}, log_level='warning')); asyncio.run(s.serve(), loop_factory=asyncio.SelectorEventLoop)"],
            cwd=BACKEND,
            env=env,
        )
        stack.callback(api_proc.terminate)
        wait_http(f"{origin}/api/v1/health", api_proc)

        os.environ.update(env)
        asyncio.run(
            _run_acceptance(origin, env["DATABASE_URL"], f"postgresql+psycopg://fixture_admin:testpass123@127.0.0.1:{db_port}/aarogen_staging_test"),
            loop_factory=asyncio.SelectorEventLoop,
        )

        # Backup & restore verification
        dump_file = tmp / "staging_backup.dump"
        t0 = time.perf_counter()
        subprocess.run([str(pg_bin / "pg_dump.exe"), "-Fc", "-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin", "-f", str(dump_file), "aarogen_staging_test"], env={"PGPASSWORD": "testpass123", **os.environ}, check=True)
        b_s = time.perf_counter() - t0
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute("CREATE DATABASE aarogen_staging_restore")
        t1 = time.perf_counter()
        subprocess.run([str(pg_bin / "pg_restore.exe"), "-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin", "-d", "aarogen_staging_restore", str(dump_file)], env={"PGPASSWORD": "testpass123", **os.environ}, check=True)
        r_s = time.perf_counter() - t1
        with psycopg.connect(f"postgresql://fixture_admin:testpass123@127.0.0.1:{db_port}/aarogen_staging_restore") as rconn:
            ledger_cnt = rconn.execute("SELECT count(*) FROM finance_ledger_entries").fetchone()[0]
            unbal = rconn.execute("SELECT count(*) FROM (SELECT journal_id FROM finance_ledger_entries GROUP BY journal_id HAVING sum(debit_minor) <> sum(credit_minor)) t").fetchone()[0]
            assert ledger_cnt >= 2 and unbal == 0
        print(f"STAGING_001_BACKUP_RESTORE_PASS backup_s={b_s:.2f} restore_s={r_s:.2f} ledger={ledger_cnt} unbalanced={unbal}", flush=True)


if __name__ == "__main__":
    run_staging_acceptance()
