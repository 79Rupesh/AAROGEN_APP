"""CORE-CLOSURE-001-FIX: Branch backfill, ledger balance/immutability triggers, and admin DB authorization."""

from alembic import op

revision = "0033_core_closure_001_fix"
down_revision = "0032_core_closure_001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        DO $$
        BEGIN
            IF to_regclass('booking_sandbox.bookings') IS NOT NULL THEN
                UPDATE lab_invoices i
                SET branch_id = b.site
                FROM booking_sandbox.bookings b
                WHERE i.order_id = b.order_id
                  AND i.branch_id IS NULL
                  AND b.site IS NOT NULL;
            END IF;
        END $$;

        UPDATE finance_payment_orders po
        SET branch_id = i.branch_id
        FROM lab_invoices i
        WHERE po.invoice_id = i.id
          AND po.branch_id IS NULL
          AND i.branch_id IS NOT NULL;

        UPDATE finance_refund_requests rr
        SET branch_id = COALESCE(po.branch_id, i.branch_id)
        FROM lab_invoices i
        LEFT JOIN finance_payment_orders po ON po.invoice_id = i.id
        WHERE rr.invoice_id = i.id
          AND rr.branch_id IS NULL
          AND COALESCE(po.branch_id, i.branch_id) IS NOT NULL;

        UPDATE finance_ledger_entries le
        SET branch_id = po.branch_id
        FROM finance_payment_orders po
        WHERE le.reference_type = 'PAYMENT_ORDER'
          AND le.reference_id = po.id
          AND le.branch_id IS NULL
          AND po.branch_id IS NOT NULL;

        UPDATE finance_ledger_entries le
        SET branch_id = rr.branch_id
        FROM finance_refund_requests rr
        WHERE le.reference_type = 'REFUND_REQUEST'
          AND le.reference_id = rr.id
          AND le.branch_id IS NULL
          AND rr.branch_id IS NOT NULL;

        ALTER TABLE finance_settlement_batches
            ADD COLUMN IF NOT EXISTS branch_id uuid;
        ALTER TABLE finance_settlement_items
            ADD COLUMN IF NOT EXISTS branch_id uuid;

        -- Ledger immutability & commit-time balanced journal invariant
        CREATE OR REPLACE FUNCTION fn_finance_ledger_immutable()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'finance_ledger_entries is append-only and immutable';
        END;
        $$;

        DROP TRIGGER IF EXISTS trg_finance_ledger_immutable ON finance_ledger_entries;
        CREATE TRIGGER trg_finance_ledger_immutable
            BEFORE UPDATE OR DELETE ON finance_ledger_entries
            FOR EACH ROW EXECUTE FUNCTION fn_finance_ledger_immutable();

        CREATE OR REPLACE FUNCTION fn_check_finance_ledger_balanced()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_debits bigint;
            v_credits bigint;
        BEGIN
            SELECT COALESCE(SUM(debit_minor), 0), COALESCE(SUM(credit_minor), 0)
            INTO v_debits, v_credits
            FROM finance_ledger_entries
            WHERE tenant_id = NEW.tenant_id
              AND journal_id = NEW.journal_id
              AND currency = NEW.currency;
            IF v_debits <= 0 OR v_debits <> v_credits THEN
                RAISE EXCEPTION 'Unbalanced or empty journal % (debits=%, credits=%)',
                    NEW.journal_id, v_debits, v_credits;
            END IF;
            RETURN NULL;
        END;
        $$;

        DROP TRIGGER IF EXISTS trg_finance_ledger_balanced ON finance_ledger_entries;
        CREATE CONSTRAINT TRIGGER trg_finance_ledger_balanced
            AFTER INSERT ON finance_ledger_entries
            DEFERRABLE INITIALLY DEFERRED
            FOR EACH ROW EXECUTE FUNCTION fn_check_finance_ledger_balanced();

        -- Admin audit immutability & grant revocation attribution
        CREATE OR REPLACE FUNCTION fn_admin_audit_immutable()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'admin_audit_logs is append-only and immutable';
        END;
        $$;

        DROP TRIGGER IF EXISTS trg_admin_audit_immutable ON admin_audit_logs;
        CREATE TRIGGER trg_admin_audit_immutable
            BEFORE UPDATE OR DELETE ON admin_audit_logs
            FOR EACH ROW EXECUTE FUNCTION fn_admin_audit_immutable();

        ALTER TABLE admin_role_grants
            ADD COLUMN IF NOT EXISTS revoked_by uuid REFERENCES users(id);

        CREATE TABLE IF NOT EXISTS admin_branch_verifications (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            laboratory_id uuid NOT NULL REFERENCES laboratories(id),
            branch_id uuid NOT NULL,
            submitted_by uuid NOT NULL REFERENCES users(id),
            reviewed_by uuid REFERENCES users(id),
            status varchar(24) NOT NULL DEFAULT 'PENDING' CHECK (
                status IN ('PENDING', 'INFO_REQUESTED', 'APPROVED', 'REJECTED', 'SUSPENDED')
            ),
            evidence_ref varchar(240) NOT NULL,
            decision_note varchar(240),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK (reviewed_by IS NULL OR reviewed_by <> submitted_by)
        );
        CREATE INDEX IF NOT EXISTS idx_admin_branch_verif_status
            ON admin_branch_verifications (status, created_at DESC);
        REVOKE ALL ON admin_branch_verifications FROM PUBLIC, medconnect_app_user;
        GRANT SELECT, INSERT, UPDATE ON admin_branch_verifications TO medconnect_app_user;
        """
    )


def downgrade():
    op.execute(
        """
        DROP TABLE IF EXISTS admin_branch_verifications;
        ALTER TABLE admin_role_grants DROP COLUMN IF EXISTS revoked_by;
        DROP TRIGGER IF EXISTS trg_admin_audit_immutable ON admin_audit_logs;
        DROP FUNCTION IF EXISTS fn_admin_audit_immutable();
        DROP TRIGGER IF EXISTS trg_finance_ledger_balanced ON finance_ledger_entries;
        DROP FUNCTION IF EXISTS fn_check_finance_ledger_balanced();
        DROP TRIGGER IF EXISTS trg_finance_ledger_immutable ON finance_ledger_entries;
        DROP FUNCTION IF EXISTS fn_finance_ledger_immutable();
        ALTER TABLE finance_settlement_items DROP COLUMN IF EXISTS branch_id;
        ALTER TABLE finance_settlement_batches DROP COLUMN IF EXISTS branch_id;
        """
    )
