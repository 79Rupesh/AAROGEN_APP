"""Install sandbox QC row policies and enforce independent transitions."""
from pathlib import Path

from alembic import op

revision = "0024_lab002_access_enforcement"
down_revision = "0023_booking_publication"
branch_labels = None
depends_on = None


def upgrade():
    rules = Path(__file__).resolve().parents[2] / "app" / "booking" / "quality_access.sql"
    op.execute(rules.read_text(encoding="utf-8"))
    op.execute("""
        ALTER PROCEDURE booking_sandbox.publish_booking_counts(uuid) RENAME TO publish_booking_counts_base;
        CREATE PROCEDURE booking_sandbox.publish_booking_counts(target_lab uuid)
        LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog AS $$
        BEGIN
          IF target_lab IS NULL OR current_user <> 'aarogen_booking_publisher'
              OR target_lab::text IS DISTINCT FROM current_setting('app.current_tenant_id',true) THEN
            RAISE EXCEPTION 'Publisher and explicit tenant context required' USING ERRCODE='42501';
          END IF;
          PERFORM pg_advisory_xact_lock(hashtextextended(target_lab::text,0));
          IF EXISTS(SELECT FROM booking_sandbox.booking_publication WHERE lab=target_lab) THEN RETURN; END IF;
          WITH facts AS MATERIALIZED (
            SELECT b.id,b.site,b.patient,b.status,b.method,coalesce(o.status='COMPLETED',false) AS completed,
                EXISTS(SELECT FROM booking_sandbox.events e WHERE e.booking=b.id AND e.kind='BOOKING_RESCHEDULED') AS moved
            FROM booking_sandbox.bookings b LEFT JOIN public.test_orders o ON (o.tenant_id,o.id)=(b.lab,b.order_id)
            WHERE b.lab=target_lab
          ), small AS (
            SELECT site FROM facts GROUP BY site,status,method,completed,moved
            HAVING count(DISTINCT patient)<5
          ), metrics AS (
            SELECT b.id AS site,count(f.id) AS total,count(f.id) FILTER(WHERE f.status='CONFIRMED') AS confirmed,
              count(f.id) FILTER(WHERE f.status='CANCELLED') AS cancelled,count(f.id) FILTER(WHERE f.completed) AS completed,
              count(f.id) FILTER(WHERE f.moved) AS rescheduled,count(f.id) FILTER(WHERE f.method='HOME') AS home,
              count(f.id) FILTER(WHERE f.status='NO_SHOW') AS no_show
            FROM branch_sandbox.laboratory_branches b LEFT JOIN facts f ON f.site=b.id
            WHERE b.laboratory_id=target_lab GROUP BY b.id
          )
          INSERT INTO booking_sandbox.booking_publication(lab,site,at,metrics)
          SELECT target_lab,m.site,statement_timestamp(),
             (SELECT jsonb_object_agg(k,CASE WHEN v::bigint>0 AND EXISTS(SELECT FROM small s WHERE s.site=m.site)
               THEN to_jsonb('SUPPRESSED'::text) ELSE to_jsonb(v::bigint) END)
              FROM jsonb_each_text(to_jsonb(m)-'site') AS t(k,v))
          FROM metrics m;
        END $$;
        REVOKE ALL ON PROCEDURE booking_sandbox.publish_booking_counts(uuid) FROM PUBLIC, medconnect_app_user;

        DROP POLICY visit_access ON booking_sandbox.home_visit;
        CREATE POLICY visit_desk ON booking_sandbox.home_visit
          USING (lab::text=current_setting('app.current_tenant_id',true) AND branch_sandbox.allowed(site,'PAY',NULL))
          WITH CHECK (lab::text=current_setting('app.current_tenant_id',true) AND branch_sandbox.allowed(site,'PAY',NULL));
        CREATE POLICY visit_collector_read ON booking_sandbox.home_visit FOR SELECT
          USING (lab::text=current_setting('app.current_tenant_id',true)
                 AND worker=booking_sandbox.qc_actor() AND booking_sandbox.collector_ok(lab,site,worker));
        CREATE POLICY visit_collector_progress ON booking_sandbox.home_visit FOR UPDATE
          USING (lab::text=current_setting('app.current_tenant_id',true) AND phase IN ('ASSIGNED','COLLECTED')
                 AND worker=booking_sandbox.qc_actor() AND booking_sandbox.collector_ok(lab,site,worker))
          WITH CHECK (lab::text=current_setting('app.current_tenant_id',true) AND phase IN ('COLLECTED','FAILED','HANDED_OVER')
                 AND worker=booking_sandbox.qc_actor() AND booking_sandbox.collector_ok(lab,site,worker));
        REVOKE UPDATE ON booking_sandbox.home_visit FROM medconnect_app_user;
        GRANT UPDATE(worker,phase,order_id) ON booking_sandbox.home_visit TO medconnect_app_user;

        ALTER TABLE booking_sandbox.analyzer_binding ADD COLUMN revoked_at timestamptz;
        GRANT UPDATE (revoked_at) ON booking_sandbox.analyzer_binding TO medconnect_app_user;
        CREATE POLICY binding_revoke ON booking_sandbox.analyzer_binding AS RESTRICTIVE FOR UPDATE TO medconnect_app_user
          USING (booking_sandbox.qc_authorized(lab,site,'APPROVE') AND revoked_at IS NULL)
          WITH CHECK (booking_sandbox.qc_authorized(lab,site,'APPROVE') AND revoked_at IS NOT NULL);
        CREATE FUNCTION booking_sandbox.serialize_binding_change() RETURNS trigger
        LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog AS $$
        BEGIN
          IF NOT pg_try_advisory_xact_lock(hashtextextended(old.lab::text,0)) THEN
            RAISE EXCEPTION 'A clinical transaction is in progress' USING ERRCODE='40001';
          END IF;
          RETURN new;
        END $$;
        CREATE TRIGGER serialize_binding_change BEFORE UPDATE ON booking_sandbox.analyzer_binding
          FOR EACH ROW EXECUTE FUNCTION booking_sandbox.serialize_binding_change();
        REVOKE ALL ON FUNCTION booking_sandbox.serialize_binding_change() FROM PUBLIC;
        CREATE UNIQUE INDEX quality_policy_one_active
          ON booking_sandbox.quality_policy (lab,site,serial,code) NULLS NOT DISTINCT WHERE stage='ACTIVE';
        CREATE FUNCTION booking_sandbox.check_quality_transition() RETURNS trigger
        LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog AS $$
        DECLARE
          actor uuid := booking_sandbox.qc_actor();
        BEGIN
          IF old.stage='DRAFT' AND new.stage='PENDING_APPROVAL' THEN
            IF NOT booking_sandbox.qc_authorized(old.lab,old.site,'DRAFT') THEN
              RAISE EXCEPTION 'Draft authority required' USING ERRCODE='42501';
            END IF;
          ELSE
            -- Share the same transaction lock as API policy changes and releases.
            IF NOT pg_try_advisory_xact_lock(hashtextextended(old.lab::text,0)) THEN
              RAISE EXCEPTION 'A clinical transaction is in progress' USING ERRCODE='40001';
            END IF;
            IF NOT booking_sandbox.qc_authorized(old.lab,old.site,'APPROVE') OR NOT (
              (old.stage='PENDING_APPROVAL' AND new.stage='APPROVED' AND actor<>old.author
                AND new.approver IS NOT DISTINCT FROM actor)
              OR (old.stage='APPROVED' AND new.stage='ACTIVE' AND actor<>old.author AND old.approver<>old.author
                AND new.activated IS NOT NULL AND now()>=(old.spec->>'effective')::timestamptz
                AND now()<(old.spec->>'review')::timestamptz)
              OR (old.stage='ACTIVE' AND new.stage='SUPERSEDED')
              OR (old.stage IN ('PENDING_APPROVAL','APPROVED','ACTIVE') AND new.stage='REVOKED')
            ) THEN
              RAISE EXCEPTION 'Independent approval and a valid transition required' USING ERRCODE='42501';
            END IF;
          END IF;
          IF (new.stage<>'APPROVED' AND new.approver IS DISTINCT FROM old.approver)
            OR (new.stage<>'ACTIVE' AND new.activated IS DISTINCT FROM old.activated) THEN
            RAISE EXCEPTION 'Approval history is immutable' USING ERRCODE='42501';
          END IF;
          RETURN new;
        END
        $$;
        CREATE TRIGGER quality_transition BEFORE UPDATE ON booking_sandbox.quality_policy
          FOR EACH ROW EXECUTE FUNCTION booking_sandbox.check_quality_transition();
        REVOKE ALL ON FUNCTION booking_sandbox.check_quality_transition() FROM PUBLIC;
    """)


def downgrade():
    op.execute("""
        DO $$ BEGIN
          IF EXISTS(SELECT FROM booking_sandbox.analyzer_binding WHERE revoked_at IS NOT NULL) THEN
            RAISE EXCEPTION 'Analyzer revocation history requires a reviewed archive';
          END IF;
        END $$;
        DROP PROCEDURE booking_sandbox.publish_booking_counts(uuid);
        ALTER PROCEDURE booking_sandbox.publish_booking_counts_base(uuid) RENAME TO publish_booking_counts;
        DROP TRIGGER quality_transition ON booking_sandbox.quality_policy;
        DROP FUNCTION booking_sandbox.check_quality_transition();
        DROP INDEX booking_sandbox.quality_policy_one_active;
        DROP TRIGGER serialize_binding_change ON booking_sandbox.analyzer_binding;
        DROP FUNCTION booking_sandbox.serialize_binding_change();
        DROP POLICY binding_revoke ON booking_sandbox.analyzer_binding;
        DROP POLICY binding_insert ON booking_sandbox.analyzer_binding;
        ALTER TABLE booking_sandbox.analyzer_binding DROP COLUMN revoked_at;
        DROP POLICY decision_access ON booking_sandbox.quality_decision;
        DROP POLICY result_access ON booking_sandbox.result_source;
        DROP POLICY run_access ON booking_sandbox.quality_run_source;
        DROP POLICY binding_access ON booking_sandbox.analyzer_binding;
        DROP POLICY draft_only ON booking_sandbox.quality_policy;
        DROP POLICY scoped_policies ON booking_sandbox.quality_policy;
        DROP POLICY own_grants ON booking_sandbox.quality_authority;
        DROP POLICY visit_collector_progress ON booking_sandbox.home_visit;
        DROP POLICY visit_collector_read ON booking_sandbox.home_visit;
        DROP POLICY visit_desk ON booking_sandbox.home_visit;
        CREATE POLICY visit_access ON booking_sandbox.home_visit USING (
          lab::text=current_setting('app.current_tenant_id',true) AND (
             branch_sandbox.allowed(site,'PAY',NULL) OR (
             worker::text=current_setting('app.actor_id',true) AND booking_sandbox.collector_ok(lab,site,worker))));
        GRANT UPDATE ON booking_sandbox.home_visit TO medconnect_app_user;
        DROP FUNCTION booking_sandbox.qc_assigned(uuid,uuid,uuid), booking_sandbox.qc_authorized(uuid,uuid,text);
        DROP FUNCTION booking_sandbox.qc_actor();
    """)

