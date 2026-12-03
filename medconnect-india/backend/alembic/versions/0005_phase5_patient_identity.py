"""Phase 5: Permanent Patient Health ID, Mobile OTP Verification, and Digital Card Schema

Revision ID: 0005_phase5_patient_identity
Revises: 0004_qc_and_westgard_rls
Create Date: 2026-11-23 23:59:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0005_phase5_patient_identity'
down_revision: Union[str, None] = '0004_qc_and_westgard_rls'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enhance global_patients table with permanent Patient ID and card metadata
    op.add_column(
        'global_patients',
        sa.Column('permanent_patient_id', sa.String(64), nullable=True, comment="Cryptographic Permanent MedConnect Patient ID")
    )
    op.add_column(
        'global_patients',
        sa.Column('full_name', sa.String(255), nullable=True, comment="Patient legal full name")
    )
    op.add_column(
        'global_patients',
        sa.Column('is_mobile_verified', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'global_patients',
        sa.Column('card_issued_at', sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        'global_patients',
        sa.Column('card_status', sa.String(32), server_default='ACTIVE', nullable=False)
    )

    op.create_index(
        'ix_global_patients_permanent_patient_id',
        'global_patients',
        ['permanent_patient_id'],
        unique=True
    )

    # 2. Create otp_verifications table for database-backed, zero-plaintext OTP storage
    op.create_table(
        'otp_verifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('phone_blind_index', sa.String(64), nullable=False),
        sa.Column('otp_verifier_hash', sa.String(64), nullable=False),
        sa.Column('purpose', sa.String(32), nullable=False),
        sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
        sa.Column('max_attempts', sa.Integer(), server_default='5', nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resend_after', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_verified', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_otp_verifications_phone_blind_index', 'otp_verifications', ['phone_blind_index'])
    op.create_index('ix_otp_verifications_purpose', 'otp_verifications', ['purpose'])
    op.create_index('ix_otp_verifications_expires_at', 'otp_verifications', ['expires_at'])

    # 3. Create patient_recovery_events table for audit logging
    op.create_table(
        'patient_recovery_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('global_patient_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('global_patients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_type', sa.String(64), nullable=False),
        sa.Column('ip_address', sa.String(64), nullable=True),
        sa.Column('user_agent', sa.String(255), nullable=True),
        sa.Column('status', sa.String(32), server_default='SUCCESS', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_patient_recovery_events_global_patient_id', 'patient_recovery_events', ['global_patient_id'])

    # 4. Permissions for runtime application role
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON otp_verifications TO medconnect_app_user;")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON patient_recovery_events TO medconnect_app_user;")
    op.execute("GRANT SELECT, INSERT, UPDATE ON global_patients TO medconnect_app_user;")


def downgrade() -> None:
    op.drop_table('patient_recovery_events')
    op.drop_table('otp_verifications')
    op.drop_index('ix_global_patients_permanent_patient_id', table_name='global_patients')
    op.drop_column('global_patients', 'card_status')
    op.drop_column('global_patients', 'card_issued_at')
    op.drop_column('global_patients', 'is_mobile_verified')
    op.drop_column('global_patients', 'full_name')
    op.drop_column('global_patients', 'permanent_patient_id')
