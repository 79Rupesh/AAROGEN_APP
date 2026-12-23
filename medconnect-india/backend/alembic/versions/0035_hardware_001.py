"""TEST ONLY gateway inventory and non-reusable credential history."""
from alembic import op

revision = "0035_hardware_001"
down_revision = "0034_core_integrity_0034"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    ALTER TABLE gateway_test.machine ADD COLUMN display_name varchar(64),
        ADD COLUMN manufacturer varchar(64), ADD COLUMN model varchar(64);
    CREATE TABLE gateway_test.key_history(
        lab uuid NOT NULL, site uuid NOT NULL, machine uuid NOT NULL,
        credential uuid PRIMARY KEY, fingerprint bytea UNIQUE NOT NULL CHECK(octet_length(fingerprint)=32),
        recorded timestamptz NOT NULL DEFAULT clock_timestamp(),
        FOREIGN KEY(lab,site,machine) REFERENCES gateway_test.machine(lab,site,id));
    INSERT INTO gateway_test.key_history(lab,site,machine,credential,fingerprint)
        SELECT lab,site,id,credential,sha256(verify_key) FROM gateway_test.machine;
    ALTER TABLE gateway_test.key_history ENABLE ROW LEVEL SECURITY;
    ALTER TABLE gateway_test.key_history FORCE ROW LEVEL SECURITY;
    REVOKE ALL ON gateway_test.key_history FROM PUBLIC,medconnect_app_user;
    GRANT SELECT, INSERT ON gateway_test.key_history TO medconnect_app_user;
    CREATE POLICY scoped_read ON gateway_test.key_history FOR SELECT TO medconnect_app_user
        USING(lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid
          AND site=nullif(current_setting('app.gateway_site',true),'')::uuid);
    CREATE POLICY registration ON gateway_test.key_history FOR INSERT TO medconnect_app_user
        WITH CHECK(pg_trigger_depth()=1 AND lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid
          AND site=nullif(current_setting('app.gateway_site',true),'')::uuid);
    CREATE POLICY preservation ON gateway_test.key_history FOR SELECT TO medconnect_migrator USING(true);
    CREATE FUNCTION gateway_test.remember_key() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$
    BEGIN
        INSERT INTO gateway_test.key_history(lab,site,machine,credential,fingerprint)
        VALUES(NEW.lab,NEW.site,NEW.id,NEW.credential,sha256(NEW.verify_key));
        RETURN NEW;
    END $$;
    REVOKE ALL ON FUNCTION gateway_test.remember_key() FROM PUBLIC;
    CREATE TRIGGER gateway_key_event AFTER INSERT OR UPDATE OF credential,verify_key
        ON gateway_test.machine FOR EACH ROW EXECUTE FUNCTION gateway_test.remember_key();
    """)


def downgrade():
    op.execute("""
    DO $$ BEGIN
        IF EXISTS (SELECT FROM gateway_test.machine WHERE display_name IS NOT NULL
          OR manufacturer IS NOT NULL OR model IS NOT NULL OR profile IN ('ASTM-TEST-2','HL7-TEST-2'))
          OR EXISTS (SELECT FROM gateway_test.key_history k WHERE NOT EXISTS (
              SELECT FROM gateway_test.machine m WHERE m.id=k.machine AND m.credential=k.credential))
        THEN RAISE EXCEPTION 'Preserve hardware registry and retired key evidence before rollback';
        END IF;
    END $$;
    DROP TRIGGER gateway_key_event ON gateway_test.machine;
    DROP FUNCTION gateway_test.remember_key();
    DROP TABLE gateway_test.key_history;
    ALTER TABLE gateway_test.machine DROP COLUMN display_name, DROP COLUMN manufacturer, DROP COLUMN model;
    """)
