"""FINANCE-001: Payment orders, durable webhook events, controlled refunds, double-entry ledger, and settlement reconciliation."""

from alembic import op

revision = "0030_finance_001"
down_revision = "0029_gateway_002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE TABLE finance_payment_orders (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            invoice_id uuid NOT NULL REFERENCES lab_invoices,
            global_patient_id uuid REFERENCES global_patients,
            idempotency_key varchar(96) NOT NULL,
            amount_minor bigint NOT NULL CHECK (amount_minor > 0),
            currency char(3) NOT NULL DEFAULT 'INR' CHECK (currency = 'INR'),
            provider varchar(32) NOT NULL DEFAULT 'synthetic',
            provider_order_ref varchar(128) NOT NULL,
            provider_tx_ref varchar(128),
            status varchar(24) NOT NULL DEFAULT 'CREATED' CHECK (
                status IN (
                    'CREATED', 'PENDING', 'AUTHORIZED', 'CAPTURED',
                    'FAILED', 'EXPIRED', 'CANCELLED', 'PARTIALLY_REFUNDED', 'REFUNDED'
                )
            ),
            created_by uuid NOT NULL REFERENCES users,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, idempotency_key)
        );
        CREATE INDEX idx_finance_po_invoice ON finance_payment_orders (tenant_id, invoice_id, created_at DESC);
        CREATE UNIQUE INDEX idx_finance_po_provider_ref ON finance_payment_orders (provider, provider_order_ref);
        """
    )

    op.execute(
        """
        CREATE TABLE finance_payment_events (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            payment_order_id uuid NOT NULL REFERENCES finance_payment_orders,
            provider varchar(32) NOT NULL,
            provider_event_id varchar(128) NOT NULL,
            event_type varchar(48) NOT NULL,
            provider_tx_ref varchar(128),
            amount_minor bigint NOT NULL CHECK (amount_minor >= 0),
            currency char(3) NOT NULL DEFAULT 'INR',
            signature_verified boolean NOT NULL DEFAULT false,
            payload_sha256 char(64) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (provider, provider_event_id)
        );
        CREATE INDEX idx_finance_pe_order ON finance_payment_events (tenant_id, payment_order_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE finance_refund_requests (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            invoice_id uuid NOT NULL REFERENCES lab_invoices,
            payment_order_id uuid REFERENCES finance_payment_orders,
            idempotency_key varchar(96) NOT NULL,
            amount_minor bigint NOT NULL CHECK (amount_minor > 0),
            currency char(3) NOT NULL DEFAULT 'INR' CHECK (currency = 'INR'),
            reason varchar(240) NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'REQUESTED' CHECK (
                status IN ('REQUESTED', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'PROCESSING', 'COMPLETED', 'FAILED')
            ),
            requested_by uuid NOT NULL REFERENCES users,
            reviewed_by uuid REFERENCES users,
            approved_by uuid REFERENCES users,
            provider_refund_ref varchar(128),
            decision_note varchar(240),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, idempotency_key),
            CHECK (approved_by IS NULL OR approved_by <> requested_by)
        );
        CREATE INDEX idx_finance_refund_inv ON finance_refund_requests (tenant_id, invoice_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE finance_ledger_entries (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            journal_id uuid NOT NULL,
            entry_type varchar(32) NOT NULL CHECK (
                entry_type IN (
                    'INVOICE_RECEIVABLE', 'PAYMENT_RECEIPT', 'REFUND_PAYOUT',
                    'DISCOUNT', 'CREDIT_ADJUSTMENT', 'PROCESSING_FEE',
                    'SETTLEMENT', 'RECONCILIATION_ADJUSTMENT'
                )
            ),
            account_code varchar(48) NOT NULL,
            debit_minor bigint NOT NULL DEFAULT 0 CHECK (debit_minor >= 0),
            credit_minor bigint NOT NULL DEFAULT 0 CHECK (credit_minor >= 0),
            currency char(3) NOT NULL DEFAULT 'INR' CHECK (currency = 'INR'),
            reference_type varchar(32) NOT NULL,
            reference_id uuid NOT NULL,
            description varchar(240) NOT NULL,
            created_by uuid NOT NULL REFERENCES users,
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK ((debit_minor > 0 AND credit_minor = 0) OR (credit_minor > 0 AND debit_minor = 0))
        );
        CREATE INDEX idx_finance_ledger_journal ON finance_ledger_entries (tenant_id, journal_id, created_at);
        CREATE INDEX idx_finance_ledger_ref ON finance_ledger_entries (tenant_id, reference_type, reference_id);
        """
    )

    op.execute(
        """
        CREATE TABLE finance_settlement_batches (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            provider varchar(32) NOT NULL,
            batch_ref varchar(96) NOT NULL,
            settlement_date date NOT NULL,
            gross_minor bigint NOT NULL CHECK (gross_minor >= 0),
            fee_minor bigint NOT NULL DEFAULT 0 CHECK (fee_minor >= 0),
            net_minor bigint NOT NULL CHECK (net_minor >= 0),
            currency char(3) NOT NULL DEFAULT 'INR' CHECK (currency = 'INR'),
            status varchar(24) NOT NULL DEFAULT 'IMPORTED' CHECK (status IN ('IMPORTED', 'RECONCILED', 'DISCREPANCY')),
            created_by uuid NOT NULL REFERENCES users,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, provider, batch_ref)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE finance_settlement_items (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES laboratories,
            batch_id uuid NOT NULL REFERENCES finance_settlement_batches,
            payment_order_id uuid REFERENCES finance_payment_orders,
            provider_tx_ref varchar(128) NOT NULL,
            expected_minor bigint NOT NULL DEFAULT 0 CHECK (expected_minor >= 0),
            settled_minor bigint NOT NULL DEFAULT 0 CHECK (settled_minor >= 0),
            fee_minor bigint NOT NULL DEFAULT 0 CHECK (fee_minor >= 0),
            match_status varchar(24) NOT NULL CHECK (
                match_status IN (
                    'MATCHED', 'MISSING_INTERNAL', 'MISSING_PROVIDER',
                    'AMOUNT_MISMATCH', 'UNMATCHED_REFUND', 'RESOLVED'
                )
            ),
            resolution_note varchar(240),
            resolved_by uuid REFERENCES users,
            resolved_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_finance_si_batch ON finance_settlement_items (tenant_id, batch_id, match_status);
        """
    )

    mutable_tables = (
        "finance_payment_orders",
        "finance_refund_requests",
        "finance_settlement_batches",
        "finance_settlement_items",
    )
    immutable_tables = (
        "finance_payment_events",
        "finance_ledger_entries",
    )

    for table in mutable_tables + immutable_tables:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_access ON {table} USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid)"
        )
        op.execute(f"REVOKE ALL ON {table} FROM medconnect_app_user")
        if table in mutable_tables:
            op.execute(f"GRANT SELECT, INSERT, UPDATE ON {table} TO medconnect_app_user")
        else:
            op.execute(f"GRANT SELECT, INSERT ON {table} TO medconnect_app_user")


def downgrade():
    for table in (
        "finance_settlement_items",
        "finance_settlement_batches",
        "finance_ledger_entries",
        "finance_refund_requests",
        "finance_payment_events",
        "finance_payment_orders",
    ):
        op.drop_table(table)
