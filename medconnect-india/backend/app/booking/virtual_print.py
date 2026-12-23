"""TEST ONLY in-memory print proofs. No OS print access, document paths or arbitrary content."""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import re
from typing import Literal
from uuid import UUID,uuid4

from fastapi import APIRouter, HTTPException
from pydantic import Field
import qrcode
from PIL import Image, ImageDraw, ImageFont
from reportlab.graphics.barcode.code128 import Code128

from app.api.v1 import billing
from .app import Actor, BASE, DB, govern, locked_booking
from . import corrections, release
from .gateway import Input, event, scope
from .scheduling import execute, one

router=APIRouter(prefix="/lab-booking"+BASE+"/print",tags=["TEST ONLY virtual print"])


class Job(Input):
    printer: Literal["TEST_ONLY_VIRTUAL"]
    kind: Literal["LABEL","BARCODE","BOOKING","INVOICE","RECEIPT","REFUND","REPORT"]
    reference: str=Field(pattern=r"^(BAR-[A-F0-9]{10}|[0-9a-f-]{36})$")
    copies: int=Field(ge=1,le=2)
    reprint: bool
    confirm: Literal[True]


def proof(kind,ref,lines):
    page=Image.new("RGB",(780,340),"white")
    draw=ImageDraw.Draw(page)
    font=ImageFont.load_default(size=18)
    if kind in {"LABEL","BARCODE"}:
        if not re.fullmatch(r"BAR-[A-F0-9]{10}",ref):
            raise ValueError("Invalid sample reference")
        qr=qrcode.QRCode(box_size=7,border=4)
        qr.add_data(ref)
        qr.make(fit=True)
        page.paste(qr.make_image().convert("RGB"),(512,40))
        barcode=Code128(ref)
        barcode.validate()
        barcode.encode()
        x=40
        for component in barcode.decompose():
            width=2*(ord(component.lower())-ord('a')+1)
            if component.isupper():
                draw.rectangle((x,121,x+width-1,221),fill="black")
            x+=width
        if x>490:
            raise ValueError("Barcode exceeds virtual layout")
    for n,line in enumerate(["AAROGEN | TEST ONLY | "+kind,ref,*lines]):
        draw.text((18,20+40*n),line,font=font,fill="black")
    buffer=BytesIO()
    page.save(buffer,format="PNG")
    return buffer.getvalue()


async def render(db,lab,site,booking,kind,ref):
    if kind=="REPORT":
        # booking field is the order UUID for this document class only.
        await release.case(db,lab,site,booking)
        _,current=await corrections.current(db,lab,site,booking)
        state=await corrections.visibility(db,lab,booking,current["id"])
        if state["lifecycle"]!="CURRENT":
            raise HTTPException(409,"Current released report required")
        if str(current["id"])!=ref or not current["digest"] or not await one(db,
            """SELECT id FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o
            AND id=:r AND signature_ed25519 IS NOT NULL AND NOT EXISTS(
              SELECT FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o AND version>:v)""",
            l=lab,o=booking,r=current["id"],v=current["version"]):
            raise HTTPException(409,"Current signed version required")
        digest=current["digest"]
        return proof(kind,ref,["Signed report identity proof only",f"Version {current['version']}",digest[:32],digest[32:]])
    await govern(db,site,"PAY")
    b=await locked_booking(db,lab,site,booking)
    if kind=="BOOKING" and str(booking)==ref and b["status"] in {"CONFIRMED","CHECKED_IN"}:
        return proof(kind,ref,["Booking "+b["reference"],b["status"],"Not a payment receipt"])
    order=b["order_id"]
    if order and b["status"]=="CHECKED_IN":
        if kind in {"LABEL","BARCODE"}:
            sample=await one(db,"""SELECT barcode FROM samples WHERE tenant_id=:l AND order_id=:o AND barcode=:b
                      AND status IN ('ORDERED','COLLECTED','RECEIVED_LAB')""",l=lab,o=order,b=ref)
            if sample:
                return proof(kind,ref,[])
        else:
            bill=await one(db,billing.invoice_query+" WHERE i.tenant_id=:l AND i.order_id=:o",l=lab,o=order)
            if bill and bill["branch_id"]==site and not bill["cancellation_reason"]:
                if kind=="INVOICE" and str(bill["id"])==ref:
                    return proof(kind,ref,[f"Total {bill['total']}",f"Due {bill['due']}"])
                if kind=="RECEIPT":
                    for receipt in bill["receipts"]:
                        if str(receipt["id"])==ref:
                            if not await one(db,"""SELECT p.id FROM lab_payments p
                                    LEFT JOIN finance_payment_orders po ON po.id=p.request_id
                                    WHERE p.tenant_id=:l AND p.invoice_id=:i AND p.id=:p AND p.amount>0
                                      AND (po.id IS NULL OR (po.tenant_id=:l AND po.branch_id=:s
                                        AND po.invoice_id=:i AND po.amount_minor=p.amount*100
                                        AND po.status IN ('CAPTURED','PARTIALLY_REFUNDED','REFUNDED')))""",
                                    l=lab,i=bill["id"],p=UUID(ref),s=site):
                                break
                            return proof(kind,ref,[f"Received {receipt['amount']}",str(receipt["mode"])])
                if kind=="REFUND":
                    refund=await one(db,"""SELECT r.currency,r.amount_minor FROM finance_refund_requests r
                        JOIN finance_payment_orders p ON (p.tenant_id,p.branch_id,p.invoice_id,p.id)=
                            (r.tenant_id,r.branch_id,r.invoice_id,r.payment_order_id)
                        JOIN lab_payments a ON (a.tenant_id,a.invoice_id,a.request_id)=(p.tenant_id,p.invoice_id,p.id)
                        WHERE r.tenant_id=:l AND r.branch_id=:s AND r.invoice_id=:i AND r.id=:r
                          AND r.status='COMPLETED' AND r.approved_by IS NOT NULL
                          AND p.status IN ('PARTIALLY_REFUNDED','REFUNDED')""",
                        l=lab,s=site,i=bill["id"],r=UUID(ref))
                    if refund:
                        major,minor=divmod(refund["amount_minor"],100)
                        return proof(kind,ref,[f"Refunded {refund['currency']} {major}.{minor:02d}","COMPLETED"])
    raise HTTPException(404,"Document unavailable")


async def repeated(db,kind,ref,digest):
    return bool(await one(db,"""SELECT id FROM gateway_test.print_job WHERE kind=:k AND ref=:r
                  AND digest=:d AND state='VIRTUAL' LIMIT 1""",k=kind,r=ref,d=digest))


@router.post("/request/{booking}",status_code=201)
async def request_job(lab:UUID,site:UUID,booking:UUID,user:Actor,db:DB,data:Job):
    if data.kind in {"LABEL","BARCODE"}:
        if not data.reference.startswith("BAR-"):
            raise HTTPException(422,"Sample reference required")
    elif not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",data.reference):
        raise HTTPException(422,"Document reference required")
    await scope(db,site)
    image=await render(db,lab,site,booking,data.kind,data.reference)
    digest=sha256(image).hexdigest()
    if await repeated(db,data.kind,data.reference,digest)!=data.reprint:
        raise HTTPException(409,"Confirm the correct reprint state")
    job=uuid4()
    await execute(db,"""INSERT INTO gateway_test.print_job
        (lab,site,id,actor,session_id,booking,report_order,kind,ref,digest,copies,reprint,state)
        VALUES(:l,:s,:i,:u,current_setting('app.session_id')::uuid,:b,:o,:k,:r,:d,:c,:p,'PENDING')""",
        l=lab,s=site,i=job,u=user.id,b=booking if data.kind!='REPORT' else None,o=booking if data.kind=='REPORT' else None,k=data.kind,r=data.reference,d=digest,c=data.copies,p=data.reprint)
    await event(db,"PRINT_REQUEST",lab,site,user.id,job=job,kind_name=data.kind,reprint=data.reprint,copies=data.copies)
    await db.commit()
    return {"id":job,"state":"PENDING","digest":digest,"image":b64encode(image).decode("ascii")}


@router.post("/{job}/{action}")
async def decide(lab:UUID,site:UUID,job:UUID,action:Literal["cancel","submit"],user:Actor,db:DB):
    await scope(db,site)
    row=await one(db,"""SELECT *,created>clock_timestamp()-interval '5 minutes' AS fresh
       FROM gateway_test.print_job WHERE id=:i AND actor=:u AND session_id=current_setting('app.session_id')::uuid
       AND state='PENDING' FOR UPDATE""",i=job,u=user.id)
    if not row:
        raise HTTPException(404,"Current print job required")
    state="CANCELLED"
    if action=="submit":
        await execute(db,"SELECT pg_advisory_xact_lock(hashtextextended(:ref,0))",
                      ref=f"print:{lab}:{site}:{row['kind']}:{row['ref']}")
        state="FAILED"
        try:
            doc=await render(db,lab,site,row["booking"] or row["report_order"],row["kind"],row["ref"])
            if (row["fresh"] and sha256(doc).hexdigest()==row["digest"]
                and await repeated(db,row["kind"],row["ref"],row["digest"])==row["reprint"]):
                for _ in range(row["copies"]):
                    with Image.open(BytesIO(doc)) as image:
                        image.verify()
                state="VIRTUAL"
        except (HTTPException,OSError,ValueError):
            pass
    await execute(db,"UPDATE gateway_test.print_job SET state=:s,finished=clock_timestamp() WHERE id=:i",s=state,i=job)
    await event(db,"PRINT_"+state,lab,site,user.id,job=job)
    await db.commit()
    return {"state":state}
