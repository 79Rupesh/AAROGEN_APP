"""TEST ONLY disposable integration acceptance, executed by run_parity."""
from contextlib import ExitStack
import os
import sys
import ssl
import subprocess
from pathlib import Path
import httpx
import psycopg
import pytest
from app.core.config import Settings
from app.main import app
from integration_stage import start, ORIGIN, ROOT, api_env, clean_env, free_port, launch


def test_settings_and_route_ownership(monkeypatch):
    monkeypatch.delenv("MIGRATION_DATABASE_URL",raising=False)
    safe=api_env()
    import json
    for name in ("CORS_ORIGINS","ALLOWED_HOSTS"):
        safe[name]=json.loads(safe[name])
    assert Settings(_env_file=None,**safe).AAROGEN_INTEGRATION=="TEST_ONLY"
    for changes in [dict(ENVIRONMENT="production"),dict(ENVIRONMENT="staging"),dict(DEBUG=True),
                    dict(SMS_PROVIDER="twilio"),dict(SMTP_HOST="invalid"),dict(MIGRATION_DATABASE_URL="forbidden"),
                    dict(DATABASE_URL=safe["DATABASE_URL"].replace("127.0.0.1","example.invalid"))]:
        with pytest.raises(ValueError):
            Settings(_env_file=None,**(safe | changes))
    def walk(application,prefix=""):
        for route in application.routes:
            path=prefix+getattr(route,"path","")
            if hasattr(route,"routes"):
                yield from walk(route,path)
            else:
                yield path
    paths=set(walk(app)) | set(app.openapi()["paths"])
    assert not any(set(p.split("/")) & {"sandbox","phr","lab-booking","gateway","branch-sandbox"} for p in paths)
    from app.integration import create_app
    with pytest.raises(RuntimeError):
        create_app()


def test_roles_and_worker_restart():
    with psycopg.connect(os.environ["INTEGRATION_READER"],autocommit=True) as db:
        assert db.execute("SHOW transaction_read_only").fetchone()[0]=="on"
        db.execute("SELECT id,email FROM public.users LIMIT 1")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("SELECT * FROM public.users LIMIT 1")
        assert not db.execute("SELECT has_any_column_privilege(current_user,'users','UPDATE')").fetchone()[0]
    with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as db:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("SELECT * FROM mobile_notice.outbox")
    for _ in range(2):
        subprocess.run([sys.executable,"-m","app.integration_worker"],env=clean_env() | dict(
            ENVIRONMENT="testing",INTEGRATION_JOB="TEST_ONLY",TEST_WORKER_ONCE="1",
            MOBILE_TEST_WORKER_URL=os.environ["MOBILE_TEST_WORKER_URL"]),check=True,timeout=40)


@pytest.mark.skipif(not os.environ.get("BIFIX_NGINX"),reason="Approved portable Nginx path required")
def test_tls_edge(tmp_path):
    with ExitStack() as stack:
        web=free_port()
        launch(stack,tmp_path,"vite",["node","node_modules/vite/bin/vite.js","preview","--host","127.0.0.1",
            "--port",str(web),"--strictPort"],clean_env(),ROOT/"frontend-vite",f"http://127.0.0.1:{web}/login")
        next_port=None
        if (ROOT/"frontend/.next-bifix/BUILD_ID").exists():
            next_port=free_port()
            launch(stack,tmp_path,"next",["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p",str(next_port)],
                   clean_env() | dict(NEXT_DIST_DIR=".next-bifix",NEXT_TELEMETRY_DISABLED="1"),
                   ROOT/"frontend",f"http://127.0.0.1:{next_port}/")
        root,_=start(stack,tmp_path/"tls",free_port(),web,next_port=next_port)
        tls=ssl.create_default_context(cafile=str(root))
        with httpx.Client(verify=tls,trust_env=False,base_url=ORIGIN,timeout=10) as c:
            assert 'id="root"' in c.get("/login").text
            if next_port:
                assert c.get("https://127.0.0.1:18444/").status_code==200
                print("TEST ONLY Next and Vite responded through HTTPS")
            codes=[c.get("/api/v1/auth/nonexistent").status_code for _ in range(24)]
            assert 429 in codes,codes
            print("TEST ONLY Nginx returned 429")

def test_policy_roundtrip(tmp_path):
    """Compare effective policies before and after a real custom-format reload."""
    import shutil
    from uuid import uuid4
    from urllib.parse import urlsplit
    from psycopg import sql
    from integration_restore import snapshot, compare_policies

    source=urlsplit(os.environ["AUTH004_ADMIN_URL"])
    assert source.hostname=="127.0.0.1" and source.username=="fixture_admin"
    assert source.path=="/aarogen_auth004_test" and os.environ["ENVIRONMENT"]=="testing"
    args=dict(user=source.username,password=source.password,host=source.hostname,port=source.port)
    env=clean_env() | dict(PGUSER=source.username,PGPASSWORD=source.password,
                           PGHOST=source.hostname,PGPORT=str(source.port))
    dest="policy_check_"+uuid4().hex
    archive=tmp_path/"policies.dump"
    dump=shutil.which("pg_dump",path=os.environ.get("PG_BINDIR"))
    restore=shutil.which("pg_restore",path=os.environ.get("PG_BINDIR"))
    with psycopg.connect(**args,dbname=source.path[1:],autocommit=True) as conn:
        before=snapshot(conn)
        subprocess.run([dump,"-Fc","-f",str(archive),source.path[1:]],env=env,check=True,timeout=180)
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(dest)))
        try:
            subprocess.run([restore,"--single-transaction","-d",dest,str(archive)],env=env,check=True,timeout=180)
            with psycopg.connect(**args,dbname=dest) as restored:
                after=snapshot(restored)
                compare_policies(restored,before["policies"],after["policies"])
                # A changed access rule must fail the same check.
                row=next(r for r in before["policies"] if r[2]=="clinical_consultations_select")
                with pytest.raises(AssertionError,match="RLS predicate changed"):
                    compare_policies(restored,[row],[(*row[:-2],"true",row[-1])])
                assert before["rls"]==after["rls"]
                assert before["access"]==after["access"]
                print("TEST ONLY policy replay and altered-predicate rejection passed",flush=True)
        finally:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(dest)))
            archive.unlink(missing_ok=True)
