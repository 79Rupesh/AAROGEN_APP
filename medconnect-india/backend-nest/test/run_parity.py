"""Run authentication parity against a fresh PostgreSQL cluster and real FastAPI login.

Set PG_BINDIR if the PostgreSQL server utilities are outside PATH. Requires the
existing backend requirements, Node 24 and npm ci in backend-nest. All database
URLs and credentials used by child processes are generated here.
Pass --browser after building frontend/ to run the AUTH-003 Chromium regression.
Pass --branch-review for the PostgreSQL catalog, synthetic history and session
revocation checks. This mode uses the Python backend and does not require Node.
"""

import json
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import urlopen

import psycopg
from psycopg import sql

NEST = Path(__file__).resolve().parents[1]
BACKEND = NEST.parent / "backend"


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--browser", action="store_true")
    mode.add_argument("--branch-review", action="store_true", help="Review the catalog and synthetic history and run focused branch policy tests")
    mode.add_argument("--auth004", action="store_true", help="Run AUTH-004, existing regressions and Nest parity on a disposable database")
    mode.add_argument("--vault002", action="store_true", help="Exercise PHR storage using disposable PostgreSQL and synthetic providers")
    mode.add_argument("--lab002", action="store_true", help="Exercise booking on the migrated disposable database")
    mode.add_argument("--android001", action="store_true", help="Exercise the Flutter client against the isolated FastAPI contract")
    mode.add_argument("--android002", action="store_true", help="Exercise native verification and recovery on disposable FastAPI")
    mode.add_argument("--android003-fix", action="store_true", help="Exercise Android patient closure against isolated main FastAPI and PHR")
    mode.add_argument("--backend-integration", action="store_true", help="Run BACKEND-INTEGRATION-001 migration, RLS, readiness, backup/restore and security verification")
    mode.add_argument("--performance002", choices=("paced","endurance","history","paired","web","pool","mixed","tier2","tier3"),
                      help="TEST ONLY disposable performance measurements")
    args = parser.parse_args()
    if args.performance002:
        args.backend_integration = True
    pg_bin = os.environ.get("PG_BINDIR")
    pg_ctl = shutil.which("pg_ctl", path=pg_bin)
    initdb = shutil.which("initdb", path=pg_bin)
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    needs_node = not (args.branch_review or args.vault002 or args.lab002 or args.android001 or args.android002 or args.android003_fix or args.backend_integration)
    if not pg_ctl or not initdb or (needs_node and not npm):
        raise SystemExit("Install PostgreSQL server utilities and npm, or set PG_BINDIR.")
    # Build before starting PostgreSQL. No database URL is required for generation.
    if needs_node:
        subprocess.run([npm, "run", "build"], cwd=NEST, check=True)
    with tempfile.TemporaryDirectory(prefix="aarogen-auth-") as temp:
        folder = Path(temp)
        data = folder / "pgdata"
        pwfile = folder / "init-password"
        passwords = {r: secrets.token_hex(32) for r in
                     ("fixture_admin", "medconnect_migrator", "medconnect_app_user", "aarogen_auth_reader")}
        if args.backend_integration or args.lab002:
            passwords["aarogen_booking_publisher"] = secrets.token_hex(32)
            if args.backend_integration or os.environ.get("AAROGEN_ANDROID006_ONLY") == "1" or os.environ.get("BIFIX_HTTPS") == "1":
                passwords["aarogen_notification_worker"] = secrets.token_hex(32)
        pwfile.write_text(passwords["fixture_admin"], encoding="ascii")
        try:
            subprocess.run([initdb, "-D", data, "-U", "fixture_admin", "-A", "scram-sha-256",
                            "--encoding=UTF8", "--locale=C", "--pwfile", pwfile], check=True, stdout=subprocess.DEVNULL)
        finally:
            pwfile.unlink(missing_ok=True)
        db_port = port()
        subprocess.run([pg_ctl, "-D", data, "-l", folder / "postgres.log", "-o",
                        f"-h 127.0.0.1 -p {db_port}", "-w", "start"], check=True)
        try:
            run_tests(db_port, passwords, folder, browser=args.browser, branch_review=args.branch_review,
                      auth004=args.auth004, vault002=args.vault002, lab002=args.lab002,
                      android001=args.android001, android002=args.android002, android003_fix=args.android003_fix,
                      backend_integration=args.backend_integration, measurement=args.performance002)
        finally:
            subprocess.run([pg_ctl, "-D", data, "-m", "fast", "-w", "stop"], check=True)


def run_tests(db_port, passwords, folder, *, browser, branch_review=False, auth004=False, vault002=False,
              lab002=False, android001=False, android002=False, android003_fix=False, backend_integration=False,
              measurement=None):
    database = "aarogen_auth004_test" if auth004 or vault002 or lab002 or android003_fix or backend_integration else "aarogen_auth_test"
    conn = dict(host="127.0.0.1", port=db_port, user="fixture_admin", password=passwords["fixture_admin"])
    with psycopg.connect(**conn, dbname="postgres", autocommit=True) as db:
        for name, password in passwords.items():
            if name != "fixture_admin" and not backend_integration:
                db.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD {}")
                           .format(sql.Identifier(name), sql.Literal(password)))
        db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(database),
            sql.Identifier("fixture_admin" if backend_integration else "medconnect_migrator")))
        # Exercise correct timestamptz decoding even when the server default uses a half-hour offset.
        db.execute(sql.SQL("ALTER DATABASE {} SET TimeZone TO 'Asia/Kolkata'").format(sql.Identifier(database)))
    if backend_integration:
        pg = BACKEND.parent / "infrastructure/docker/postgres"
        env_psql = os.environ | dict(PGPASSWORD=passwords["fixture_admin"],POSTGRES_DB=database,
            POSTGRES_APP_PASSWORD=passwords["medconnect_app_user"],
            POSTGRES_MIGRATOR_PASSWORD=passwords["medconnect_migrator"],
            POSTGRES_READER_PASSWORD=passwords["aarogen_auth_reader"],
            POSTGRES_WORKER_PASSWORD=passwords["aarogen_notification_worker"])
        init = (pg / "init-db.sh").read_text().split("<<'SQL'\n",1)[1].split("\nSQL",1)[0]
        subprocess.run([shutil.which("psql",path=os.environ.get("PG_BINDIR")),"-X","-v","ON_ERROR_STOP=1",
            "-h","127.0.0.1","-p",str(db_port),"-U","fixture_admin","-d",database],env=env_psql,check=True,
            input=init+"\n"+(pg/"integration-roles.sql").read_text(),text=True)
    else:
      with psycopg.connect(**conn, dbname=database, autocommit=True) as db:
        db.execute('CREATE EXTENSION "uuid-ossp"')
        db.execute("CREATE EXTENSION pgcrypto")
        db.execute("ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public "
                   "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO medconnect_app_user")
        db.execute("ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public "
                   "GRANT SELECT, USAGE ON SEQUENCES TO medconnect_app_user")

    def url(role):
        return f"postgresql://{role}:{passwords[role]}@127.0.0.1:{db_port}/{database}"

    writer = url("medconnect_app_user")
    reader = url("aarogen_auth_reader")
    env = os.environ | dict(ENVIRONMENT="testing", SMS_PROVIDER="mock", ALGORITHM="HS256",
                            SECRET_KEY=secrets.token_hex(40), OTP_PEPPER=secrets.token_hex(40),
                            DATABASE_URL=writer.replace("postgresql:", "postgresql+psycopg:"),
                            MIGRATION_DATABASE_URL=url("medconnect_migrator").replace("postgresql:", "postgresql+psycopg:"),
                            RLS_TEST_DATABASE_URL=writer.replace("postgresql:", "postgresql+psycopg:"))
    migration = ["tests/auth004_migrate.py"] if auth004 or vault002 else ["-m", "alembic", "upgrade", "head"]
    def provision():
        job = {k:v for k,v in env.items() if k in ("PATH","Path","TEMP","TMP","USERPROFILE","APPDATA",
            "LOCALAPPDATA","SystemRoot","SYSTEMROOT","ENVIRONMENT","MIGRATION_DATABASE_URL","PG_BINDIR")}
        job.update(INTEGRATION_JOB="TEST_ONLY",INTEGRATION_READER_GRANTS=str(NEST/"prisma/auth-reader-grants.sql"))
        subprocess.run([sys.executable,"-m","app.integration_migrate"],cwd=BACKEND,env=job,check=True)
        env.update(INTEGRATION_READER=reader, MOBILE_TEST_WORKER_URL=url("aarogen_notification_worker"),
                   G2_TEST_SOURCE_KEY=secrets.token_hex(32), G2_TEST_ACK_KEY=secrets.token_hex(32))
    if backend_integration:
        provision()
        env["PYTHONPATH"]=str(BACKEND.parent/"lab-gateway")+os.pathsep+env.get("PYTHONPATH","")
    else:
        subprocess.run([sys.executable, *migration], cwd=BACKEND, env=env, check=True)
    if backend_integration:
        env["AUTH004_ADMIN_URL"] = url("fixture_admin").replace("postgresql:", "postgresql+psycopg:")
        env["AUTH004_WRITER"] = env["DATABASE_URL"]
        profile = os.environ.get("AAROGEN_PERFORMANCE_001")
        if measurement:
            env.pop("MIGRATION_DATABASE_URL")
            if measurement == "mixed":
                env["LAB002_FIXTURE_URL"] = url("fixture_admin")
            env.update(DEBUG="false", PYTHONPATH=str(BACKEND)+os.pathsep+env["PYTHONPATH"])
            subprocess.run([sys.executable, "tests/performance002.py", measurement],
                           cwd=BACKEND, env=env, check=True)
            return
        if profile:
            if profile not in {"load", "history", "paired", "edge", "endurance", "finance"}:
                raise ValueError("Unknown TEST ONLY measurement")
            env.pop("MIGRATION_DATABASE_URL")
            env.update(DEBUG="false", PYTHONPATH=str(BACKEND)+os.pathsep+env["PYTHONPATH"])
            subprocess.run([sys.executable, "tests/performance001.py", profile],
                           cwd=BACKEND, env=env, check=True)
            return
        subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_backend_integration_001.py",
             "tests/test_health.py", "tests/test_multitenant_rls.py", "tests/test_performance001.py",
             "tests/test_security_001_hardening.py", "tests/test_security_001_fix.py",
             "tests/integration_fix.py", "tests/integration_redis.py", "tests/test_provider_readiness.py", "tests/test_provider_001.py", "tests/test_finance_001.py", "tests/test_admin_001.py", "tests/test_core_closure_001.py", "tests/test_core_closure_001_fix.py", "tests/test_core_integrity_0034.py", "tests/test_provider_closure_001.py", "-rs", "-q", "-s", "--tb=short", "--basetemp", str(folder/"pytest"),
             "-p","no:cacheprovider"], cwd=BACKEND, env=env, check=True)
        return
    signup = lab002 and env.get("NATIVE_ANDROID_SIGNUP") == "1"
    if android002 or android001 or android003_fix or signup:
        # Keep Flutter builds on the private development drive. Only run a
        # staging copy whose app and acceptance sources match this checkout.
        checkout = NEST.parent / "apps" / "android"
        mirror = os.environ.get("AAROGEN_TEST_ANDROID_ROOT")
        if mirror:
            root = Path(mirror).resolve(strict=True)
            if root == checkout.resolve() or not Path(mirror).is_absolute():
                raise RuntimeError("Expected a separate absolute Flutter staging directory")
            for component in ("lib", "test", "integration_test", "android/app/src"):
                files = {p.relative_to(checkout) for p in (checkout / component).rglob("*")
                         if p.is_file() and p.name != "GeneratedPluginRegistrant.java"}
                copied = {p.relative_to(root) for p in (root / component).rglob("*")
                          if p.is_file() and p.name != "GeneratedPluginRegistrant.java"}
                if not files or files != copied or any(
                    (root / path).read_bytes() != (checkout / path).read_bytes() for path in files
                ):
                    raise RuntimeError("Flutter staging copy is stale in " + component)
            for name in ("pubspec.yaml", "pubspec.lock", "android/app/build.gradle.kts"):
                if (root / name).read_bytes() != (checkout / name).read_bytes():
                    raise RuntimeError("Flutter staging metadata mismatch in " + name)
            env["AAROGEN_TEST_ANDROID_ROOT"] = str(root)
    if android003_fix:
        emulator = os.environ.get("AAROGEN_ANDROID003_FIX_EMULATOR", "")
        if not emulator.startswith("emulator-") or not emulator[9:].isdigit():
            raise RuntimeError("Set AAROGEN_ANDROID003_FIX_EMULATOR to an authorized local emulator")
        env["VAULT_TEST_ADMIN_URL"] = url("fixture_admin").replace("postgresql:", "postgresql+psycopg:")
        subprocess.run([sys.executable, "-m", "pytest", "tests/android003_fix_acceptance.py",
                        "-q", "-s", "--tb=short", "--basetemp", str(folder / "pytest"),
                        "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True)
        return
    if android001 or android002:
        if android002:
            subprocess.run([sys.executable, "-m", "pytest", "tests/test_android002.py",
                            "tests/test_phase5_patient_identity.py", "tests/test_endpoint_coverage_audit.py",
                            "tests/test_critical_security_verification.py", "-q", "--tb=short",
                            "--basetemp", str(folder / "pytest"), "-p", "no:cacheprovider"],
                           cwd=BACKEND, env=env, check=True)
        run_android_contract(env, folder, android002=android002)
        return
    if lab002:
        env["LAB002_FIXTURE_URL"] = url("fixture_admin")
        env["PYTHONPATH"] = str(BACKEND.parent / "lab-gateway") + os.pathsep + env.get("PYTHONPATH", "")
        env["G2_TEST_SOURCE_KEY"] = secrets.token_hex(32)
        env["G2_TEST_ACK_KEY"] = secrets.token_hex(32)
        if env.get("AAROGEN_SECURITY001_ONLY") == "1":
            env.update(AUTH004_ADMIN_URL=url("fixture_admin").replace("postgresql:", "postgresql+psycopg:"),
                       AUTH004_WRITER=env["DATABASE_URL"])
            subprocess.run([sys.executable,"-m","pytest","tests/test_security_001_fix.py",
                            "tests/test_security_001_hardening.py","-q","--tb=short","--basetemp",
                            str(folder/"pytest"),"-p","no:cacheprovider"],cwd=BACKEND,env=env,check=True)
            return
        if env.get("AAROGEN_GATEWAY002_ONLY") == "1":
            for direction, target in [("downgrade","0028_android_006"), ("upgrade","head")]:
                subprocess.run([sys.executable,"-m","alembic",direction,target],cwd=BACKEND,env=env,check=True)
            subprocess.run([sys.executable,"-m","pytest","tests/gateway002_acceptance.py","-q","--tb=short",
                            "--basetemp",str(folder/"pytest"),"-p","no:cacheprovider"],cwd=BACKEND,env=env,check=True)
            return
        if env.get("AAROGEN_CLINICAL005_ONLY") == "1":
            subprocess.run([sys.executable, "-m", "pytest", "tests/clinical005_acceptance.py",
                            "-q", "--tb=short", "--basetemp", str(folder / "pytest"),
                            "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True)
            return
        if env.get("AAROGEN_CLINICAL004_ONLY") == "1":
            env["APP_DATABASE_URL"] = env["DATABASE_URL"]
            subprocess.run([sys.executable, "-m", "pytest", "tests/test_clinical_004.py",
                            "-q", "--tb=short", "--basetemp", str(folder / "pytest"),
                            "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True)
            return
        for direction, target in [("downgrade", "0020_branch_sandbox_schema"), ("upgrade", "0023_booking_publication")]:
            subprocess.run([sys.executable, "-m", "alembic", direction, target], cwd=BACKEND, env=env, check=True)
        with psycopg.connect(**conn, dbname=database) as db:
            lab = db.execute("""INSERT INTO laboratories(id,name,code,license_number,is_active,created_at,updated_at)
                VALUES(gen_random_uuid(),'TEST ONLY archived laboratory','LAB002-UPGRADE','TEST ONLY',false,now(),now())
                RETURNING id""").fetchone()[0]
            site = db.execute("""INSERT INTO branch_sandbox.laboratory_branches(id,laboratory_id,code,display_name,status,
                  site_evidence_ref,site_verified,revision,created_at)
                VALUES(gen_random_uuid(),%s,'TEST-only','TEST ONLY archived branch','INACTIVE','TEST ONLY',false,1,now())
                RETURNING id""",(lab,)).fetchone()[0]
            db.execute("INSERT INTO booking_sandbox.analyzer_binding VALUES (%s,%s,'TEST-ONLY-ARCHIVED')",(lab,site))
            prior = db.execute("""INSERT INTO booking_sandbox.booking_publication VALUES (%s,%s,now(),'{"total":0}')
                RETURNING at,metrics""",(lab,site)).fetchone()
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        with psycopg.connect(**conn, dbname=database) as db:
            assert db.execute("SELECT at,metrics FROM booking_sandbox.booking_publication WHERE site=%s",(site,)).fetchone()==prior
            assert db.execute("SELECT serial,revoked_at FROM booking_sandbox.analyzer_binding WHERE site=%s",(site,)).fetchone()==(
                "TEST-ONLY-ARCHIVED",None)
            print("LAB-002 migration preserved existing 0023 snapshot and analyzer binding.",flush=True)
            db.execute("""
                GRANT USAGE ON SCHEMA booking_sandbox,branch_sandbox TO aarogen_booking_publisher;
                GRANT SELECT(lab,site,id,patient,status,method,order_id) ON booking_sandbox.bookings TO aarogen_booking_publisher;
                GRANT SELECT(lab,booking,kind) ON booking_sandbox.events TO aarogen_booking_publisher;
                GRANT SELECT(id,tenant_id,status) ON test_orders TO aarogen_booking_publisher;
                GRANT SELECT(id,laboratory_id) ON branch_sandbox.laboratory_branches TO aarogen_booking_publisher;
                GRANT SELECT,INSERT ON booking_sandbox.booking_publication TO aarogen_booking_publisher;
                GRANT EXECUTE ON PROCEDURE booking_sandbox.publish_booking_counts(uuid) TO aarogen_booking_publisher;
                ALTER POLICY read ON booking_sandbox.bookings TO medconnect_app_user;
                ALTER POLICY field_read ON booking_sandbox.bookings TO medconnect_app_user;
                ALTER POLICY read ON booking_sandbox.events TO medconnect_app_user;
                ALTER POLICY publication_read ON booking_sandbox.booking_publication TO medconnect_app_user;
                CREATE POLICY publisher_facts ON booking_sandbox.bookings FOR SELECT TO aarogen_booking_publisher
                  USING(lab::text=current_setting('app.current_tenant_id',true));
                CREATE POLICY publisher_facts ON booking_sandbox.events FOR SELECT TO aarogen_booking_publisher
                  USING(lab::text=current_setting('app.current_tenant_id',true));
                CREATE POLICY publisher_snapshot ON booking_sandbox.booking_publication TO aarogen_booking_publisher
                  USING(lab::text=current_setting('app.current_tenant_id',true))
                  WITH CHECK(lab::text=current_setting('app.current_tenant_id',true));
            """)
        if env.get("BIFIX_HTTPS")=="1":
            provision()
        env["LAB002_PUBLISHER_URL"] = url("aarogen_booking_publisher")
        if env.get("AAROGEN_ANDROID006_ONLY")=="1":
            with psycopg.connect(**conn, dbname=database) as db:
                db.execute("""GRANT USAGE ON SCHEMA mobile_notice TO aarogen_notification_worker;
                    GRANT EXECUTE ON FUNCTION mobile_notice.take(),mobile_notice.finish(uuid,text,text),
                    mobile_notice.dispatch_allowed(uuid,uuid,uuid,uuid,text,text),
                    mobile_notice.confirm_receipt(text) TO aarogen_notification_worker""")
            env["MOBILE_TEST_WORKER_URL"]=url("aarogen_notification_worker")
            subprocess.run([sys.executable,"-m","pytest","tests/android006_acceptance.py","-q","--tb=short",
                            "--basetemp",str(folder/"pytest"),"-p","no:cacheprovider"],cwd=BACKEND,env=env,check=True)
            return
        if env.get("AAROGEN_DESKTOP001_ONLY") == "1":
            subprocess.run([sys.executable, "-m", "pytest", "tests/desktop001_acceptance.py",
                            "-q", "-s", "--tb=short", "--basetemp", str(folder / "pytest"),
                            "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True, timeout=540)
            return
        if signup:
            register_native_patient(env, folder)
        subprocess.run([sys.executable, "-m", "pytest", "tests/lab002_acceptance.py", "-q", "--tb=short",
                        "--basetemp", str(folder / "pytest"), "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True)
        return
    if vault002:
        def catalog():
            with psycopg.connect(**conn, dbname=database) as db:
                return db.execute("""
                    SELECT c.relname, c.relkind, c.relrowsecurity, c.relforcerowsecurity, c.relacl::text,
                           a.attname, a.atttypid::text, a.attnotnull, a.attacl::text
                    FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                    LEFT JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped
                    WHERE n.nspname='public' ORDER BY c.relname, a.attnum
                """).fetchall()
        env["AUTH004_ADMIN_URL"] = url("fixture_admin").replace("postgresql:", "postgresql+psycopg:")
        subprocess.run([sys.executable, "tests/auth004_setup.py", "--mfa-only"], cwd=BACKEND, env=env, check=True)
        before = catalog()
        env["VAULT_TEST_ADMIN_URL"] = url("fixture_admin").replace("postgresql:", "postgresql+psycopg:")
        with psycopg.connect(**conn, dbname=database) as db:
            print("Verification PostgreSQL", db.execute("SHOW server_version").fetchone()[0],
                  "database", database, "schema phr_sandbox", flush=True)
        suites = ["tests/test_vault_002.py", "tests/test_vault_002_api.py", "tests/test_phr_001.py",
                  "tests/test_crypto.py", "tests/test_doctor_key_rewrapping.py", "tests/test_multitenant_rls.py"]
        suites += [str(p.relative_to(BACKEND)) for p in sorted((BACKEND / "tests").glob("test_vault_002_verify_*.py"))]
        subprocess.run([sys.executable, "-m", "pytest", *suites, "-q", "-s", "--tb=short",
                        "--basetemp", str(folder / "pytest"), "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=True)
        if catalog() != before:
            raise RuntimeError("Public relation, column or permission drift in isolated rehearsal")
        print("Public relation/column/ACL snapshot matched before and after VAULT-002.", flush=True)
        return
    if auth004:
        with psycopg.connect(**conn, dbname=database) as db:
            migration, clinical = db.execute("SELECT version_num,to_regclass('public.clinical_entries')::text FROM alembic_version").fetchone()
            assert migration == "0019_numeric_health_ids" and clinical == "clinical_entries"
            print(f"Disposable schema confirmed: {migration}, public.{clinical}", flush=True)
        env.update(AUTH004_ADMIN_URL=url("fixture_admin").replace("postgresql:", "postgresql+psycopg:"),
                   AUTH004_WRITER=env["DATABASE_URL"], AUTH004_READER=reader)
        subprocess.run([sys.executable, "tests/auth004_setup.py"], cwd=BACKEND, env=env, check=True)
    if branch_review:
        with psycopg.connect(**conn, dbname=database, autocommit=True) as db:
            verify_branch_proposal(db)
            selected = ["test_branch_policy_review", "test_multitenant_rls", "test_lab_billing", "test_clinical_core"]
            subprocess.run([sys.executable, "-m", "pytest", *(f"tests/{name}.py" for name in selected),
                            "-q", "--tb=short", "--basetemp", str(folder / "pytest"), "-p", "no:cacheprovider"],
                           cwd=BACKEND, env=env, check=True)
            inspect_branch_evidence(db)
        return
    with psycopg.connect(**conn, dbname=database, autocommit=True) as db:
        db.execute((NEST / "prisma/auth-reader-grants.sql").read_text(encoding="utf-8"))
        branches = db.execute("SELECT table_name, column_name FROM information_schema.columns WHERE "
                              "table_schema='public' AND (table_name LIKE '%branch%' OR column_name LIKE '%branch%')").fetchall()
        assert not branches, "Review the branch authorization design against the migrated schema"
        verify_branch_proposal(db)
        # Only the synthetic RLS test callback needs to read these two fixture columns.
        db.execute("GRANT SELECT (id,laboratory_id) ON laboratory_resources TO aarogen_auth_reader")
    regression = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "--tb=short", "--basetemp",
                                 str(folder / "pytest"), "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=not auth004)
    diagnostic_status = 0
    if auth004:
        diagnostic = subprocess.run([sys.executable, "-m", "pytest", "tests/auth004_clinical_diagnostic.py",
                                     "-q", "-s", "--tb=short", "--basetemp", str(folder / "clinical-check"),
                                     "-p", "no:cacheprovider"], cwd=BACKEND, env=env, check=False)
        diagnostic_status = diagnostic.returncode
    permissions = subprocess.check_output([
        sys.executable, "-c",
        "import json; from app.api.deps import ROLE_PERMISSIONS; "
        "print(json.dumps({role.value: sorted(p.value for p in perms) for role, perms in ROLE_PERMISSIONS.items()}))",
    ], cwd=BACKEND, env=env, text=True).strip()
    api_port = port()
    origin = f"http://127.0.0.1:{api_port}"
    report_dir = folder / "reports"
    report_dir.mkdir()
    env["AUTH_TEST_REPORT_DIR"] = str(report_dir)
    launch = ("import asyncio, os, sys, uvicorn; from pathlib import Path; from app.services import storage; "
              "storage.STORAGE_ROOT=Path(os.environ['AUTH_TEST_REPORT_DIR']); "
              f"server=uvicorn.Server(uvicorn.Config('app.main:app',host='127.0.0.1',port={api_port},access_log=False)); "
              "asyncio.run(server.serve(),loop_factory=asyncio.SelectorEventLoop) if sys.platform=='win32' "
              "else asyncio.run(server.serve())")
    with (folder / "fastapi.log").open("w", encoding="utf-8") as log:
        api = subprocess.Popen([sys.executable, "-c", launch], cwd=BACKEND, env=env, stdout=log, stderr=log)
        try:
            for _ in range(100):
                if api.poll() is not None:
                    raise RuntimeError("Isolated FastAPI exited before readiness")
                try:
                    with urlopen(origin + "/api/v1/health", timeout=1) as response:
                        health = json.load(response)
                    if health["environment"] == "testing" and health["database_connected"]:
                        break
                except OSError:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("Isolated FastAPI did not become ready")
            test_env = env | dict(NEST_TEST_DATABASE_URL=reader, NEST_DATABASE_URL=reader,
                                  AUTH_FIXTURE_DATABASE_URL=writer, AUTH_TEST_FASTAPI=origin,
                                  AUTH_TEST_PERMISSIONS=permissions)
            subprocess.run(["node", "--test", *sorted(str(f) for f in (NEST / "test").glob("*.test.mjs"))],
                           cwd=NEST, env=test_env, check=True)
            if browser:
                run_browser(test_env, folder)
        finally:
            api.terminate()
            api.wait(timeout=15)


    if regression.returncode or diagnostic_status:
        raise SystemExit(f"Full Python suite exit {regression.returncode}, independent clinical diagnostic exit {diagnostic_status}")


def register_native_patient(env, folder):
    """TEST ONLY. Provision the patient by UI before any lab fixtures are seeded."""
    import hashlib

    serial = "emulator-5556"
    if not all((
        env.get("NATIVE_ACCEPTANCE_001") == "1",
        env.get("BIFIX_HTTPS") == "1",
        env.get("AAROGEN_ANDROID005_EMULATOR") == serial,
        env.get("AAROGEN_ANDROID_TEST_EMULATOR") == serial,
        env.get("ENVIRONMENT") == "testing",
        env.get("AAROGEN_TEST_ANDROID_ROOT"),
    )):
        raise RuntimeError("Dedicated Android TEST ONLY staging profile required")
    adb = [shutil.which("adb"), "-s", serial]
    package = "com.aarogen.health"
    def installed():
        if subprocess.check_output([*adb, "emu", "avd", "name"]).splitlines()[0] != b"AAROGEN_TEST_ONLY_API30":
            raise RuntimeError("Unexpected emulator")
        base = subprocess.run([*adb, "shell", "pm", "path", package], capture_output=True, timeout=30)
        if not base.stdout and base.returncode == 1:
            return None
        import re
        match = re.fullmatch(rb"package:(/data/app/[a-zA-Z0-9._=~/+-]+/base[.]apk)", base.stdout.strip())
        if not match:
            raise RuntimeError("Unexpected APK path")
        return subprocess.check_output([*adb, "shell", "sha256sum", match[1].decode()]).split()[0].decode()

    def digest(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    apk = Path(env["BIFIX_DEVICE_RUN"]) / "device.apk"
    original = digest(apk)
    if installed() != original:
        raise RuntimeError("Pinned staging build must be installed first")
    run_android_contract(env, folder, android002=True)
    account = Path(env["AAROGEN_TEST_ANDROID_ROOT"]) / "build/app/outputs/flutter-apk/app-debug.apk"
    current = installed()
    if current is not None and current != digest(account):
        raise RuntimeError("Preserving unknown package after registration")
    if digest(apk) != original:
        raise RuntimeError("Pinned staging build changed")
    subprocess.run([*adb, "install", "--no-streaming", "-r", str(apk)], check=True, timeout=180)
    if installed() != original:
        raise RuntimeError("Pinned application verification failed")
    print("TEST ONLY registration completed and pinned booking APK checked", flush=True)


def run_android_contract(env, folder, *, android002=False):
    """Run the native HTTP contract test without an existing Android or clinical database."""
    flutter = shutil.which("flutter.bat" if os.name == "nt" else "flutter")
    if not flutter:
        raise RuntimeError("Flutter is required on PATH")
    api_port = port()
    origin = f"http://127.0.0.1:{api_port}"
    outbox = folder / "sms"
    api_env = env | {"E2E_SMS_OUTBOX": str(outbox), "E2E_API_PORT": str(api_port)}
    if os.environ.get("AAROGEN_ANDROID_TEST_EMULATOR"):
        # 10.0.2.2 is the Android emulator alias for this fixture's loopback
        # listener. Keep the isolated HTTPS stage and production hosts unchanged.
        api_env["ALLOWED_HOSTS"] = json.dumps(["127.0.0.1", "localhost", "10.0.2.2"])
    if android002:
        api_env.update(SMTP_HOST="localhost", SMTP_FROM="aarogen-test@example.com",
                       SMTP_USERNAME="", SMTP_PASSWORD="", E2E_ANDROID_RESET_CAPTURE="1")
    with (folder / "fastapi-android.log").open("w", encoding="utf-8") as log:
        api = subprocess.Popen([sys.executable, "tests/serve_browser_fixture.py"], cwd=BACKEND,
                               env=api_env, stdout=log, stderr=log)
        try:
            for _ in range(100):
                if api.poll() is not None:
                    raise RuntimeError("Isolated FastAPI failed to start")
                try:
                    with urlopen(f"{origin}/api/v1/health", timeout=1) as response:
                        health = json.load(response)
                    if health["environment"] == "testing" and health["database_connected"]:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("Isolated FastAPI did not become ready")
            android = Path(env.get("AAROGEN_TEST_ANDROID_ROOT") or NEST.parent / "apps" / "android")
            test_command = [flutter, "--suppress-analytics", "test", "--no-pub", "--reporter", "expanded",
                            "--dart-define=AAROGEN_TEST_LIVE=true", "--dart-define=AAROGEN_ENV=local",
                            f"--dart-define=AAROGEN_API_BASE_URL={origin}",
                            "test/live_contract_test.dart"]
            if android002:
                test_command.extend([f"--dart-define=AAROGEN_TEST_OUTBOX={outbox}",
                                     "test/live_account_test.dart"])
            subprocess.run(test_command, cwd=android, check=True)
            emulator = os.environ.get("AAROGEN_ANDROID_TEST_EMULATOR")
            if emulator:
                if not emulator.startswith("emulator-") or not emulator[9:].isdigit():
                    raise RuntimeError("Select a local Android emulator for the 10.0.2.2 probe")
                device_command = [flutter, "test", "--no-pub", "-d", emulator,
                                "--dart-define=AAROGEN_ANDROID_LIVE=true",
                                "--dart-define=AAROGEN_ENV=emulator",
                                f"--dart-define=AAROGEN_API_BASE_URL=http://10.0.2.2:{api_port}",
                                "integration_test/smoke_test.dart"]
                if android002:
                    device_command[-1] = "integration_test/account_test.dart"
                    if env.get("NATIVE_ANDROID_SIGNUP") == "1":
                        device_command.insert(2, "--no-uninstall")
                    run_android_device(device_command, android, outbox, emulator)
                else:
                    subprocess.run(device_command, cwd=android, check=True)
        finally:
            if api.poll() is None:
                api.terminate()
                api.wait(timeout=15)


def run_android_device(command, android, outbox, emulator):
    """Bridge synthetic codes through emulator app-private files, outside the HTTP API."""
    adb = shutil.which("adb")
    if not adb:
        adb = Path(os.environ.get("LOCALAPPDATA", "")) / "Android/sdk/platform-tools/adb.exe"
    if not Path(adb).is_file():
        raise RuntimeError("Android SDK platform-tools are required for the test mailbox")
    expected = ("919870200002-REGISTRATION", "919870200002-ID_RECOVERY", "android002-device-RESET")
    stopped = threading.Event()

    def forward():
        delivered = {}
        while not stopped.wait(0.25):
            for name in expected:
                source = outbox / name
                if not source.is_file():
                    continue
                content = source.read_bytes()
                if not content or delivered.get(name) == content:
                    continue
                target = f"cache/android002/{name}"
                remote = (f"run-as com.aarogen.health sh -c 'mkdir -p cache/android002 "
                          f"&& cat > {target}.tmp && mv {target}.tmp {target}'")
                try:
                    child = subprocess.run([str(adb), "-s", emulator, "shell", "-T", remote],
                                           input=content, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                           timeout=10)
                except subprocess.TimeoutExpired:
                    continue
                if child.returncode == 0:
                    delivered[name] = content
                    print("Synthetic Android mailbox confirmed a test transfer.", flush=True)

    mailbox = threading.Thread(target=forward, daemon=True)
    mailbox.start()
    try:
        subprocess.run(command, cwd=android, check=True)
    finally:
        stopped.set()
        mailbox.join(timeout=12)


def verify_branch_proposal(db):
    """Rehearse the proposed composite foreign keys using transaction-local synthetic data."""
    with db.transaction(force_rollback=True):
        db.execute("CREATE TEMP TABLE proposed_branches (lab int, branch int, PRIMARY KEY (lab, branch))")
        db.execute("CREATE TEMP TABLE proposed_staff (lab int, member int, PRIMARY KEY (lab, member))")
        db.execute("CREATE TEMP TABLE proposed_assignments (lab int, branch int, member int, "
                   "PRIMARY KEY (lab, branch, member), FOREIGN KEY (lab, branch) REFERENCES proposed_branches, "
                   "FOREIGN KEY (lab, member) REFERENCES proposed_staff)")
        db.execute("INSERT INTO proposed_branches VALUES (1,10),(1,11),(2,20)")
        db.execute("INSERT INTO proposed_staff VALUES (1,100),(2,200)")
        db.execute("INSERT INTO proposed_assignments VALUES (1,10,100),(2,20,200)")
        for row in [(1, 20, 100), (1, 10, 200)]:
            try:
                with db.transaction():
                    db.execute("INSERT INTO proposed_assignments VALUES (%s,%s,%s)", row)
            except psycopg.errors.ForeignKeyViolation:
                continue
            raise AssertionError("A proposed cross-laboratory assignment succeeded")
        assert db.execute("SELECT branch FROM proposed_assignments WHERE lab=1 AND member=100").fetchall() == [(10,)]
    assert db.execute("SELECT to_regclass('pg_temp.proposed_assignments') IS NULL").fetchone()[0]
    print("Branch design rehearsal passed for two labs, three branches, same-lab links and rollback.", flush=True)


def inspect_branch_evidence(db):
    """Observe only catalog names and aggregate links in the runner's freshly seeded database."""
    with db.transaction():
        db.execute("SET TRANSACTION READ ONLY")
        tables = db.execute("SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
                            "WHERE relnamespace='public'::regnamespace AND relkind='r' ORDER BY relname").fetchall()
        branch_fields = db.execute("SELECT table_name,column_name FROM information_schema.columns WHERE table_schema='public' "
                                   "AND (table_name LIKE '%branch%' OR column_name LIKE '%branch%' OR column_name='owner_user_id')").fetchall()
        print("Revision:", db.execute("SELECT version_num FROM alembic_version").fetchone()[0])
        print("Public tables:", len(tables), "branch/owner catalog matches:", branch_fields)
        print("Forced RLS tables:", [name for name, enabled, forced in tables if enabled and forced])
        print("Policies:", db.execute("SELECT count(*) FROM pg_policies WHERE schemaname='public'").fetchone()[0])
        chains = {
            "same-tenant order-registration": "FROM test_orders o JOIN lab_patient_records r ON (r.id,r.tenant_id)=(o.lab_patient_record_id,o.tenant_id)",
            "sample-order-result": "FROM samples s JOIN test_results r ON (r.sample_id,r.order_id,r.tenant_id)=(s.id,s.order_id,s.tenant_id)",
            "same-tenant invoice-order": "FROM lab_invoices i JOIN test_orders o ON (i.order_id,i.tenant_id)=(o.id,o.tenant_id)",
            "same-tenant receipt-invoice": "FROM lab_payments p JOIN lab_invoices i ON (p.invoice_id,p.tenant_id)=(i.id,i.tenant_id)",
            "same-order successive signed versions": "FROM diagnostic_reports a JOIN diagnostic_reports b ON "
                "(a.order_id,a.tenant_id,a.version+1)=(b.order_id,b.tenant_id,b.version) WHERE a.signer_user_id IS NOT NULL AND b.signer_user_id IS NOT NULL",
            "tenant-linked audit": "FROM audit_events e JOIN laboratories l ON l.id=e.laboratory_id",
        }
        # Unlike the AUTH-004 rehearsal, this runner uses the current migration head.
        # Fail on any additional branch surface until it is explicitly reviewed.
        scoped = {
            "lab_invoices", "finance_payment_orders", "finance_refund_requests",
            "finance_reconciliation_exceptions", "finance_settlement_batches",
            "finance_settlement_items", "finance_ledger_entries",
        }
        expected = {(table, "branch_id") for table in scoped}
        expected.update(("admin_branch_verifications", col) for col in (
            "id", "laboratory_id", "branch_id", "submitted_by", "reviewed_by",
            "status", "evidence_ref", "decision_note", "created_at", "updated_at"))
        assert set(branch_fields) == expected, "Review public branch/owner catalog drift"
        assert scoped <= {name for name, enabled, forced in tables if enabled and forced}
        for label, joins in chains.items():
            count = db.execute("SELECT count(*) " + joins).fetchone()[0]
            assert count > 0, label
            print(label, count)


def run_browser(env, folder):
    frontend = NEST.parent / "frontend"
    with ExitStack() as stack:
        def launch(args, cwd, child_env, ready_path):
            service_port = port()
            origin = f"http://127.0.0.1:{service_port}"
            log = stack.enter_context((folder / f"service-{service_port}.log").open("w"))
            proc = subprocess.Popen(args(service_port), cwd=cwd, env=env | child_env(service_port), stdout=log, stderr=log)
            stack.callback(proc.wait, 15)
            stack.callback(proc.terminate)
            for _ in range(150):
                if proc.poll() is not None:
                    raise RuntimeError(f"Test service exited before {ready_path} became ready")
                try:
                    with urlopen(origin + ready_path, timeout=2) as response:
                        if response.status == 200:
                            return origin
                except OSError:
                    time.sleep(0.2)
            raise RuntimeError(f"Test service timed out at {ready_path}")

        nest = launch(lambda _: ["node", "dist/main.js"], NEST, lambda p: {"NEST_PORT": str(p)}, "/api/v1/health")
        web = launch(lambda p: ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", str(p)],
                     frontend, lambda _: {}, "/login")
        subprocess.run(["node", "node_modules/@playwright/test/cli.js", "test", "auth-vault-compatibility.spec.ts",
                        "--workers=1", "--reporter=line", "--output", str(folder / "playwright")],
                       cwd=frontend, env=env | {"E2E_BASE_URL": web, "E2E_NEST_ORIGIN": nest}, check=True)


if __name__ == "__main__":
    main()
