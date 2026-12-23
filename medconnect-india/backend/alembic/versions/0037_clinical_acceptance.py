"""Scope protected observation history, safety reviews and non-destructive privacy requests."""
from alembic import op

revision = "0037_clinical_acceptance"
down_revision = "0036_notice_dispatch"
branch_labels = depends_on = None


def upgrade():
    op.execute("""
    ALTER TABLE admin_privacy_requests DROP CONSTRAINT admin_privacy_requests_request_type_check,
      ADD CONSTRAINT admin_privacy_requests_request_type_check CHECK
        (request_type IN ('ACCESS','CORRECTION','EXPORT','RESTRICTION','RETENTION_REVIEW',
                          'DUPLICATE_IDENTITY','DELETION','GRIEVANCE'));
    ALTER TABLE admin_doctor_verifications ADD COLUMN qualification_ref varchar(160),
      ADD COLUMN evidence_ref varchar(160), ADD COLUMN review_due timestamptz;
    CREATE TABLE booking_sandbox.observation_history(
      lab uuid NOT NULL, site uuid NOT NULL, family uuid NOT NULL REFERENCES test_orders,
      result uuid NOT NULL REFERENCES test_results, revision integer NOT NULL CHECK(revision>0),
      actor uuid NOT NULL REFERENCES users, origin text NOT NULL CHECK(origin IN ('GATEWAY','MANUAL')),
      evidence jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(result,revision),
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
    CREATE TABLE booking_sandbox.safety_review(
      ticket uuid NOT NULL, revision integer NOT NULL CHECK(revision IN (1,2,3)),
      lab uuid NOT NULL, site uuid NOT NULL, family uuid NOT NULL REFERENCES test_orders,
      result uuid NOT NULL REFERENCES test_results, category varchar(64) NOT NULL,
      policy uuid, actor uuid NOT NULL REFERENCES users, assigned uuid REFERENCES users,
      stage text NOT NULL, evidence jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(ticket,revision),
      CHECK((stage='OPEN' AND revision=1) OR (stage='ACKNOWLEDGED' AND revision=2)
            OR (stage='REVIEWED' AND revision=3)),
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
    CREATE INDEX safety_order ON booking_sandbox.safety_review(lab,family,ticket,revision);
    """)
    for name in ("observation_history","safety_review"):
        op.execute(f"""
        ALTER TABLE booking_sandbox.{name} ENABLE ROW LEVEL SECURITY;
        ALTER TABLE booking_sandbox.{name} FORCE ROW LEVEL SECURITY;
        REVOKE ALL ON booking_sandbox.{name} FROM PUBLIC,medconnect_app_user;
        GRANT SELECT,INSERT ON booking_sandbox.{name} TO medconnect_app_user;
        CREATE POLICY preserve ON booking_sandbox.{name} FOR SELECT TO medconnect_migrator USING(true);
        CREATE POLICY scoped_read ON booking_sandbox.{name} FOR SELECT TO medconnect_app_user
          USING(booking_sandbox.correction_role(lab,site,family) IS NOT NULL);
        CREATE POLICY scoped_append ON booking_sandbox.{name} FOR INSERT TO medconnect_app_user
          WITH CHECK(actor=booking_sandbox.qc_actor() AND
            booking_sandbox.correction_role(lab,site,family)={"'AUTHOR'" if name=="observation_history" else "CASE WHEN revision=1 THEN 'AUTHOR' ELSE 'REVIEW' END"}
            AND EXISTS(SELECT FROM public.test_results r WHERE r.id=result AND r.tenant_id=lab AND r.order_id=family));
        """)
    op.execute("""
    CREATE FUNCTION booking_sandbox.pending_safety(l uuid,o uuid) RETURNS boolean
    LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
      SELECT l::text IS DISTINCT FROM current_setting('app.current_tenant_id',true) OR EXISTS(
        SELECT FROM booking_sandbox.safety_review x WHERE x.lab=l AND x.family=o AND x.revision=1
        AND NOT EXISTS(SELECT FROM booking_sandbox.safety_review y WHERE y.ticket=x.ticket AND y.revision=3))
    $$;
    REVOKE ALL ON FUNCTION booking_sandbox.pending_safety(uuid,uuid) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION booking_sandbox.pending_safety(uuid,uuid) TO medconnect_app_user;
    CREATE FUNCTION booking_sandbox.review_totals() RETURNS TABLE(open_cases bigint,open_corrections bigint)
    LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
      SELECT (SELECT count(*) FROM (SELECT DISTINCT ON(ticket) stage FROM booking_sandbox.safety_review
                       ORDER BY ticket,revision DESC) t WHERE stage<>'REVIEWED'),
             (SELECT count(*) FROM (SELECT DISTINCT ON(request_id) stage FROM booking_sandbox.correction_log
                       ORDER BY request_id,revision DESC) c WHERE stage NOT IN ('RELEASED','REJECTED','WITHDRAWN'))
    $$;
    REVOKE ALL ON FUNCTION booking_sandbox.review_totals() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION booking_sandbox.review_totals() TO medconnect_app_user;
    """)


def downgrade():
    op.execute("""
    DO $$ BEGIN
      IF EXISTS(SELECT FROM booking_sandbox.observation_history)
         OR EXISTS(SELECT FROM booking_sandbox.safety_review)
         OR EXISTS(SELECT FROM admin_doctor_verifications WHERE qualification_ref IS NOT NULL
                   OR evidence_ref IS NOT NULL OR review_due IS NOT NULL)
         OR EXISTS(SELECT FROM admin_privacy_requests WHERE request_type IN ('DUPLICATE_IDENTITY','DELETION','GRIEVANCE'))
      THEN RAISE EXCEPTION 'Preserve clinical governance evidence before rollback';
      END IF;
    END $$;
    DROP FUNCTION booking_sandbox.review_totals();
    DROP FUNCTION booking_sandbox.pending_safety(uuid,uuid);
    DROP TABLE booking_sandbox.safety_review, booking_sandbox.observation_history;
    ALTER TABLE admin_doctor_verifications DROP COLUMN qualification_ref, DROP COLUMN evidence_ref, DROP COLUMN review_due;
    ALTER TABLE admin_privacy_requests DROP CONSTRAINT admin_privacy_requests_request_type_check,
      ADD CONSTRAINT admin_privacy_requests_request_type_check CHECK
        (request_type IN ('ACCESS','CORRECTION','EXPORT','RESTRICTION','RETENTION_REVIEW'));
    """)
