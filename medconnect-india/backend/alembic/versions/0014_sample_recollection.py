"""Keep rejected specimen provenance on replacement samples."""

from alembic import op

revision = "0014_sample_recollection"
down_revision = "0013_lab_finance"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE samples ADD COLUMN replaces_sample_id uuid UNIQUE REFERENCES samples(id)"
    )


def downgrade():
    op.drop_column("samples", "replaces_sample_id")
