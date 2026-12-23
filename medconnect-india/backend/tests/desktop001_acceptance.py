"""TEST ONLY. Run with the disposable LAB-002 parity runner on Windows."""

import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4
from urllib.request import urlopen

import psycopg
import psutil
import pytest

from app.core.config import settings
from lab002_acceptance import PASS, seeded_world, world

ROOT = Path(__file__).resolve().parents[2]


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def launch(w, folder, clock, *, shared_port=None, stage=None, on_ingest=None, test_root=None):
    assert settings.ENVIRONMENT == "testing" and sys.platform == "win32"
    api_port = shared_port or port()
    origin = f"http://127.0.0.1:{api_port}"
    context = None
    if test_root:
        import ssl
        assert shared_port == 18443
        context=ssl.create_default_context(cafile=str(test_root))
        origin="https://127.0.0.1:18443"
    exe = Path(os.environ["AAROGEN_DESKTOP_TEST_EXE"]).resolve(strict=True)
    assert exe.name in ("aarogen-desktop.exe", "AAROGEN-DESKTOP-001.exe")
    server = None if shared_port else subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import asyncio,uvicorn; from app.booking.app import create_app; "
            f"s=uvicorn.Server(uvicorn.Config(create_app(),host='127.0.0.1',port={api_port},access_log=False,log_level='warning')); "
            "asyncio.run(s.serve(),loop_factory=asyncio.SelectorEventLoop)",
        ]
    )
    desktop = harness = None
    try:
        for _ in range(120):
            assert shared_port or server.poll() is None
            try:
                if test_root:
                    with urlopen(origin+"/api/v1/ready",context=context,timeout=4) as response:
                        assert json.load(response)["status"]=="ready"
                        break
                with urlopen(origin + "/openapi.json", timeout=2) as response:
                    assert (
                        "laboratory booking sandbox"
                        in json.load(response)["info"]["title"]
                    )
                    break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError("TEST ONLY service did not start")
        # Restrict the automation channel to this one synthetic WebView process.
        # No desktop debugging endpoint is configured by the application itself.
        control = port()
        clean = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "SYSTEMROOT",
                "SYSTEMDRIVE",
                "COMSPEC",
                "WINDIR",
                "TEMP",
                "TMP",
                "USERPROFILE",
                "LOCALAPPDATA",
                "APPDATA",
                "PROGRAMFILES",
                "PROGRAMFILES(X86)",
                "PROGRAMDATA",
                "PROCESSOR_ARCHITECTURE",
                "NUMBER_OF_PROCESSORS",
                "HOMEPATH",
                "HOMEDRIVE",
                "USERNAME",
            }
        }
        start = time.monotonic()
        desktop = subprocess.Popen(
            [str(exe)],
            cwd=folder,
            env={
                **clean,
                **({"AAROGEN_DESKTOP_MODE":"TEST_ONLY_HTTPS",
                    "AAROGEN_TEST_ROOT_PEM":test_root.read_text(encoding="ascii")} if test_root
                    else {"AAROGEN_TEST_PORT":str(api_port)}),
                "WEBVIEW2_USER_DATA_FOLDER": str(folder / "WebView2"),
                "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": f"--remote-debugging-address=127.0.0.1 --remote-debugging-port={control}",
            },
        )
        endpoint = f"http://127.0.0.1:{control}"
        for _ in range(180):
            assert desktop.poll() is None, "Native process stopped"
            try:
                with urlopen(endpoint + "/json/list", timeout=1) as pages:
                    if any(
                        p["url"].startswith("http://tauri.localhost/")
                        for p in json.load(pages)
                    ):
                        break
            except OSError:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("Local WebView2 diagnostic attachment unavailable")
        print(
            "TEST ONLY local WebView started ms",
            int(1000 * (time.monotonic() - start)),
            flush=True,
        )
        proc = psutil.Process(desktop.pid)
        children = {p.pid for p in proc.children(recursive=True)}
        assert any(
            c.pid in children
            and c.laddr.ip == "127.0.0.1"
            and c.laddr.port == control
            and c.status == "LISTEN"
            for c in psutil.net_connections(kind="tcp4")
        )
        harness = subprocess.Popen(
            ["node", "e2e/desktop002.mjs" if stage else "e2e/desktop001.mjs"],
            cwd=ROOT / "frontend",
            env=clean,
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )

        def write(value):
            harness.stdin.write(json.dumps(value) + "\n")
            harness.stdin.flush()

        write(
            dict(
                endpoint=endpoint, stage=stage, refs=getattr(w, "native_refs", {}),
                checkIdle=stage is None and os.environ.get("NATIVE_DESKTOP_IDLE") == "1",
                password=PASS,
                lab=str(w.lab.id),
                site=str(w.sites[0].id),
                otherSite=str(w.sites[1].id),
                otherLab=str(uuid4()),
                pid=w.patients[0].permanent_patient_id,
                users={
                    i: dict(email=w.users[i].email, codes=w.factors[i])
                    for i in w.factors
                },
            )
        )
        for line in harness.stdout:
            command = line.strip()
            if command == "ingest" and on_ingest:
                on_ingest(w, origin, test_root)
                write(True)
            elif command == "factor":
                # Avoid reusing the step consumed by enrollment.
                time.sleep(30.5 - time.time() % 30)
                write(clock())
            elif command == "ready":
                print(
                    "TEST ONLY login UI upper bound ms",
                    int(1000 * (time.monotonic() - start)),
                    flush=True,
                )
            elif command == "memory":
                print(
                    "TEST ONLY native RSS bytes",
                    proc.memory_info().rss,
                    "children RSS sum",
                    sum(
                        p.memory_info().rss
                        for p in proc.children(recursive=True)
                        if p.is_running()
                    ),
                    flush=True,
                )
            elif command == "idleState" and stage is None and os.environ.get("NATIVE_DESKTOP_IDLE") == "1":
                with psycopg.connect(w.admin) as db:
                    revoked, = db.execute(
                        "SELECT is_revoked FROM user_sessions WHERE user_id=%s ORDER BY created_at DESC LIMIT 1",
                        (w.users[3].id,),
                    ).fetchone()
                write(revoked)
            elif command in {"suspend", "revoke", "logout"}:
                with psycopg.connect(w.admin) as db:
                    if command == "suspend":
                        db.execute(
                            "UPDATE users SET is_active=false WHERE id=%s",
                            (w.users[5].id,),
                        )
                    elif command == "revoke":
                        db.execute(
                            "UPDATE user_sessions SET is_revoked=true WHERE user_id=%s",
                            (w.users[3].id,),
                        )
                    else:
                        # Verify the latest interactive session, excluding fixture sessions.
                        assert db.execute(
                            "SELECT is_revoked FROM user_sessions WHERE user_id=%s ORDER BY created_at DESC LIMIT 1",
                            (w.users[3].id,),
                        ).fetchone() == (True,)
                write(True)
            elif command == "offline":
                server.terminate()
                server.wait(timeout=15)
                write(True)
            else:
                assert command.startswith("TEST ONLY ")
                print(command, flush=True)
        assert harness.wait(timeout=10) == 0
    finally:
        # WebView2 owns the profile lockfile in a child process. Request a
        # normal close of this test's window before the temporary tree exits.
        views = []
        if desktop and desktop.poll() is None:
            import ctypes
            from ctypes import wintypes

            # The host can exit between poll() and child enumeration.
            try:
                views = psutil.Process(desktop.pid).children(recursive=True)
            except psutil.NoSuchProcess:
                views = []
            # WebView2 appends EBWebView and may launch utility processes
            # that omit the profile flag. Capture the owned tree before close.
            profile = (folder / "WebView2").resolve(strict=True)
            owned = set()
            for view in views:
                try:
                    if view.name().lower() != "msedgewebview2.exe":
                        continue
                    for arg in view.cmdline():
                        if arg.startswith(("--user-data-dir=", "--database=")):
                            where = Path(arg.split("=", 1)[1].strip('"')).resolve()
                            if where.is_relative_to(profile):
                                owned.add(view)
                                owned.update(view.children(recursive=True))
                                break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            ui = ctypes.windll.user32
            ui.GetWindowThreadProcessId.argtypes = [
                wintypes.HWND,
                ctypes.POINTER(wintypes.DWORD),
            ]
            ui.PostMessageW.argtypes = [
                wintypes.HWND,
                wintypes.UINT,
                wintypes.WPARAM,
                wintypes.LPARAM,
            ]

            @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            def close_window(hwnd, _):
                owner = wintypes.DWORD()
                ui.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                if owner.value == desktop.pid:
                    ui.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
                return True

            ui.EnumWindows(close_window, 0)
            try:
                desktop.wait(timeout=15)
            except subprocess.TimeoutExpired:
                desktop.terminate()
                desktop.wait(timeout=15)
        for child in (harness, desktop, server):
            if child and child.poll() is None:
                child.terminate()
                child.wait(timeout=15)
        if views:
            _, pending = psutil.wait_procs(views, timeout=20)
            # WebView2 sometimes retains a renderer after the host exits.
            # Only clean up children captured from this host and explicitly
            # scoped to this temporary profile, never another WebView.
            for view in pending:
                try:
                    if view in owned and view.is_running() and view.name().lower()=="msedgewebview2.exe":
                        view.terminate()
                except psutil.NoSuchProcess:
                    continue
            if pending:
                _, pending = psutil.wait_procs(pending, timeout=15)
            residual=[view.name() for view in pending if view.is_running()]
            assert not residual, "WebView2 profile still in use: "+str(residual)


def provision(w):
    assert settings.ENVIRONMENT == "testing"
    with psycopg.connect(w.admin) as db:
        db.execute(
            """INSERT INTO branch_sandbox.pathologist_assignments
            (id,laboratory_id,branch_id,user_id,credential_verifier_id,credential_valid_until,
             is_temporary,starts_at,ends_at,workstation_attested)
            VALUES(gen_random_uuid(),%s,%s,%s,%s,now()+interval '3 hours',true,now(),now()+interval '2 hours',false)""",
            (w.lab.id, w.sites[0].id, w.users[7].id, w.users[2].id),
        )


@pytest.mark.asyncio
async def test_contracts(world):
    """TEST ONLY. Canary for current role permissions and response shapes."""
    w = world
    provision(w)
    root = f"/api/v1/lab-booking/labs/{w.lab.id}"
    for i, suffix in [
        (2, "operations"),
        (3, "queue"),
        (4, "visits"),
        (5, "bench"),
        (7, "assigned-cases"),
    ]:
        reply = await w.api.get(root + "/workspaces", headers=w.h[i])
        assert reply.status_code == 200
        branches = reply.json()
        assert any(b["site"] == str(w.sites[0].id) and b["assigned"] for b in branches)
        if i == 2:
            assert any(b["owner"] and b["branch_admin"] for b in branches)
        else:
            assert all(b["site"] != str(w.sites[1].id) for b in branches)
        assert (
            await w.api.get(w.url + "/" + suffix, headers=w.h[i])
        ).status_code == 200
    # Real login with a separate native session. Browser cookies must not be required.
    w.api.cookies.clear()
    login = await w.api.post(
        "/api/v1/auth/login", json=dict(email=w.users[3].email, password=PASS)
    )
    assert login.status_code == 200
    auth = login.json()
    assert auth["expires_in_seconds"] > 0 and len(auth["refresh_token"]) > 15
    bearer = {"Authorization": "Bearer " + auth["access_token"]}
    w.api.cookies.clear()
    assert (await w.api.get(root + "/workspaces", headers=bearer)).status_code == 403
    assert (
        await w.api.post(
            "/api/v1/auth/mfa/verify", json={"code": w.factors[3][2]}, headers=bearer
        )
    ).status_code == 200
    assert (await w.api.get(root + "/workspaces", headers=bearer)).status_code == 200
    assert (
        await w.api.get(f"{root}/branches/{w.sites[1].id}/queue", headers=bearer)
    ).status_code == 403
    refreshed = await w.api.post(
        "/api/v1/auth/refresh", json={"refresh_token": auth["refresh_token"]}
    )
    assert (
        refreshed.status_code == 200
        and refreshed.json()["refresh_token"] != auth["refresh_token"]
    )
    w.api.cookies.clear()
    bearer = {"Authorization": "Bearer " + refreshed.json()["access_token"]}
    assert (await w.api.post("/api/v1/auth/logout", headers=bearer)).status_code in (
        200,
        204,
    )
    assert (await w.api.get(root + "/workspaces", headers=bearer)).status_code in (
        401,
        403,
    )


@pytest.mark.asyncio
async def test_desktop(tmp_path):
    clock = []
    async with seeded_world(desktop_clock=clock) as w:
        provision(w)
        created = await w.api.post(w.url + "/bookings", headers=w.h[0], json=w.payload)
        assert created.status_code == 200
        await asyncio.to_thread(launch, w, tmp_path, clock[0])


@pytest.mark.asyncio
async def test_native_financial_controls(tmp_path):
    """Real Chromium checkout and independent WebView2 decisions in a fresh lab."""
    if os.environ.get("NATIVE_ACCEPTANCE_001") != "1" or os.environ.get("BIFIX_HTTPS") != "1":
        pytest.skip("Requires the dedicated disposable HTTPS native finance profile")
    from contextlib import ExitStack
    from integration_stage import start, clean_env, launch as start_service, ORIGIN

    async with seeded_world() as w:
        created = await w.api.post(w.url + "/bookings", headers=w.h[0], json=w.payload)
        assert created.status_code == 200
        booking = w.url + "/bookings/" + created.json()["id"]
        check = await w.api.post(booking + "/check-in", headers=w.h[3],
                                 json={"health_id": w.patients[0].permanent_patient_id})
        assert check.status_code == 200
        issue = await w.api.post(booking + "/invoice", headers=w.h[3])
        assert issue.status_code == 200
        invoice = issue.json()["id"]
        with ExitStack() as stack:
            web_port = port()
            origin = f"http://127.0.0.1:{web_port}"
            root, _ = start(stack, tmp_path / "tls", port(), web_port)
            start_service(stack, tmp_path, "vite", ["node", "node_modules/vite/bin/vite.js",
                "--mode", "lab002", "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"],
                clean_env() | dict(NODE_EXTRA_CA_CERTS=str(root), VITE_API_INTERNAL_URL=ORIGIN),
                ROOT / "frontend-vite", origin + "/login")
            subprocess.run(["node", "e2e/native-finance.mjs"], check=True, timeout=210,
                           cwd=ROOT/"frontend", env=clean_env(), input=json.dumps(dict(
                               origin=origin, email=w.users[0].email, password=PASS)).encode())
            with psycopg.connect(w.admin) as db:
                [(number, tx)] = db.execute("""SELECT o.order_number,po.provider_tx_ref
                    FROM finance_payment_orders po JOIN lab_invoices i ON i.id=po.invoice_id
                    JOIN test_orders o ON o.id=i.order_id WHERE i.id=%s AND po.status='CAPTURED'""",
                    (invoice,)).fetchall()
                assert db.execute("SELECT count(*) FROM lab_payments WHERE invoice_id=%s", (invoice,)).fetchone()==(1,)
            w.native_refs = dict(number=number, tx=tx)
            launch(w, tmp_path, None, shared_port=18443, stage="settle", test_root=root)
            with psycopg.connect(w.admin) as db:
                assert db.execute("""SELECT requested_by,reviewed_by,approved_by,status,amount_minor
                    FROM finance_refund_requests WHERE invoice_id=%s""", (invoice,)).fetchall() == [
                        (w.users[3].id,w.users[2].id,w.users[8].id,"COMPLETED",1000)]
                assert db.execute("""SELECT b.status,i.match_status,i.resolved_by
                    FROM finance_settlement_items i JOIN finance_settlement_batches b ON b.id=i.batch_id
                    WHERE i.branch_id=%s AND i.provider_tx_ref=%s""", (w.sites[0].id,tx)).fetchall() == [
                        ("RECONCILED","RESOLVED",w.users[8].id)]
                journal = db.execute("""SELECT sum(debit_minor),sum(credit_minor) FROM finance_ledger_entries
                    WHERE tenant_id=%s GROUP BY journal_id""",(w.lab.id,)).fetchall()
                assert len(journal)>=2 and all(a == b and a>0 for a,b in journal)
            print("TEST ONLY three distinct refund actors, resolved settlement and balanced journals confirmed")
