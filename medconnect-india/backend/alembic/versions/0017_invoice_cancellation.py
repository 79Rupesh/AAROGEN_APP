"""Auditable cancellation without deleting financial history."""

from alembic import op

revision = "0017_invoice_cancellation"
down_revision = "0016_catalog_profiles"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """CREATE TABLE lab_invoice_voids(id uuid PRIMARY KEY REFERENCES lab_invoices,tenant_id uuid NOT NULL REFERENCES laboratories,
        reason varchar(240) NOT NULL,cancelled_by uuid NOT NULL REFERENCES users,created_at timestamptz NOT NULL DEFAULT now())"""
    )
    op.execute("ALTER TABLE lab_invoice_voids ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE lab_invoice_voids FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_access ON lab_invoice_voids USING(tenant_id=nullif(current_setting('app.current_tenant_id',true),'')::uuid)"
    )
    op.execute("REVOKE ALL ON lab_invoice_voids FROM medconnect_app_user")
    op.execute("GRANT SELECT,INSERT ON lab_invoice_voids TO medconnect_app_user")


def downgrade():
    op.drop_table("lab_invoice_voids")
