"""Tenant expense ledger."""

from alembic import op

revision = "0015_expenses"
down_revision = "0014_sample_recollection"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """CREATE TABLE lab_expenses(id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES laboratories,
        description varchar(180) NOT NULL,amount numeric(14,2) NOT NULL CHECK(amount>0),spent_on date NOT NULL,
        recorded_by uuid NOT NULL REFERENCES users,created_at timestamptz NOT NULL DEFAULT now())"""
    )
    op.execute("CREATE INDEX lab_expenses_day ON lab_expenses(tenant_id,spent_on)")
    op.execute("ALTER TABLE lab_expenses ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE lab_expenses FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_access ON lab_expenses USING(tenant_id=nullif(current_setting('app.current_tenant_id',true),'')::uuid)"
    )
    op.execute("REVOKE ALL ON lab_expenses FROM medconnect_app_user")
    op.execute("GRANT SELECT,INSERT ON lab_expenses TO medconnect_app_user")


def downgrade():
    op.drop_table("lab_expenses")
