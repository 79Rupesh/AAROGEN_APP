"""Replay the synthetic workload backup into a second disposable database."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import psycopg
from psycopg import sql
from app.core.crypto import verify_report_ed25519

TABLES = ("global_patients", "clinical_consultations", "clinical_prescriptions", "booking_sandbox.bookings",
          "test_orders","diagnostic_reports","pathologist_signing_keys","report_key_capsules",
          "gateway_test.frame","gateway_test.slot","consent_grants","mobile_notice.inbox",
          "audit_events", "alembic_version")


def snapshot(conn):
    result={}
    for name in TABLES:
        # Order encoded rows in Python to avoid depending on locale or TOAST layout.
        rows=conn.execute(sql.SQL("SELECT to_jsonb(t)::text FROM {} t").format(sql.Identifier(*name.split(".")))).fetchall()
        h=hashlib.sha256()
        for (row,) in sorted(rows):
            h.update(row.encode()+b"\\0")
        result[name]=(len(rows),h.digest())
    result["policies"]=conn.execute("""SELECT schemaname,tablename,policyname,roles,cmd,permissive,qual,with_check
      FROM pg_policies WHERE schemaname NOT LIKE 'pg_%' ORDER BY 1,2,3""").fetchall()
    result["rls"]=conn.execute("""SELECT nspname,relname,relrowsecurity,relforcerowsecurity FROM pg_class c
      JOIN pg_namespace n ON n.oid=c.relnamespace WHERE relrowsecurity ORDER BY 1,2""").fetchall()
    result["access"]=conn.execute("""SELECT grantee,table_schema,table_name,column_name,privilege_type
      FROM information_schema.column_privileges WHERE grantee IN ('medconnect_app_user','aarogen_auth_reader',
      'aarogen_notification_worker') ORDER BY 1,2,3,4,5""").fetchall()
    return result


def compare_policies(conn, original, replay):
    """Reparse only differing catalog expressions on the disposable destination.

    pg_dump can redistribute array casts and flatten nested AND expressions.
    Ask the same PostgreSQL parser to canonicalize both sides without executing
    any row predicate or altering an existing policy.
    """
    assert len(original)==len(replay), "RLS policy count changed"

    def canonical(row, expression):
        if expression is None:
            return None
        view=sql.Identifier("compare_"+uuid4().hex)
        table=sql.Identifier(row[0],row[1])
        # Only pg_policies output from the two disposable databases is passed in.
        conn.execute(sql.SQL("CREATE TEMP VIEW {} AS SELECT ({}) AS allowed FROM {}")
                     .format(view,sql.SQL(expression),table))
        try:
            return conn.execute("SELECT pg_get_viewdef(%s::regclass,false)",(view.as_string(conn),)).fetchone()[0]
        finally:
            conn.execute(sql.SQL("DROP VIEW pg_temp.{}").format(view))

    for left,right in zip(original,replay,strict=True):
        assert left[:-2]==right[:-2], "RLS name, role, command or mode changed"
        for a,b in zip(left[-2:],right[-2:],strict=True):
            if a!=b:
                assert canonical(left,a)==canonical(right,b), f"RLS predicate changed on {left[:3]}"


def rehearse(world,folder,*,mobile):
    source=urlsplit(world.admin)
    if (os.environ.get("ENVIRONMENT")!="testing" or source.hostname!="127.0.0.1"
            or source.username!="fixture_admin" or source.path!="/aarogen_auth004_test"):
        raise RuntimeError("Only disposable loopback fixtures permitted")
    dest="restore_"+uuid4().hex
    env=dict(os.environ,PGPASSWORD=source.password,PGHOST=source.hostname,PGUSER=source.username,PGPORT=str(source.port))
    archive=folder/"test-only.dump"
    dump=shutil.which("pg_dump",path=env["PG_BINDIR"])
    restore=shutil.which("pg_restore",path=env["PG_BINDIR"])
    with psycopg.connect(world.admin,autocommit=True) as db:
        assert db.execute("SELECT current_database(),current_user").fetchone()==("aarogen_auth004_test","fixture_admin")
        db.execute("SET timezone='UTC'")
        with db.transaction():
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            snap=db.execute("SELECT pg_export_snapshot()").fetchone()[0]
            before=snapshot(db)
            for table in TABLES:
                if not mobile and table.startswith("clinical_"):
                    continue
                assert before[table][0]>0,table
            assert before["access"] and before["policies"]
            subprocess.run([dump,"--snapshot",snap,"-Fc","-f",str(archive),"-d","aarogen_auth004_test"],
                           env=env,check=True,timeout=180)
        db.execute(sql.SQL("CREATE DATABASE {} OWNER medconnect_migrator TEMPLATE template0").format(sql.Identifier(dest)))
        try:
            subprocess.run([restore,"--exit-on-error","--single-transaction","-d",dest,str(archive)],env=env,check=True,timeout=180)
            with psycopg.connect(world.admin,dbname=dest) as restored:
                restored.execute("SET timezone='UTC'")
                after=snapshot(restored)
                compare_policies(restored,before.pop("policies"),after.pop("policies"))
                mismatch=[key for key in before if after[key]!=before[key]]
                assert not mismatch, "Restore mismatch: "+",".join(mismatch)
            writer=os.environ["DATABASE_URL"].replace("postgresql+psycopg:","postgresql:")
            with psycopg.connect(writer,dbname=dest) as app:
                assert app.execute("SELECT current_user,current_setting('row_security')").fetchone()==("medconnect_app_user","on")
                assert app.execute("SELECT count(*) FROM diagnostic_reports").fetchone()[0]==0
                app.execute("SELECT set_config('app.current_tenant_id',%s,true)",(str(world.lab.id),))
                bundles=app.execute("""SELECT d.version,d.encrypted_payload,d.signature_ed25519,d.s3_storage_key,
                  d.id,k.public_key_hex FROM diagnostic_reports d JOIN pathologist_signing_keys k ON
                  (k.laboratory_id,k.user_id,k.public_key_hex)=(d.tenant_id,d.signer_user_id,d.encrypted_payload->>'signer_public_key_hex')
                  WHERE d.tenant_id=%s ORDER BY d.version""",(world.lab.id,)).fetchall()
                assert [r[0] for r in bundles]==[1,2]
                for _,data,sig,ref,ident,public in bundles:
                    assert data["ciphertext"] and data["nonce"] and ref=="db:"+str(ident)
                    assert verify_report_ed25519(data["signed_payload"].encode(),sig,bytes.fromhex(public))
                app.execute("SELECT set_config('app.current_tenant_id',%s,true)",(str(uuid4()),))
                assert app.execute("SELECT count(*) FROM diagnostic_reports").fetchone()[0]==0
            print("TEST ONLY restore, RLS, ACL, audit, notifications, gateway, DB ciphertext and Ed25519 V1/V2 verified. Mobile clinical rows required",mobile,flush=True)
        finally:
            db.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(dest)))
            archive.unlink(missing_ok=True)
