import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


PHR_SCHEMA = "phr_sandbox"


class PHRBase(DeclarativeBase):
    """Isolated declarative base for PHR-001 sandbox schema."""
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PHRRecordSource(PHRBase):
    """Normalized provider/upload source for a longitudinal medical record."""
    __tablename__ = "record_sources"
    __table_args__ = ({"schema": PHR_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False,
        server_default=text("NULLIF(current_setting('app.current_patient_id', true), '')::uuid"))
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # LAB, DOCTOR, HOSPITAL, IMAGING, PATIENT_UPLOAD, OTHER_PROVIDER
    provider_name: Mapped[str] = mapped_column(String(255), nullable=False)
    laboratory_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    author_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PHRMedicalRecord(PHRBase):
    """Patient medical record index bound to existing GlobalPatient UUID & 14-digit Health ID."""
    __tablename__ = "medical_records"
    __table_args__ = (
        CheckConstraint("current_version >= 1", name="ck_phr_record_version_pos"),
        {"schema": PHR_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    permanent_patient_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey(f"{PHR_SCHEMA}.record_sources.id"), nullable=False)
    laboratory_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    category: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    record_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")  # VERIFIED, UNVERIFIED, PENDING_VERIFICATION, REJECTED
    linked_report_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    linked_order_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    linked_clinical_entry_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PHRMedicalRecordVersion(PHRBase):
    """Append-only record version & amendment history (never overwrites released versions)."""
    __tablename__ = "medical_record_versions"
    __table_args__ = (
        UniqueConstraint("record_id", "version_number", name="uq_phr_record_ver"),
        {"schema": PHR_SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    record_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey(f"{PHR_SCHEMA}.medical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    author_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    change_reason: Mapped[str] = mapped_column(String(500), nullable=False)
    structured_summary: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    sha256_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    signer_public_key_hex: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    signature_hex: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    is_amendment: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PHRMedicalDocument(PHRBase):
    """Document metadata pointing to encrypted private object storage (no raw PDF BLOB in PG)."""
    __tablename__ = "medical_documents"
    __table_args__ = ({"schema": PHR_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    record_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey(f"{PHR_SCHEMA}.medical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    object_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    encryption_alg: Mapped[str] = mapped_column(String(32), nullable=False, default="AES-256-GCM")
    nonce_b64: Mapped[str] = mapped_column(String(64), nullable=False)
    wrapped_dek_b64: Mapped[str] = mapped_column(String(512), nullable=False)
    malware_scan_status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")  # PENDING, CLEAN, INFECTED, UNAVAILABLE
    provenance: Mapped[str] = mapped_column(String(32), nullable=False)  # LAB_SIGNED, DOCTOR_AUTHORED, PATIENT_UPLOADED
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PHRVaultObject(PHRBase):
    """Sandbox envelope and transactional upload outbox. Only ciphertext may be staged."""
    __tablename__ = "vault_objects"
    __table_args__ = (
        UniqueConstraint("global_patient_id", "actor_id", "request_id"),
        {"schema": PHR_SCHEMA},
    )

    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(f"{PHR_SCHEMA}.medical_documents.id"), primary_key=True)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    request_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    capsule: Mapped[dict] = mapped_column(JSONB, nullable=False)
    cipher_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    staged: Mapped[Optional[bytes]] = mapped_column(LargeBinary)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    retain_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    legal_hold: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PHRConsentGrant(PHRBase):
    """Patient-governed longitudinal record consent & revocation."""
    __tablename__ = "record_consents"
    __table_args__ = ({"schema": PHR_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    grantee_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    grantee_role: Mapped[str] = mapped_column(String(32), nullable=False)  # DOCTOR, LABORATORY, GUARDIAN, EMERGENCY
    laboratory_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    scope: Mapped[str] = mapped_column(String(32), nullable=False, default="FULL_TIMELINE")  # FULL_TIMELINE, SINGLE_RECORD, EMERGENCY_SUMMARY
    allowed_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    consent_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")  # ACTIVE, REVOKED, EXPIRED
    granted_by_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PHRAccessLog(PHRBase):
    """Append-only record access & consent audit log."""
    __tablename__ = "record_access_logs"
    __table_args__ = ({"schema": PHR_SCHEMA},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    record_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    consent_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    consent_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(48), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)  # ALLOWED, DENIED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


PHR_RLS_TABLES = [
    "record_sources",
    "vault_objects",
    "medical_records",
    "medical_record_versions",
    "medical_documents",
    "record_consents",
    "record_access_logs",
]


async def ensure_phr_schema(admin_engine: AsyncEngine) -> None:
    """Initializes the isolated phr_sandbox schema with forced PostgreSQL RLS."""
    from app.core.config import settings
    url = admin_engine.url
    if (settings.ENVIRONMENT != "testing" or url.host not in {"localhost","127.0.0.1","::1"}
            or not (url.database or "").endswith(("_test","_sandbox"))):
        raise ValueError("PHR schema setup requires an isolated local test database")
    async with admin_engine.begin() as conn:
        await conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {PHR_SCHEMA};"))
        await conn.run_sync(PHRBase.metadata.create_all)
        # Older sandbox catalogs predate patient ownership on sources. Ambiguous or unlinked
        # legacy sources stay invisible pending explicit reconciliation.
        await conn.execute(text(f"ALTER TABLE {PHR_SCHEMA}.record_sources ADD COLUMN IF NOT EXISTS global_patient_id uuid"))
        await conn.execute(text(f"""UPDATE {PHR_SCHEMA}.record_sources s SET global_patient_id=m.patient
            FROM (SELECT source_id, min(global_patient_id::text)::uuid AS patient FROM {PHR_SCHEMA}.medical_records
                  GROUP BY source_id HAVING count(DISTINCT global_patient_id)=1) m
            WHERE s.id=m.source_id AND s.global_patient_id IS NULL"""))  # noqa: S608
        await conn.execute(text(f"""ALTER TABLE {PHR_SCHEMA}.record_sources ALTER COLUMN global_patient_id
            SET DEFAULT NULLIF(current_setting('app.current_patient_id', true), '')::uuid"""))
        # Bind index relationships to the same patient even when the child itself passes RLS.
        for parent in ("record_sources", "medical_records", "medical_documents"):
            await conn.execute(text(f"CREATE UNIQUE INDEX IF NOT EXISTS uq_{parent}_patient "
                                    f"ON {PHR_SCHEMA}.{parent}(id,global_patient_id)"))
        for child, column, parent in (
            ("medical_records", "source_id", "record_sources"),
            ("medical_record_versions", "record_id", "medical_records"),
            ("medical_documents", "record_id", "medical_records"),
            ("vault_objects", "document_id", "medical_documents"),
            ("record_consents", "allowed_record_id", "medical_records"),
        ):
            constraint = f"fk_{child}_{column}_patient"
            table = f"{PHR_SCHEMA}.{child}"
            present = await conn.scalar(text("SELECT 1 FROM pg_constraint WHERE conrelid=to_regclass(:tbl) AND conname=:name"),
                                        {"tbl":table, "name":constraint})
            if not present:
                await conn.execute(text(f"ALTER TABLE {table} ADD CONSTRAINT {constraint} FOREIGN KEY "
                    f"({column},global_patient_id) REFERENCES {PHR_SCHEMA}.{parent}(id,global_patient_id)"))
        # PHR-001 granted these privileges to PUBLIC. Narrow existing sandbox grants too.
        await conn.execute(text(f"REVOKE ALL ON SCHEMA {PHR_SCHEMA} FROM PUBLIC"))
        await conn.execute(text(f"REVOKE ALL ON ALL TABLES IN SCHEMA {PHR_SCHEMA} FROM PUBLIC"))
        await conn.execute(text(f"GRANT USAGE ON SCHEMA {PHR_SCHEMA} TO medconnect_app_user;"))
        await conn.execute(text(f"GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA {PHR_SCHEMA} TO medconnect_app_user;"))

        await conn.execute(text(f"REVOKE UPDATE ON {PHR_SCHEMA}.record_access_logs, {PHR_SCHEMA}.record_sources, {PHR_SCHEMA}.medical_record_versions FROM medconnect_app_user;"))
        for tbl in PHR_RLS_TABLES:
            fq = f"{PHR_SCHEMA}.{tbl}"
            await conn.execute(text(f"ALTER TABLE {fq} ENABLE ROW LEVEL SECURITY;"))
            await conn.execute(text(f"ALTER TABLE {fq} FORCE ROW LEVEL SECURITY;"))
            await conn.execute(text(f"DROP POLICY IF EXISTS phr_patient_isolation ON {fq};"))
            await conn.execute(text(f"""
                CREATE POLICY phr_patient_isolation ON {fq}
                FOR ALL TO PUBLIC
                USING (global_patient_id = NULLIF(current_setting('app.current_patient_id', true), '')::uuid)
                WITH CHECK (global_patient_id = NULLIF(current_setting('app.current_patient_id', true), '')::uuid);
            """))
