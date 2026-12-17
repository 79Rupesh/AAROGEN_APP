"""Signed lineage and recipient-safe notices in the isolated clinical service."""
from hashlib import sha256
import json

from fastapi import HTTPException
from sqlalchemy import text
from app.services.audit import record_audit_event
from .scheduling import rows, one


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                     default=str, allow_nan=False)
    return sha256(raw.encode()).hexdigest()


async def provenance(db, lab, order):
    values = await rows(db, """
      SELECT r.id,r.sample_id,r.parameter_code,r.parameter_name,r.unit,r.clinical_value,r.flag,
        r.applied_range,r.technician_id,r.verified_by_id,r.verified_at,r.entry_remark,r.profile_code,
        s.barcode,s.specimen_type,s.collected_at,s.status,x.site,x.serial,
        o.lab_patient_record_id,p.global_patient_id
      FROM test_results r JOIN test_orders o ON (o.tenant_id,o.id)=(r.tenant_id,r.order_id)
      JOIN lab_patient_records p ON (p.tenant_id,p.id)=(o.tenant_id,o.lab_patient_record_id)
      JOIN samples s ON (s.tenant_id,s.order_id,s.id)=(r.tenant_id,r.order_id,r.sample_id)
      JOIN booking_sandbox.result_source x ON (x.lab,x.result)=(r.tenant_id,r.id)
      WHERE r.tenant_id=:lab AND r.order_id=:o AND r.status='PATHOLOGIST_VERIFIED'
      ORDER BY r.id""", lab=lab, o=order)
    if not values or len(values)>200 or not all(r["global_patient_id"] for r in values):
        raise HTTPException(409,"Incomplete or oversized result provenance")
    return fingerprint([dict(r) for r in values]), values


def signing_message(lab, family, recipient, digest, info):
    return ":".join(["aarogen-report","v2",str(lab),str(family),recipient,digest,
                     info["id"],str(info["number"]),info["source"],info["key"],
                     info["site"],info["challenge"],str(info["issued"]),info["context"]])


async def visibility(db, lab, order, report, *, protect=False):
    if not db.info.get("clinical005"):
        return {}
    row = await one(db, """
        SELECT d.version,d.status,d.encrypted_payload->'issuance' AS issuance,
         (SELECT max(r.version) FROM diagnostic_reports r WHERE r.tenant_id=d.tenant_id
            AND r.order_id=d.order_id AND r.status IN ('FINAL','AMENDED')) AS latest,
         (SELECT kind FROM booking_sandbox.version_notice n WHERE n.lab=d.tenant_id AND n.family=d.order_id
            AND n.kind IN ('ON_HOLD','WITHDRAWN') ORDER BY n.at DESC LIMIT 1) AS stop
        FROM diagnostic_reports d WHERE d.tenant_id=:lab AND d.order_id=:o AND d.id=:id
        AND d.status IN ('FINAL','AMENDED')""",lab=lab,o=order,id=report)
    if not row:
        raise HTTPException(404,"Issued report unavailable")
    if protect and row["stop"]:
        raise HTTPException(410,"Report recalled or under an identity hold. Contact the issuing laboratory.")
    state = row["stop"] or ("CURRENT" if row["version"] == row["latest"] else "SUPERSEDED")
    return {"lifecycle": state, "version":row["version"], "latest_version":row["latest"],
            "issuance": row["issuance"]}


async def protected_access(db, lab, order, report, user):
    info = await visibility(db, lab, order, report, protect=True)
    if info:
        await record_audit_event(db, "REPORT_VERSION_ACCESSED", user.id, lab,
                                 details={"report":report,"version":info["version"],"state":info["lifecycle"]})
    return info


async def report_notices(db, authorized, limit=50):
    """Project durable events only for sources from a fresh authorized report list."""
    from uuid import UUID
    from app.core.database import set_tenant_context

    scopes = {}
    for lab, report in authorized:
        scopes.setdefault(UUID(str(lab)), set()).add(UUID(str(report)))
    events = []
    for lab, source_ids in scopes.items():
        await set_tenant_context(db, lab)
        events.extend(await rows(db, """
            SELECT id,kind,at FROM booking_sandbox.version_notice
            WHERE lab=:lab AND source=ANY(CAST(:sources AS uuid[]))
            ORDER BY at DESC,id LIMIT :n""", lab=lab, sources=list(source_ids), n=limit))
    return events
