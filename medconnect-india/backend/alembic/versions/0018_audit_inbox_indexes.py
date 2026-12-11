"""Index patient and doctor notification feeds by their owner and event time."""

from alembic import op

revision = "0018_audit_inbox_indexes"
down_revision = "0017_invoice_cancellation"
branch_labels = None
depends_on = None


def upgrade():
    for index, field in (
        ("ix_audit_events_patient_feed", "global_patient_id"),
        ("ix_audit_events_doctor_feed", "requesting_doctor_user_id"),
        ("ix_audit_events_consent_feed", "consent_id"),
    ):
        op.execute(f"CREATE INDEX {index} ON audit_events ((details->>'{field}'), created_at DESC)")


def downgrade():
    for index in ("ix_audit_events_consent_feed", "ix_audit_events_doctor_feed", "ix_audit_events_patient_feed"):
        op.drop_index(index, table_name="audit_events")
