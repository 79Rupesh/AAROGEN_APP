"""Doctor Portal Role Fields and Consent Lifecycle Extensions

Revision ID: 0009_doctor_consent_lifecycle
Revises: 0008_pathologist_signing_keys
Create Date: 2026-11-25 23:58:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0009_doctor_consent_lifecycle'
down_revision: Union[str, None] = '0008_pathologist_signing_keys'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add doctor identity & unverified status columns to users
    op.add_column('users', sa.Column('is_doctor', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('users', sa.Column('is_doctor_verified', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('users', sa.Column('doctor_nmc_number', sa.String(length=64), nullable=True))
    op.add_column('users', sa.Column('doctor_specialization', sa.String(length=128), nullable=True))
    op.add_column('users', sa.Column('doctor_clinic_name', sa.String(length=255), nullable=True))

    # 2. Extend consent_grants for doctor-specific consent requests, purpose, and rejection
    op.alter_column('consent_grants', 'requesting_tenant_id', existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.add_column(
        'consent_grants',
        sa.Column('requesting_doctor_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    )
    op.create_index('ix_consent_grants_doctor_user_id', 'consent_grants', ['requesting_doctor_user_id'])
    op.add_column('consent_grants', sa.Column('purpose', sa.String(length=255), nullable=True))
    op.add_column('consent_grants', sa.Column('rejected_at', sa.DateTime(timezone=True), nullable=True))

    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'medconnect_app_user') THEN
                GRANT SELECT, INSERT, UPDATE ON consent_grants TO medconnect_app_user;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.drop_column('consent_grants', 'rejected_at')
    op.drop_column('consent_grants', 'purpose')
    op.drop_index('ix_consent_grants_doctor_user_id', table_name='consent_grants')
    op.drop_column('consent_grants', 'requesting_doctor_user_id')
    op.alter_column('consent_grants', 'requesting_tenant_id', existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_column('users', 'doctor_clinic_name')
    op.drop_column('users', 'doctor_specialization')
    op.drop_column('users', 'doctor_nmc_number')
    op.drop_column('users', 'is_doctor_verified')
    op.drop_column('users', 'is_doctor')
