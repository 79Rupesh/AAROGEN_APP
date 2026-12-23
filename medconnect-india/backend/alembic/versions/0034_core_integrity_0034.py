"""CORE-INTEGRITY-0034: Finalized ledger journal protection, duplicate settlement guard, and admin DB hardening."""

from alembic import op

revision = "0034_core_integrity_0034"
down_revision = "0033_core_closure_001_fix"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        -- Prevent appending lines to an already-committed ledger journal in a later transaction
        CREATE OR REPLACE FUNCTION fn_finance_ledger_no_append_finalized()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM finance_ledger_entries
                WHERE tenant_id = NEW.tenant_id
                  AND journal_id = NEW.journal_id
                  AND xmin::text <> pg_current_xact_id()::text
            ) THEN
                RAISE EXCEPTION 'Ledger journal % is finalized and closed to additional entries', NEW.journal_id;
            END IF;
            RETURN NEW;
        END;
        $$;

        DROP TRIGGER IF EXISTS trg_finance_ledger_no_append_finalized ON finance_ledger_entries;
        CREATE TRIGGER trg_finance_ledger_no_append_finalized
            BEFORE INSERT ON finance_ledger_entries
            FOR EACH ROW EXECUTE FUNCTION fn_finance_ledger_no_append_finalized();

        -- Prevent duplicate business-transaction ledger posting for the same reference/entry/account
        CREATE UNIQUE INDEX IF NOT EXISTS uq_finance_ledger_business_line
            ON finance_ledger_entries (tenant_id, reference_type, reference_id, entry_type, account_code);

        -- Prevent duplicate settlement matching/resolution for the same provider transaction across batches
        CREATE UNIQUE INDEX IF NOT EXISTS uq_finance_settlement_matched_tx
            ON finance_settlement_items (tenant_id, provider_tx_ref)
            WHERE match_status IN ('MATCHED', 'RESOLVED');

        -- Harden append-only privileges and grant revocation attribution
        REVOKE UPDATE, DELETE, TRUNCATE ON finance_ledger_entries FROM PUBLIC, medconnect_app_user;
        REVOKE UPDATE, DELETE, TRUNCATE ON admin_audit_logs FROM PUBLIC, medconnect_app_user;

        ALTER TABLE admin_role_grants
            DROP CONSTRAINT IF EXISTS chk_admin_grant_revoked_by;
        ALTER TABLE admin_role_grants
            ADD CONSTRAINT chk_admin_grant_revoked_by
            CHECK (revoked_at IS NULL OR revoked_by IS NOT NULL) NOT VALID;

        DO $outer$
        BEGIN
            IF to_regclass('booking_sandbox.bookings') IS NOT NULL THEN
                EXECUTE $fn$
                    CREATE OR REPLACE FUNCTION booking_sandbox.order_branch_id(p_lab uuid, p_order uuid)
                    RETURNS uuid
                    LANGUAGE sql
                    STABLE
                    SECURITY DEFINER
                    SET search_path = booking_sandbox, pg_temp
                    AS $body$
                        SELECT site FROM booking_sandbox.bookings WHERE lab = p_lab AND order_id = p_order LIMIT 1;
                    $body$;
                $fn$;
                REVOKE ALL ON FUNCTION booking_sandbox.order_branch_id(uuid, uuid) FROM PUBLIC;
                GRANT EXECUTE ON FUNCTION booking_sandbox.order_branch_id(uuid, uuid) TO medconnect_app_user;
            END IF;
        END $outer$;
        """
    )


def downgrade():
    op.execute(
        """
        DROP FUNCTION IF EXISTS booking_sandbox.order_branch_id(uuid, uuid);
        ALTER TABLE admin_role_grants DROP CONSTRAINT IF EXISTS chk_admin_grant_revoked_by;
        DROP INDEX IF EXISTS uq_finance_settlement_matched_tx;
        DROP INDEX IF EXISTS uq_finance_ledger_business_line;
        DROP TRIGGER IF EXISTS trg_finance_ledger_no_append_finalized ON finance_ledger_entries;
        DROP FUNCTION IF EXISTS fn_finance_ledger_no_append_finalized();
        """
    )
