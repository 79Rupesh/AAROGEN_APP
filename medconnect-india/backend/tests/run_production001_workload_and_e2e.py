"""PRODUCTION-001: Bounded staging workload benchmark, cross-platform finance E2E & PG backup/restore test."""

from __future__ import annotations

import asyncio
from contextlib import ExitStack
from datetime import date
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


def stop_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def run() -> None:
    pg_bin = os.environ.get("PG_BINDIR")
    pg_ctl = shutil.which("pg_ctl", path=pg_bin)
    initdb = shutil.which("initdb", path=pg_bin)
    psql = shutil.which("psql", path=pg_bin)
    pg_dump = shutil.which("pg_dump", path=pg_bin)
    if not all([pg_ctl, initdb, psql, pg_dump]):
        raise SystemExit("PostgreSQL 18 server utilities required")

    with tempfile.TemporaryDirectory(prefix="aarogen-prod001-bench-") as temp:
        folder = Path(temp)
        data = folder / "pgdata"
        pwfile = folder / "pw"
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
                [initdb, "-D", str(data), "-U", "fixture_admin", "-A", "scram-sha-256", "--encoding=UTF8", "--locale=C", "--pwfile", str(pwfile)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        finally:
            pwfile.unlink(missing_ok=True)

        db_port = free_port()
        subprocess.run(
            [pg_ctl, "-D", str(data), "-l", str(folder / "postgres.log"), "-o", f"-h 127.0.0.1 -p {db_port}", "-w", "start"],
            check=True,
        )
        try:
            db_name = "aarogen_auth004_test"
            restore_db = "aarogen_restore_verify_test"
            conn_info = dict(host="127.0.0.1", port=db_port, user="fixture_admin", password=passwords["fixture_admin"])
            with psycopg.connect(**conn_info, dbname="postgres", autocommit=True) as db:
                db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(db_name), sql.Identifier("fixture_admin")))
                db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(restore_db), sql.Identifier("fixture_admin")))

            pg_dir = ROOT / "infrastructure/docker/postgres"
            pg_init_sql = (
                (pg_dir / "init-db.sh").read_text(encoding="utf-8").split("<<'SQL'\n", 1)[1].split("\nSQL", 1)[0]
                + "\n"
                + (pg_dir / "integration-roles.sql").read_text(encoding="utf-8")
            )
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

            migrator_url = f"postgresql+psycopg://medconnect_migrator:{passwords['medconnect_migrator']}@127.0.0.1:{db_port}/{db_name}"
            app_url = f"postgresql+psycopg://medconnect_app_user:{passwords['medconnect_app_user']}@127.0.0.1:{db_port}/{db_name}"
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
            subprocess.run([sys.executable, "-m", "app.integration_migrate"], cwd=BACKEND, env=backend_env, check=True)

            # Seed synthetic patient, receptionist, branch_admin, owner, lab, and invoice
            seed_code = """
import asyncio, sys, uuid
from decimal import Decimal
from sqlalchemy import text
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from decimal import Decimal
from app.models.user import User
from app.models.diagnostic import TestCatalog
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.services import health_id_v1

async def main():
    async with AsyncSessionLocal() as db:
        async with db.begin():
            gp = GlobalPatient(full_name="Bench Patient", permanent_patient_id=health_id_v1.generate())
            db.add(gp)
            await db.flush()
            g_pid = gp.id
            pat = User(email="bench.pat@example.in", password_hash=hash_password("Pass123!"), full_name="Bench Patient", is_active=True, global_patient_id=g_pid)
            rec = User(email="bench.rec@example.in", password_hash=hash_password("Pass123!"), full_name="Bench Receptionist", is_active=True)
            adm = User(email="bench.adm@example.in", password_hash=hash_password("Pass123!"), full_name="Bench BranchAdmin", is_active=True)
            own = User(email="bench.own@example.in", password_hash=hash_password("Pass123!"), full_name="Bench Owner", is_active=True)
            lab = Laboratory(name="Bench Lab", code="BNCH01", license_number="LIC-BNCH-1", is_active=True)
            db.add_all([pat, rec, adm, own, lab])
            await db.flush()
            db.add_all([
                LaboratoryMembership(user_id=rec.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST, is_active=True),
                LaboratoryMembership(user_id=adm.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
                LaboratoryMembership(user_id=own.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            ])
            await db.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab.id)})
            db.add(TestCatalog(tenant_id=lab.id, code="CBC", name="Complete Blood Count", department="HEMATOLOGY", specimen_type="EDTA_BLOOD", price=Decimal("500.00"), is_active=True))
            print(f"LAB_ID={lab.id}")

asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop) if sys.platform == "win32" else asyncio.run(main())
"""
            seed_res = subprocess.run([sys.executable, "-c", seed_code], cwd=BACKEND, env=backend_env, capture_output=True, text=True)
            if seed_res.returncode != 0:
                raise RuntimeError(seed_res.stderr)
            lab_id = [l for l in seed_res.stdout.splitlines() if l.startswith("LAB_ID=")][0].split("=", 1)[1].strip()

            api_port = free_port()
            origin = f"http://127.0.0.1:{api_port}"
            launch_api = (
                "import asyncio,sys,uvicorn; from app.main import app; "
                f"s=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port={api_port},access_log=False)); "
                "asyncio.run(s.serve(),loop_factory=asyncio.SelectorEventLoop) if sys.platform=='win32' else asyncio.run(s.serve())"
            )
            with ExitStack() as stack:
                api_log = stack.enter_context((folder / "api.log").open("w", encoding="utf-8"))
                proc = subprocess.Popen([sys.executable, "-c", launch_api], cwd=BACKEND, env=backend_env, stdout=api_log, stderr=api_log)
                stack.callback(stop_proc, proc)
                wait_http(f"{origin}/api/v1/openapi.json", proc)

                with httpx.Client(base_url=origin, timeout=15.0) as client:
                    def login(email: str, lab: str | None = None) -> tuple[dict[str, str], dict[str, str]]:
                        r = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass123!", "active_laboratory_id": lab})
                        assert r.status_code == 200, r.text
                        tok = r.json()["access_token"]
                        return {"Authorization": f"Bearer {tok}"}, dict(r.cookies)

                    pat_h, _ = login("bench.pat@example.in")
                    rec_h, _ = login("bench.rec@example.in", lab_id)
                    adm_h, _ = login("bench.adm@example.in", lab_id)
                    own_h, _ = login("bench.own@example.in", lab_id)
                    import json
                    import jwt as pyjwt
                    own_claims = pyjwt.decode(own_h["Authorization"].split(" ", 1)[1], options={"verify_signature": False})
                    with psycopg.connect(**conn_info, dbname=db_name) as mdb:
                        mdb.execute(
                            "INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled) VALUES (%s, 'TEST_ONLY_SECRET', true) ON CONFLICT (user_id) DO UPDATE SET is_enabled = true",
                            (own_claims["sub"],),
                        )
                        mdb.execute(
                            "INSERT INTO audit_events (id, user_id, event_type, details) VALUES (%s, %s, 'MFA_VERIFIED', %s::jsonb)",
                            (str(uuid.uuid4()), own_claims["sub"], json.dumps({"session_id": own_claims["session_id"]})),
                        )
                        mdb.commit()

                    # Patient creates booking -> Receptionist issues invoice -> Patient sees bill
                    book = client.post(f"/api/v1/patients/me/booking/{lab_id}", headers=pat_h, json={"request_id": str(uuid.uuid4()), "test_codes": ["CBC"]})
                    assert book.status_code == 200, book.text
                    order_num = book.json()["order_number"]
                    billing = client.get(f"/api/v1/laboratories/{lab_id}/billing", headers=rec_h)
                    assert billing.status_code == 200, billing.text
                    order_id = [o["id"] for o in billing.json()["unbilled"] if o["order_number"] == order_num][0]
                    inv_res = client.post(f"/api/v1/laboratories/{lab_id}/billing/invoices", headers=rec_h, json={"order_id": order_id, "discount": "0.00", "tax": "0.00"})
                    assert inv_res.status_code == 200, inv_res.text
                    bills = client.get("/api/v1/patients/me/bills", headers=pat_h)
                    assert bills.status_code == 200 and len(bills.json()) >= 1, bills.text
                    inv_id = bills.json()[0]["id"]

                    # Cross-platform finance lifecycle + negative RBAC
                    po = client.post(f"/api/v1/finance/invoices/{inv_id}/payment-orders", headers=pat_h, json={"idempotency_key": f"e2e-{uuid.uuid4()}", "laboratory_id": lab_id})
                    assert po.status_code == 200, po.text
                    po_id = po.json()["id"]
                    ver = client.post(f"/api/v1/finance/payment-orders/{po_id}/verify?laboratory_id={lab_id}", headers=pat_h, json={"simulated_outcome": "CAPTURED"})
                    assert ver.status_code == 200 and ver.json()["status"] == "CAPTURED", ver.text
                    tx_ref = ver.json().get("provider_tx_ref") or f"syn_tx_{uuid.UUID(po_id).hex[:12]}"

                    # Patient receipt
                    rcpt = client.get(f"/api/v1/finance/invoices/{inv_id}/receipt?laboratory_id={lab_id}", headers=pat_h)
                    assert rcpt.status_code == 200 and rcpt.json()["status"] == "PAID", rcpt.text

                    # Receptionist sees summary, DENIED ledger
                    assert client.get(f"/api/v1/finance/laboratories/{lab_id}/summary", headers=rec_h).status_code == 200
                    assert client.get(f"/api/v1/finance/laboratories/{lab_id}/ledger", headers=rec_h).status_code == 403

                    # Receptionist requests refund -> BranchAdmin reviews -> Owner approves (dual control)
                    ref = client.post(
                        f"/api/v1/finance/invoices/{inv_id}/refunds?laboratory_id={lab_id}",
                        headers=rec_h,
                        json={"idempotency_key": f"ref-{uuid.uuid4()}", "payment_order_id": po_id, "amount": "100.00", "reason": "Synthetic test adjustment"},
                    )
                    assert ref.status_code == 200, ref.text
                    ref_id = ref.json()["id"]
                    assert client.post(f"/api/v1/finance/refunds/{ref_id}/approve?laboratory_id={lab_id}", headers=rec_h, json={"decision_note": "Unauthorized self-approve"}).status_code == 403
                    assert client.post(f"/api/v1/finance/refunds/{ref_id}/review?laboratory_id={lab_id}", headers=adm_h, json={"action": "UNDER_REVIEW", "decision_note": "Reviewed by branch admin"}).status_code == 200
                    assert client.post(f"/api/v1/finance/refunds/{ref_id}/approve?laboratory_id={lab_id}", headers=own_h, json={"decision_note": "Approved by owner"}).status_code == 200

                    # Settlement import (discrepancy) + resolution + ledger check
                    imp = client.post(
                        f"/api/v1/finance/laboratories/{lab_id}/settlements/import",
                        headers=own_h,
                        json={"provider": "synthetic", "batch_ref": "BATCH-E2E-1", "settlement_date": date.today().isoformat(), "items": [{"provider_tx_ref": tx_ref, "settled_amount": "490.00", "fee_amount": "0.00"}]},
                    )
                    assert imp.status_code == 200 and imp.json()["discrepancies"] == 1, imp.text
                    st_list = client.get(f"/api/v1/finance/laboratories/{lab_id}/settlements", headers=own_h)
                    assert st_list.status_code == 200 and len(st_list.json()["items"]) >= 1, st_list.text
                    disc_item_id = st_list.json()["items"][0]["id"]
                    res_disc = client.post(
                        f"/api/v1/finance/laboratories/{lab_id}/settlements/items/{disc_item_id}/resolve",
                        headers=own_h,
                        json={"resolution_note": "Resolved synthetic fee variance"},
                    )
                    assert res_disc.status_code == 200 and res_disc.json()["match_status"] == "RESOLVED", res_disc.text
                    led = client.get(f"/api/v1/finance/laboratories/{lab_id}/ledger", headers=own_h)
                    assert led.status_code == 200 and len(led.json()["entries"]) >= 2
                    print("CROSS_PLATFORM_FINANCE_E2E=PASS")

                    # Bounded workload benchmark (30 sequential requests per endpoint)
                    def measure(label: str, fn):
                        times = []
                        errs = 0
                        for _ in range(30):
                            t0 = time.perf_counter()
                            r = fn()
                            times.append((time.perf_counter() - t0) * 1000)
                            if r.status_code >= 400:
                                errs += 1
                        times.sort()
                        print(f"BENCH {label}: n=30 errs={errs} p50_ms={statistics.median(times):.2f} p95_ms={times[int(0.95*len(times))]:.2f}")

                    measure("health", lambda: client.get("/api/v1/health"))
                    measure("metrics", lambda: client.get("/api/v1/metrics"))
                    measure("patient_bills", lambda: client.get("/api/v1/patients/me/bills", headers=pat_h))
                    measure("lab_summary", lambda: client.get(f"/api/v1/finance/laboratories/{lab_id}/summary", headers=own_h))
                    metrics_txt = client.get("/api/v1/metrics").text
                    assert "aarogen_http_requests_total" in metrics_txt and "aarogen_database_up 1" in metrics_txt
                    print("METRICS_ENDPOINT=PASS")

            # Backup & restore verification into second disposable DB
            dump_file = folder / "backup.sql"
            t_b0 = time.perf_counter()
            subprocess.run([pg_dump, "-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin", "-d", db_name, "-f", str(dump_file)], env=env_psql, check=True)
            backup_s = time.perf_counter() - t_b0
            t_r0 = time.perf_counter()
            subprocess.run([psql, "-h", "127.0.0.1", "-p", str(db_port), "-U", "fixture_admin", "-d", restore_db, "-v", "ON_ERROR_STOP=1", "-f", str(dump_file)], env=env_psql, check=True, stdout=subprocess.DEVNULL)
            restore_s = time.perf_counter() - t_r0
            with psycopg.connect(**conn_info, dbname=restore_db) as rdb:
                ledger_cnt = rdb.execute("SELECT count(*) FROM finance_ledger_entries").fetchone()[0]
                refund_cnt = rdb.execute("SELECT count(*) FROM finance_refund_requests WHERE status='COMPLETED'").fetchone()[0]
                audit_cnt = rdb.execute("SELECT count(*) FROM audit_events").fetchone()[0]
                inv_paid_cnt = rdb.execute("SELECT count(*) FROM lab_payments p JOIN lab_invoices i ON i.id = p.invoice_id").fetchone()[0]
                unbalanced_journals = rdb.execute(
                    "SELECT count(*) FROM (SELECT journal_id FROM finance_ledger_entries GROUP BY tenant_id, journal_id, currency HAVING sum(debit_minor) <> sum(credit_minor) OR sum(debit_minor) <= 0) t"
                ).fetchone()[0]
                resolved_settle = rdb.execute("SELECT count(*) FROM finance_settlement_items WHERE match_status = 'RESOLVED'").fetchone()[0]
                assert ledger_cnt >= 2 and refund_cnt == 1 and audit_cnt >= 1 and inv_paid_cnt >= 1
                assert unbalanced_journals == 0 and resolved_settle >= 1
            print(f"BACKUP_RESTORE=PASS backup_s={backup_s:.2f} restore_s={restore_s:.2f} ledger={ledger_cnt} refunds={refund_cnt} audits={audit_cnt} unbalanced={unbalanced_journals} resolved_settle={resolved_settle}")
        finally:
            subprocess.run([pg_ctl, "-D", str(data), "-m", "fast", "-w", "stop"], check=True)


if __name__ == "__main__":
    run()
