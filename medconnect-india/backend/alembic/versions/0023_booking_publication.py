"""Immutable, custodian-published branch booking counts."""
from alembic import op

revision = "0023_booking_publication"
down_revision = "0022_lab_quality_policy"
branch_labels = depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE booking_sandbox.booking_publication(
          lab uuid NOT NULL,site uuid NOT NULL,at timestamptz NOT NULL,metrics jsonb NOT NULL,
          PRIMARY KEY(lab,site),FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id));
        ALTER TABLE booking_sandbox.booking_publication ENABLE ROW LEVEL SECURITY;
        ALTER TABLE booking_sandbox.booking_publication FORCE ROW LEVEL SECURITY;
        CREATE POLICY publication_read ON booking_sandbox.booking_publication FOR SELECT USING(
          lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid AND
          (branch_sandbox.allowed(site,'OWNER',NULL) OR branch_sandbox.allowed(site,'BRANCH_PROFILE',NULL)));
        GRANT SELECT ON booking_sandbox.booking_publication TO medconnect_app_user;
        CREATE POLICY archive_check ON booking_sandbox.booking_publication FOR SELECT TO medconnect_migrator USING(true);
        CREATE PROCEDURE booking_sandbox.publish_booking_counts(target_lab uuid)
        LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog AS $$
        BEGIN
          WITH facts AS MATERIALIZED (
            SELECT b.id,b.site,b.patient,b.status,b.method,o.status='COMPLETED' AS completed,
                   EXISTS(SELECT FROM booking_sandbox.events e WHERE e.booking=b.id AND e.kind='BOOKING_RESCHEDULED') AS moved
            FROM booking_sandbox.bookings b LEFT JOIN public.test_orders o ON (o.tenant_id,o.id)=(b.lab,b.order_id)
            WHERE b.lab=target_lab
          ), small AS (
            SELECT site FROM facts GROUP BY site,status,method,coalesce(completed,false),moved
            HAVING count(DISTINCT patient)<5
          ), metrics AS (
            SELECT b.id AS site,count(f.id) AS total,count(f.id) FILTER(WHERE f.status='CONFIRMED') AS confirmed,
              count(f.id) FILTER(WHERE f.status='CANCELLED') AS cancelled,count(f.id) FILTER(WHERE f.completed) AS completed,
              count(f.id) FILTER(WHERE f.moved) AS rescheduled,count(f.id) FILTER(WHERE f.method='HOME') AS home
            FROM branch_sandbox.laboratory_branches b LEFT JOIN facts f ON f.site=b.id
            WHERE b.laboratory_id=target_lab GROUP BY b.id
          )
          INSERT INTO booking_sandbox.booking_publication(lab,site,at,metrics)
          SELECT target_lab,m.site,statement_timestamp(),
              (SELECT jsonb_object_agg(k,CASE WHEN v::bigint>0 AND EXISTS(SELECT FROM small s WHERE s.site=m.site)
                      THEN to_jsonb('SUPPRESSED'::text) ELSE to_jsonb(v::bigint) END)
               FROM jsonb_each_text(to_jsonb(m)-'site') AS t(k,v))
          FROM metrics m WHERE NOT EXISTS(SELECT FROM booking_sandbox.booking_publication WHERE lab=target_lab)
          ON CONFLICT DO NOTHING;
        END
        $$;
        REVOKE ALL ON PROCEDURE booking_sandbox.publish_booking_counts(uuid) FROM PUBLIC
    """)


def downgrade():
    op.execute("""DO $$ BEGIN IF EXISTS(SELECT FROM booking_sandbox.booking_publication) THEN
        RAISE EXCEPTION 'Published statistics require an archive'; END IF; END $$""")
    op.execute("DROP PROCEDURE booking_sandbox.publish_booking_counts(uuid)")
    op.execute("DROP TABLE booking_sandbox.booking_publication")

