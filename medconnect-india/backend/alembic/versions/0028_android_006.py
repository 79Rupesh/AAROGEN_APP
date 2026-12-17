"""ANDROID-006 isolated notification center and leased delivery queue."""
from pathlib import Path

from alembic import op

revision = "0028_android_006"
down_revision = "0027_clinical_005"
branch_labels = depends_on = None

SOURCES = (
    "booking_sandbox.events", "booking_sandbox.home_visit", "public.doctor_appointments",
    "public.clinical_prescriptions", "public.consent_grants", "public.diagnostic_reports",
    "booking_sandbox.version_notice", "booking_sandbox.correction_inbox",
    "branch_sandbox.branch_work_handoffs", "public.samples", "public.test_results",
    "branch_sandbox.laboratory_branches", "branch_sandbox.branch_memberships", "public.reagent_items",
)


def upgrade():
    op.execute(Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))
    for table in SOURCES:
        op.execute(f"""CREATE TRIGGER mobile_capture AFTER INSERT OR UPDATE ON {table}
                    FOR EACH ROW EXECUTE FUNCTION mobile_notice.capture()""")


def downgrade():
    op.execute("""LOCK TABLE mobile_notice.inbox, mobile_notice.preference, mobile_notice.device IN ACCESS EXCLUSIVE MODE;
        DO $$ BEGIN IF EXISTS(SELECT FROM mobile_notice.inbox) OR EXISTS(SELECT FROM mobile_notice.device)
          OR EXISTS(SELECT FROM mobile_notice.preference) THEN
            RAISE EXCEPTION 'Preserve notification history and device records';
        END IF; END $$""")
    for table in SOURCES:
        op.execute(f"DROP TRIGGER mobile_capture ON {table}")
    op.execute("DROP TRIGGER mobile_logout ON public.user_sessions")
    op.execute("DROP POLICY mobile_visits ON booking_sandbox.home_visit")
    op.execute("DROP SCHEMA mobile_notice CASCADE")
