"""Doctor X25519 Encryption Keys, PoP Challenges, and Re-Encrypted Capsules

Revision ID: 0010_doctor_key_rewrapping
Revises: 0009_doctor_consent_lifecycle
Create Date: 2026-11-26 22:05:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0010_doctor_key_rewrapping'
down_revision: Union[str, None] = '0009_doctor_consent_lifecycle'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'doctor_encryption_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('public_key_b64', sa.String(length=128), nullable=False),
        sa.Column('key_fingerprint', sa.String(length=128), nullable=False),
        sa.Column('key_version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('status', sa.String(length=16), server_default='ACTIVE', nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_doctor_encryption_keys_user_id', 'doctor_encryption_keys', ['user_id'])
    op.create_index('ix_doctor_encryption_keys_fingerprint', 'doctor_encryption_keys', ['key_fingerprint'])
    op.create_index('ix_doctor_encryption_keys_status', 'doctor_encryption_keys', ['status'])

    op.create_table(
        'doctor_key_challenges',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('public_key_b64', sa.String(length=128), nullable=False),
        sa.Column('server_ephemeral_public_b64', sa.String(length=128), nullable=False),
        sa.Column('server_ephemeral_private_wrapped', postgresql.JSONB(), nullable=False),
        sa.Column('challenge_nonce_b64', sa.String(length=64), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_doctor_key_challenges_user_id', 'doctor_key_challenges', ['user_id'])

    op.create_table(
        'doctor_report_key_capsules',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('consent_grant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('consent_grants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('diagnostic_reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('global_patient_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('global_patients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('doctor_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('doctor_key_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('doctor_encryption_keys.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('doctor_key_version', sa.Integer(), nullable=False),
        sa.Column('patient_key_version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('encrypted_dek', sa.String(length=512), nullable=False),
        sa.Column('nonce', sa.String(length=64), nullable=False),
        sa.Column('ephemeral_public_key', sa.String(length=128), nullable=False),
        sa.Column('aad_context', sa.String(length=512), nullable=False),
        sa.Column('is_revoked', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('consent_grant_id', 'report_id', 'doctor_key_id', name='uq_consent_report_doc_key'),
    )
    op.create_index('ix_doctor_report_key_capsules_consent_id', 'doctor_report_key_capsules', ['consent_grant_id'])
    op.create_index('ix_doctor_report_key_capsules_report_id', 'doctor_report_key_capsules', ['report_id'])
    op.create_index('ix_doctor_report_key_capsules_patient_id', 'doctor_report_key_capsules', ['global_patient_id'])
    op.create_index('ix_doctor_report_key_capsules_doctor_id', 'doctor_report_key_capsules', ['doctor_user_id'])
    op.create_index('ix_doctor_report_key_capsules_is_revoked', 'doctor_report_key_capsules', ['is_revoked'])

    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'medconnect_app_user') THEN
                GRANT SELECT, INSERT, UPDATE ON doctor_encryption_keys TO medconnect_app_user;
                GRANT SELECT, INSERT, UPDATE ON doctor_key_challenges TO medconnect_app_user;
                GRANT SELECT, INSERT, UPDATE ON doctor_report_key_capsules TO medconnect_app_user;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.drop_table('doctor_report_key_capsules')
    op.drop_table('doctor_key_challenges')
    op.drop_table('doctor_encryption_keys')
