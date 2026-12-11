"""Issue numeric cards on the existing patient UUID and retain printed card aliases."""

import sqlalchemy as sa
from alembic import op

from app.services import health_id_v1

revision = "0019_numeric_health_ids"
down_revision = "0018_audit_inbox_indexes"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    # Transactional DDL holds the table lock until all mappings and audits commit.
    op.add_column("global_patients", sa.Column("legacy_patient_id", sa.String(64)))
    if db.scalar(sa.text("""
        SELECT EXISTS (SELECT FROM global_patients
                       WHERE permanent_patient_id IS NOT NULL
                         AND permanent_patient_id NOT LIKE 'MC-P-%')
    """)):
        raise RuntimeError("Unexpected existing card format. Reconcile the source inventory before migration.")

    last_id = None
    while True:
        rows = db.scalars(sa.text("""
            SELECT id FROM global_patients WHERE permanent_patient_id LIKE 'MC-P-%'
              AND (CAST(:last_id AS uuid) IS NULL OR id > CAST(:last_id AS uuid))
            ORDER BY id LIMIT 500
        """), {"last_id": last_id}).all()
        if not rows:
            break
        for patient_id in rows:
            for _ in range(8):
                updated = db.execute(sa.text("""
                    UPDATE global_patients SET legacy_patient_id = permanent_patient_id,
                           permanent_patient_id = :candidate
                    WHERE id = :patient AND NOT EXISTS
                          (SELECT FROM global_patients WHERE permanent_patient_id = :candidate)
                """), {"patient": patient_id, "candidate": health_id_v1.generate()})
                if updated.rowcount == 1:
                    break
            else:
                raise RuntimeError("Health ID allocation retries exhausted. Migration rolled back.")
        last_id = rows[-1]

    op.create_index("ix_global_patients_legacy_patient_id", "global_patients", ["legacy_patient_id"], unique=True)
    op.execute("""
        CREATE FUNCTION aarogen_valid_health_id(value text) RETURNS boolean
        LANGUAGE SQL IMMUTABLE STRICT PARALLEL SAFE AS $$
            SELECT CASE WHEN value ~ '^[0-9]{14}$' THEN (
                SELECT sum(CASE WHEN i % 2 = 1 THEN 2*d - CASE WHEN d >= 5 THEN 9 ELSE 0 END
                                ELSE d END) % 10 = 0
                FROM generate_series(1, 14) AS pos(i)
                CROSS JOIN LATERAL (SELECT substr(value, i, 1)::int AS d) digit
            ) ELSE false END
        $$
    """)
    op.create_check_constraint("ck_global_health_id", "global_patients", "aarogen_valid_health_id(permanent_patient_id)")
    op.create_check_constraint("ck_global_legacy_card", "global_patients",
                               "legacy_patient_id IS NULL OR (legacy_patient_id LIKE 'MC-P-%' AND permanent_patient_id IS NOT NULL)")
    op.execute("""
        INSERT INTO audit_events (id, event_type, details)
        SELECT gen_random_uuid(), 'HEALTH_ID_MIGRATED',
               jsonb_build_object('global_patient_id', id, 'revision', '0019_numeric_health_ids')
        FROM global_patients WHERE legacy_patient_id IS NOT NULL
    """)
    op.execute("""
        CREATE FUNCTION aarogen_protect_card_ids() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF (OLD.permanent_patient_id IS NOT NULL AND NEW.permanent_patient_id IS DISTINCT FROM OLD.permanent_patient_id)
                OR NEW.legacy_patient_id IS DISTINCT FROM OLD.legacy_patient_id THEN
                RAISE EXCEPTION 'Issued patient identifiers are immutable' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER protect_issued_card BEFORE UPDATE OF permanent_patient_id, legacy_patient_id
        ON global_patients FOR EACH ROW EXECUTE FUNCTION aarogen_protect_card_ids()
    """)


def downgrade():
    op.execute("LOCK TABLE global_patients IN ACCESS EXCLUSIVE MODE")
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT FROM global_patients WHERE permanent_patient_id IS NOT NULL)")):
        raise RuntimeError("Issued Health IDs exist. Preserve mappings and roll forward.")
    op.execute("DROP TRIGGER protect_issued_card ON global_patients")
    op.execute("DROP FUNCTION aarogen_protect_card_ids()")
    op.drop_constraint("ck_global_legacy_card", "global_patients")
    op.drop_constraint("ck_global_health_id", "global_patients")
    op.execute("DROP FUNCTION aarogen_valid_health_id(text)")
    op.drop_index("ix_global_patients_legacy_patient_id", table_name="global_patients")
    op.drop_column("global_patients", "legacy_patient_id")
