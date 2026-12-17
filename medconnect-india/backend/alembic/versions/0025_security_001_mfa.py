"""Add user_mfa_factors table for privileged TOTP MFA and recovery codes.

Revision ID: 0025_security_001_mfa
Revises: 0024_lab002_access_enforcement
Create Date: 2026-12-12 02:15:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0025_security_001_mfa"
down_revision: Union[str, Sequence[str], None] = "0024_lab002_access_enforcement"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            CREATE TABLE IF NOT EXISTS user_mfa_factors (
                user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                secret_encrypted TEXT NOT NULL,
                recovery_hashes JSONB NOT NULL DEFAULT '[]'::jsonb,
                is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                last_used_step BIGINT NULL,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TIMESTAMPTZ NULL,
                enrolled_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            GRANT SELECT, INSERT, UPDATE, DELETE ON user_mfa_factors TO medconnect_app_user;
            """
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP TABLE IF EXISTS user_mfa_factors;"))
