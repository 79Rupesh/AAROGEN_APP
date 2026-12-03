"""Critical Security Remediation: Verified Patient Ownership, DEK Wrapping, Trusted Signer Keys, Immutable Audit Log

Revision ID: 0007_critical_sec_remediation
Revises: 0006_recycled_sim_rate_limit
Create Date: 2026-11-25 22:05:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0007_critical_sec_remediation'
down_revision: Union[str, None] = '0006_recycled_sim_rate_limit'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add verified patient identity link and pathologist trusted public key to users
    op.add_column(
        'users',
        sa.Column('is_phone_verified', sa.Boolean(), server_default=sa.text('false'), nullable=False)
    )
    op.add_column(
        'users',
        sa.Column('global_patient_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('global_patients.id', ondelete='SET NULL'), nullable=True)
    )
    op.create_index('ix_users_global_patient_id', 'users', ['global_patient_id'])
    op.add_column(
        'users',
        sa.Column('ed25519_public_key_hex', sa.String(length=64), nullable=True)
    )

    # 2. Add wrapped_dek to lab_patient_records so DEKs are never discarded
    op.add_column(
        'lab_patient_records',
        sa.Column('wrapped_dek', postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )

    # 3. Enforce append-only immutability on audit_events for runtime role
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'medconnect_app_user') THEN
                REVOKE UPDATE, DELETE, TRUNCATE ON audit_events FROM medconnect_app_user;
                GRANT SELECT, INSERT ON audit_events TO medconnect_app_user;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.drop_column('lab_patient_records', 'wrapped_dek')
    op.drop_column('users', 'ed25519_public_key_hex')
    op.drop_index('ix_users_global_patient_id', table_name='users')
    op.drop_column('users', 'global_patient_id')
    op.drop_column('users', 'is_phone_verified')
