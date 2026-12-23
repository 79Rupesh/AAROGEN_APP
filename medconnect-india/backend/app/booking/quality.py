"""Versioned, independently approved quality policy for the isolated laboratory service."""
from datetime import datetime, timezone
import json
from typing import Literal
from math import isfinite
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import AwareDatetime, Field, model_validator
from sqlalchemy import text

from app.services.audit import record_audit_event
from app.api.v1.qc import QCRunCreate, evaluate_qc_run
from .app import Actor, DB
from .contracts import Input
from .scheduling import execute, one, rows

router=APIRouter(prefix="/lab-booking/labs/{lab}/quality",tags=["Quality policy"])


class Policy(Input):
    site: UUID | None = None
    serial: str | None = Field(None,min_length=1,max_length=64)
    code: str | None = Field(None,min_length=1,max_length=32)
    sop: str = Field(min_length=1,max_length=200)
    version: str = Field(min_length=1,max_length=64)
    levels: set[str] = Field(min_length=1,max_length=20)
    frequency_minutes: int = Field(gt=0)
    validity_minutes: int = Field(gt=0)
    acceptance: Literal["IN_CONTROL","IN_CONTROL_AND_APPROVED_INTERVAL"]
    z_min: float | None = None
    z_max: float | None = None
    warning: Literal["HOLD","ACCEPT_WITH_AUDIT"]
    escalation_category: str | None = Field(default=None,pattern=r"^[A-Z][A-Z0-9_]{1,39}$")
    failure: Literal["HOLD","REPEAT_CONTROLS"]
    effective: AwareDatetime
    review: AwareDatetime

    @model_validator(mode="after")
    def dates(self):
        if self.review<=self.effective or (self.serial and not self.site):
            raise ValueError("Check policy dates and analyzer branch")
        if self.acceptance=="IN_CONTROL_AND_APPROVED_INTERVAL":
            if self.z_min is None or self.z_max is None or not all(map(isfinite,(self.z_min,self.z_max))) or self.z_min>=self.z_max:
                raise ValueError("An ordered, finite SOP interval is required")
        elif self.z_min is not None or self.z_max is not None:
            raise ValueError("Specify an interval only for the interval criterion")
        if any(not level.strip() or len(level)>16 for level in self.levels):
            raise ValueError("Invalid control level")
        return self


async def authority(db,lab,site,user,capability):
    # Trusted grants are provisioned independently. Ordinary lab admin status conveys no approval authority.
    grant=await one(db,"""SELECT a.id FROM booking_sandbox.quality_authority a JOIN laboratory_memberships m
        ON (m.laboratory_id,m.user_id)=(a.lab,a.actor) JOIN laboratories l ON l.id=m.laboratory_id
        WHERE l.is_active AND m.is_active AND a.lab=:lab AND a.actor=:actor AND a.capability=:cap
        AND (a.site IS NULL OR a.site=CAST(:site AS uuid)) AND a.expires>clock_timestamp()
        AND (CAST(:site AS uuid) IS NULL OR booking_sandbox.eligible(:lab,:site))
        ORDER BY a.id LIMIT 1 FOR SHARE OF m""",lab=lab,site=site,actor=user.id,cap=capability)
    if not grant:
        raise HTTPException(403,"Current quality authority for this scope required")


class AnalyzerBindingInput(Input):
    site: UUID
    serial: str = Field(min_length=1, max_length=64)


@router.get("/analyzer-bindings")
async def analyzer_bindings(lab: UUID, user: Actor, db: DB, site: UUID | None = None):
    await authority(db, lab, site, user, "DRAFT")
    return await rows(
        db,
        """SELECT lab, site, serial, revoked_at FROM booking_sandbox.analyzer_binding
        WHERE lab=:lab AND (CAST(:site AS uuid) IS NULL OR site=CAST(:site AS uuid))
        ORDER BY site, serial LIMIT 200""",
        lab=lab,
        site=site,
    )


@router.post("/analyzer-bindings", status_code=201)
async def bind_analyzer(lab: UUID, data: AnalyzerBindingInput, user: Actor, db: DB):
    await authority(db, lab, data.site, user, "DRAFT")
    clean_serial = data.serial.strip()
    existing = await one(
        db,
        "SELECT site FROM booking_sandbox.analyzer_binding WHERE lab=:lab AND serial=:serial",
        lab=lab,
        serial=clean_serial,
    )
    if existing:
        raise HTTPException(409, "Analyzer is already bound to a branch")
    inserted = await one(
        db,
        "INSERT INTO booking_sandbox.analyzer_binding(lab, site, serial) VALUES(:lab, :site, :serial) ON CONFLICT DO NOTHING RETURNING serial",
        lab=lab,
        site=data.site,
        serial=clean_serial,
    )
    if not inserted:
        raise HTTPException(409, "Analyzer is already bound")
    await record_audit_event(
        db,
        "ANALYZER_BOUND_TO_BRANCH",
        user.id,
        lab,
        details={"branch": data.site, "serial": clean_serial},
    )
    await db.commit()
    return {"lab": str(lab), "site": str(data.site), "serial": clean_serial}


@router.post("/branches/{site}/analyzer-bindings/{serial}/revoke")
async def revoke_analyzer(lab: UUID, site: UUID, serial: str, user: Actor, db: DB):
    await authority(db, lab, site, user, "APPROVE")
    binding = await one(db, """UPDATE booking_sandbox.analyzer_binding SET revoked_at=clock_timestamp()
        WHERE lab=:lab AND site=:site AND serial=:serial AND revoked_at IS NULL RETURNING serial""",
        lab=lab,site=site,serial=serial)
    if not binding:
        raise HTTPException(404, "Active analyzer binding unavailable")
    await record_audit_event(db,"ANALYZER_BINDING_REVOKED",user.id,lab,details={"branch":site,"serial":serial})
    await db.commit()
    return {"serial":serial,"status":"REVOKED"}


@router.get("/decisions")
async def quality_decisions(lab: UUID, user: Actor, db: DB, site: UUID | None = None):
    await authority(db, lab, site, user, "APPROVE")
    return await rows(
        db,
        """SELECT id, site, result, policy, report, actor, at, outcome, evidence
        FROM booking_sandbox.quality_decision
        WHERE lab=:lab AND (CAST(:site AS uuid) IS NULL OR site=CAST(:site AS uuid))
        ORDER BY at DESC, id DESC LIMIT 100""",
        lab=lab,
        site=site,
    )


@router.get("/branches/{site}/lots")
async def branch_lots(lab: UUID, site: UUID, user: Actor, db: DB):
    await authority(db,lab,site,user,"OPERATE")
    return await rows(db, """SELECT l.id,l.lot_number,l.control_level,l.parameter_code,l.unit,b.serial
        FROM qc_lots l JOIN booking_sandbox.analyzer_binding b ON (b.lab,b.serial)=(l.tenant_id,l.analyzer_serial)
        WHERE b.lab=:lab AND b.site=:site AND b.revoked_at IS NULL AND l.is_active
        ORDER BY b.serial,l.parameter_code,l.control_level,l.lot_number""",lab=lab,site=site)


@router.post("/branches/{site}/runs",status_code=201)
async def record_run(lab:UUID,site:UUID,data:QCRunCreate,user:Actor,db:DB):
    await authority(db,lab,site,user,"OPERATE")
    lot=await one(db,"""SELECT b.serial FROM qc_lots l JOIN booking_sandbox.analyzer_binding b
        ON (b.lab,b.serial)=(l.tenant_id,l.analyzer_serial) WHERE l.id=:lot AND b.lab=:lab AND b.site=:site
        AND l.is_active AND b.revoked_at IS NULL FOR UPDATE OF l""",lab=lab,site=site,lot=data.qc_lot_id)
    if not lot:
        raise HTTPException(404,"Branch-bound analyzer and active control lot required")
    if not isfinite(data.observed_value):
        raise HTTPException(422,"QC observation must be finite")
    run=await evaluate_qc_run(lab,data,db,branch_id=site)
    await execute(db,"INSERT INTO booking_sandbox.quality_run_source VALUES(:run,:lab,:site,:serial)",
                  run=run.id,lab=lab,site=site,serial=lot["serial"])
    await record_audit_event(db,"BRANCH_QC_RUN",user.id,lab,details={"run":run.id,"branch":site})
    await db.commit()
    return run


@router.post("/policies",status_code=201)
async def draft(lab:UUID,data:Policy,user:Actor,db:DB):
    await authority(db,lab,data.site,user,"DRAFT")
    if data.serial and not await one(db,"SELECT serial FROM booking_sandbox.analyzer_binding WHERE lab=:lab AND site=:site AND serial=:s",
                                     lab=lab,site=data.site,s=data.serial):
        raise HTTPException(422,"Analyzer is not bound to the selected branch")
    if data.code and not await one(db,"SELECT id FROM test_catalog WHERE tenant_id=:lab AND code=:code AND is_active",
                                   lab=lab,code=data.code):
        raise HTTPException(422,"Unknown test")
    policy=await one(db,"""INSERT INTO booking_sandbox.quality_policy(lab,site,serial,code,spec,stage,author)
        VALUES(:lab,:site,:serial,:code,CAST(:spec AS jsonb),'DRAFT',:author) RETURNING id,stage""",
        lab=lab,site=data.site,serial=data.serial,code=data.code,spec=data.model_dump_json(),author=user.id)
    await record_audit_event(db,"QC_POLICY_DRAFTED",user.id,lab,details={"policy":policy["id"]})
    await db.commit()
    return policy


@router.get("/policies")
async def policies(lab:UUID,user:Actor,db:DB,site:UUID|None=None):
    return await rows(db,"""SELECT p.* FROM booking_sandbox.quality_policy p WHERE p.lab=:lab
        AND (p.site IS NULL OR p.site=CAST(:site AS uuid)) AND EXISTS(SELECT FROM booking_sandbox.quality_authority a
        JOIN laboratory_memberships m ON (m.user_id,m.laboratory_id)=(a.actor,a.lab)
        WHERE a.lab=p.lab AND a.actor=:actor AND m.is_active AND a.expires>clock_timestamp()
        AND (a.site IS NULL OR a.site=CAST(:site AS uuid))) ORDER BY p.id LIMIT 100""",lab=lab,site=site,actor=user.id)


@router.post("/policies/{policy}/{stage}")
async def transition(lab:UUID,policy:UUID,stage:Literal["PENDING_APPROVAL","APPROVED","ACTIVE","REVOKED"],user:Actor,db:DB):
    row=await one(db,"SELECT * FROM booking_sandbox.quality_policy WHERE lab=:lab AND id=:p FOR UPDATE",lab=lab,p=policy)
    if not row:
        raise HTTPException(404,"Policy unavailable")
    await authority(db,lab,row["site"],user,"DRAFT" if stage=="PENDING_APPROVAL" else "APPROVE")
    previous={"PENDING_APPROVAL":{"DRAFT"},"APPROVED":{"PENDING_APPROVAL"},"ACTIVE":{"APPROVED"},"REVOKED":{"PENDING_APPROVAL","APPROVED","ACTIVE"}}
    if row["stage"] not in previous[stage]:
        raise HTTPException(409,"Invalid quality policy transition")
    if stage in ("APPROVED","ACTIVE") and row["author"]==user.id:
        raise HTTPException(403,"Independent approval required")
    spec=Policy.model_validate(row["spec"])
    if stage=="ACTIVE":
        now=datetime.now(timezone.utc)
        if not spec.effective<=now<spec.review:
            raise HTTPException(409,"Policy is outside its effective period")
        replaced=await rows(db,"""UPDATE booking_sandbox.quality_policy SET stage='SUPERSEDED'
            WHERE lab=:lab AND site IS NOT DISTINCT FROM CAST(:site AS uuid) AND serial IS NOT DISTINCT FROM CAST(:serial AS text)
            AND code IS NOT DISTINCT FROM CAST(:code AS text) AND stage='ACTIVE' RETURNING id""",lab=lab,site=spec.site,serial=spec.serial,code=spec.code)
        for old in replaced:
            await record_audit_event(db,"QC_POLICY_SUPERSEDED",user.id,lab,details={"policy":old["id"],"successor":policy})
    await execute(db,"""UPDATE booking_sandbox.quality_policy SET stage=:stage,
        approver=CASE WHEN :stage='APPROVED' THEN :actor ELSE approver END,
        activated=CASE WHEN :stage='ACTIVE' THEN clock_timestamp() ELSE activated END WHERE id=:p""",
        stage=stage,p=policy,actor=user.id)
    await record_audit_event(db,"QC_POLICY_"+stage,user.id,lab,details={"policy":policy})
    await db.commit()
    return {"id":policy,"stage":stage}


async def current_policy(db,lab,site,serial,code):
    policy=await one(db,"""SELECT id,stage,spec FROM booking_sandbox.quality_policy WHERE lab=:lab
        AND activated IS NOT NULL AND (site IS NULL OR site=:site) AND (serial IS NULL OR serial=:serial)
        AND (code IS NULL OR code=:code) ORDER BY (code IS NOT NULL) DESC,(serial IS NOT NULL) DESC,
        (site IS NOT NULL) DESC,activated DESC,id LIMIT 1""",lab=lab,site=site,serial=serial,code=code)
    if policy and policy["stage"]=="ACTIVE":
        spec=Policy.model_validate(policy["spec"])
        if spec.effective<=datetime.now(timezone.utc)<spec.review:
            return policy
    return None


async def evaluate(db,lab,site,result,user,report=None,*,trace=None):
    source=await one(db,"""SELECT s.serial,r.parameter_code,r.flag,b.revoked_at FROM booking_sandbox.result_source s
        JOIN test_results r ON (r.tenant_id,r.id)=(s.lab,s.result)
        JOIN booking_sandbox.analyzer_binding b ON (b.lab,b.site,b.serial)=(s.lab,s.site,s.serial)
        WHERE s.lab=:lab AND s.site=:site AND s.result=:r
        AND booking_sandbox.eligible(s.lab,s.site)""",lab=lab,site=site,r=result)
    policy=None
    evidence=[]
    reason="Analyzer provenance missing"
    if source and source["revoked_at"]:
        reason="Analyzer branch binding has been revoked"
    if source and not source["revoked_at"]:
        policy=await one(db,"""SELECT id,stage,spec FROM booking_sandbox.quality_policy WHERE lab=:lab
            AND activated IS NOT NULL AND (site IS NULL OR site=:site) AND (serial IS NULL OR serial=:serial)
            AND (code IS NULL OR code=:code) ORDER BY (code IS NOT NULL) DESC,(serial IS NOT NULL) DESC,
            (site IS NOT NULL) DESC,activated DESC,id LIMIT 1""",lab=lab,site=site,serial=source["serial"],code=source["parameter_code"])
        reason="Approved active QC policy required"
    if policy and policy["stage"]=="ACTIVE":
        spec=Policy.model_validate(policy["spec"])
        now=datetime.now(timezone.utc)
        reason="QC policy expired or not yet effective"
        if spec.effective<=now<spec.review:
            found=await rows(db,"""SELECT DISTINCT ON(l.control_level) l.control_level,r.id,r.run_timestamp,r.status,r.z_score
                FROM booking_sandbox.quality_run_source s JOIN qc_runs r ON (r.tenant_id,r.id)=(s.lab,s.run)
                JOIN qc_lots l ON (l.tenant_id,l.id)=(r.tenant_id,r.qc_lot_id)
                WHERE s.lab=:lab AND s.site=:site AND s.serial=:serial AND l.analyzer_serial=s.serial
                AND l.parameter_code=:code AND l.is_active AND r.run_timestamp<=clock_timestamp()
                ORDER BY l.control_level,r.run_timestamp DESC,r.id DESC""",lab=lab,site=site,serial=source["serial"],code=source["parameter_code"])
            levels={r["control_level"]:r for r in found}
            reason=""
            for level in sorted(spec.levels):
                run=levels.get(level)
                if not run:
                    reason="Required QC level missing"; break
                evidence.append({"run":str(run["id"]),"level":level,"status":run["status"],
                                 "z_score":run["z_score"],"at":run["run_timestamp"].isoformat()})
                if (now-run["run_timestamp"]).total_seconds()>60*min(spec.frequency_minutes,spec.validity_minutes):
                    reason="QC evidence expired"; break
                if spec.acceptance=="IN_CONTROL_AND_APPROVED_INTERVAL" and not spec.z_min<=run["z_score"]<=spec.z_max:
                    reason="Outside approved QC interval: "+spec.failure; break
                if run["status"]=="WARNING_1_2S":
                    evidence[-1]["disposition"]=spec.warning
                    if spec.warning=="HOLD":
                        reason="QC warning held by approved policy"; break
                elif run["status"]!="IN_CONTROL":
                    reason="Failed QC: "+spec.failure; break
    if not reason and source["flag"]=="CRITICAL_PANIC":
        if not spec.escalation_category or not await one(db,"""SELECT y.ticket FROM booking_sandbox.safety_review y
            JOIN booking_sandbox.safety_review x ON y.ticket=x.ticket AND x.revision=1
            WHERE y.lab=:l AND y.site=:s AND y.result=:r AND y.policy=:p AND y.stage='REVIEWED'
              AND y.category=:c AND NOT EXISTS (SELECT FROM booking_sandbox.observation_history h
              WHERE h.result=y.result AND h.at>x.at) LIMIT 1""",
            l=lab,s=site,r=result,p=policy["id"],c="ESCALATION_"+spec.escalation_category):
            reason="Independent escalation review under the current approved policy required"
    await execute(db,"""INSERT INTO booking_sandbox.quality_decision(lab,site,result,policy,report,actor,outcome,evidence)
        VALUES(:lab,:site,:r,:p,:report,:actor,:outcome,CAST(:evidence AS jsonb))""",
        lab=lab,site=site,r=result,p=policy["id"] if policy else None,report=report,actor=user.id,
        outcome=reason or "ACCEPTED",evidence=json.dumps(evidence))
    if trace is not None and not reason:
        trace.append({"result":str(result),"policy":str(policy["id"]),"runs":evidence})
    return reason

