"""Quality Control & Westgard Multirule RLS Policies

Revision ID: 0004_qc_and_westgard_rls
Revises: 0003_clinical_core_rls
Create Date: 2026-11-17 21:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0004_qc_and_westgard_rls'
down_revision: Union[str, None] = '0003_clinical_core_rls'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. qc_lots
    op.create_table(
        'qc_lots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('analyzer_serial', sa.String(64), nullable=False),
        sa.Column('parameter_code', sa.String(32), nullable=False),
        sa.Column('control_level', sa.String(16), nullable=False),
        sa.Column('lot_number', sa.String(64), nullable=False),
        sa.Column('target_mean', sa.Float(), nullable=False),
        sa.Column('target_sd', sa.Float(), nullable=False),
        sa.Column('unit', sa.String(32), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_qc_lots_tenant_id', 'qc_lots', ['tenant_id'])
    op.create_index('ix_qc_lots_param_code', 'qc_lots', ['parameter_code'])
    op.create_index('ix_qc_lots_analyzer', 'qc_lots', ['analyzer_serial'])

    # 2. qc_runs
    op.create_table(
        'qc_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('qc_lot_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('qc_lots.id', ondelete='CASCADE'), nullable=False),
        sa.Column('observed_value', sa.Float(), nullable=False),
        sa.Column('z_score', sa.Float(), nullable=False),
        sa.Column('status', sa.String(32), nullable=False),
        sa.Column('violated_rules', sa.Text(), server_default='', nullable=False),
        sa.Column('operator_notes', sa.Text(), nullable=True),
        sa.Column('run_timestamp', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_qc_runs_tenant_id', 'qc_runs', ['tenant_id'])
    op.create_index('ix_qc_runs_qc_lot_id', 'qc_runs', ['qc_lot_id'])
    op.create_index('ix_qc_runs_timestamp', 'qc_runs', ['run_timestamp'])

    # 3. Enable & Force Row-Level Security (RLS) on both tables
    op.execute("ALTER TABLE qc_lots ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE qc_lots FORCE ROW LEVEL SECURITY;")
    op.execute("""
        CREATE POLICY qc_lots_tenant_isolation ON qc_lots
        FOR ALL TO medconnect_app_user
        USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
        WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
    """)

    op.execute("ALTER TABLE qc_runs ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE qc_runs FORCE ROW LEVEL SECURITY;")
    op.execute("""
        CREATE POLICY qc_runs_tenant_isolation ON qc_runs
        FOR ALL TO medconnect_app_user
        USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
        WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
    """)

    # 4. Grant runtime DML permissions to restricted runtime user
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON qc_lots, qc_runs TO medconnect_app_user;")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS qc_runs_tenant_isolation ON qc_runs;")
    op.execute("DROP POLICY IF EXISTS qc_lots_tenant_isolation ON qc_lots;")
    op.drop_table('qc_runs')
    op.drop_table('qc_lots')
