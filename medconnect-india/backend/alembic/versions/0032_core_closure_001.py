"""CORE-CLOSURE-001: Financial branch isolation, request digests, reconciliation exceptions & durable callback nonces."""

from alembic import op

revision = "0032_core_closure_001"
down_revision = "0031_admin_001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        ALTER TABLE lab_invoices
            ADD COLUMN IF NOT EXISTS branch_id uuid;
        ALTER TABLE finance_payment_orders
            ADD COLUMN IF NOT EXISTS branch_id uuid,
            ADD COLUMN IF NOT EXISTS request_sha256 char(64);
        ALTER TABLE finance_refund_requests
            ADD COLUMN IF NOT EXISTS branch_id uuid,
            ADD COLUMN IF NOT EXISTS request_sha256 char(64);
        ALTER TABLE finance_ledger_entries
            ADD COLUMN IF NOT EXISTS branch_id uuid;

        CREATE TABLE IF NOT EXISTS finance_reconciliation_exceptions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories(id),
            branch_id uuid,
            invoice_id uuid NOT NULL REFERENCES lab_invoices(id),
            payment_order_id uuid REFERENCES finance_payment_orders(id),
            expected_minor bigint NOT NULL,
            captured_minor bigint NOT NULL,
            reason varchar(240) NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'RESOLVED')),
            resolution_note varchar(240),
            resolved_by uuid REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            resolved_at timestamptz
        );
        ALTER TABLE finance_reconciliation_exceptions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE finance_reconciliation_exceptions FORCE ROW LEVEL SECURITY;
        CREATE POLICY tenant_isolation_finance_recon_exc ON finance_reconciliation_exceptions
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
        GRANT SELECT, INSERT, UPDATE ON finance_reconciliation_exceptions TO medconnect_app_user;

        CREATE TABLE IF NOT EXISTS provider_callback_nonces (
            provider_id varchar(96) NOT NULL,
            nonce varchar(64) NOT NULL,
            epoch bigint NOT NULL,
            status varchar(32) NOT NULL,
            payload_sha256 char(64) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (provider_id, nonce)
        );
        GRANT SELECT, INSERT ON provider_callback_nonces TO medconnect_app_user;
        """
    )


def downgrade():
    op.execute(
        """
        DROP TABLE IF EXISTS provider_callback_nonces;
        DROP TABLE IF EXISTS finance_reconciliation_exceptions;
        ALTER TABLE finance_ledger_entries DROP COLUMN IF EXISTS branch_id;
        ALTER TABLE finance_refund_requests
            DROP COLUMN IF EXISTS request_sha256,
            DROP COLUMN IF EXISTS branch_id;
        ALTER TABLE finance_payment_orders
            DROP COLUMN IF EXISTS request_sha256,
            DROP COLUMN IF EXISTS branch_id;
        ALTER TABLE lab_invoices DROP COLUMN IF EXISTS branch_id;
        """
    )
