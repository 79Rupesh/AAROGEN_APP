"""TEST ONLY gateway staging. No write privileges on clinical records."""
from alembic import op

revision = "0029_gateway_002"
down_revision = "0028_android_006"
branch_labels = depends_on = None

GRANTS = {
    "machine": "credential,verify_key,expires,revoked,seen,pending,failures",
    "mapping": "reviewer,approved",
    "receipt": "",
    "frame": "duplicates,disposition,reviewer,decided",
    "slot": "entered,technician",
    "print_job": "state,finished",
}


def upgrade():
    op.execute("""
    CREATE SCHEMA gateway_test;
    REVOKE ALL ON SCHEMA gateway_test FROM PUBLIC;
    GRANT USAGE ON SCHEMA gateway_test TO medconnect_app_user;
    ALTER TABLE booking_sandbox.analyzer_binding ADD COLUMN binding_live boolean
      GENERATED ALWAYS AS (revoked_at IS NULL) STORED,
      ADD CONSTRAINT gateway_binding UNIQUE(lab,site,serial,binding_live);
    CREATE TABLE gateway_test.machine(
      lab uuid NOT NULL,site uuid NOT NULL,id uuid PRIMARY KEY,serial text NOT NULL,
      binding_live boolean NOT NULL DEFAULT true, profile text NOT NULL,registered_by uuid NOT NULL REFERENCES users,
      registered timestamptz NOT NULL DEFAULT now(), credential uuid UNIQUE NOT NULL,
      verify_key bytea NOT NULL CHECK(octet_length(verify_key)=32),expires timestamptz NOT NULL,
      revoked timestamptz,seen timestamptz,pending integer,failures integer,
      UNIQUE(lab,site,id),FOREIGN KEY(lab,site,serial,binding_live)
        REFERENCES booking_sandbox.analyzer_binding(lab,site,serial,binding_live) ON UPDATE CASCADE);
    CREATE UNIQUE INDEX live_device ON gateway_test.machine(lab,site,serial) WHERE revoked IS NULL;
    CREATE UNIQUE INDEX unique_key ON gateway_test.machine(verify_key);
    CREATE TABLE gateway_test.mapping(
      lab uuid NOT NULL,site uuid NOT NULL,machine uuid NOT NULL,external text NOT NULL,version integer NOT NULL,
      code text NOT NULL,unit text,source text NOT NULL,author uuid NOT NULL REFERENCES users,
      reviewer uuid REFERENCES users,approved timestamptz,created timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY(machine,external,version),CHECK(reviewer<>author),
      FOREIGN KEY(lab,site,machine) REFERENCES gateway_test.machine(lab,site,id),
      FOREIGN KEY(lab,code) REFERENCES test_catalog(tenant_id,code));
    CREATE TABLE gateway_test.receipt(
      lab uuid NOT NULL,site uuid NOT NULL,result uuid PRIMARY KEY REFERENCES test_results,
      actor uuid NOT NULL REFERENCES users,created timestamptz NOT NULL DEFAULT now(),
      FOREIGN KEY(lab,site) REFERENCES booking_sandbox.sites,
      UNIQUE(lab,site,result));
    CREATE TABLE gateway_test.frame(
      lab uuid NOT NULL,site uuid NOT NULL,id uuid PRIMARY KEY,machine uuid NOT NULL,credential uuid NOT NULL,
      external text NOT NULL,digest text NOT NULL,source bytea NOT NULL,stamp bigint,
      received timestamptz NOT NULL DEFAULT clock_timestamp(),version integer,
      outcome text NOT NULL CHECK(outcome IN ('STAGED','QUARANTINED')),reason text,
      duplicates integer NOT NULL DEFAULT 0,disposition text,reviewer uuid REFERENCES users,decided timestamptz,
      UNIQUE(machine,digest),UNIQUE(lab,site,id),
      FOREIGN KEY(lab,site,machine) REFERENCES gateway_test.machine(lab,site,id));
    CREATE UNIQUE INDEX canonical_frame ON gateway_test.frame(machine,external) WHERE outcome='STAGED';
    CREATE INDEX frame_identity ON gateway_test.frame(machine,external);
    CREATE INDEX frame_time ON gateway_test.frame(lab,site,received DESC);
    CREATE TABLE gateway_test.slot(
      lab uuid NOT NULL,site uuid NOT NULL,frame uuid NOT NULL,result uuid PRIMARY KEY,
      external text NOT NULL,code text NOT NULL,entered timestamptz,technician uuid REFERENCES users,
      FOREIGN KEY(lab,site,result) REFERENCES gateway_test.receipt(lab,site,result),
      FOREIGN KEY(lab,site,frame) REFERENCES gateway_test.frame(lab,site,id));
    CREATE TABLE gateway_test.print_job(
      lab uuid NOT NULL,site uuid NOT NULL,id uuid PRIMARY KEY,actor uuid NOT NULL REFERENCES users,
      session_id uuid NOT NULL,booking uuid,report_order uuid REFERENCES test_orders,kind text NOT NULL,ref text NOT NULL,
      CHECK(num_nonnulls(booking,report_order)=1 AND (kind='REPORT')=(report_order IS NOT NULL)),
      digest text NOT NULL,copies integer NOT NULL CHECK(copies BETWEEN 1 AND 2),reprint boolean NOT NULL,
      state text NOT NULL CHECK(state IN ('PENDING','CANCELLED','FAILED','VIRTUAL')),created timestamptz DEFAULT now(),
      finished timestamptz,FOREIGN KEY(lab,site,booking) REFERENCES booking_sandbox.bookings(lab,site,id));
    CREATE INDEX print_history ON gateway_test.print_job(lab,site,kind,ref);
    """)
    for name, updates in GRANTS.items():
        table = "gateway_test." + name
        scope = """lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid
          AND site=nullif(current_setting('app.gateway_site',true),'')::uuid"""
        if name == "print_job":
            scope += " AND booking_sandbox.qc_actor() IS NOT NULL"
            op.execute(f"""CREATE POLICY own_job ON {table} AS RESTRICTIVE FOR UPDATE TO medconnect_app_user
                USING (actor=booking_sandbox.qc_actor() AND session_id=nullif(current_setting('app.session_id',true),'')::uuid)""")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY scope ON {table} TO medconnect_app_user USING ({scope}) WITH CHECK ({scope})")
        op.execute(f"CREATE POLICY preservation ON {table} FOR SELECT TO medconnect_migrator USING(true)")
        op.execute(f"GRANT SELECT,INSERT ON {table} TO medconnect_app_user")
        if updates:
            op.execute(f"GRANT UPDATE({updates}) ON {table} TO medconnect_app_user")


def downgrade():
    for name in reversed(GRANTS):
        op.execute(f"""DO $$ BEGIN IF EXISTS(SELECT FROM gateway_test.{name}) THEN
            RAISE EXCEPTION 'Preserve gateway evidence before rollback'; END IF; END $$""")
        op.execute(f"DROP TABLE gateway_test.{name}")
    op.execute("DROP SCHEMA gateway_test")
    op.execute("ALTER TABLE booking_sandbox.analyzer_binding DROP CONSTRAINT gateway_binding, DROP COLUMN binding_live")
