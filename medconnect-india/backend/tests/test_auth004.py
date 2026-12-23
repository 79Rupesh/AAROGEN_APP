"""Session-backed integration tests. All data lives in the disposable 0019 database."""

import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from httpx import ASGITransport, AsyncClient
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
import pytest
import pytest_asyncio
from sqlalchemy import text

from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox import models as sb
from app.core.database import AsyncSessionLocal
from app.core.security import decode_access_token, hash_password
from app.models.diagnostic import PathologistSigningKey
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.user import User
from branch_test_support import sandbox_urls


@pytest.fixture(scope="module")
def password_hash():
    return hash_password("Test-only long password")


@pytest_asyncio.fixture
async def scope(client, password_hash):
    writer, admin = sandbox_urls()
    now = datetime.now(timezone.utc)
    w = SimpleNamespace(
        users={},
        cookies={},
        tokens={},
        sid={},
        members={},
        case=uuid4(),
        key=Ed25519PrivateKey.generate(),
        until=now + timedelta(days=1),
    )
    w.db = psycopg.connect(admin.replace("+psycopg", ""), autocommit=True)
    w.writer = writer.replace("+psycopg", "")
    roles = {
        "admin": "LAB_ADMIN",
        "tech": "TECHNICIAN",
        "path": "PATHOLOGIST",
        "reception": "RECEPTIONIST",
        "owner": None,
    }
    async with AsyncSessionLocal() as s:
        labs = [
            Laboratory(name="Auth004", code=uuid4().hex, license_number="synthetic")
            for _ in range(2)
        ]
        s.add_all(labs)
        await s.flush()
        w.lab, w.foreign = [x.id for x in labs]
        for who, role in roles.items():
            user = User(
                email=f"{uuid4().hex}@example.in",
                full_name=who,
                password_hash=password_hash,
            )
            s.add(user)
            await s.flush()
            w.users[who] = user
            if role:
                s.add(
                    LaboratoryMembership(
                        laboratory_id=w.lab, user_id=user.id, role=LaboratoryRole(role)
                    )
                )
        await s.commit()
        await s.execute(
            text("SELECT set_config('app.current_tenant_id',:lab,true)"),
            {"lab": str(w.lab)},
        )
        sites = [
            sb.SandboxBranch(
                laboratory_id=w.lab,
                code=name,
                display_name=name,
                status="ACTIVE",
                site_evidence_ref="test",
            )
            for name in ("AA", "BB")
        ]
        owner = w.users["owner"].id
        tenure = sb.SandboxOwnerTenure(
            laboratory_id=w.lab, user_id=owner, evidence_ref="verified"
        )
        s.add_all([*sites, tenure])
        await s.flush()
        w.a, w.b = [site.id for site in sites]
        for who, site in [("admin", w.a), ("tech", w.a), ("reception", w.b)]:
            member = sb.SandboxBranchMembership(
                laboratory_id=w.lab,
                branch_id=site,
                user_id=w.users[who].id,
                grantor_id=owner,
                approved_role="BRANCH_ADMIN" if who == "admin" else roles[who],
                reason="fixture",
            )
            s.add(member)
            await s.flush()
            w.members[who] = member.id
        s.add(
            sb.SandboxBranchAdminMandate(
                laboratory_id=w.lab,
                branch_membership_id=w.members["admin"],
                owner_tenure_id=tenure.id,
                capability="ROSTER_ROUTINE",
            )
        )
        path = w.users["path"].id
        public = w.key.public_key().public_bytes_raw().hex()
        s.add(
            PathologistSigningKey(
                user_id=path,
                laboratory_id=w.lab,
                public_key_hex=public,
                key_version=1,
                status="ACTIVE",
                enrolled_by_user_id=owner,
            )
        )
        k = sb.SandboxSigningKey(
            laboratory_id=w.lab, user_id=path, public_key_hex=public
        )
        s.add(k)
        pa = sb.SandboxPathologistAssignment(
            laboratory_id=w.lab,
            branch_id=w.a,
            user_id=path,
            credential_verifier_id=owner,
            credential_valid_until=w.until,
            ends_at=w.until,
        )
        first = sb.SandboxInvoice(
            laboratory_id=w.lab, branch_id=w.a, total_amount=100, patient_ref=uuid4()
        )
        origin = sb.SandboxRecordOrigin(
            laboratory_id=w.lab,
            origin_branch_id=w.a,
            record_type="ORDER",
            record_id=w.case,
        )
        s.add_all([pa, first, origin])
        await s.flush()
        w.invoice = first.id
        s.add_all(
            [
                sb.SandboxWorkHandoff(
                    laboratory_id=w.lab,
                    record_origin_id=origin.id,
                    sending_branch_id=w.a,
                    receiving_branch_id=w.a,
                    assigned_user_id=path,
                    professional_term_id=pa.id,
                    expires_at=w.until,
                    purpose="VERIFY",
                    status="ACCEPTED",
                ),
                sb.SandboxOwnershipReview(
                    laboratory_id=w.lab,
                    record_origin_id=origin.id,
                    candidate_branch_id=w.a,
                ),
                sb.SandboxOwnershipTransfer(
                    laboratory_id=w.lab,
                    from_tenure_id=tenure.id,
                    incoming_user_id=path,
                    evidence_ref="transfer",
                ),
                sb.SandboxSignedReport(
                    laboratory_id=w.lab,
                    branch_id=w.a,
                    case_id=uuid4(),
                    signer_user_id=path,
                    signing_key_id=k.id,
                    content_hash="fixture",
                    signature_hex="fixture",
                ),
            ]
        )
        await s.commit()
    for who, user in w.users.items():
        client.cookies.clear()
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": "Test-only long password"},
        )
        assert response.status_code == 200, response.text
        w.tokens[who] = response.cookies["access_token"]
        w.cookies[who] = {
            key: response.cookies[key] for key in ("access_token", "csrf_token")
        }
        w.sid[who] = UUID(decode_access_token(w.tokens[who])["session_id"])
    client.cookies.clear()
    w.db.execute(
        """INSERT INTO branch_sandbox.authorization_evidence
        (id,laboratory_id,user_id,kind,reference_id,session_id,expires_at) VALUES(%s,%s,%s,'WORKSTATION',%s,%s,%s)""",
        (uuid4(), w.lab, path, w.a, w.sid["path"], w.until),
    )
    app = create_branch_sandbox_app(AsyncSessionLocal)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://sandbox.test"
    ) as http:
        w.http = http

        def url(path, site=None, lab=None):
            base = f"/sandbox/laboratories/{lab or w.lab}"
            return base + (f"/branches/{site}" if site else "") + path

        w.url = url

        def headers(who):
            return {"authorization": "Bearer " + w.tokens[who]}

        w.headers = headers
        for who in w.users:
            response = await http.post(
                url("/session/confirm"),
                headers=headers(who),
                json={"password": "Test-only long password"},
            )
            assert response.status_code == 200, response.text
        try:
            yield w
        finally:
            w.db.close()


def void_body():
    return {
        "expected_revision": 1,
        "request_uuid": str(uuid4()),
        "reason": "Duplicate sandbox bill",
    }


@pytest.mark.asyncio
async def test_authentication_csrf_and_resolution(scope):
    w = scope
    path = w.url("/worklist", w.a)
    assert (await w.http.get(path)).status_code == 401
    assert (
        await w.http.get(path, headers={"x-sandbox-user-id": str(w.users["admin"].id)})
    ).status_code == 401
    assert (
        await w.http.get(
            path, headers={**w.headers("tech"), "x-sandbox-platform-reviewer": "true"}
        )
    ).status_code == 403
    ok = await w.http.get(w.url("/access/WORKLIST", w.a), headers=w.headers("tech"))
    assert ok.json() == {"actor": str(w.users["tech"].id)}
    assert (await w.http.post(w.url("/session/confirm",lab=w.foreign),headers=w.headers("tech"),
                              json={"password":"Test-only long password"})).status_code==403
    cookie = w.cookies["tech"]
    w.http.cookies.update(cookie)
    assert (await w.http.get(path)).status_code == 200
    for csrf in ({}, {"x-csrf-token": "wrong"}, {"x-csrf-token": cookie["csrf_token"]}):
        r = await w.http.post(
            w.url("/session/confirm"),
            headers=csrf,
            json={"password": "Test-only long password"},
        )
        assert r.status_code == (
            200 if csrf.get("x-csrf-token") == cookie["csrf_token"] else 403
        )
    w.http.cookies.clear()
    w.db.execute(
        "UPDATE user_sessions SET expires_at=now()-interval '1 second' WHERE id=%s",
        (w.sid["tech"],),
    )
    assert (await w.http.get(path, headers=w.headers("tech"))).status_code == 401
    w.db.execute(
        "UPDATE user_sessions SET is_revoked=true WHERE id=%s", (w.sid["admin"],)
    )
    assert (await w.http.get(path, headers=w.headers("admin"))).status_code == 401


@pytest.mark.asyncio
async def test_scope_stepup_and_replay(scope):
    w = scope
    for site, lab in [(w.b, w.lab), (uuid4(), w.lab), (w.a, w.foreign)]:
        assert (
            await w.http.get(w.url("/worklist", site, lab), headers=w.headers("tech"))
        ).status_code == 403
    path = w.url(f"/invoices/{w.invoice}/void", w.a)
    w.db.execute(
        "UPDATE branch_sandbox.session_confirmations SET confirmed_at=now()-interval '6 minutes' WHERE session_id=%s",
        (w.sid["admin"],),
    )
    payload = void_body()
    assert (
        await w.http.post(path, json=payload, headers=w.headers("admin"))
    ).status_code == 403
    assert (
        await w.http.post(
            path,
            json=payload,
            headers={**w.headers("admin"), "x-sandbox-step-up-at": w.until.isoformat()},
        )
    ).status_code == 403
    await w.http.post(
        w.url("/session/confirm"),
        headers=w.headers("admin"),
        json={"password": "Test-only long password"},
    )
    a, b = await asyncio.gather(
        *(w.http.post(path, json=payload, headers=w.headers("admin")) for _ in range(2))
    )
    assert a.status_code == b.status_code == 200, (a.text, b.text)
    assert a.json() == b.json()
    assert (
        w.db.execute(
            "SELECT count(*) FROM branch_sandbox.branch_audit_events WHERE laboratory_id=%s AND event_type='INVOICE_VOIDED'",
            (w.lab,),
        ).fetchone()[0]
        == 1
    )
    assert (
        await w.http.post(
            w.url(f"/invoices/{w.invoice}/void", w.b),
            json=payload,
            headers=w.headers("admin"),
        )
    ).status_code == 403
    w.db.execute(
        "UPDATE branch_sandbox.branch_memberships SET status='REVOKED' WHERE id=%s",
        (w.members["admin"],),
    )
    assert (
        await w.http.post(path, json=payload, headers=w.headers("admin"))
    ).status_code == 403


@pytest.mark.asyncio
async def test_concurrent_revocation_and_audit_rollback(scope):
    w = scope
    revoke = w.url(f"/staff-assignments/{w.members['admin']}/revoke", w.a)
    body = {
        "reason": "Removed after shift",
        "expected_revision": 1,
        "request_uuid": str(uuid4()),
    }
    w.db.execute(
        "REVOKE INSERT ON branch_sandbox.branch_audit_events FROM medconnect_app_user"
    )
    try:
        r = await w.http.post(revoke, json=body, headers=w.headers("owner"))
        assert r.status_code == 503, r.text
        assert (
            w.db.execute(
                "SELECT status FROM branch_sandbox.branch_memberships WHERE id=%s",
                (w.members["admin"],),
            ).fetchone()[0]
            == "ACTIVE"
        )
    finally:
        w.db.execute(
            "GRANT INSERT ON branch_sandbox.branch_audit_events TO medconnect_app_user"
        )
    path = w.url(f"/invoices/{w.invoice}/void", w.a)
    revoked, action = await asyncio.gather(
        w.http.post(revoke, json=body, headers=w.headers("owner")),
        w.http.post(path, json=void_body(), headers=w.headers("admin")),
    )
    assert revoked.status_code == 200, revoked.text
    assert action.status_code in (200, 403)
    assert (
        await w.http.get(w.url("/worklist", w.a), headers=w.headers("admin"))
    ).status_code == 403
    assert (
        w.db.execute(
            "SELECT count(*) FROM branch_sandbox.branch_denial_logs WHERE actor_user_id=%s AND laboratory_id=%s",
            (w.users["admin"].id, w.lab),
        ).fetchone()[0]
        >= 1
    )
    w.db.execute(
        "REVOKE INSERT ON branch_sandbox.branch_denial_logs FROM medconnect_app_user"
    )
    try:
        assert (
            await w.http.get(w.url("/worklist", w.a), headers=w.headers("admin"))
        ).status_code == 503
    finally:
        w.db.execute(
            "GRANT INSERT ON branch_sandbox.branch_denial_logs TO medconnect_app_user"
        )


@pytest.mark.asyncio
async def test_small_cells_repeated_queries_and_filters(scope):
    w = scope
    for site, patients in [(w.a, [uuid4()] * 7), (w.b, [uuid4() for _ in range(5)])]:
        for patient in patients:
            w.db.execute(
                """INSERT INTO branch_sandbox.branch_invoices
                (id,laboratory_id,branch_id,total_amount,paid_amount,status,revision,patient_ref) VALUES(%s,%s,%s,100,0,'UNPAID',1,%s)""",
                (uuid4(), w.lab, site, patient),
            )
    w.db.execute("CALL branch_sandbox.publish_counts(%s)", (w.lab,))
    path = w.url("/operations/summary")
    r = await w.http.get(path, headers=w.headers("owner"))
    expected = {str(w.a): "<5 (suppressed)", str(w.b): 5}
    assert r.json()["branch_invoice_counts"] == expected
    for filters in (
        {"from": "2026-01-01"},
        {"branch_id": str(w.a)},
        {"include_total": "true"},
    ):
        assert (
            await w.http.get(path, params=filters, headers=w.headers("owner"))
        ).status_code == 422
    w.db.execute(
        "UPDATE branch_sandbox.branch_invoices SET patient_ref=gen_random_uuid() WHERE laboratory_id=%s",
        (w.lab,),
    )
    assert (await w.http.get(path, headers=w.headers("owner"))).json() == r.json()
    with pytest.raises(psycopg.errors.UniqueViolation):
        w.db.execute("CALL branch_sandbox.publish_counts(%s)", (w.lab,))


@pytest.mark.asyncio
async def test_fastapi_nest_live_decisions(scope):
    w = scope

    async def compare(cases):
        inputs = []
        expected = []
        for who, site, lab, op, resource, status in cases:
            headers = w.headers(who)
            fast = await w.http.get(
                w.url(
                    "/access/" + op + ("/" + str(resource) if resource else ""),
                    site,
                    lab,
                ),
                headers=headers,
            )
            assert fast.status_code == status, (who, op, fast.text)
            inputs.append(
                {
                    "headers": headers,
                    "lab": str(lab),
                    "branch": str(site),
                    "operation": op,
                    "resource": str(resource) if resource else None,
                }
            )
            expected.append(
                {
                    "status": status,
                    **({"actor": str(w.users[who].id)} if status == 200 else {}),
                }
            )
        nest = Path(__file__).resolve().parents[2] / "backend-nest"
        import subprocess

        proc = await asyncio.to_thread(
            subprocess.run,
            ["node", "test/branch_auth004.mjs"],
            cwd=nest,
            input=json.dumps(inputs),
            capture_output=True,
            text=True,
            check=True,
        )
        assert json.loads(proc.stdout.splitlines()[-1]) == expected

    await compare(
        [
            ("admin", w.a, w.lab, "VOID", None, 200),
            ("tech", w.a, w.lab, "VOID", None, 403),
            ("admin", w.b, w.lab, "VOID", None, 403),
            ("admin", w.a, w.foreign, "WORKLIST", None, 403),
            ("owner", w.a, w.lab, "OWNER", None, 200),
            ("admin", w.a, w.lab, "ROSTER_ROUTINE", None, 200),
            ("path", w.a, w.lab, "SIGN", w.case, 200),
            ("path", w.a, w.lab, "SIGN", uuid4(), 403),
        ]
    )
    w.db.execute(
        "UPDATE branch_sandbox.branch_admin_mandates SET revoked_at=now() WHERE laboratory_id=%s",
        (w.lab,),
    )
    w.db.execute(
        "UPDATE branch_sandbox.pathologist_assignments SET ends_at=now() WHERE laboratory_id=%s",
        (w.lab,),
    )
    w.db.execute(
        "UPDATE branch_sandbox.branch_memberships SET revoked_at=now() WHERE id=%s",
        (w.members["tech"],),
    )
    w.db.execute(
        "UPDATE laboratory_memberships SET is_active=false WHERE user_id=%s",
        (w.users["reception"].id,),
    )
    await compare(
        [
            ("tech", w.a, w.lab, "WORKLIST", None, 403),
            ("reception", w.b, w.lab, "PAY", None, 403),
            ("admin", w.a, w.lab, "ROSTER_ROUTINE", None, 403),
            ("admin", w.a, w.lab, "VOID", None, 200),
            ("path", w.a, w.lab, "SIGN", w.case, 403),
        ]
    )


@pytest.mark.asyncio
async def test_catalog_and_direct_role_boundaries_for_every_table(scope):
    w = scope
    actor = w.users["admin"].id
    w.db.execute("CALL branch_sandbox.publish_counts(%s)", (w.lab,))
    w.db.execute(
        """INSERT INTO branch_sandbox.branch_audit_events(id,event_type,actor_user_id,laboratory_id,target_ref,reason,details,created_at)
        VALUES(%s,'TEST',%s,%s,'fixture','Test fixture','{}',now())""",
        (uuid4(), actor, w.lab),
    )
    w.db.execute(
        """INSERT INTO branch_sandbox.branch_denial_logs(id,actor_user_id,laboratory_id,operation,reason_code,created_at)
        VALUES(%s,%s,%s,'TEST','DENIED',now())""",
        (uuid4(), actor, w.lab),
    )
    w.db.execute(
        """INSERT INTO branch_sandbox.idempotency_records(id,actor_id,laboratory_id,operation,request_uuid,body_hash,status_code,response_body)
        VALUES(%s,%s,%s,'TEST',%s,'fixture',200,'{}')""",
        (uuid4(), actor, w.lab, uuid4()),
    )
    with psycopg.connect(w.writer, autocommit=True) as db:
        role = db.execute(
            "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
        ).fetchone()
        assert role == ("medconnect_app_user", False, False)
        catalog = db.execute("""SELECT relname,relrowsecurity,relforcerowsecurity,pg_get_userbyid(relowner)
            FROM pg_class WHERE relnamespace='branch_sandbox'::regnamespace AND relkind='r' ORDER BY relname""").fetchall()
        assert [name for name, *_ in catalog] == sb.RLS_TABLES
        assert all(
            enabled and forced and owner != role[0]
            for _, enabled, forced, owner in catalog
        )
        pid = db.execute("SELECT pg_backend_pid()").fetchone()
        for name in sb.RLS_TABLES:
            table = sql.Identifier("branch_sandbox", name)
            row = w.db.execute(
                sql.SQL(
                    "SELECT to_jsonb(t) FROM {} t WHERE laboratory_id=%s LIMIT 1"
                ).format(table),
                (w.lab,),
            ).fetchone()
            assert row, name
            session = row[0].get("session_id", str(w.sid["admin"]))
            user = row[0].get("actor_id", str(actor))
            for tenant, visible in ((w.lab, True), (w.foreign, False), (None, False)):
                with db.transaction():
                    if tenant:
                        db.execute(
                            """SELECT set_config('app.current_tenant_id',%s,true),set_config('app.actor_id',%s,true),
                            set_config('app.session_id',%s,true)""",
                            (str(tenant), user, session),
                        )
                    result = db.execute(
                        sql.SQL(
                            "SELECT count(*) FROM {} WHERE laboratory_id=%s"
                        ).format(table),
                        (w.lab,),
                    ).fetchone()
                    assert bool(result[0]) == visible, (name, tenant)
                    if not visible:
                        with (
                            pytest.raises(psycopg.errors.InsufficientPrivilege),
                            db.transaction(),
                        ):
                            db.execute(
                                sql.SQL(
                                    "INSERT INTO {} SELECT * FROM jsonb_populate_record(NULL::{},%s)"
                                ).format(table, table),
                                (Jsonb(row[0]),),
                            )
            assert db.execute("SELECT pg_backend_pid()").fetchone() == pid
        for name in (
            "branch_audit_events",
            "branch_denial_logs",
            "idempotency_records",
            "published_summaries",
        ):
            for priv in ("UPDATE", "DELETE", "TRUNCATE"):
                assert not db.execute(
                    "SELECT has_table_privilege(current_user,%s,%s)",
                    ("branch_sandbox." + name, priv),
                ).fetchone()[0]


@pytest.mark.asyncio
async def test_case_bound_signing_and_workstation(scope):
    w = scope
    digest = "ab" * 32
    message = f"aarogen-sandbox-report:v1:{w.lab}:{w.a}:{w.case}:{digest}".encode()
    body = {
        "content_hash": digest,
        "case_id": str(w.case),
        "signature_hex": w.key.sign(message).hex(),
        "workstation_attested": True,
    }
    path = w.url("/cases/sign", w.a)
    for change in ({"case_id": str(uuid4())}, {"content_hash": "cd" * 32}):
        assert (
            await w.http.post(path, json={**body, **change}, headers=w.headers("path"))
        ).status_code == 403
    result = await w.http.post(path, json=body, headers=w.headers("path"))
    assert result.status_code == 201, result.text
    w.db.execute(
        "UPDATE branch_sandbox.authorization_evidence SET expires_at=now() WHERE user_id=%s",
        (w.users["path"].id,),
    )
    assert (
        await w.http.post(path, json=body, headers=w.headers("path"))
    ).status_code == 403

    w.db.execute(
        "UPDATE branch_sandbox.authorization_evidence SET expires_at=%s WHERE user_id=%s",
        (w.until, w.users["path"].id),
    )
    w.db.execute(
        "UPDATE branch_sandbox.pathologist_assignments SET revoked_at=now() WHERE laboratory_id=%s",
        (w.lab,),
    )
    w.db.execute(
        """INSERT INTO branch_sandbox.pathologist_assignments
        (id,laboratory_id,branch_id,user_id,credential_verifier_id,credential_valid_until,is_temporary,starts_at,ends_at,workstation_attested)
        VALUES (%s,%s,%s,%s,%s,%s,true,now(),%s,true)""",
        (
            uuid4(),
            w.lab,
            w.a,
            w.users["path"].id,
            w.users["owner"].id,
            w.until,
            w.until,
        ),
    )
    assert (
        await w.http.get(w.url("/access/WORKLIST", w.a), headers=w.headers("path"))
    ).status_code == 200
    assert (
        await w.http.post(path, json=body, headers=w.headers("path"))
    ).status_code == 403

    w.db.execute(
        """INSERT INTO branch_sandbox.branch_admin_mandates
        (id,laboratory_id,branch_membership_id,owner_tenure_id,capability,starts_at)
        SELECT gen_random_uuid(),laboratory_id,branch_membership_id,owner_tenure_id,'WORK_DISPATCH',now()
        FROM branch_sandbox.branch_admin_mandates WHERE laboratory_id=%s AND capability='ROSTER_ROUTINE'""",
        (w.lab,),
    )
    origin = w.db.execute(
        "SELECT id FROM branch_sandbox.branch_record_origins WHERE laboratory_id=%s AND record_id=%s",
        (w.lab, w.case),
    ).fetchone()[0]
    handoffs = w.url("/work-handoffs", w.a)
    nominated = await w.http.post(
        handoffs,
        headers=w.headers("admin"),
        json={
            "record_origin_id": str(origin),
            "receiving_branch_id": str(w.a),
            "assigned_user_id": str(w.users["path"].id),
            "purpose": "VERIFY",
            "expires_at": w.until.isoformat(),
        },
    )
    assert nominated.status_code == 201, nominated.text
    accepted = await w.http.post(
        handoffs + "/" + nominated.json()["handoff_id"] + "/acknowledge",
        headers=w.headers("admin"),
    )
    assert accepted.status_code == 200, accepted.text
    assert (
        await w.http.get(
            w.url("/access/SIGN/" + str(w.case), w.a), headers=w.headers("path")
        )
    ).status_code == 200


def test_production_router_and_metadata_exclude_sandbox():
    from app.main import app
    from app.models.base import Base

    paths = app.openapi()["paths"]
    assert "/api/v1/auth/me" in paths
    assert not any(
        "/sandbox" in path or ("/branches/" in path and not path.startswith("/api/v1/admin/branches/"))
        for path in paths
    )
    assert all(
        table.schema != "branch_sandbox" for table in Base.metadata.tables.values()
    )
    assert all(
        table.schema == "branch_sandbox"
        for table in sb.SandboxBase.metadata.tables.values()
    )


@pytest.mark.asyncio
async def test_local_unpaid_invoice_only_with_authenticated_admin(scope):
    w = scope
    pay = w.url(f"/invoices/{w.invoice}/void", w.a)
    body = void_body()
    assert (
        await w.http.post(
            pay, json={**body, "reason": "   "}, headers=w.headers("admin")
        )
    ).status_code == 422
    assert (
        await w.http.post(pay, json=body, headers=w.headers("owner"))
    ).status_code == 403
    assert (
        await w.http.get(w.url("/access/OWNER", uuid4()), headers=w.headers("owner"))
    ).status_code == 403
    for status, amount in (("PARTIALLY_PAID", 1), ("PAID", 100)):
        w.db.execute(
            "UPDATE branch_sandbox.branch_invoices SET status=%s,paid_amount=%s WHERE id=%s",
            (status, amount, w.invoice),
        )
        assert (
            await w.http.post(pay, json=body, headers=w.headers("admin"))
        ).status_code == 409
    assert (
        await w.http.post(
            w.url(f"/invoices/{w.invoice}/refund", w.a),
            json={"amount": 1, "reason": "Test adjustment"},
            headers=w.headers("admin"),
        )
    ).status_code == 403
    assert (
        w.db.execute(
            "SELECT count(*) FROM branch_sandbox.branch_audit_events WHERE laboratory_id=%s AND event_type='INVOICE_VOIDED'",
            (w.lab,),
        ).fetchone()[0]
        == 0
    )
