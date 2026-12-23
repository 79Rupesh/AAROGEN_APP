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


def run_browser(world, folder, password, outside_technician, outside_code):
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
        QA_FINAL_ROLES=os.environ.get("QA_FINAL_ROLES",""),
        CA001_LIVE=os.environ.get("CA001_LIVE",""),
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
    factors = {world.users[i].email: values[0] for i, values in world.factors.items()}
    factors[outside_technician] = outside_code
    staff = os.environ.get("AAROGEN_ANDROID005_EMULATOR")
    sync = bool(staff and os.environ.get("AAROGEN_CLINICAL005_LIVE") == "1")
    if sync or os.environ.get("AAROGEN_CLINICAL005_BROWSER") == "1":
        env["AAROGEN_CLINICAL005_BROWSER"] = "sync" if sync else "browser"
    if staff:
        env["AAROGEN_ANDROID005_EMULATOR"] = staff
    doctor = staff or os.environ.get("AAROGEN_ANDROID004_EMULATOR")
    android = doctor or os.environ.get("AAROGEN_ANDROID003_EMULATOR")
    if android:
        if not android.startswith("emulator-") or not android[9:].isdigit():
            raise RuntimeError("ANDROID-003 acceptance requires a local emulator")
        native_fixture = folder / "android003-synthetic.json"
        env["AAROGEN_ANDROID004_FIXTURE" if doctor else "AAROGEN_ANDROID003_FIXTURE"] = str(native_fixture)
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
        test_root=None
        if os.environ.get("BIFIX_HTTPS")=="1":
            from integration_stage import start,ORIGIN
            test_root,pins=start(stack,folder/"tls",api_port,web_port)
            api_port=18443
            origin=ORIGIN
            env.update(VITE_API_INTERNAL_URL=origin,NODE_EXTRA_CA_CERTS=str(test_root))
        for n, (cmd, cwd, url) in enumerate(services):
            if n==0 and test_root:
                continue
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
        # Prime the actual module graph, not only the SPA shell. No credentials in these GETs.
        started=time.monotonic()
        for resource in ("/src/main.tsx","/src/lib/crypto/keystore.ts","/src/lib/crypto/reportCrypto.ts"):
            with urlopen(web+resource,timeout=30) as source:
                if source.status!=200 or "javascript" not in source.headers.get("Content-Type",""):
                    raise RuntimeError("Vite transform unavailable")
                source.read()
        print("TEST ONLY Vite module readiness ms",round((time.monotonic()-started)*1000),flush=True)
        web_cmd = ["node", "e2e/lab002-browser.mjs"]
        desktop = os.environ.get("AAROGEN_DESKTOP002_LIVE") == "1"
        gateway = os.environ.get("AAROGEN_GATEWAY002_LIVE") == "1"
        if desktop or gateway:
            assert not (desktop and (android or gateway))
            env["AAROGEN_DESKTOP_EXCHANGE"] = str(folder)
            env["AAROGEN_DESKTOP_MODE"] = "gateway" if gateway else "desktop"
        def device_test(reserving=False):
            flutter = shutil.which("flutter.bat" if os.name == "nt" else "flutter")
            if not flutter:
                raise RuntimeError("Flutter is required for ANDROID-003 acceptance")
            adb = shutil.which("adb")
            if not adb and os.name == "nt":
                adb = str(Path(os.environ["LOCALAPPDATA"]) / "Android/sdk/platform-tools/adb.exe")
            if not adb:
                raise RuntimeError("Android platform-tools are required")
            if staff and not reserving:
                # Never expose verification inputs in Flutter flags or host logs.
                data = json.loads(native_fixture.read_text(encoding="utf-8"))
                if sync:
                    data["nextCode"]=world.factors[5][2]
                data["desk"] = world.desk
                data["visit"] = world.visit
                data["otherSite"] = str(world.sites[1].id)
                data["staff"] = {str(i): {"email":world.users[i].email,
                    "id":str(world.users[i].id),"code":world.factors[i][1]} for i in (2,3,4,5,7)}
                with psycopg.connect(world.admin) as setup:
                    # Move only this synthetic reservation into its visit window.
                    setup.execute("""UPDATE booking_sandbox.bookings SET starts=now()-interval '1 minute',
                        ends=now()+interval '30 minutes' WHERE id=%s""",(world.visit,))
                native_fixture.write_text(json.dumps(data),encoding="utf-8")
            if staff and os.environ.get("AAROGEN_ANDROID005_INSTALLED") == "1":
                from android004_apk import verify_package
                try:
                    verify_package(adb, android, api_port, native_fixture, stack, staff=True)
                finally:
                    native_fixture.unlink(missing_ok=True)
                return
            if doctor and os.environ.get("AAROGEN_ANDROID004_INSTALLED") == "1":
                from android004_apk import verify_package
                try:
                    verify_package(adb, android, api_port, native_fixture, stack)
                finally:
                    native_fixture.unlink(missing_ok=True)
                return
            port_spec = f"tcp:{api_port}"
            native_origin = f"http://127.0.0.1:{api_port}"
            defines = {
                "AAROGEN_ENV": "sandbox", "AAROGEN_API_BASE_URL": native_origin,
                "AAROGEN_BOOKING_BASE_URL": native_origin, "AAROGEN_ANDROID003_LIVE": "true",
            }
            if test_root:
                import base64
                defines.update(AAROGEN_API_BASE_URL=origin,AAROGEN_BOOKING_BASE_URL=origin,
                    BIFIX_ROOT=base64.b64encode(test_root.read_bytes()).decode(),AAROGEN_SPKI_PINS=pins)
            if reserving:
                defines["BIFIX_RESERVE"]="true"
            if doctor:
                defines["AAROGEN_ANDROID004_LIVE"] = "true"
            if staff:
                defines["AAROGEN_ANDROID005_LIVE"] = "true"
                if sync:
                    defines["AAROGEN_CLINICAL005_LIVE"]="true"
                    if os.environ.get("AAROGEN_ANDROID006_LIVE")=="1":
                        defines["AAROGEN_ANDROID006_LIVE"]="true"
                        if os.environ.get("AAROGEN_ANDROID007_LIVE")=="1":
                            defines["AAROGEN_ANDROID007_LIVE"]="true"
            package = "com.aarogen.health"
            mailbox = f"cache/aarogen-lab002-{api_port}.json"
            defines["AAROGEN_ANDROID003_FIXTURE_PORT"] = str(api_port)
            define_file = folder / "android003-build-defines.json"
            define_file.write_text(json.dumps(defines), encoding="utf-8")
            device = [adb, "-s", android]
            if test_root:
                if not sync or android != "emulator-5556":
                    raise RuntimeError("Only the coordinated test emulator is authorized")
                avd = subprocess.check_output([*device, "emu", "avd", "name"], text=True, timeout=20)
                if avd.splitlines()[0].strip() != "AAROGEN_TEST_ONLY_API30":
                    raise RuntimeError("Wrong Android device")
            # Build tools do not need access to the fixture or server credentials.
            build_env = client_env | {k: v for k, v in os.environ.items() if k.upper() in {
                "ANDROID_HOME","ANDROID_SDK_ROOT","ANDROID_AVD_HOME","JAVA_HOME","JAVA_TOOL_OPTIONS",
                "GRADLE_OPTS","GRADLE_USER_HOME","FLUTTER_ROOT","FLUTTER_SUPPRESS_ANALYTICS","PUB_CACHE",
                "TMPDIR","SYSTEMDRIVE","PROGRAMDATA","PROGRAMFILES","PROGRAMFILES(X86)","PROCESSOR_ARCHITECTURE",
                "NUMBER_OF_PROCESSORS","OS","USERNAME","HOME","COMMONPROGRAMFILES","COMPUTERNAME","PUBLIC",
                "ALLUSERSPROFILE","LOCALAPPDATA","LANG","PSMODULEPATH","PROGRAMW6432","USERDOMAIN"}}
            try:
                if reserving or not test_root:
                    subprocess.run([*device, "reverse", "--no-rebind", port_spec, port_spec], check=True, timeout=30)
                    stack.callback(subprocess.run, [*device, "reverse", "--remove", port_spec],
                                   check=False, timeout=30)
                stack.callback(subprocess.run,
                               [*device, "shell", "run-as", package, "rm", "-f", mailbox, f"{mailbox}.tmp"],
                               check=False, timeout=30)
                if test_root and os.environ.get("BIFIX_DEVICE_RUN"):
                    from integration_device import exercise
                    exercise(device, native_fixture, reserving, stack, defines)
                    if not reserving and browser.wait(timeout=90):
                        raise RuntimeError("Browser V2 acceptance failed")
                    return
                command = [
                    flutter, "test", "--no-pub", "--no-uninstall", "-d", android,
                    f"--dart-define-from-file={define_file}", "integration_test/doctor004_test.dart" if doctor else "integration_test/patient003_test.dart",
                ]
                if reserving:
                    command[-1]="integration_test/integration_booking_test.dart"
                deadline = time.monotonic() + 1200
                process = subprocess.Popen(command, cwd=ROOT / "apps" / "android", env=build_env)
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
                    if sync and not reserving and browser.wait(timeout=90):
                        raise RuntimeError("Browser V2 acceptance failed")
                finally:
                    if process.poll() is None:
                        process.terminate()
                        process.wait(timeout=20)
            finally:
                define_file.unlink(missing_ok=True)
                native_fixture.unlink(missing_ok=True)

        if test_root and sync:
            assert gateway and staff and "emulator-5556"==staff
            native_fixture.write_text(json.dumps(dict(patient=world.users[0].email,password=password,
                day=world.day.isoformat(),tag=world.tag)),encoding="utf-8")
            device_test(reserving=True)
            with psycopg.connect(world.admin) as db:
                created=db.execute("""SELECT id,reference FROM booking_sandbox.bookings WHERE lab=%s AND site=%s
                    AND patient=%s AND id NOT IN (%s,%s)""",
                    (lab,site,world.patients[0].id,world.desk,world.visit)).fetchall()
            assert len(created)==1
            ident,ref=created[0]
            world.native_refs["integrated"]=ref
            finance = os.environ.get("NATIVE_ACCEPTANCE_001") == "1"
            if finance:
                world.native_refs["androidFinance"] = True
            from desktop001_acceptance import launch as desktop_launch
            profile=folder/"intake-profile"
            profile.mkdir()
            desktop_launch(world,profile,None,shared_port=api_port,stage="intake",test_root=test_root)
            with psycopg.connect(world.admin) as db:
                order=db.execute("""SELECT order_id FROM booking_sandbox.bookings WHERE id=%s AND
                    status='CHECKED_IN' AND lab=%s""",(ident,lab)).fetchone()[0]
            assert order
            if finance:
                from native_acceptance import checkout
                checkout(world, folder, stack, device_id=android, root=test_root, ident=ident,
                         order=order, fixture=native_fixture, password=password, env=env)
            env["BIFIX_BOOKING"]=json.dumps(dict(id=str(ident),reference=ref,order_id=str(order)))
        if sync or desktop or gateway:
            browser = subprocess.Popen(web_cmd, stdin=subprocess.PIPE, cwd=ROOT/"frontend", env=env)
            stack.callback(stop,browser)
            browser.stdin.write(json.dumps(factors).encode())
            browser.stdin.close()
            if desktop or gateway:
                from desktop001_acceptance import launch
                on_ingest = None
                if gateway:
                    from gateway002_acceptance import live
                    on_ingest = live
                for stage in (["gateway"] if gateway else ["operations","changes"]):
                    deadline=time.monotonic()+300
                    while not (folder/stage).exists():
                        if browser.poll() is not None or time.monotonic() >= deadline:
                            raise RuntimeError("Missing desktop handshake " + stage)
                        time.sleep(0.25)
                    if test_root and (gateway or stage == 'operations'):
                        # All synthetic users share a single loopback peer. Start the
                        # desktop group after the current booking quota window ends.
                        # No reset, override or duplicate submission of a mutation.
                        with psycopg.connect(world.admin) as db:
                            wait_seconds = db.execute("""
                              SELECT COALESCE(MAX(EXTRACT(epoch FROM
                                (window_start + interval '61 seconds' - now()))), 0)
                              FROM ip_rate_limits WHERE ip_address LIKE 'booking-%'
                            """).fetchone()[0]
                        if wait_seconds > 0:
                            print("TEST ONLY booking window wait seconds", round(wait_seconds), flush=True)
                            time.sleep(min(float(wait_seconds), 61))
                    profile = folder / (stage+"-profile")
                    profile.mkdir()
                    launch(world, profile, None, shared_port=api_port, stage=stage, on_ingest=on_ingest, test_root=test_root)
                    (folder/(stage+".done")).touch()
                if not sync and browser.wait(timeout=420):
                    raise RuntimeError("Browser acceptance failed after native stage")
            deadline=time.monotonic()+420
            while sync and not native_fixture.exists():
                if browser.poll() is not None or time.monotonic()>=deadline:
                    raise RuntimeError("Browser did not release V1")
                time.sleep(0.5)
        else:
            subprocess.run(web_cmd,input=json.dumps(factors).encode(),cwd=ROOT/"frontend",
                           env=env,check=True,timeout=420)
        if android:
            device_test()
            if test_root and sync and finance:
                from native_acceptance import payment_phase, verify_finance
                with psycopg.connect(world.admin) as db:
                    verify_finance(db,world)
                payment_phase(world, android, stack, native_fixture, "receipt", password)
