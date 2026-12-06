"""Patient-authorized clinician-authored records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "0012_clinical_entries"
down_revision = "0011_portal_account"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("consent_grants", sa.Column("clinical_access", sa.Boolean, nullable=False, server_default=sa.false()))
    op.create_table("clinical_entries",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("consent_id", UUID, sa.ForeignKey("consent_grants.id"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("encrypted_details", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_clinical_entries_consent_id", "clinical_entries", ["consent_id"])
    op.execute("ALTER TABLE clinical_entries ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE clinical_entries FORCE ROW LEVEL SECURITY")
    patient = "g.global_patient_id = u.global_patient_id"
    doctor = """g.requesting_doctor_user_id = u.id AND u.is_doctor_verified AND g.clinical_access
                AND g.status = 'ACTIVE' AND g.scope = 'FULL_HISTORY' AND g.expires_at > now()"""
    relation = """SELECT 1 FROM consent_grants g JOIN users u ON u.id = nullif(current_setting('app.clinical_user', true), '')::uuid
                  WHERE g.id = clinical_entries.consent_id AND u.is_active"""
    op.execute(f"CREATE POLICY clinical_read ON clinical_entries FOR SELECT USING (EXISTS ({relation} AND (({patient}) OR ({doctor}))))")
    op.execute(f"CREATE POLICY clinical_write ON clinical_entries FOR INSERT WITH CHECK (EXISTS ({relation} AND ({doctor})))")
    op.execute("GRANT SELECT, INSERT ON clinical_entries TO medconnect_app_user")
    op.execute("REVOKE UPDATE, DELETE ON clinical_entries FROM medconnect_app_user")


def downgrade():
    op.drop_table("clinical_entries")
    op.drop_column("consent_grants", "clinical_access")
