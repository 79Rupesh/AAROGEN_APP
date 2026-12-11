"""Trusted sandbox custody operations. No HTTP registration or ambient provider selection."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.phr.app import _set_patient_rls
from app.phr.documents import manifest
from app.phr.models import (
    PHRAccessLog,
    PHRMedicalDocument,
    PHRMedicalRecord,
    PHRVaultObject,
)
from app.phr.object_store import ObjectStore
from app.phr.vault import Vault


async def maintain(
    s: AsyncSession,
    vault: Vault,
    patient: UUID,
    document: UUID,
    operator: UUID,
    operation: str,
    archive: ObjectStore | None = None,
) -> None:
    """Caller supplies a dedicated operator session and independent trusted metadata restore."""
    await _set_patient_rls(s, patient)
    doc = await s.get(
        PHRMedicalDocument, document, with_for_update=True, populate_existing=True
    )
    row = await s.get(
        PHRVaultObject, document, with_for_update=True, populate_existing=True
    )
    if not doc or doc.deleted_at or not row or row.state != "STORED":
        raise ValueError("Document unavailable for custody operation")
    rec = await s.get(PHRMedicalRecord, doc.record_id)
    env = manifest(doc, rec, row)
    if operation == "REWRAP":
        updated = await run_in_threadpool(vault.rewrap, env)
        row.capsule = updated.capsule
    elif operation == "BACKUP" and archive is not None:
        await run_in_threadpool(vault.backup, env, archive)
    elif operation == "RESTORE" and archive is not None:
        await run_in_threadpool(vault.restore, env, archive)
    else:
        raise ValueError("Invalid custody operation")
    s.add(
        PHRAccessLog(
            global_patient_id=patient,
            record_id=doc.record_id,
            document_id=document,
            actor_user_id=operator,
            actor_role="CUSTODY_OPERATOR",
            purpose="Sandbox custody operation",
            action=operation,
            outcome="ALLOWED",
        )
    )
    await s.commit()
