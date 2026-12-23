"""Recheck a single live notice lease without worker access to account tables."""
from alembic import op

revision = "0036_notice_dispatch"
down_revision = "0035_hardware_001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE FUNCTION mobile_notice.dispatch_allowed(ticket uuid, job_id uuid, notice_id uuid,
        destination uuid, medium text, locale text) RETURNS boolean
    LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
        SELECT EXISTS (
          SELECT FROM mobile_notice.outbox j
          JOIN mobile_notice.inbox n ON n.id=j.notice
          JOIN mobile_notice.preference p ON p.owner=n.owner
          JOIN mobile_notice.attempt a ON a.lease=j.lease AND a.job=j.id AND a.finished IS NULL
          WHERE j.lease=ticket AND j.id=job_id AND j.notice=notice_id
            AND j.state='PROCESSING' AND j.available>clock_timestamp()
            AND j.deadline>clock_timestamp() AND j.channel=medium AND p.language=locale
            AND CASE j.channel WHEN 'push' THEN p.push WHEN 'sms' THEN p.sms
                     WHEN 'email' THEN p.email ELSE false END
            AND CASE n.category WHEN 'booking' THEN p.booking WHEN 'appointments' THEN p.appointments
                     WHEN 'reminders' THEN p.reminders WHEN 'operations' THEN p.operations ELSE true END
            AND CASE WHEN j.channel='push' THEN j.device=destination AND EXISTS (
                SELECT FROM mobile_notice.device d JOIN public.user_sessions s
                  ON s.id=d.sid AND s.user_id=d.owner
                WHERE d.installation=j.device AND d.owner=n.owner AND d.updated_at<=a.began
                  AND NOT s.is_revoked AND s.expires_at>clock_timestamp()
            ) ELSE destination=n.owner END
            AND mobile_notice.eligible(n)
        )
    $$;
    REVOKE ALL ON FUNCTION mobile_notice.dispatch_allowed(uuid,uuid,uuid,uuid,text,text)
        FROM PUBLIC, medconnect_app_user;
    """)


def downgrade():
    op.execute("DROP FUNCTION mobile_notice.dispatch_allowed(uuid,uuid,uuid,uuid,text,text)")
