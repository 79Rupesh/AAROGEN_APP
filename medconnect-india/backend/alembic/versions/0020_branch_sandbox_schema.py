"""Create isolated branch_sandbox schema, RLS policies, and governance functions.

Revision ID: 0020_branch_sandbox_schema
Revises: 0011_sync_model_columns
Create Date: 2026-12-09 12:30:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0020_branch_sandbox_schema"
down_revision: Union[str, Sequence[str], None] = "0011_sync_model_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from app.branch_sandbox.models import RLS_TABLES, SandboxBase

    bind = op.get_bind()
    op.execute(sa.text("CREATE SCHEMA IF NOT EXISTS branch_sandbox"))
    SandboxBase.metadata.create_all(bind=bind, checkfirst=True)
    op.execute(sa.text("REVOKE ALL ON SCHEMA branch_sandbox FROM PUBLIC"))
    op.execute(sa.text("GRANT USAGE ON SCHEMA branch_sandbox TO medconnect_app_user"))
    op.execute(
        sa.text(
            "DO $$ BEGIN "
            "IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'aarogen_auth_reader') THEN "
            "GRANT USAGE ON SCHEMA branch_sandbox TO aarogen_auth_reader; "
            "END IF; END $$;"
        )
    )

    for table in RLS_TABLES:
        relation = f"branch_sandbox.{table}"
        op.execute(sa.text(f"REVOKE ALL ON {relation} FROM PUBLIC, medconnect_app_user"))
        op.execute(sa.text(f"ALTER TABLE {relation} ENABLE ROW LEVEL SECURITY"))
        op.execute(sa.text(f"ALTER TABLE {relation} FORCE ROW LEVEL SECURITY"))
        predicate = "laboratory_id = nullif(current_setting('app.current_tenant_id',true),'')::uuid"
        if table == "idempotency_records":
            predicate += " AND actor_id = nullif(current_setting('app.actor_id',true),'')::uuid"
        if table == "session_confirmations":
            predicate += " AND session_id = nullif(current_setting('app.session_id',true),'')::uuid"
        op.execute(sa.text(f"DROP POLICY IF EXISTS sb_tenant_isolation ON {relation}"))
        op.execute(
            sa.text(
                f"CREATE POLICY sb_tenant_isolation ON {relation} "
                f"TO PUBLIC USING ({predicate}) WITH CHECK ({predicate})"
            )
        )
        permissions = "SELECT, INSERT, UPDATE"
        if table in {"branch_audit_events", "branch_denial_logs", "idempotency_records", "signed_reports"}:
            permissions = "SELECT, INSERT"
        if table in {"authorization_evidence", "published_summaries"}:
            permissions = "SELECT"
        op.execute(sa.text(f"GRANT {permissions} ON {relation} TO medconnect_app_user"))

    op.execute(
        sa.text(
            """
            CREATE OR REPLACE FUNCTION branch_sandbox.allowed(site uuid, op text, resource uuid DEFAULT NULL)
            RETURNS boolean LANGUAGE sql VOLATILE SET search_path=pg_catalog, branch_sandbox AS $$
            WITH ctx AS (
                SELECT nullif(current_setting('app.current_tenant_id',true),'')::uuid AS lab,
                       nullif(current_setting('app.actor_id',true),'')::uuid AS actor,
                       nullif(current_setting('app.session_id',true),'')::uuid AS sid
            ), identity AS (
                SELECT c.* FROM ctx c JOIN public.users u ON u.id=c.actor AND u.is_active
                JOIN public.user_sessions s ON s.id=c.sid AND s.user_id=c.actor AND NOT s.is_revoked AND s.expires_at>clock_timestamp()
                JOIN public.laboratories l ON l.id=c.lab AND l.is_active
            ), member AS (
                SELECT i.*,m.role FROM identity i JOIN public.laboratory_memberships m
                ON m.laboratory_id=i.lab AND m.user_id=i.actor AND m.is_active
            ), branch_staff AS (
                SELECT b.id,b.approved_role FROM member m JOIN laboratory_branches s ON s.laboratory_id=m.lab
                AND s.id=site AND s.status='ACTIVE' JOIN branch_memberships b ON (b.branch_id,b.laboratory_id,b.user_id)=(site,m.lab,m.actor)
                WHERE b.approved_role=CASE WHEN m.role='LAB_ADMIN' THEN 'BRANCH_ADMIN' ELSE m.role END
                    AND b.status='ACTIVE' AND b.revoked_at IS NULL AND b.starts_at<=clock_timestamp()
                    AND (b.ends_at IS NULL OR b.ends_at>clock_timestamp())
            ), professional AS (
                SELECT p.id,p.user_id FROM member m JOIN laboratory_branches s ON s.laboratory_id=m.lab AND s.id=site AND s.status='ACTIVE'
                JOIN pathologist_assignments p ON (p.laboratory_id,p.branch_id,p.user_id)=(m.lab,site,m.actor)
                WHERE m.role='PATHOLOGIST' AND p.revoked_at IS NULL AND p.starts_at<=clock_timestamp()
                  AND (p.ends_at IS NULL OR p.ends_at>clock_timestamp()) AND p.credential_valid_until>clock_timestamp()
            )
            SELECT CASE
             WHEN site IS NOT NULL AND NOT EXISTS(SELECT FROM laboratory_branches b JOIN identity i ON b.laboratory_id=i.lab
                 WHERE b.id=site) THEN false
             WHEN op='OWNER' THEN EXISTS(SELECT FROM owner_tenures t JOIN identity i ON (t.laboratory_id,t.user_id)=(i.lab,i.actor)
                 WHERE t.is_verified AND t.is_active AND NOT t.disputed AND t.valid_from<=clock_timestamp()
                 AND (t.valid_to IS NULL OR t.valid_to>clock_timestamp()))
             WHEN op='WORKLIST' THEN EXISTS(SELECT FROM branch_staff) OR EXISTS(SELECT FROM professional)
             WHEN op='VOID' THEN EXISTS(SELECT FROM branch_staff WHERE approved_role='BRANCH_ADMIN')
             WHEN op='PAY' THEN EXISTS(SELECT FROM branch_staff WHERE approved_role='RECEPTIONIST')
             WHEN op IN ('WORK_DISPATCH','ROSTER_ROUTINE','BRANCH_PROFILE') THEN EXISTS(SELECT FROM branch_staff b JOIN branch_admin_mandates m
                 ON m.branch_membership_id=b.id JOIN owner_tenures t ON (t.laboratory_id,t.id)=(m.laboratory_id,m.owner_tenure_id)
                 WHERE b.approved_role='BRANCH_ADMIN' AND m.capability=op AND m.revoked_at IS NULL
                   AND m.starts_at<=clock_timestamp() AND (m.ends_at IS NULL OR m.ends_at>clock_timestamp())
                   AND t.is_active AND t.is_verified AND NOT t.disputed AND t.valid_from<=clock_timestamp()
                   AND (t.valid_to IS NULL OR t.valid_to>clock_timestamp()))
             WHEN op='SIGN' THEN EXISTS(SELECT FROM professional p JOIN identity i ON i.actor=p.user_id
                 JOIN authorization_evidence e ON (e.laboratory_id,e.user_id,e.reference_id,e.session_id)=(i.lab,i.actor,site,i.sid)
                   AND e.kind='WORKSTATION' AND e.expires_at>clock_timestamp()
                 JOIN pathologist_signing_keys k ON (k.laboratory_id,k.user_id)=(i.lab,i.actor) AND k.is_active AND k.revoked_at IS NULL
                 JOIN public.pathologist_signing_keys enrolled ON (enrolled.laboratory_id,enrolled.user_id,enrolled.public_key_hex)=(i.lab,i.actor,k.public_key_hex)
                   AND enrolled.status='ACTIVE' AND enrolled.revoked_at IS NULL
                 JOIN branch_work_handoffs h ON (h.laboratory_id,h.receiving_branch_id,h.assigned_user_id)=(i.lab,site,i.actor)
                   AND h.status='ACCEPTED' AND h.purpose='VERIFY' AND h.professional_term_id=p.id AND h.expires_at>clock_timestamp()
                 JOIN branch_record_origins o ON (o.laboratory_id,o.id)=(i.lab,h.record_origin_id)
                   AND o.record_id=resource AND o.record_type='ORDER' AND o.attribution_state='ASSIGNED')
             ELSE false END
            $$;
            """
        )
    )
    op.execute(sa.text("REVOKE ALL ON FUNCTION branch_sandbox.allowed (uuid, text, uuid) FROM PUBLIC"))
    op.execute(sa.text("GRANT EXECUTE ON FUNCTION branch_sandbox.allowed (uuid, text, uuid) TO medconnect_app_user"))
    op.execute(
        sa.text(
            """
            CREATE OR REPLACE PROCEDURE branch_sandbox.publish_counts(lab uuid)
            LANGUAGE sql SET search_path=pg_catalog,branch_sandbox AS $$
             INSERT INTO published_summaries(laboratory_id,counts)
             SELECT lab,coalesce(jsonb_object_agg(id::text,published),'{}'::jsonb) FROM (
                SELECT b.id,CASE WHEN count(DISTINCT i.patient_ref)>=5 AND count(i.id)=count(i.patient_ref)
                  THEN to_jsonb(count(i.id)) ELSE to_jsonb('<5 (suppressed)'::text) END AS published
                FROM laboratory_branches b LEFT JOIN branch_invoices i ON (b.laboratory_id,b.id)=(i.laboratory_id,i.branch_id)
                WHERE b.laboratory_id=lab GROUP BY b.id) published_cells
            $$;
            """
        )
    )
    op.execute(sa.text("REVOKE ALL ON PROCEDURE branch_sandbox.publish_counts (uuid) FROM PUBLIC"))


def downgrade() -> None:
    op.execute(sa.text("DROP SCHEMA IF EXISTS branch_sandbox CASCADE"))
