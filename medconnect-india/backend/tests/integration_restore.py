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
from app.core.crypto import verify_report_ed25519, unwrap_tenant_dek

GOVERNANCE = ("users","laboratories","laboratory_memberships","lab_patient_records",
              "branch_sandbox.laboratory_branches","branch_sandbox.branch_memberships",
              "branch_sandbox.branch_work_handoffs","branch_sandbox.pathologist_assignments",
              "samples","test_results","booking_sandbox.result_source","booking_sandbox.quality_decision",
              "booking_sandbox.quality_policy","booking_sandbox.quality_run_source","qc_runs",
              "booking_sandbox.safety_review","booking_sandbox.observation_history",
              "booking_sandbox.correction_log","admin_doctor_verifications","admin_lab_verifications",
              "admin_branch_verifications","doctor_signing_keys")

TABLES = ("global_patients", "clinical_consultations", "clinical_prescriptions", "booking_sandbox.bookings",
          "test_orders","diagnostic_reports","pathologist_signing_keys","report_key_capsules",
          "gateway_test.machine","gateway_test.key_history","gateway_test.mapping","gateway_test.receipt",
          "gateway_test.frame","gateway_test.slot","gateway_test.print_job","consent_grants","mobile_notice.inbox",
          "audit_events", "alembic_version", "lab_invoices", "lab_payments", "finance_payment_orders",
          "finance_ledger_entries", "finance_refund_requests", "admin_audit_logs") + GOVERNANCE


def clinical_links(db, world):
    lab,site=world.lab.id,world.sites[0].id
    patient,doctor=world.patients[0].id,world.users[6].id
    identity=db.execute("SELECT permanent_patient_id FROM global_patients WHERE id=%s",(patient,)).fetchone()[0]
    assert identity==world.patients[0].permanent_patient_id and len(identity)==14 and identity.isdigit()
    assert db.execute("""SELECT EXISTS (SELECT FROM users u JOIN admin_doctor_verifications d
        ON u.id=d.doctor_user_id WHERE u.id=%s AND u.is_doctor_verified AND d.status='VERIFIED'
        AND d.qualification_ref IS NOT NULL AND d.evidence_ref IS NOT NULL AND d.reviewed_by<>d.submitted_by)
        AND EXISTS (SELECT FROM admin_lab_verifications WHERE laboratory_id=%s AND status='APPROVED')
        AND EXISTS (SELECT FROM admin_branch_verifications WHERE laboratory_id=%s AND branch_id=%s
            AND status='APPROVED')""",(doctor,lab,lab,site)).fetchone()[0]
    reports=db.execute("""SELECT DISTINCT d.version,d.encrypted_payload->>'ciphertext',d.order_id
        FROM diagnostic_reports d JOIN test_orders o ON (o.tenant_id,o.id)=(d.tenant_id,d.order_id)
        JOIN lab_patient_records p ON (p.tenant_id,p.id)=(o.tenant_id,o.lab_patient_record_id)
        JOIN samples s ON (s.tenant_id,s.order_id)=(o.tenant_id,o.id)
        JOIN test_results r ON (r.tenant_id,r.order_id,r.sample_id)=(s.tenant_id,s.order_id,s.id)
        JOIN booking_sandbox.observation_history h ON (h.lab,h.result,h.family)=(r.tenant_id,r.id,o.id)
        JOIN gateway_test.slot t ON (t.lab,t.site,t.result)=(h.lab,h.site,h.result)
        JOIN gateway_test.frame f ON (f.lab,f.site,f.id)=(t.lab,t.site,t.frame)
        JOIN booking_sandbox.quality_decision q ON (q.lab,q.site,q.result)=(t.lab,t.site,r.id)
        JOIN booking_sandbox.quality_policy v ON (v.lab,v.id)=(q.lab,q.policy)
        JOIN booking_sandbox.safety_review e ON (e.lab,e.site,e.result,e.policy)=(q.lab,q.site,r.id,q.policy)
        WHERE p.global_patient_id=%s AND d.tenant_id=%s AND h.site=%s AND h.origin='GATEWAY'
        AND f.outcome='STAGED' AND f.duplicates>0 AND q.outcome='ACCEPTED' AND v.author<>v.approver
        AND e.stage='REVIEWED' AND e.actor=%s ORDER BY 1""",(patient,lab,site,world.users[7].id)).fetchall()
    assert [r[0] for r in reports]==[1,2] and reports[0][2]==reports[1][2] and reports[0][1]!=reports[1][1]
    prescriptions=db.execute("""SELECT r.consent_id,r.pdf_encrypted,r.pdf_sha256,r.prescription_number,
        r.version,r.signature_ed25519,k.public_key_hex FROM clinical_prescriptions r
        JOIN clinical_consultations c ON (c.id,c.doctor_user_id,c.global_patient_id,c.consent_id)=
            (r.consultation_id,r.doctor_user_id,r.global_patient_id,r.consent_id)
        JOIN doctor_signing_keys k ON (k.id,k.user_id)=(r.signing_key_id,r.doctor_user_id)
        JOIN consent_grants g ON (g.id,g.requesting_doctor_user_id,g.global_patient_id)=
            (r.consent_id,r.doctor_user_id,r.global_patient_id)
        WHERE c.status='FINALIZED' AND r.status='SIGNED' AND r.doctor_user_id=%s AND r.global_patient_id=%s""",
        (doctor,patient)).fetchall()
    assert prescriptions
    for grant,encrypted,digest,number,version,signature,key in prescriptions:
        assert hashlib.sha256(unwrap_tenant_dek(encrypted,grant)).hexdigest()==digest
        message=f"RX|{number}|v{version}|{digest}|{doctor}|{patient}"
        assert verify_report_ed25519(message.encode(),signature,bytes.fromhex(key))
    assert db.execute("""SELECT EXISTS(SELECT FROM consent_grants WHERE global_patient_id=%s
        AND requesting_doctor_user_id=%s AND status='REVOKED')""",(patient,doctor)).fetchone()[0]
    events={e[0] for e in db.execute("SELECT DISTINCT event_type FROM audit_events")}
    assert {"OBSERVATION_RECORDED","QC_POLICY_APPROVED","SAFETY_OPEN","SAFETY_ACKNOWLEDGED",
            "SAFETY_REVIEWED","CONSULTATION_FINALIZED","PRESCRIPTION_ISSUED"}<=events
    print("TEST ONLY linked identity, approvals, gateway, QC, escalation, versions, consent, Rx signature and audit verified",flush=True)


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
            governance=os.environ.get("CA001_LIVE")=="1"
            if governance:
                clinical_links(db,world)
            for table in TABLES:
                if not governance and table in GOVERNANCE:
                    continue
                if (not governance and table == "admin_audit_logs") or (table.startswith("finance_") and
                        os.environ.get("NATIVE_ACCEPTANCE_001") != "1"):
                    # Always compare contents, including empty non-participating tables.
                    continue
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
                if governance:
                    clinical_links(restored,world)
                if os.environ.get("NATIVE_ACCEPTANCE_001") == "1":
                    from native_acceptance import verify_finance
                    verify_finance(restored,world)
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
