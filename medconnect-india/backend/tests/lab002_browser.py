"""Launch only disposable loopback services for the Playwright acceptance scenario."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import time
import threading
from datetime import datetime, timezone
from uuid import uuid4
import psycopg
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_browser(world, folder, password, outside_technician):
    api_port, web_port = free_port(), free_port()
    origin = f"http://127.0.0.1:{api_port}"
    web = f"http://127.0.0.1:{web_port}"
    # This independent fixture issuer attests one new loopback login. Browser processes
    # receive neither a database connection nor a capability to issue attestations.
    since=datetime.now(timezone.utc)
    lot=uuid4()
    with psycopg.connect(world.admin) as db:
        lab,site,owner,path=world.lab.id,world.sites[0].id,world.users[2].id,world.users[7].id
        db.execute("""INSERT INTO branch_sandbox.pathologist_assignments(id,laboratory_id,branch_id,user_id,
            credential_verifier_id,credential_valid_until,is_temporary,starts_at,ends_at,workstation_attested)
            VALUES(gen_random_uuid(),%s,%s,%s,%s,now()+interval '3 hours',true,now(),now()+interval '2 hours',true)""",
            (lab,site,path,owner))
        db.execute("""INSERT INTO branch_sandbox.branch_admin_mandates(id,laboratory_id,branch_membership_id,owner_tenure_id,capability,starts_at)
            SELECT gen_random_uuid(),b.laboratory_id,b.id,t.id,'WORK_DISPATCH',now() FROM branch_sandbox.branch_memberships b
            JOIN branch_sandbox.owner_tenures t ON (t.laboratory_id,t.user_id)=(b.laboratory_id,b.user_id)
            WHERE b.user_id=%s AND b.branch_id=%s""",(owner,site))

        for uid,cap in [(owner,"DRAFT"),(path,"APPROVE"),(world.users[5].id,"OPERATE")]:
            db.execute("INSERT INTO booking_sandbox.quality_authority(lab,site,actor,capability,expires) VALUES(%s,%s,%s,%s,now()+interval '2 hours')",(lab,site,uid,cap))
        db.execute("""INSERT INTO qc_lots(id,tenant_id,analyzer_serial,parameter_code,control_level,lot_number,
            target_mean,target_sd,unit,is_active,created_at) VALUES(%s,%s,'TEST-ONLY-ANALYZER','CBC','NORMAL','TEST ONLY',10,1,'TEST',true,now())""",(lot,lab))
    stop_attestation=threading.Event()
    def attest():
        while not stop_attestation.wait(0.5):
            with psycopg.connect(world.admin) as db:
                row=db.execute("""INSERT INTO branch_sandbox.authorization_evidence(id,laboratory_id,user_id,reference_id,session_id,kind,expires_at)
                   SELECT gen_random_uuid(),%s,%s,%s,id,'WORKSTATION',now()+interval '1 hour' FROM user_sessions
                   WHERE user_id=%s AND created_at>=%s AND NOT is_revoked ORDER BY created_at LIMIT 1 RETURNING id""",
                   (lab,path,site,path,since)).fetchone()
                if row: return

    client_env={k:v for k,v in os.environ.items() if k.upper() in {"PATH","PATHEXT","SYSTEMROOT","WINDIR","USERPROFILE",
        "HOMEDRIVE","HOMEPATH","APPDATA","LOCALAPPDATA","TEMP","TMP","COMSPEC","PLAYWRIGHT_BROWSERS_PATH"}}
    env = client_env | dict(
        LAB002_LAB=str(lab),LAB002_LOT=str(lot),LAB002_OWNER=world.users[2].email,
        LAB002_TECH=world.users[5].email,LAB002_TECH_ID=str(world.users[5].id),
        LAB002_PATH=world.users[7].email,LAB002_PATH_ID=str(path),LAB002_OTHER=world.users[1].email,
        VITE_API_INTERNAL_URL=origin,
        LAB002_WEB=web,
        LAB002_PASSWORD=password,
        LAB002_PATIENT=world.users[0].email,
        LAB002_RECEPTION=world.users[3].email,
        LAB002_DOCTOR=world.users[6].email,
        LAB002_DOCTOR_ID=str(world.users[6].id),
        LAB002_PATIENT_UUID=str(world.patients[0].id),
        LAB002_OUTSIDE_TECH=outside_technician,
        LAB002_OTHER_SITE=str(world.sites[1].id),
        LAB002_CONSENT=str(world.consent),
        LAB002_SITE=str(world.sites[0].id),
        LAB002_TAG=world.tag,
        LAB002_DAY=world.day.isoformat(),
    )
    android = os.environ.get("AAROGEN_ANDROID003_EMULATOR")
    if android:
        if not android.startswith("emulator-") or not android[9:].isdigit():
            raise RuntimeError("ANDROID-003 acceptance requires a local emulator")
        native_fixture = folder / "android003-synthetic.json"
        env["AAROGEN_ANDROID003_FIXTURE"] = str(native_fixture)
    launch = (
        "import asyncio,sys,uvicorn; from app.booking.app import create_app; "
        f"s=uvicorn.Server(uvicorn.Config(create_app(),host='127.0.0.1',port={api_port},access_log=False)); "
        "asyncio.run(s.serve(),loop_factory=asyncio.SelectorEventLoop) if sys.platform=='win32' else asyncio.run(s.serve())"
    )

    def stop(proc):
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    with ExitStack() as stack:
        issuer=threading.Thread(target=attest,daemon=True)
        issuer.start()
        stack.callback(issuer.join,5)
        stack.callback(stop_attestation.set)
        services = [
            (
                [sys.executable, "-c", launch],
                ROOT / "backend",
                origin + "/openapi.json",
            ),
            (
                [
                    "node",
                    "node_modules/vite/bin/vite.js",
                    "--mode",
                    "lab002",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(web_port),
                    "--strictPort",
                ],
                ROOT / "frontend-vite",
                web + "/login",
            ),
        ]
        for n, (cmd, cwd, url) in enumerate(services):
            log = stack.enter_context(
                (folder / f"lab002-service-{n}.log").open("w", encoding="utf-8")
            )
            api_env = {key: value for key, value in os.environ.items()
                       if key not in {"LAB002_FIXTURE_URL", "LAB002_PUBLISHER_URL", "MIGRATION_DATABASE_URL"}}
            proc = subprocess.Popen(cmd, cwd=cwd, env=api_env if n==0 else env, stdout=log, stderr=log)
            stack.callback(stop, proc)
            for _ in range(160):
                if proc.poll() is not None:
                    raise RuntimeError(
                        f"Isolated service {n} exited with {proc.returncode}"
                    )
                try:
                    with urlopen(url, timeout=1) as r:
                        if r.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(0.25)
            else:
                raise RuntimeError(f"Service {n} readiness timed out")
        subprocess.run(
            ["node", "e2e/lab002-browser.mjs"],
            cwd=ROOT / "frontend",
            env=env,
            check=True,
            timeout=220,
        )
        if android:
            flutter = shutil.which("flutter.bat" if os.name == "nt" else "flutter")
            if not flutter:
                raise RuntimeError("Flutter is required for ANDROID-003 acceptance")
            adb = shutil.which("adb")
            if not adb and os.name == "nt":
                adb = str(Path(os.environ["LOCALAPPDATA"]) / "Android/sdk/platform-tools/adb.exe")
            if not adb:
                raise RuntimeError("Android platform-tools are required")
            port_spec = f"tcp:{api_port}"
            native_origin = f"http://127.0.0.1:{api_port}"
            defines = {
                "AAROGEN_ENV": "sandbox", "AAROGEN_API_BASE_URL": native_origin,
                "AAROGEN_BOOKING_BASE_URL": native_origin, "AAROGEN_ANDROID003_LIVE": "true",
            }
            package = "com.aarogen.health"
            mailbox = f"cache/aarogen-lab002-{api_port}.json"
            defines["AAROGEN_ANDROID003_FIXTURE_PORT"] = str(api_port)
            define_file = folder / "android003-build-defines.json"
            define_file.write_text(json.dumps(defines), encoding="utf-8")
            device = [adb, "-s", android]
            try:
                subprocess.run([*device, "reverse", "--no-rebind", port_spec, port_spec], check=True, timeout=30)
                stack.callback(subprocess.run, [*device, "reverse", "--remove", port_spec],
                               check=False, timeout=30)
                stack.callback(subprocess.run,
                               [*device, "shell", "run-as", package, "rm", "-f", mailbox, f"{mailbox}.tmp"],
                               check=False, timeout=30)
                command = [
                    flutter, "test", "--no-pub", "--no-uninstall", "-d", android,
                    f"--dart-define-from-file={define_file}", "integration_test/patient003_test.dart",
                ]
                deadline = time.monotonic() + 1200
                process = subprocess.Popen(command, cwd=ROOT / "apps" / "android")
                try:
                    # A newly created emulator can receive the fixture once Flutter installs the app.
                    runtime = native_fixture.read_bytes()
                    while process.poll() is None and time.monotonic() < deadline:
                        try:
                            result = subprocess.run(
                                [*device, "shell", "-T", f"run-as {package} sh -c "
                                 f"'umask 077; cat > {mailbox}.tmp && mv {mailbox}.tmp {mailbox}'"],
                                input=runtime, capture_output=True, check=False, timeout=15,
                            )
                            if result.returncode == 0:
                                break
                        except subprocess.TimeoutExpired:
                            pass
                        time.sleep(1)
                    else:
                        raise RuntimeError("Could not deliver the private LAB-002 Android fixture")
                    remaining = max(1, deadline - time.monotonic())
                    exit_status = process.wait(timeout=remaining)
                    if exit_status:
                        raise RuntimeError(f"LAB-002 Android test exited {exit_status}")
                finally:
                    if process.poll() is None:
                        process.terminate()
                        process.wait(timeout=20)
            finally:
                define_file.unlink(missing_ok=True)
                native_fixture.unlink(missing_ok=True)
