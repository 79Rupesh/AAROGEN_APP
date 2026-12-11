"""Sync model columns added after 0010

Revision ID: 0011_sync_model_columns
Revises: 0019_numeric_health_ids
Create Date: 2026-12-08 13:55:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0011_sync_model_columns"
down_revision: Union[str, Sequence[str], None] = "0019_numeric_health_ids"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text("ALTER TABLE users ADD COLUMN IF NOT EXISTS account_type VARCHAR(16) NOT NULL DEFAULT 'PATIENT';"))
    op.execute(sa.text("ALTER TABLE users ADD COLUMN IF NOT EXISTS profile_encrypted JSONB;"))
    op.execute(sa.text("ALTER TABLE global_patients ADD COLUMN IF NOT EXISTS legacy_patient_id VARCHAR(64);"))
    op.execute(sa.text("ALTER TABLE consent_grants ADD COLUMN IF NOT EXISTS clinical_access BOOLEAN NOT NULL DEFAULT false;"))
    op.execute(sa.text("ALTER TABLE diagnostic_reports ADD COLUMN IF NOT EXISTS encrypted_payload JSONB;"))
    op.execute(sa.text("ALTER TABLE ip_rate_limits ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();"))
    op.execute(sa.text("ALTER TABLE samples ADD COLUMN IF NOT EXISTS replaces_sample_id UUID REFERENCES samples(id);"))
    op.execute(sa.text("ALTER TABLE test_catalog ADD COLUMN IF NOT EXISTS component_codes JSONB;"))
    op.execute(sa.text("ALTER TABLE test_orders ADD COLUMN IF NOT EXISTS booked_items JSONB;"))
    op.execute(sa.text("ALTER TABLE test_results ADD COLUMN IF NOT EXISTS entry_remark VARCHAR(500);"))
    op.execute(sa.text("ALTER TABLE test_results ADD COLUMN IF NOT EXISTS profile_code VARCHAR(32);"))
    op.execute(sa.text("ALTER TABLE test_results ADD COLUMN IF NOT EXISTS applied_range JSONB;"))


def downgrade() -> None:
    pass
