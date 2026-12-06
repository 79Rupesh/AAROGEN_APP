"""Order price snapshots and tenant-isolated financial records."""

from alembic import op

revision = "0013_lab_finance"
down_revision = "0012_clinical_entries"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE test_orders ADD COLUMN booked_items jsonb")
    op.execute(
        """CREATE TABLE lab_invoices (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES laboratories,
        order_id uuid NOT NULL UNIQUE REFERENCES test_orders, items jsonb NOT NULL,
        subtotal numeric(14,2) NOT NULL CHECK(subtotal>=0), discount numeric(14,2) NOT NULL CHECK(discount>=0 AND discount<=subtotal),
        tax numeric(14,2) NOT NULL CHECK(tax>=0), created_at timestamptz NOT NULL DEFAULT now())"""
    )
    op.execute(
        """CREATE TABLE lab_payments (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES laboratories,
        invoice_id uuid NOT NULL REFERENCES lab_invoices, request_id uuid NOT NULL,
        mode varchar(8) NOT NULL CHECK(mode IN ('CASH','CARD','UPI','BANK')), amount numeric(14,2) NOT NULL CHECK(amount>0),
        received_by uuid NOT NULL REFERENCES users, created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(invoice_id,request_id))"""
    )
    op.execute(
        "CREATE INDEX lab_payments_collection ON lab_payments(tenant_id,created_at)"
    )
    for table in ("lab_invoices", "lab_payments"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_access ON {table} USING (tenant_id=nullif(current_setting('app.current_tenant_id',true),'')::uuid)"
        )
        op.execute(f"REVOKE ALL ON {table} FROM medconnect_app_user")
        op.execute(f"GRANT SELECT, INSERT ON {table} TO medconnect_app_user")


def downgrade():
    op.drop_table("lab_payments")
    op.drop_table("lab_invoices")
    op.drop_column("test_orders", "booked_items")
