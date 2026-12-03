"""Pathologist Signing Key Registry for Trusted Provenance, Rotation & Revocation

Revision ID: 0008_pathologist_signing_keys
Revises: 0007_critical_sec_remediation
Create Date: 2026-11-25 22:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0008_pathologist_signing_keys'
down_revision: Union[str, None] = '0007_critical_sec_remediation'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'pathologist_signing_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('laboratory_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('public_key_hex', sa.String(length=64), nullable=False),
        sa.Column('key_version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('status', sa.String(length=16), server_default='ACTIVE', nullable=False),
        sa.Column('enrolled_by_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_pathologist_signing_keys_user_id', 'pathologist_signing_keys', ['user_id'])
    op.create_index('ix_pathologist_signing_keys_lab_id', 'pathologist_signing_keys', ['laboratory_id'])
    op.create_index('ix_pathologist_signing_keys_pub', 'pathologist_signing_keys', ['public_key_hex'])
    op.create_index('ix_pathologist_signing_keys_status', 'pathologist_signing_keys', ['status'])

    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'medconnect_app_user') THEN
                GRANT SELECT, INSERT, UPDATE ON pathologist_signing_keys TO medconnect_app_user;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.drop_table('pathologist_signing_keys')
