"""Preserve catalogue profile membership and result annotations."""

from alembic import op

revision = "0016_catalog_profiles"
down_revision = "0015_expenses"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE test_catalog ADD COLUMN component_codes jsonb")
    op.execute(
        "ALTER TABLE test_results ADD COLUMN entry_remark varchar(500), ADD COLUMN profile_code varchar(32), ADD COLUMN applied_range jsonb"
    )


def downgrade():
    op.drop_column("test_results", "applied_range")
    op.drop_column("test_results", "profile_code")
    op.drop_column("test_results", "entry_remark")
    op.drop_column("test_catalog", "component_codes")
