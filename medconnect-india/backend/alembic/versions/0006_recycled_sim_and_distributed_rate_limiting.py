"""Phase 5 Security Hardening: Recycled SIM Support, Shared Phones, and Distributed Rate Limiting

Revision ID: 0006_recycled_sim_and_distributed_rate_limiting
Revises: 0005_phase5_patient_identity
Create Date: 2026-11-24 09:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0006_recycled_sim_rate_limit'
down_revision: Union[str, None] = '0005_phase5_patient_identity'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Allow multiple patients per phone number (family sharing and recycled SIMs)
    # Drop table unique constraint and unique index
    op.execute("ALTER TABLE global_patients DROP CONSTRAINT IF EXISTS global_patients_blind_index_phone_key;")
    op.drop_index('ix_global_patients_phone', table_name='global_patients')
    op.create_index(
        'ix_global_patients_phone',
        'global_patients',
        ['blind_index_phone'],
        unique=False
    )

    # 2. Add birth_year to global_patients for demographic challenge verification
    op.add_column(
        'global_patients',
        sa.Column('birth_year', sa.Integer(), nullable=True, comment="Patient birth year for recovery challenge")
    )

    # 3. Create ip_rate_limits table for distributed cross-worker rate limiting
    op.create_table(
        'ip_rate_limits',
        sa.Column('ip_address', sa.String(64), primary_key=True),
        sa.Column('request_count', sa.Integer(), server_default='1', nullable=False),
        sa.Column('window_start', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_ip_rate_limits_window_start', 'ip_rate_limits', ['window_start'])

    # 4. Permissions for runtime application user
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ip_rate_limits TO medconnect_app_user;")
    op.execute("GRANT SELECT, INSERT, UPDATE ON global_patients TO medconnect_app_user;")


def downgrade() -> None:
    op.drop_table('ip_rate_limits')
    op.drop_column('global_patients', 'birth_year')
    op.drop_index('ix_global_patients_phone', table_name='global_patients')
    op.create_index(
        'ix_global_patients_phone',
        'global_patients',
        ['blind_index_phone'],
        unique=True
    )
