"""TEST ONLY metadata and plan benchmark. Never connects outside run_parity."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from time import perf_counter as now
from uuid import uuid4
import os
import httpx
from sqlalchemy import create_engine, insert, text
from sqlalchemy.orm import Session

from performance001 import guard, stats, observe, footprint, cpu, write


def seed(*, tier2=False, tier3=False):
    from app.models.laboratory import Laboratory
    from app.models.patient import GlobalPatient, LabPatientRecord
    from app.models.user import User
    from app.models.diagnostic import TestOrder, DiagnosticReport
    from app.services import health_id_v1
    from app.core.security import hash_password

    eng = create_engine(os.environ["AUTH004_ADMIN_URL"])
    tick = now()
    with Session(eng) as s, s.begin():
        before = s.scalar(text("SELECT pg_database_size(current_database())"))
        pw = hash_password(uuid4().hex + "Test!")
        persons, lab_count, doctors, volume = (
            (10000, 50, 500, 100000) if tier2 else (1000, 10, 100, 10000)
        )
        if tier3:
            from performance002 import staging_reserve

            if not staging_reserve():
                raise RuntimeError("Insufficient isolated staging reserve")
            persons, lab_count, doctors, volume = 100000, 100, 1000, 1000000
        index_size = text("SELECT coalesce(sum(pg_indexes_size(relid)),0) FROM pg_stat_user_tables")
        index_before = int(s.scalar(index_size))
        people = [uuid4() for i in range(persons)]
        labs = [uuid4() for i in range(lab_count)]
        sites = [uuid4() for _ in labs]
        users = [uuid4() for i in range(doctors)]
        rec = [uuid4() for p in people]
        orders = [uuid4() for i in range(volume)]
        s.execute(
            insert(GlobalPatient),
            [
                dict(
                    id=p,
                    blind_index_phone=p.hex,
                    full_name="TEST ONLY",
                    permanent_patient_id=health_id_v1.generate(),
                )
                for p in people
            ],
        )
        s.execute(
            insert(User),
            [
                dict(
                    id=u,
                    full_name="TEST ONLY doctor",
                    email=u.hex + "@example.com",
                    password_hash=pw,
                    is_doctor=True,
                )
                for u in users
            ],
        )
        for i in range(3):
            s.add(
                User(
                    full_name="TEST ONLY",
                    email=f"patient{i}@example.com",
                    global_patient_id=people[i],
                    is_phone_verified=True,
                    password_hash=pw,
                )
            )
        s.execute(
            insert(Laboratory),
            [
                dict(id=lab, name="TEST ONLY " + str(i), code=f"TEST{i}", license_number=lab.hex)
                for i, lab in enumerate(labs)
            ],
        )
        s.flush()
        s.execute(
            text("""INSERT INTO branch_sandbox.laboratory_branches
             (id,laboratory_id,code,display_name,status,site_evidence_ref,site_verified,revision,created_at)
             VALUES (:b,:l,'TEST','TEST ONLY','ACTIVE','TEST ONLY',true,1,now())"""),
            [dict(l=lab, b=site) for lab, site in zip(labs, sites)],
        )
        s.execute(
            text("""INSERT INTO booking_sandbox.sites (lab,site,profile)
             VALUES (:l,:b,'{"name":"TEST ONLY"}'::jsonb)"""),
            [dict(l=lab, b=site) for lab, site in zip(labs, sites)],
        )
        s.execute(
            insert(LabPatientRecord),
            [
                dict(
                    id=rec[i],
                    tenant_id=labs[i % lab_count],
                    global_patient_id=p,
                    lab_mrn="TEST-" + str(i),
                    full_name_encrypted="TEST ONLY metadata",
                )
                for i, p in enumerate(people)
            ],
        )
        # One heavier owner, one light owner, one no-history control.
        owners = [0] * 60 + [1] + [3 + i % (persons - 3) for i in range(volume - 61)]
        stamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
        ids = [uuid4() for i in orders]
        for offset in range(0, volume, 2500):
            if tier3 and not staging_reserve():
                raise RuntimeError("Tier 3 resource reserve reached")
            if tier2 and footprint()["availableMiB"] < 400:
                raise RuntimeError("Tier 2 memory reserve reached")
            group = range(offset, min(volume, offset + 2500))
            s.execute(
                insert(TestOrder),
                [
                    dict(
                        id=orders[i],
                        tenant_id=labs[owners[i] % lab_count],
                        lab_patient_record_id=rec[owners[i]],
                        order_number=f"TEST-{i}",
                        status="COMPLETED",
                    )
                    for i in group
                ],
            )
            s.execute(
                insert(DiagnosticReport),
                [
                    dict(
                        id=ids[i],
                        tenant_id=labs[owners[i] % lab_count],
                        order_id=orders[i],
                        version=1,
                        status="FINAL",
                        content_sha256=sha256(orders[i].bytes).hexdigest(),
                        signature_ed25519="TEST ONLY METADATA",
                        signed_at=stamp + timedelta(seconds=i),
                        signer_user_id=users[i % doctors],
                        s3_storage_key="TEST-ONLY/" + orders[i].hex,
                    )
                    for i in group
                ],
            )
        # No signed clinical release, external objects, valid signatures or real PDF fixtures.
        s.execute(
            text("""INSERT INTO booking_sandbox.bookings
             (id,reference,lab,site,patient,request_id,fingerprint,items,starts,ends,timezone,method,fee,total,status)
             SELECT gen_random_uuid(),'TEST-'||o.order_number,o.tenant_id,b.id,p.global_patient_id,
             gen_random_uuid(),'TEST ONLY','[]'::jsonb,now(),now()+interval '15 minutes',
             'Asia/Kolkata','BRANCH',0,0,'CONFIRMED' FROM test_orders o
             JOIN lab_patient_records p ON p.id=o.lab_patient_record_id
             JOIN branch_sandbox.laboratory_branches b ON b.laboratory_id=o.tenant_id""")
        )
        for table, count in (
            ("global_patients", persons),
            ("laboratories", lab_count),
            ("users", doctors + 3),
            ("diagnostic_reports", volume),
            ("booking_sandbox.bookings", volume),
        ):
            assert s.scalar(text("select count(*) from " + table)) == count
            s.execute(text("ANALYZE " + table))
        for table in ("test_orders", "lab_patient_records"):
            s.execute(text("ANALYZE " + table))
        u = [
            s.scalar(text("select id from users where email=:e"), dict(e=f"patient{i}@example.com"))
            for i in range(3)
        ]
        size = s.scalar(text("SELECT pg_database_size(current_database())"))
        index_growth = int(s.scalar(index_size)) - index_before
        health = s.scalar(
            text("select permanent_patient_id from global_patients where id=:id"),
            dict(id=people[0]),
        )
        scans = s.execute(
            text("""SELECT sum(n_dead_tup),sum(n_live_tup) FROM pg_stat_user_tables""")
        ).first()
        indexes = s.execute(
            text("""SELECT count(*) FROM (SELECT indrelid,indkey FROM pg_index
          WHERE indisvalid AND indexprs IS NULL AND indpred IS NULL GROUP BY 1,2 HAVING count(*)>1) t""")
        ).scalar()
    eng.dispose()
    return (
        u,
        people[0],
        labs[0],
        ids,
        health,
        dict(
            seedSeconds=round(now() - tick, 3),
            sizeBytes=size,
            growthBytes=size - before,
            indexGrowthBytes=index_growth,
            patients=persons,
            laboratories=lab_count,
            doctorUsers=doctors,
            bookings=volume,
            reports=volume,
            sameColumnIndexGroups=indexes,
            estimatedDeadRows=int(scans[0]),
            estimatedLiveRows=int(scans[1]),
        ),
    )


async def legacy_items(db, history):
    """QA-FINAL-001 per-row read, isolated comparison only. Retain all access checks."""
    from app.booking.versioning import one, visibility
    from app.core.database import set_tenant_context

    items = []
    for report in history:
        await set_tenant_context(db, report.tenant_id)
        metadata = await one(
            db,
            """SELECT d.version,d.content_sha256,b.display_name AS branch_name,
            u.full_name AS pathologist_name FROM diagnostic_reports d JOIN test_orders o ON o.id=d.order_id
            LEFT JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.record_id)=(d.tenant_id,o.id)
                AND g.record_type='ORDER' AND g.attribution_state='ASSIGNED'
            LEFT JOIN branch_sandbox.laboratory_branches b ON (b.laboratory_id,b.id)=(g.laboratory_id,g.origin_branch_id)
            LEFT JOIN users u ON u.id=d.signer_user_id WHERE d.id=:report AND d.tenant_id=:lab""",
            report=report.report_id,
            lab=report.tenant_id,
        )
        view = await visibility(db, report.tenant_id, report.order_id, report.report_id)
        items.append({**report.model_dump(), **(metadata or {}), **view})
    return items


async def compare(client, headers, count, sql, holds, *, membership=False):
    from unittest.mock import patch
    from app.booking import versioning
    from app.core.database import engine

    variants = [("baseline", legacy_items), ("optimized", versioning.patient_history_items)]
    if membership:
        from app.api import deps
        from sqlalchemy.orm import selectinload

        # These synthetic patients have no staff memberships. Reproduce the
        # earlier two-step membership loader without changing auth decisions.
        class PreviousLoader:
            def joinedload(self, relation):
                return selectinload(deps.User.memberships).selectinload(relation)

        variants = [("baseline", lambda relation: PreviousLoader()), ("optimized", deps.joinedload)]
    measurements = {
        k: {key: [] for key in ("requestMs", "queries", "sqlMs", "connectionMs", "bytes")}
        for k, _ in variants
    }
    for i in range(13):
        pair = []
        for name, fn in variants[:: 1 if i % 2 else -1]:
            # No parallel requests in this standalone benchmark process.
            context = (
                patch.object(deps, "joinedload", fn)
                if membership
                else patch.object(versioning, "patient_history_items", fn)
            )
            with context:
                sql.clear()
                holds.clear()
                start = now()
                response = await client.get("/api/v1/patients/me/reports", headers=headers)
                elapsed = (now() - start) * 1000
            assert response.status_code == 200 and len(response.json()) == count
            assert engine.sync_engine.pool.checkedout() == 0
            pair.append(response.json())
            if i:
                metrics = measurements[name]
                for key, value in dict(
                    requestMs=elapsed,
                    queries=len(sql),
                    sqlMs=sum(sql),
                    connectionMs=sum(holds),
                    bytes=len(response.content),
                ).items():
                    metrics[key].append(value)
        assert pair[0] == pair[1]
    return {
        k: {key: stats(values) for key, values in metrics.items()}
        for k, metrics in measurements.items()
    }


async def run(*, paired=False, tier2=False, tier3=False, membership=False):
    guard()
    from app.booking.app import create_app
    from app.core.database import engine, AsyncSessionLocal, set_tenant_context
    from session_helpers import issue_test_token

    users, pid, lab, ids, health, info = seed(tier2=tier2, tier3=tier3)
    print("TEST ONLY dataset seeded", flush=True)
    out = dict(dataset=info, plans={}, cases={})
    sql, holds = observe()
    page_session = await issue_test_token(users[0])
    async with AsyncSessionLocal() as s:
        await set_tenant_context(s, lab)
        assert await s.scalar(text("select current_user")) == "medconnect_app_user"
        assert (
            await s.scalar(
                text("select count(*) from diagnostic_reports where tenant_id<>:lab"), dict(lab=lab)
            )
            == 0
        )
        # A tenant alone must not see patient bookings. Repeat with the actual
        # session and booking dependencies used by the patient's own listing.
        from fastapi import Request
        from fastapi.security import HTTPAuthorizationCredentials
        from app.api.deps import get_current_user
        from app.booking.app import actor

        page = text(
            "select id from booking_sandbox.bookings where lab=:l and patient=:p "
            "order by starts desc,id limit 20"
        )
        assert not (await s.execute(page, dict(l=lab, p=pid))).all()
        request = Request({"type": "http", "method": "GET", "path": "/api/v1/lab-booking/me",
                           "headers": [], "path_params": {}})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=page_session)
        patient = await get_current_user(request, credentials, s)
        await actor(request, s, patient)
        assert patient.global_patient_id == pid
        assert len((await s.execute(page, dict(l=lab, p=pid))).all()) == 20
        cases = {
            "bookingPage": (str(page), dict(l=lab, p=pid)),
            "reportPage": (
                """select d.id from diagnostic_reports d join test_orders o on (o.tenant_id,o.id)=(d.tenant_id,d.order_id)
                 join lab_patient_records r on (r.tenant_id,r.id)=(o.tenant_id,o.lab_patient_record_id)
                 where d.tenant_id=:l and r.global_patient_id=:p order by d.signed_at desc,d.id limit 20""",
                dict(l=lab, p=pid),
            ),
            "identity": (
                "select id from global_patients where permanent_patient_id=:hid",
                dict(hid=health),
            ),
            "report": (
                """SELECT d.id,d.order_id,d.signed_at,d.status,o.order_number FROM diagnostic_reports d
                   JOIN test_orders o on o.id=d.order_id JOIN lab_patient_records p on p.id=o.lab_patient_record_id
                   WHERE p.global_patient_id=:p""",
                dict(p=pid),
            ),
            "metadata": (
                """SELECT d.id,d.content_sha256,d.version,u.full_name FROM diagnostic_reports d
                JOIN users u on u.id=d.signer_user_id WHERE d.tenant_id=:l and d.id=ANY(:ids)""",
                dict(l=lab, ids=ids[:60]),
            ),
        }
        for name, (stmt, args) in cases.items():
            plans = []
            for prefix in ["EXPLAIN (FORMAT JSON) "] + [
                "EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) "
            ] * 8:
                plan = (await s.scalar(text(prefix + stmt), args))[0]
                plans.append(plan)

            def nodes(p):
                yield p["Node Type"]
                for item in p.get("Plans", []):
                    yield from nodes(item)

            out["plans"][name] = dict(
                nodes=list(nodes(plan["Plan"])),
                rows=plan["Plan"]["Actual Rows"],
                sharedHits=plan["Plan"]["Shared Hit Blocks"],
                sharedReads=plan["Plan"]["Shared Read Blocks"],
                executionMs=stats([p["Execution Time"] for p in plans[1:]]),
            )
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1", trust_env=False
    ) as client:
        for i, count in enumerate((60, 1, 0)):
            hdr = {"Authorization": "Bearer " + await issue_test_token(users[i])}
            if paired or membership:
                out["cases"][str(count)] = await compare(
                    client, hdr, count, sql, holds, membership=membership
                )
                continue
            elapsed = []
            statements = []
            total_sql = []
            per_request = []
            sizes = []
            ticks = cpu()
            mem = footprint()
            for attempt in range(12):
                sql.clear()
                holds.clear()
                tick = now()
                r = await client.get("/api/v1/patients/me/reports", headers=hdr)
                ms = 1000 * (now() - tick)
                if r.status_code != 200:
                    raise RuntimeError("TEST ONLY history HTTP " + str(r.status_code))
                data = r.json()
                assert len(data) == count
                assert [d["report_id"] for d in data] == [
                    str(k) for k in (ids[:60][::-1], ids[60:61], [])[i]
                ]
                assert all(
                    d["lifecycle"] == "CURRENT"
                    and d["version"] == d["latest_version"] == 1
                    and not d["has_patient_capsule"]
                    and d["pathologist_name"] == "TEST ONLY doctor"
                    and d["issuance"] is None
                    for d in data
                )
                assert engine.sync_engine.pool.checkedout() == 0
                if attempt:
                    elapsed.append(ms)
                    statements.append(len(sql))
                    total_sql.append(sum(sql))
                    per_request.append(sum(holds))
                    sizes.append(len(r.content))
            out["cases"][str(count)] = dict(
                requestMs=stats(elapsed),
                queries=stats(statements),
                sqlMs=stats(total_sql),
                connectionMs=stats(per_request),
                bytes=stats(sizes),
                coreSeconds=round(cpu() - ticks, 3),
                before=mem,
                after=footprint(),
            )
            print(
                "TEST ONLY history",
                count,
                stats(elapsed)["median"],
                stats(statements)["median"],
                flush=True,
            )
        assert (await client.get("/api/v1/patients/me/reports")).status_code == 401
        assert (
            await client.get(f"/api/v1/patients/reports/{ids[0]}/encrypted", headers=hdr)
        ).status_code == 404
    await engine.dispose()
    write("paired" if paired or membership else "history", out)
