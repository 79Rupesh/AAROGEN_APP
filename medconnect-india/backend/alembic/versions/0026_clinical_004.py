"""CLINICAL-004: consultations, prescriptions, doctor signing keys, and doctor appointments.

Revision ID: 0026_clinical_004
Revises: 0025_security_001_mfa
Create Date: 2026-12-12 14:30:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID


revision: str = "0026_clinical_004"
down_revision: Union[str, Sequence[str], None] = "0025_security_001_mfa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table(
        "clinical_consultations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("consent_id", UUID(as_uuid=True), sa.ForeignKey("consent_grants.id"), nullable=False),
        sa.Column("global_patient_id", UUID(as_uuid=True), sa.ForeignKey("global_patients.id"), nullable=False),
        sa.Column("doctor_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("organization_name", sa.String(255), nullable=False),
        sa.Column("consultation_date", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="DRAFT"),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("parent_consultation_id", UUID(as_uuid=True), sa.ForeignKey("clinical_consultations.id"), nullable=True),
        sa.Column("root_consultation_id", UUID(as_uuid=True), sa.ForeignKey("clinical_consultations.id"), nullable=True),
        sa.Column("amendment_reason", sa.String(500), nullable=True),
        sa.Column("encrypted_payload", JSONB, nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_clinical_consultations_consent_id", "clinical_consultations", ["consent_id"])
    op.create_index("ix_clinical_consultations_patient_id", "clinical_consultations", ["global_patient_id"])
    op.create_index("ix_clinical_consultations_doctor_id", "clinical_consultations", ["doctor_user_id"])

    op.create_table(
        "doctor_signing_keys",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("public_key_hex", sa.String(64), nullable=False),
        sa.Column("key_fingerprint", sa.String(128), nullable=False),
        sa.Column("key_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("status", sa.String(16), nullable=False, server_default="ACTIVE"),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_doctor_signing_keys_user_id", "doctor_signing_keys", ["user_id"])
    op.execute(
        "CREATE UNIQUE INDEX uq_doctor_signing_key_active ON doctor_signing_keys (user_id) WHERE status = 'ACTIVE'"
    )

    op.create_table(
        "clinical_prescriptions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("prescription_number", sa.String(64), unique=True, nullable=False),
        sa.Column("consent_id", UUID(as_uuid=True), sa.ForeignKey("consent_grants.id"), nullable=False),
        sa.Column("consultation_id", UUID(as_uuid=True), sa.ForeignKey("clinical_consultations.id"), nullable=True),
        sa.Column("global_patient_id", UUID(as_uuid=True), sa.ForeignKey("global_patients.id"), nullable=False),
        sa.Column("doctor_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("parent_prescription_id", UUID(as_uuid=True), sa.ForeignKey("clinical_prescriptions.id"), nullable=True),
        sa.Column("root_prescription_id", UUID(as_uuid=True), sa.ForeignKey("clinical_prescriptions.id"), nullable=True),
        sa.Column("amendment_reason", sa.String(500), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="DRAFT"),
        sa.Column("encrypted_content", JSONB, nullable=False),
        sa.Column("pdf_encrypted", JSONB, nullable=True),
        sa.Column("pdf_sha256", sa.String(64), nullable=True),
        sa.Column("signing_key_id", UUID(as_uuid=True), sa.ForeignKey("doctor_signing_keys.id"), nullable=True),
        sa.Column("signature_ed25519", sa.Text, nullable=True),
        sa.Column("signed_payload_hash", sa.String(64), nullable=True),
        sa.Column("verification_code", sa.String(64), unique=True, nullable=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("signed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_clinical_prescriptions_consent_id", "clinical_prescriptions", ["consent_id"])
    op.create_index("ix_clinical_prescriptions_patient_id", "clinical_prescriptions", ["global_patient_id"])
    op.create_index("ix_clinical_prescriptions_doctor_id", "clinical_prescriptions", ["doctor_user_id"])

    op.create_table(
        "doctor_availability_slots",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("doctor_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_name", sa.String(255), nullable=False),
        sa.Column("slot_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("slot_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timezone_name", sa.String(64), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("status", sa.String(16), nullable=False, server_default="AVAILABLE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("slot_end > slot_start", name="ck_doctor_slot_window"),
        sa.UniqueConstraint("doctor_user_id", "slot_start", "slot_end", name="uq_doctor_slot_window"),
    )
    op.create_index("ix_doctor_availability_slots_doctor", "doctor_availability_slots", ["doctor_user_id", "slot_start"])

    op.create_table(
        "doctor_appointments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("slot_id", UUID(as_uuid=True), sa.ForeignKey("doctor_availability_slots.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("doctor_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("global_patient_id", UUID(as_uuid=True), sa.ForeignKey("global_patients.id"), nullable=False),
        sa.Column("patient_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="CONFIRMED"),
        sa.Column("reason", sa.String(500), nullable=True),
        sa.Column("cancellation_reason", sa.String(500), nullable=True),
        sa.Column("rescheduled_from_id", UUID(as_uuid=True), sa.ForeignKey("doctor_appointments.id"), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_doctor_appointments_doctor", "doctor_appointments", ["doctor_user_id"])
    op.create_index("ix_doctor_appointments_patient", "doctor_appointments", ["global_patient_id"])
    op.execute(
        "CREATE UNIQUE INDEX uq_active_slot_booking ON doctor_appointments (slot_id) WHERE status = 'CONFIRMED'"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_appt_idempotency ON doctor_appointments (patient_user_id, idempotency_key) WHERE idempotency_key IS NOT NULL"
    )

    # Row-Level Security & least-privilege grants
    actor_sql = "nullif(current_setting('app.clinical_user', true), '')::uuid"
    patient_join = f"""EXISTS (
        SELECT 1 FROM users u WHERE u.id = {actor_sql} AND u.is_active AND u.global_patient_id = %s.global_patient_id
    )"""
    doctor_join = f"""EXISTS (
        SELECT 1 FROM consent_grants g JOIN users u ON u.id = {actor_sql}
        WHERE g.id = %s.consent_id AND u.is_active AND u.is_doctor AND u.is_doctor_verified
          AND g.requesting_doctor_user_id = u.id AND g.clinical_access
          AND g.status = 'ACTIVE' AND g.scope = 'FULL_HISTORY' AND g.expires_at > now()
    )"""

    for tbl in ("clinical_consultations", "clinical_prescriptions"):
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY")
        visible_to_patient = "status NOT IN ('DRAFT', 'CANCELLED')"
        verify_cond = (
            " OR (status IN ('SIGNED', 'AMENDED') AND verification_code IS NOT NULL "
            "AND verification_code = nullif(current_setting('app.rx_verify_code', true), ''))"
            if tbl == "clinical_prescriptions"
            else ""
        )
        op.execute(
            f"CREATE POLICY {tbl}_select ON {tbl} FOR SELECT USING (({visible_to_patient} AND {patient_join % tbl}) OR ({doctor_join % tbl}){verify_cond})"
        )
        op.execute(
            f"CREATE POLICY {tbl}_insert ON {tbl} FOR INSERT WITH CHECK ({doctor_join % tbl})"
        )
        op.execute(
            f"CREATE POLICY {tbl}_update ON {tbl} FOR UPDATE USING ({doctor_join % tbl}) WITH CHECK ({doctor_join % tbl})"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON {tbl} TO medconnect_app_user")
        op.execute(f"REVOKE DELETE ON {tbl} FROM medconnect_app_user")

    op.execute("ALTER TABLE doctor_signing_keys ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE doctor_signing_keys FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""CREATE POLICY doctor_signing_keys_policy ON doctor_signing_keys
        USING (
            user_id = {actor_sql}
            OR EXISTS (SELECT 1 FROM users u WHERE u.id = {actor_sql} AND u.is_active)
            OR EXISTS (
                SELECT 1 FROM clinical_prescriptions rx
                WHERE rx.signing_key_id = doctor_signing_keys.id
                  AND rx.verification_code = nullif(current_setting('app.rx_verify_code', true), '')
            )
        )"""
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON doctor_signing_keys TO medconnect_app_user")
    op.execute("REVOKE DELETE ON doctor_signing_keys FROM medconnect_app_user")

    op.execute("ALTER TABLE doctor_availability_slots ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE doctor_availability_slots FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""CREATE POLICY doctor_slots_select ON doctor_availability_slots FOR SELECT
        USING (status = 'AVAILABLE' OR doctor_user_id = {actor_sql} OR EXISTS (SELECT 1 FROM doctor_appointments a WHERE a.slot_id = doctor_availability_slots.id AND a.patient_user_id = {actor_sql}))"""
    )
    op.execute(
        f"CREATE POLICY doctor_slots_insert ON doctor_availability_slots FOR INSERT WITH CHECK (doctor_user_id = {actor_sql})"
    )
    op.execute(
        f"""CREATE POLICY doctor_slots_update ON doctor_availability_slots FOR UPDATE
        USING (doctor_user_id = {actor_sql} OR EXISTS (SELECT 1 FROM users u WHERE u.id = {actor_sql} AND u.is_active AND u.global_patient_id IS NOT NULL))
        WITH CHECK (doctor_user_id = {actor_sql} OR EXISTS (SELECT 1 FROM users u WHERE u.id = {actor_sql} AND u.is_active AND u.global_patient_id IS NOT NULL))"""
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON doctor_availability_slots TO medconnect_app_user")
    op.execute("REVOKE DELETE ON doctor_availability_slots FROM medconnect_app_user")

    op.execute("ALTER TABLE doctor_appointments ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE doctor_appointments FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""CREATE POLICY doctor_appointments_policy ON doctor_appointments FOR ALL
        USING (doctor_user_id = {actor_sql} OR patient_user_id = {actor_sql})
        WITH CHECK (doctor_user_id = {actor_sql} OR patient_user_id = {actor_sql})"""
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON doctor_appointments TO medconnect_app_user")
    op.execute("REVOKE DELETE ON doctor_appointments FROM medconnect_app_user")

    op.execute(
        """
        CREATE OR REPLACE FUNCTION clinical_verify_rx_lookup(p_code TEXT)
        RETURNS TABLE (
            prescription_number VARCHAR,
            version INTEGER,
            status VARCHAR,
            issued_at TIMESTAMPTZ,
            signed_at TIMESTAMPTZ,
            pdf_sha256 VARCHAR,
            signature_ed25519 TEXT,
            doctor_user_id UUID,
            global_patient_id UUID,
            doctor_name VARCHAR,
            doctor_nmc_number VARCHAR,
            public_key_hex VARCHAR,
            key_status VARCHAR,
            key_revoked_at TIMESTAMPTZ
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT
                rx.prescription_number,
                rx.version,
                rx.status,
                rx.issued_at,
                rx.signed_at,
                rx.pdf_sha256,
                rx.signature_ed25519,
                rx.doctor_user_id,
                rx.global_patient_id,
                u.full_name,
                u.doctor_nmc_number,
                k.public_key_hex,
                k.status,
                k.revoked_at
            FROM clinical_prescriptions rx
            JOIN users u ON u.id = rx.doctor_user_id
            LEFT JOIN doctor_signing_keys k ON k.id = rx.signing_key_id
            WHERE rx.verification_code = p_code
              AND rx.status IN ('SIGNED', 'AMENDED')
            LIMIT 1;
        $$;
        GRANT EXECUTE ON FUNCTION clinical_verify_rx_lookup(TEXT) TO medconnect_app_user;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS clinical_verify_rx_lookup(TEXT);")
    for tbl in (
        "doctor_appointments",
        "doctor_availability_slots",
        "clinical_prescriptions",
        "doctor_signing_keys",
        "clinical_consultations",
    ):
        op.execute(f"DROP TABLE IF EXISTS {tbl} CASCADE")
