"""Versioned sandbox QC policies, scoped grants and branch-bound run provenance."""
from alembic import op

revision = "0022_lab_quality_policy"
down_revision = "0021_lab_booking_sandbox"
branch_labels = depends_on = None


def upgrade():
    op.execute("""
    CREATE TABLE booking_sandbox.quality_authority (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),lab uuid NOT NULL REFERENCES laboratories(id),
      site uuid,actor uuid NOT NULL REFERENCES users(id),capability text NOT NULL
        CHECK(capability IN ('DRAFT','APPROVE','OPERATE')),expires timestamptz NOT NULL,
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
    CREATE TABLE booking_sandbox.analyzer_binding (
      lab uuid NOT NULL,site uuid NOT NULL,serial text NOT NULL, PRIMARY KEY(lab,serial),
      UNIQUE(lab,site,serial), FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
    CREATE TABLE booking_sandbox.quality_policy (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),lab uuid NOT NULL REFERENCES laboratories(id),site uuid,
      serial text,code text,spec jsonb NOT NULL,stage text NOT NULL CHECK(stage IN
      ('DRAFT','PENDING_APPROVAL','APPROVED','ACTIVE','SUPERSEDED','REVOKED')),
      author uuid NOT NULL REFERENCES users(id),approver uuid REFERENCES users(id),activated timestamptz,
      UNIQUE(lab,id),CHECK(serial IS NULL OR site IS NOT NULL),
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id),
      FOREIGN KEY(lab,site,serial) REFERENCES booking_sandbox.analyzer_binding(lab,site,serial),
      FOREIGN KEY(lab,code) REFERENCES test_catalog(tenant_id,code));
    CREATE TABLE booking_sandbox.quality_run_source (
      run uuid PRIMARY KEY REFERENCES qc_runs(id),lab uuid NOT NULL,site uuid NOT NULL,serial text NOT NULL,
      FOREIGN KEY(lab,site,serial) REFERENCES booking_sandbox.analyzer_binding(lab,site,serial));
    CREATE TABLE booking_sandbox.result_source (
      result uuid PRIMARY KEY REFERENCES test_results(id),lab uuid NOT NULL,site uuid NOT NULL,serial text NOT NULL,
      FOREIGN KEY(lab,site,serial) REFERENCES booking_sandbox.analyzer_binding(lab,site,serial));
    CREATE TABLE booking_sandbox.quality_decision (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),lab uuid NOT NULL,site uuid NOT NULL,result uuid NOT NULL REFERENCES test_results(id),
      policy uuid,report uuid REFERENCES diagnostic_reports(id),actor uuid NOT NULL REFERENCES users(id),
      at timestamptz NOT NULL DEFAULT clock_timestamp(),outcome text NOT NULL,evidence jsonb NOT NULL,
      FOREIGN KEY(lab,policy) REFERENCES booking_sandbox.quality_policy(lab,id),
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
    """)
    for name in ("quality_authority","analyzer_binding","quality_policy","quality_run_source","result_source","quality_decision"):
        relation="booking_sandbox."+name
        tenant="lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid"
        op.execute(f"ALTER TABLE {relation} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {relation} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY tenant ON {relation} USING ({tenant}) WITH CHECK ({tenant})")
        grants={"quality_policy":"SELECT,INSERT","result_source":"SELECT,INSERT,UPDATE",
                "analyzer_binding":"SELECT,INSERT","quality_run_source":"SELECT,INSERT","quality_decision":"SELECT,INSERT"}.get(name,"SELECT")
        op.execute(f"GRANT {grants} ON {relation} TO medconnect_app_user")
    op.execute("GRANT UPDATE(stage,approver,activated) ON booking_sandbox.quality_policy TO medconnect_app_user")
    # Visit assignments are independent of booking RLS so the two policies cannot recurse.
    op.execute("""CREATE TABLE booking_sandbox.home_visit(
        booking uuid PRIMARY KEY,lab uuid NOT NULL,site uuid NOT NULL,worker uuid NOT NULL REFERENCES users(id),
        order_id uuid UNIQUE REFERENCES test_orders(id),
        phase text NOT NULL CHECK(phase IN ('ASSIGNED','FAILED','COLLECTED','HANDED_OVER','CLOSED')),
        FOREIGN KEY(lab,site,booking) REFERENCES booking_sandbox.bookings(lab,site,id));
        ALTER TABLE booking_sandbox.home_visit ENABLE ROW LEVEL SECURITY;
        ALTER TABLE booking_sandbox.home_visit FORCE ROW LEVEL SECURITY;
        GRANT SELECT,INSERT,UPDATE ON booking_sandbox.home_visit TO medconnect_app_user""")
    tenant="lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid"
    actor="nullif(current_setting('app.actor_id',true),'')::uuid"
    own=f"worker={actor} AND booking_sandbox.collector_ok(lab,site,worker)"
    desk="branch_sandbox.allowed(site,'PAY',NULL)"
    op.execute(f"CREATE POLICY visit_access ON booking_sandbox.home_visit USING ({tenant} AND ({desk} OR ({own})))")
    op.execute(f"""CREATE POLICY bench_visit ON booking_sandbox.home_visit FOR SELECT USING ({tenant} AND EXISTS(
        SELECT FROM branch_sandbox.branch_work_handoffs h JOIN branch_sandbox.branch_record_origins g
        ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
        WHERE g.laboratory_id=home_visit.lab AND g.record_id=home_visit.order_id AND g.record_type='ORDER'
        AND h.purpose='PROCESS' AND h.status='ACCEPTED' AND h.expires_at>now() AND h.assigned_user_id={actor}
        AND branch_sandbox.allowed(h.receiving_branch_id,'WORKLIST',NULL)))""")
    field=f"""current_setting('app.home_visit',true)='collection' AND {tenant} AND EXISTS(
        SELECT FROM booking_sandbox.home_visit v WHERE v.booking=bookings.id AND v.worker={actor}
        AND v.phase='ASSIGNED' AND booking_sandbox.collector_ok(v.lab,v.site,v.worker))"""
    op.execute("CREATE POLICY copy_legacy ON booking_sandbox.collections FOR SELECT TO medconnect_migrator USING(true)")
    op.execute("CREATE POLICY copy_legacy ON booking_sandbox.home_visit FOR INSERT TO medconnect_migrator WITH CHECK(true)")
    op.execute("""INSERT INTO booking_sandbox.home_visit(booking,lab,site,worker,phase)
        SELECT booking,lab,site,collector,'ASSIGNED' FROM booking_sandbox.collections WHERE state='ASSIGNED' AND collector IS NOT NULL""")
    op.execute("DROP POLICY copy_legacy ON booking_sandbox.collections")
    op.execute("DROP POLICY copy_legacy ON booking_sandbox.home_visit")
    op.execute(f"CREATE POLICY field_read ON booking_sandbox.bookings FOR SELECT USING ({field})")
    op.execute(f"CREATE POLICY field_intake ON booking_sandbox.bookings FOR UPDATE USING ({field}) WITH CHECK ({field} AND status='CHECKED_IN')")
    for name in ("quality_authority","analyzer_binding","quality_policy","quality_run_source","result_source","quality_decision","home_visit"):
        op.execute(f"CREATE POLICY archive_check ON booking_sandbox.{name} FOR SELECT TO medconnect_migrator USING(true)")


def downgrade():
    for name in ("quality_authority","analyzer_binding","quality_policy","quality_run_source","result_source","quality_decision","home_visit"):
        op.execute(f"""DO $$ BEGIN IF EXISTS(SELECT FROM booking_sandbox.{name}) THEN
            RAISE EXCEPTION 'A reviewed archive is required before downgrade'; END IF; END $$""")
    op.execute("DROP POLICY field_read ON booking_sandbox.bookings")
    op.execute("DROP POLICY field_intake ON booking_sandbox.bookings")
    op.execute("DROP TABLE booking_sandbox.home_visit")
    for name in ("quality_decision","result_source","quality_run_source","quality_policy","analyzer_binding","quality_authority"):
        op.execute("DROP TABLE booking_sandbox."+name)

