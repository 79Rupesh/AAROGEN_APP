import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


SANDBOX_SCHEMA = "branch_sandbox"


class SandboxBase(DeclarativeBase):
    """Isolated declarative base so production Base.metadata is never altered."""
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SandboxOwnerTenure(SandboxBase):
    """D1: Verified accountable owner tenure per laboratory."""
    __tablename__ = "owner_tenures"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "id", name="uq_sb_owner_lab_id"),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    disputed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    valid_to: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class SandboxBranch(SandboxBase):
    """D2: Laboratory branch directory."""
    __tablename__ = "laboratory_branches"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "code", name="uq_sb_branch_lab_code"),
        UniqueConstraint("laboratory_id", "id", name="uq_sb_branch_lab_id"),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="INACTIVE")  # INACTIVE, ACTIVE, DEACTIVATED, SUSPENDED
    site_evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    site_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class SandboxOwnershipTransfer(SandboxBase):
    """D1: Ownership transfer & outgoing-owner-unavailable recovery."""
    __tablename__ = "ownership_transfers"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    from_tenure_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    incoming_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARD")  # STANDARD, RECOVERY_UNAVAILABLE
    incoming_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reviewer_1_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewer_2_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")  # PENDING, APPROVED, REJECTED
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    expected_tenure_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class SandboxSigningKey(SandboxBase):
    """D4: Personal pathologist signing key in sandbox."""
    __tablename__ = "pathologist_signing_keys"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    public_key_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class SandboxSignedReport(SandboxBase):
    """D4: Signed report version bound to pathologist key and branch case."""
    __tablename__ = "signed_reports"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    case_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    signer_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    signing_key_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    signature_hex: Mapped[str] = mapped_column(String(256), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class SandboxBranchMembership(SandboxBase):
    """D3: Explicit branch assignment bound to one professional role."""
    __tablename__ = "branch_memberships"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "id", name="uq_sb_bmem_lab_id"),
        ForeignKeyConstraint(
            ["laboratory_id", "branch_id"],
            [f"{SANDBOX_SCHEMA}.laboratory_branches.laboratory_id", f"{SANDBOX_SCHEMA}.laboratory_branches.id"],
            name="fk_sb_bmem_branch",
        ),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    approved_role: Mapped[str] = mapped_column(String(32), nullable=False)  # BRANCH_ADMIN, RECEPTIONIST, TECHNICIAN, PHLEBOTOMIST, PATHOLOGIST
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")  # STAGED, ACTIVE, REVOKED
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    grantor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class SandboxBranchAdminMandate(SandboxBase):
    """D3: Owner-issued, non-transferable mandate for a Branch Admin."""
    __tablename__ = "branch_admin_mandates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["laboratory_id", "branch_membership_id"],
            [f"{SANDBOX_SCHEMA}.branch_memberships.laboratory_id", f"{SANDBOX_SCHEMA}.branch_memberships.id"],
            name="fk_sb_mandate_bmem",
        ),
        ForeignKeyConstraint(
            ["laboratory_id", "owner_tenure_id"],
            [f"{SANDBOX_SCHEMA}.owner_tenures.laboratory_id", f"{SANDBOX_SCHEMA}.owner_tenures.id"],
            name="fk_sb_mandate_owner",
        ),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_membership_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    owner_tenure_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    capability: Mapped[str] = mapped_column(String(64), nullable=False)  # ROSTER_ROUTINE, VOID_UNPAID_INVOICE, BRANCH_PROFILE, WORK_DISPATCH
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class SandboxPathologistAssignment(SandboxBase):
    """D4: Credential-verified, site-bound pathologist appointment (temporary max 7 days)."""
    __tablename__ = "pathologist_assignments"
    __table_args__ = (
        UniqueConstraint("laboratory_id","branch_id","user_id","id",name="uq_sb_professional_term"),
        ForeignKeyConstraint(
            ["laboratory_id", "branch_id"],
            [f"{SANDBOX_SCHEMA}.laboratory_branches.laboratory_id", f"{SANDBOX_SCHEMA}.laboratory_branches.id"],
            name="fk_sb_path_branch",
        ),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    credential_verifier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    credential_valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_temporary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    workstation_attested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class SandboxRecordOrigin(SandboxBase):
    """D5 & D6: Accountable origin and historical attribution state."""
    __tablename__ = "branch_record_origins"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "id", name="uq_sb_origin_lab_id"),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    origin_branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    record_type: Mapped[str] = mapped_column(String(32), nullable=False)
    record_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    attribution_state: Mapped[str] = mapped_column(String(32), nullable=False, default="ASSIGNED")  # ASSIGNED, LEGACY_UNASSIGNED, DISPUTED
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class SandboxWorkHandoff(SandboxBase):
    """D5: Same-lab purpose-bound cross-branch handoff."""
    __tablename__ = "branch_work_handoffs"
    __table_args__ = (
        ForeignKeyConstraint(["laboratory_id","receiving_branch_id","assigned_user_id","professional_term_id"],
            [f"{SANDBOX_SCHEMA}.pathologist_assignments.{c}" for c in ("laboratory_id","branch_id","user_id","id")],
            name="fk_sb_handoff_professional_term"),
        ForeignKeyConstraint(
            ["laboratory_id", "sending_branch_id"],
            [f"{SANDBOX_SCHEMA}.laboratory_branches.laboratory_id", f"{SANDBOX_SCHEMA}.laboratory_branches.id"],
            name="fk_sb_handoff_send_branch",
        ),
        ForeignKeyConstraint(
            ["laboratory_id", "receiving_branch_id"],
            [f"{SANDBOX_SCHEMA}.laboratory_branches.laboratory_id", f"{SANDBOX_SCHEMA}.laboratory_branches.id"],
            name="fk_sb_handoff_recv_branch",
        ),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    record_origin_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sending_branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    receiving_branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    assigned_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    professional_term_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    purpose: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PROPOSED")  # PROPOSED, ACCEPTED, REVOKED


class SandboxInvoice(SandboxBase):
    """D5 Clarification: Branch-scoped invoice with strict unpaid-only voiding."""
    __tablename__ = "branch_invoices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["laboratory_id", "branch_id"],
            [f"{SANDBOX_SCHEMA}.laboratory_branches.laboratory_id", f"{SANDBOX_SCHEMA}.laboratory_branches.id"],
            name="fk_sb_inv_branch",
        ),
        CheckConstraint("paid_amount >= 0 AND total_amount >= 0", name="ck_sb_inv_amounts_nonneg"),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    patient_ref: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNPAID")  # UNPAID, PARTIALLY_PAID, PAID, VOIDED
    void_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    voided_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    voided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class SandboxOwnershipReview(SandboxBase):
    """D6: Two-reviewer historical attribution release."""
    __tablename__ = "record_ownership_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["laboratory_id", "record_origin_id"],
            [f"{SANDBOX_SCHEMA}.branch_record_origins.laboratory_id", f"{SANDBOX_SCHEMA}.branch_record_origins.id"],
            name="fk_sb_rev_origin",
        ),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    record_origin_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    candidate_branch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    reviewer_1_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewer_2_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")  # PENDING, APPROVED, REJECTED


class SandboxIdempotencyRecord(SandboxBase):
    """D7: Actor + lab + operation + body-hash idempotency store."""
    __tablename__ = "idempotency_records"
    __table_args__ = (
        UniqueConstraint("actor_id", "laboratory_id", "operation", "request_uuid", name="uq_sb_idem_key"),
        {"schema": SANDBOX_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    operation: Mapped[str] = mapped_column(String(64), nullable=False)
    request_uuid: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    body_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict] = mapped_column(JSONB, nullable=False)


class SandboxAuditEvent(SandboxBase):
    """D7: Atomic append-only sandbox audit log."""
    __tablename__ = "branch_audit_events"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    target_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class SandboxDenialLog(SandboxBase):
    """D7: Durable denial sink for rejected authorization/policy attempts."""
    __tablename__ = "branch_denial_logs"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    operation: Mapped[str] = mapped_column(String(64), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class SandboxAssurance(SandboxBase):
    """Trusted out-of-band decisions. The sandbox application can only read these rows."""
    __tablename__ = "authorization_evidence"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SandboxStepUp(SandboxBase):
    __tablename__ = "session_confirmations"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SandboxPublication(SandboxBase):
    __tablename__ = "published_summaries"
    __table_args__ = ({"schema": SANDBOX_SCHEMA},)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    counts: Mapped[dict] = mapped_column(JSONB, nullable=False)


RLS_TABLES = sorted(t.name for t in SandboxBase.metadata.tables.values())


async def ensure_sandbox_schema(admin_engine: AsyncEngine) -> None:
    """Install only in the disposable runner database, outside production Alembic metadata."""
    async with admin_engine.begin() as conn:
        database = await conn.scalar(text("select current_database()"))
        if database != "aarogen_auth004_test" or admin_engine.url.host != "127.0.0.1":
            raise RuntimeError("The disposable AUTH-004 loopback database is required")
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS branch_sandbox"))
        await conn.run_sync(SandboxBase.metadata.create_all)
        await conn.execute(text("REVOKE ALL ON SCHEMA branch_sandbox FROM PUBLIC"))
        await conn.execute(text("GRANT USAGE ON SCHEMA branch_sandbox TO medconnect_app_user, aarogen_auth_reader"))
        for table in RLS_TABLES:
            relation = f"branch_sandbox.{table}"
            await conn.execute(text(f"REVOKE ALL ON {relation} FROM PUBLIC,medconnect_app_user,aarogen_auth_reader"))
            for action in ("ENABLE", "FORCE"):
                await conn.execute(text(f"ALTER TABLE {relation} {action} ROW LEVEL SECURITY"))
            predicate = "laboratory_id = nullif(current_setting('app.current_tenant_id',true),'')::uuid"
            if table == "idempotency_records":
                predicate += " AND actor_id = nullif(current_setting('app.actor_id',true),'')::uuid"
            if table == "session_confirmations":
                predicate += " AND session_id = nullif(current_setting('app.session_id',true),'')::uuid"
            await conn.execute(text(f"DROP POLICY IF EXISTS sb_tenant_isolation ON {relation}"))
            await conn.execute(text(f"CREATE POLICY sb_tenant_isolation ON {relation} "
                                    f"TO medconnect_app_user,aarogen_auth_reader USING ({predicate}) WITH CHECK ({predicate})"))
            permissions = "SELECT, INSERT, UPDATE"
            if table in {"branch_audit_events","branch_denial_logs","idempotency_records","signed_reports"}:
                permissions = "SELECT, INSERT"
            if table in {"authorization_evidence","published_summaries"}:
                permissions = "SELECT"
            await conn.execute(text(f"GRANT {permissions} ON {relation} TO medconnect_app_user"))
        await conn.exec_driver_sql(Path(__file__).with_name("auth004.sql").read_text(encoding="utf-8"))
