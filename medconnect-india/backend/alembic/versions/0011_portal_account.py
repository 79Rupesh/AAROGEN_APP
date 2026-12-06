"""Persist workspace preference and encrypted optional profile details."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0011_portal_account"
down_revision = "0010_doctor_key_rewrapping"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("diagnostic_reports", sa.Column("encrypted_payload", JSONB, nullable=True))
    op.add_column("users", sa.Column("account_type", sa.String(16), nullable=False, server_default="PATIENT"))
    op.add_column("users", sa.Column("profile_encrypted", JSONB, nullable=True))


def downgrade():
    op.drop_column("diagnostic_reports", "encrypted_payload")
    op.drop_column("users", "profile_encrypted")
    op.drop_column("users", "account_type")
