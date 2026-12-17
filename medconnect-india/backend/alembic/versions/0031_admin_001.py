"""ADMIN-001: Central platform administration, granular capabilities, verification workflows, support, privacy, and immutable audit."""

from alembic import op

revision = "0031_admin_001"
down_revision = "0030_finance_001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE TABLE admin_role_grants (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES users,
            capability varchar(48) NOT NULL CHECK (
                capability IN (
                    'PLATFORM_OVERVIEW', 'LAB_VERIFICATION', 'BRANCH_VERIFICATION',
                    'DOCTOR_VERIFICATION', 'USER_MANAGEMENT', 'FINANCE_OVERSIGHT',
                    'SUPPORT_OPERATIONS', 'PRIVACY_GOVERNANCE', 'SECURITY_OPERATIONS',
                    'AUDIT_REVIEW', 'SYSTEM_HEALTH', 'FEATURE_FLAGS'
                )
            ),
            granted_by uuid NOT NULL REFERENCES users,
            reason varchar(240) NOT NULL,
            revoked_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK (user_id <> granted_by)
        );
        CREATE UNIQUE INDEX idx_admin_grant_active ON admin_role_grants (user_id, capability) WHERE revoked_at IS NULL;
        """
    )

    op.execute(
        """
        CREATE TABLE admin_lab_verifications (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            laboratory_id uuid NOT NULL REFERENCES laboratories,
            submitted_by uuid NOT NULL REFERENCES users,
            reviewed_by uuid REFERENCES users,
            status varchar(24) NOT NULL DEFAULT 'PENDING' CHECK (
                status IN ('PENDING', 'INFO_REQUESTED', 'APPROVED', 'REJECTED', 'SUSPENDED')
            ),
            evidence_ref varchar(240) NOT NULL,
            decision_note varchar(240),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK (reviewed_by IS NULL OR reviewed_by <> submitted_by)
        );
        CREATE INDEX idx_admin_lab_verif_status ON admin_lab_verifications (status, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE admin_doctor_verifications (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            doctor_user_id uuid NOT NULL REFERENCES users,
            submitted_by uuid NOT NULL REFERENCES users,
            reviewed_by uuid REFERENCES users,
            nmc_registration_ref varchar(96) NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'PENDING' CHECK (
                status IN ('PENDING', 'INFO_REQUESTED', 'VERIFIED', 'REJECTED', 'SUSPENDED')
            ),
            decision_note varchar(240),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK (reviewed_by IS NULL OR reviewed_by <> submitted_by)
        );
        CREATE INDEX idx_admin_doc_verif_status ON admin_doctor_verifications (status, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE admin_support_tickets (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            requester_user_id uuid NOT NULL REFERENCES users,
            requester_role varchar(24) NOT NULL CHECK (requester_role IN ('PATIENT', 'DOCTOR', 'LABORATORY')),
            category varchar(48) NOT NULL,
            priority varchar(16) NOT NULL DEFAULT 'NORMAL' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'URGENT')),
            subject varchar(180) NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
            assigned_to uuid REFERENCES users,
            resolution_note varchar(500),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_admin_tickets_status ON admin_support_tickets (status, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE admin_privacy_requests (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            subject_user_id uuid NOT NULL REFERENCES users,
            request_type varchar(32) NOT NULL CHECK (
                request_type IN ('ACCESS', 'CORRECTION', 'EXPORT', 'RESTRICTION', 'RETENTION_REVIEW')
            ),
            reason varchar(240) NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'PENDING' CHECK (
                status IN ('PENDING', 'APPROVED', 'COMPLETED', 'REJECTED')
            ),
            reviewed_by uuid REFERENCES users,
            decision_note varchar(240),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK (reviewed_by IS NULL OR reviewed_by <> subject_user_id)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE admin_audit_logs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            actor_id uuid NOT NULL REFERENCES users,
            action varchar(64) NOT NULL,
            target_type varchar(48) NOT NULL,
            target_id varchar(96) NOT NULL,
            reason varchar(240) NOT NULL,
            outcome varchar(24) NOT NULL CHECK (outcome IN ('ALLOWED', 'DENIED')),
            request_id varchar(64),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_admin_audit_created ON admin_audit_logs (created_at DESC);
        """
    )

    for table in (
        "admin_role_grants",
        "admin_lab_verifications",
        "admin_doctor_verifications",
        "admin_support_tickets",
        "admin_privacy_requests",
    ):
        op.execute(f"REVOKE ALL ON {table} FROM medconnect_app_user")
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON {table} TO medconnect_app_user")

    op.execute("REVOKE ALL ON admin_audit_logs FROM medconnect_app_user")
    op.execute("GRANT SELECT, INSERT ON admin_audit_logs TO medconnect_app_user")


def downgrade():
    for table in (
        "admin_audit_logs",
        "admin_privacy_requests",
        "admin_support_tickets",
        "admin_doctor_verifications",
        "admin_lab_verifications",
        "admin_role_grants",
    ):
        op.drop_table(table)
