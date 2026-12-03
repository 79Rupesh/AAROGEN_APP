"""Clinical Core, Patients, Diagnostics, Inventory & RLS Policies

Revision ID: 0003_clinical_core_rls
Revises: 0002_auth_rls
Create Date: 2026-11-17 16:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0003_clinical_core_rls'
down_revision: Union[str, None] = '0002_auth_rls'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. global_patients
    op.create_table(
        'global_patients',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('blind_index_phone', sa.String(length=64), nullable=True, unique=True),
        sa.Column('patient_public_key', sa.String(length=128), nullable=True),
        sa.Column('recovery_capsule', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_global_patients_phone', 'global_patients', ['blind_index_phone'], unique=True)

    # 2. lab_patient_records
    op.create_table(
        'lab_patient_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('global_patient_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('global_patients.id', ondelete='SET NULL'), nullable=True),
        sa.Column('lab_mrn', sa.String(length=64), nullable=False),
        sa.Column('full_name_encrypted', sa.String(length=512), nullable=False),
        sa.Column('demographics_encrypted', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('blood_group', sa.String(length=8), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'lab_mrn', name='uq_tenant_lab_mrn')
    )
    op.create_index('ix_lab_patient_tenant_id', 'lab_patient_records', ['tenant_id'])
    op.create_index('ix_lab_patient_mrn', 'lab_patient_records', ['lab_mrn'])

    # 3. test_catalog
    op.create_table(
        'test_catalog',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(length=32), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('department', sa.String(length=64), nullable=False),
        sa.Column('specimen_type', sa.String(length=32), nullable=False),
        sa.Column('reference_ranges', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('price', sa.Numeric(precision=10, scale=2), server_default=sa.text('0.00'), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'code', name='uq_tenant_test_code')
    )
    op.create_index('ix_test_catalog_tenant', 'test_catalog', ['tenant_id'])
    op.create_index('ix_test_catalog_code', 'test_catalog', ['code'])

    # 4. test_orders
    op.create_table(
        'test_orders',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('lab_patient_record_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lab_patient_records.id', ondelete='CASCADE'), nullable=False),
        sa.Column('order_number', sa.String(length=64), nullable=False),
        sa.Column('referring_doctor', sa.String(length=128), nullable=True),
        sa.Column('clinical_notes_encrypted', sa.String(length=1024), nullable=True),
        sa.Column('status', sa.String(length=32), server_default=sa.text("'PENDING'"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'order_number', name='uq_tenant_order_number')
    )
    op.create_index('ix_test_orders_tenant', 'test_orders', ['tenant_id'])
    op.create_index('ix_test_orders_patient', 'test_orders', ['lab_patient_record_id'])
    op.create_index('ix_test_orders_status', 'test_orders', ['status'])

    # 5. samples
    op.create_table(
        'samples',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('test_orders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('barcode', sa.String(length=64), nullable=False),
        sa.Column('specimen_type', sa.String(length=32), nullable=False),
        sa.Column('status', sa.String(length=32), server_default=sa.text("'ORDERED'"), nullable=False),
        sa.Column('rejection_reason', sa.String(length=255), nullable=True),
        sa.Column('collected_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('collected_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'barcode', name='uq_tenant_sample_barcode')
    )
    op.create_index('ix_samples_tenant', 'samples', ['tenant_id'])
    op.create_index('ix_samples_order', 'samples', ['order_id'])
    op.create_index('ix_samples_barcode', 'samples', ['barcode'])

    # 6. test_results
    op.create_table(
        'test_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('test_orders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('sample_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('samples.id', ondelete='SET NULL'), nullable=True),
        sa.Column('parameter_code', sa.String(length=32), nullable=False),
        sa.Column('parameter_name', sa.String(length=128), nullable=False),
        sa.Column('raw_machine_value', sa.String(length=64), nullable=True),
        sa.Column('clinical_value', sa.String(length=64), nullable=False),
        sa.Column('numeric_value', sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column('unit', sa.String(length=32), nullable=True),
        sa.Column('flag', sa.String(length=32), server_default=sa.text("'NORMAL'"), nullable=False),
        sa.Column('status', sa.String(length=32), server_default=sa.text("'RAW_MACHINE_UNVERIFIED'"), nullable=False),
        sa.Column('technician_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('verified_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delta_flag', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('delta_change_percent', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_test_results_tenant', 'test_results', ['tenant_id'])
    op.create_index('ix_test_results_order', 'test_results', ['order_id'])
    op.create_index('ix_test_results_status', 'test_results', ['status'])

    # 7. diagnostic_reports
    op.create_table(
        'diagnostic_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('test_orders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('status', sa.String(length=32), server_default=sa.text("'FINAL'"), nullable=False),
        sa.Column('amendment_reason', sa.String(length=512), nullable=True),
        sa.Column('content_sha256', sa.String(length=64), nullable=False),
        sa.Column('signature_ed25519', sa.String(length=256), nullable=False),
        sa.Column('signer_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('signed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('s3_storage_key', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_diagnostic_reports_tenant', 'diagnostic_reports', ['tenant_id'])
    op.create_index('ix_diagnostic_reports_order', 'diagnostic_reports', ['order_id'])

    # 8. report_key_capsules
    op.create_table(
        'report_key_capsules',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('diagnostic_reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('recipient_type', sa.String(length=32), nullable=False),
        sa.Column('encrypted_dek', sa.String(length=512), nullable=False),
        sa.Column('nonce', sa.String(length=64), nullable=False),
        sa.Column('ephemeral_public_key', sa.String(length=128), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_report_capsules_report', 'report_key_capsules', ['report_id'])

    # 9. reagent_items
    op.create_table(
        'reagent_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('catalog_number', sa.String(length=64), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('department', sa.String(length=64), nullable=False),
        sa.Column('unit', sa.String(length=32), nullable=False),
        sa.Column('minimum_threshold', sa.Numeric(precision=10, scale=2), server_default=sa.text('10.00'), nullable=False),
        sa.Column('current_stock', sa.Numeric(precision=10, scale=2), server_default=sa.text('0.00'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'catalog_number', name='uq_tenant_reagent_cat')
    )
    op.create_index('ix_reagents_tenant', 'reagent_items', ['tenant_id'])

    # 10. reagent_lots
    op.create_table(
        'reagent_lots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('reagent_item_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('reagent_items.id', ondelete='CASCADE'), nullable=False),
        sa.Column('lot_number', sa.String(length=64), nullable=False),
        sa.Column('expiry_date', sa.Date(), nullable=False),
        sa.Column('quantity_received', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('quantity_remaining', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.UniqueConstraint('tenant_id', 'reagent_item_id', 'lot_number', name='uq_tenant_reagent_lot')
    )
    op.create_index('ix_reagent_lots_tenant', 'reagent_lots', ['tenant_id'])
    op.create_index('ix_reagent_lots_expiry', 'reagent_lots', ['expiry_date'])

    # 11. consent_grants
    op.create_table(
        'consent_grants',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('global_patient_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('global_patients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('requesting_tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('disclosing_tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('laboratories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('scope', sa.String(length=32), server_default=sa.text("'SINGLE_ORDER'"), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('test_orders.id', ondelete='SET NULL'), nullable=True),
        sa.Column('re_encrypted_key_capsule', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('status', sa.String(length=32), server_default=sa.text("'ACTIVE'"), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_consents_patient', 'consent_grants', ['global_patient_id'])
    op.create_index('ix_consents_req_tenant', 'consent_grants', ['requesting_tenant_id'])

    # 12. Enforce PostgreSQL Row-Level Security on all tenant-owned tables
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        tenant_tables = [
            'lab_patient_records',
            'test_catalog',
            'test_orders',
            'samples',
            'test_results',
            'diagnostic_reports',
            'reagent_items',
            'reagent_lots',
        ]
        for tbl in tenant_tables:
            op.execute(sa.text(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;"))
            op.execute(sa.text(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};"))
            op.execute(sa.text(f"""
                CREATE POLICY tenant_isolation_{tbl} ON {tbl}
                FOR ALL TO PUBLIC
                USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
            """))

        op.execute(sa.text("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO medconnect_app_user;"))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        tenant_tables = [
            'reagent_lots',
            'reagent_items',
            'report_key_capsules',
            'diagnostic_reports',
            'test_results',
            'samples',
            'test_orders',
            'test_catalog',
            'lab_patient_records',
        ]
        for tbl in tenant_tables:
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};"))

    op.drop_table('consent_grants')
    op.drop_table('reagent_lots')
    op.drop_table('reagent_items')
    op.drop_table('report_key_capsules')
    op.drop_table('diagnostic_reports')
    op.drop_table('test_results')
    op.drop_table('samples')
    op.drop_table('test_orders')
    op.drop_table('test_catalog')
    op.drop_table('lab_patient_records')
    op.drop_table('global_patients')
