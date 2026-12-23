"""Opt-in device acceptance against the real main and isolated PHR ASGI apps."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import time
from uuid import uuid4
from xml.etree import ElementTree

import httpx
import pytest
from sqlalchemy import update
import uvicorn

from app.core.config import settings
from app.core.security import hash_password
from app.main import app as main_app
from app.models.auth import UserSession
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services.patient_id_service import PatientIDService
from vault_fixtures import synthetic_pdf, vault_env  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "com.aarogen.health"
JOURNEY = "TEST ONLY ANDROID-003-FIX"


@asynccontextmanager
async def serve(app):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=port, access_log=False, log_level="warning",
        ))
        serving = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            for _ in range(100):
                if server.started:
                    break
                if serving.done():
                    raise RuntimeError("Isolated ASGI server stopped before startup")
                await asyncio.sleep(.1)
            else:
                raise RuntimeError("Isolated ASGI server startup timed out")
            yield port
        finally:
            server.should_exit = True
            await asyncio.wait_for(serving, timeout=25)


def require(response, status):
    if response.status_code != status:
        raise AssertionError(f"Sandbox operation expected HTTP {status}, received {response.status_code}")
    return response.json()


async def seed(vault_env, password):
    async with vault_env.sf() as db:
        owner, other, web, revoked = [
            GlobalPatient(permanent_patient_id=PatientIDService.generate_permanent_patient_id(),
                          full_name=JOURNEY, is_mobile_verified=True, card_status=state)
            for state in ("ACTIVE", "ACTIVE", "ACTIVE", "REVOKED")
        ]
        db.add_all([owner, other, web, revoked])
        await db.flush()
        coded = hash_password(password)
        def user(kind, patient=None):
            return User(email=f"fix-{uuid4().hex}@example.com", full_name=JOURNEY,
                        account_type=kind, is_active=True, password_hash=coded,
                        global_patient_id=patient.id if patient else None)
        patient_user, other_user, web_user = (user("PATIENT", p) for p in (owner, other, web))
        doctor = user("DOCTOR")
        doctor.is_doctor = doctor.is_doctor_verified = True
        staff = user("STAFF")
        lab = Laboratory(name="TEST ONLY closure lab", code=uuid4().hex[:12], license_number="TEST ONLY")
        db.add_all([patient_user, other_user, web_user, doctor, staff, lab])
        await db.flush()
        db.add(LaboratoryMembership(user_id=staff.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST))
        await db.commit()
        return owner, revoked, lab, patient_user, other_user, web_user, doctor, staff


def adb_for(emulator):
    exe = shutil.which("adb")
    if not exe and os.name == "nt":
        exe = str(Path(os.environ["LOCALAPPDATA"]) / "Android/sdk/platform-tools/adb.exe")
    if not exe or not emulator.startswith("emulator-") or not emulator[9:].isdigit():
        raise RuntimeError("A local Android emulator is required")
    return [exe, "-s", emulator]


def adb(prefix, *args, check=True, **extra):
    return subprocess.run([*prefix, *args], check=check, timeout=25,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, **extra)


def cleanup_adb(prefix, *args):
    try:
        return adb(prefix, *args, check=False).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def read_app(prefix, name):
    return adb(prefix, "shell", "-T", "run-as", PACKAGE, "cat", "cache/" + name, check=False)


async def push_picker_fixture(prefix, fixture, device_path):
    # Android can publish boot_completed before emulated storage is writable.
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            result = await asyncio.to_thread(adb, prefix, "push", str(fixture), device_path, check=False)
            if result.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            pass
        await asyncio.sleep(2)
    raise RuntimeError("ADB could not copy the synthetic PDF into the emulator Downloads directory")


def require_device_completion(prefix, marker):
    result = read_app(prefix, marker)
    if result.returncode or result.stdout != b"passed":
        raise RuntimeError("Android test stopped before recording its verified result")


def tap_node(prefix, root, predicate):
    for node in root.iter("node"):
        if predicate(node.attrib):
            m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
            if m:
                x1, y1, x2, y2 = map(int, m.groups())
                adb(prefix, "shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
                return True
    return False


def select_picker_file(prefix, root, name):
    rows = [node for node in root.iter("node") if node.get("resource-id", "").endswith(":id/item_root")]
    target = next((row for row in rows if any(n.get("text") == name for n in row.iter("node"))), None)
    if target is None:
        return tap_node(prefix, root, lambda node: node.get("text") == name)
    if target.get("focused") == "true":
        key = "KEYCODE_ENTER"
    else:
        key = "KEYCODE_DPAD_DOWN"
        focused = next((row for row in rows if row.get("focused") == "true"), None)
        if focused is not None:
            left, top, *_ = map(int, re.findall(r"\d+", focused.get("bounds")))
            target_left, target_top, *_ = map(int, re.findall(r"\d+", target.get("bounds")))
            if top == target_top:
                key = "KEYCODE_DPAD_RIGHT" if left < target_left else "KEYCODE_DPAD_LEFT"
            elif top > target_top:
                key = "KEYCODE_DPAD_UP"
    # DocumentsUI on Android 11 can ignore title taps. Activate only a focused
    # file row whose complete name matches this test's randomly named fixture.
    adb(prefix, "shell", "input", "keyevent", key)
    return True


def select_system_ui(prefix, activity, name, xml_path):
    """Drive the system picker and report a tap on the real permission denial."""
    if not ("documentsui" in activity or "permissioncontroller" in activity):
        return
    dumped = adb(prefix, "shell", "uiautomator", "dump", xml_path, check=False)
    if dumped.returncode:
        return
    raw = adb(prefix, "exec-out", "cat", xml_path, check=False).stdout
    try:
        root = ElementTree.fromstring(raw)
    except ElementTree.ParseError:
        return
    # A cold sandbox emulator can leave a stale system ANR dialog on top
    # of the picker. Keep the system app running and wait for its real UI.
    if tap_node(prefix, root, lambda node: node.get("resource-id") == "android:id/aerr_wait"):
        return
    if "permissioncontroller" in activity:
        deny_ids = (":id/permission_deny_button", ":id/permission_deny_and_dont_ask_again_button")
        return tap_node(prefix, root, lambda node: node.get("resource-id", "").endswith(deny_ids))
    if select_picker_file(prefix, root, name):
        return
    if tap_node(prefix, root, lambda node: node.get("text") == "Downloads"):
        return
    tap_node(prefix, root, lambda node: node.get("content-desc") in {
        "Show roots", "Open navigation drawer", "Open drawer",
    })


async def device(vault_env, prefix, flutter, defines_file, config_file, tag, fixture_name, expired_user, restart=False):
    test_name = ("restart restores the session and imports the encrypted backup" if restart else
                 "native closure uses main FastAPI, PHR and the system picker")
    command = [flutter, "test", "--no-pub", "--no-uninstall", "-d", prefix[-1],
               f"--dart-define-from-file={defines_file}", "--plain-name", test_name,
               "integration_test/patient003_fix_test.dart"]
    if restart:
        adb(prefix, "shell", "run-as", PACKAGE, "rm", "-f", "cache/" + tag + ".ready")
    else:
        # Repeated denials can suppress the Android prompt on later runs.
        # Restore the fresh-install permission state before launching the test app.
        package = adb(prefix, "shell", "dumpsys", "package", PACKAGE, check=False)
        if b"android.permission.CAMERA" in package.stdout:
            adb(prefix, "shell", "pm", "revoke", PACKAGE, "android.permission.CAMERA")
            reset = adb(prefix, "shell", "pm", "clear-permission-flags", PACKAGE,
                        "android.permission.CAMERA", "user-set", "user-fixed", check=False)
            if reset.returncode:
                # Some API 30 system images omit clear-permission-flags. One
                # prior denial still permits the real prompt. Never reset the
                # device globally or treat a suppressed prompt as success.
                state = adb(prefix, "shell", "dumpsys", "package", PACKAGE).stdout
                camera = re.search(rb"android\.permission\.CAMERA: granted=false, flags=\[([^]]*)\]", state)
                if not camera or b"FIXED" in camera[1]:
                    raise RuntimeError("Camera test requires a promptable test-only Android installation")
    android = Path(os.environ.get("AAROGEN_TEST_ANDROID_ROOT") or ROOT / "apps" / "android")
    process = subprocess.Popen(command, cwd=android)
    xml_path = f"/data/local/tmp/{tag}.xml"
    expired = False
    delivered = False
    ready = False
    denied_camera = False
    # A cold Gradle build and the Android package verifier can take longer
    # than the test itself. Start the execution budget at the Dart handshake.
    deadline = time.monotonic() + 2400
    try:
        while process.poll() is None:
            if time.monotonic() > deadline:
                stage = "workflow execution" if ready else "build, installation or startup"
                raise RuntimeError(f"Android acceptance timed out during {stage}")
            try:
                if not delivered:
                    # Flutter/Gradle diagnostics can echo every build define.
                    # Supply synthetic data through the debug app's private mailbox.
                    target = "cache/" + tag + ".fixture"
                    script = f"umask 077; cat > {target}.tmp && mv {target}.tmp {target}"
                    delivery = await asyncio.to_thread(
                        adb, prefix, "shell", "-T", f"run-as {PACKAGE} sh -c '{script}'",
                        check=False, input=config_file.read_bytes(),
                    )
                    delivered = delivery.returncode == 0
                if delivered and not ready:
                    marker = await asyncio.to_thread(read_app, prefix, tag + ".ready")
                    ready = marker.returncode == 0 and marker.stdout == b"ready"
                    if ready:
                        deadline = time.monotonic() + 1200
                        print(f"Android {'restart' if restart else 'workflow'} fixture loaded.", flush=True)
                top = await asyncio.to_thread(
                    adb, prefix, "shell", "dumpsys", "activity", "activities", check=False,
                ) if ready and not restart else None
            except subprocess.TimeoutExpired:
                await asyncio.sleep(1)
                continue
            if top is not None:
                text = top.stdout.decode("utf-8", "replace")
                active = "\n".join(line for line in text.splitlines()
                                   if "topResumedActivity" in line or "mResumedActivity" in line)
                try:
                    tapped_deny = await asyncio.to_thread(select_system_ui, prefix, active, fixture_name, xml_path)
                    if tapped_deny:
                        denied_camera = True
                except subprocess.TimeoutExpired:
                    pass  # The next activity poll retries a busy UI Automator.
                if not expired:
                    try:
                        marker = await asyncio.to_thread(read_app, prefix, tag + ".expire")
                    except subprocess.TimeoutExpired:
                        continue
                    if marker.returncode == 0 and marker.stdout == b"expire":
                        async with vault_env.sf() as sess:
                            await sess.execute(update(UserSession).where(UserSession.user_id == expired_user)
                                               .values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
                            await sess.commit()
                        await asyncio.to_thread(adb, prefix, "shell", "run-as", PACKAGE, "touch", "cache/" + tag + ".expired")
                        expired = True
            await asyncio.sleep(1)
        if process.returncode:
            raise RuntimeError(f"Flutter device suite exited {process.returncode}")
        if not delivered:
            raise RuntimeError("Unable to deliver synthetic fixtures to the debug app")
        if not restart and not expired:
            raise RuntimeError("Device suite did not exercise actual session expiry")
        if not restart and not denied_camera:
            raise RuntimeError("Device suite did not deny the Android runtime camera prompt")
    finally:
        if process.poll() is None:
            process.terminate()
            await asyncio.to_thread(process.wait, 20)
        await asyncio.to_thread(cleanup_adb, prefix, "shell", "rm", "-f", xml_path)


@pytest.mark.asyncio
async def test_android003_fix(vault_env, tmp_path):
    if settings.ENVIRONMENT != "testing" or settings.SMS_PROVIDER != "mock":
        raise RuntimeError("A disposable testing environment is required")
    emulator = os.environ["AAROGEN_ANDROID003_FIX_EMULATOR"]
    scope = os.environ.get("AAROGEN_ANDROID003_FIX_SCOPE", "all")
    if scope not in {"all", "remaining"}:
        raise RuntimeError("Choose all or remaining for the isolated Android acceptance scope")
    prefix = adb_for(emulator)
    flutter = shutil.which("flutter.bat" if os.name == "nt" else "flutter")
    if not flutter:
        raise RuntimeError("Flutter is required")
    password = "Aarogen-Test-Only!4" + secrets.token_urlsafe(18)
    passphrase = "Aarogen test only device backup " + secrets.token_urlsafe(16)
    web_phrase = "Aarogen test only web backup " + secrets.token_urlsafe(16)
    tag = "aarogen-003-fix-" + uuid4().hex[:10]
    fixture_name = tag + ".pdf"
    device_fixture = "/sdcard/Download/" + fixture_name
    fixture = tmp_path / fixture_name
    fixture.write_bytes(synthetic_pdf(JOURNEY))
    owner, revoked, lab, patient_user, other, web, doctor, staff = await seed(vault_env, password)
    browser = ROOT / "frontend/e2e/android003-fix-browser.mjs"

    async with serve(main_app) as main_port, serve(vault_env.app) as phr_port:
        origin = f"http://127.0.0.1:{main_port}"
        async with httpx.AsyncClient(base_url=origin + "/api/v1", timeout=20) as client:
            async def login(user):
                result = require(await client.post("/auth/login", json={"email": user.email, "password": password}), 200)
                return {"Authorization": "Bearer " + result["access_token"]}

            owner_headers, doctor_headers, staff_headers, web_headers = [
                await login(u) for u in (patient_user, doctor, staff, web)
            ]
            qr = require(await client.get("/patients/card", headers=owner_headers), 200)["qr_payload"]
            require(await client.post(f"/laboratories/{lab.id}/patients", headers=staff_headers, json={
                "full_name": JOURNEY, "permanent_patient_id": owner.permanent_patient_id,
            }), 201)
            from session_helpers import activate_test_factor
            recovery = await activate_test_factor(client, doctor_headers, password, prefix="")
            requests = []
            for purpose in ("TEST ONLY approve and revoke", "TEST ONLY reject"):
                requests.append(require(await client.post("/doctors/consent-requests", headers=doctor_headers, json={
                    "permanent_patient_id": owner.permanent_patient_id,
                    "disclosing_laboratory_id": str(lab.id),
                    "purpose": purpose,
                    "scope": "FULL_HISTORY",
                }), 201)["id"])

            web_input, web_output = tmp_path / "web-input.json", tmp_path / "web-output.json"
            pid = owner.permanent_patient_id
            invalid_id = pid[:-1] + str((int(pid[-1]) + 1) % 10)
            web_input.write_text(json.dumps({
                "fixture": JOURNEY, "origin": origin, "qr": qr, "invalidId": invalid_id,
                "blockedId": revoked.permanent_patient_id, "webPassphrase": web_phrase,
            }), encoding="utf-8")
            await asyncio.to_thread(subprocess.run, ["node", str(browser), "prepare", str(web_input),
                                                    str(web_output)], check=True, timeout=120)
            prepared = json.loads(web_output.read_text(encoding="utf-8"))
            require(await client.put("/patients/me/public-key", headers=web_headers, json={
                "public_key": prepared["webPublic"], "create_only": True,
            }), 200)

            defines = tmp_path / "android003-fix-defines.json"
            config = tmp_path / "android003-fix-runtime.json"
            defines.write_text(json.dumps({
                "AAROGEN_ENV": "emulator",
                "AAROGEN_API_BASE_URL": origin,
                "AAROGEN_PHR_BASE_URL": f"http://127.0.0.1:{phr_port}",
                "AAROGEN_ANDROID003_FIX": "true",
                "AAROGEN_ANDROID003_FIX_PHR": "true" if scope == "all" else "false",
                "FIX_TAG": tag,
            }), encoding="utf-8")
            config.write_text(json.dumps({
                "label": JOURNEY, "FIX_PASSWORD": password, "FIX_PASSPHRASE": passphrase,
                "FIX_WEB_PASSPHRASE": web_phrase, "FIX_WEB_ENVELOPE": prepared["webEnvelope"],
                "FIX_PATIENT": patient_user.email, "FIX_OTHER": other.email, "FIX_WEB": web.email,
                "FIX_RECOVERY": recovery[0], "FIX_DOCTOR": doctor.email, "FIX_STAFF": staff.email, "FIX_OWNER_UUID": str(owner.id),
                "FIX_APPROVE_ID": requests[0], "FIX_REJECT_ID": requests[1],
                "FIX_QR_VALID": prepared["valid"], "FIX_QR_MALFORMED": prepared["malformed"],
                "FIX_QR_UNSUPPORTED": prepared["unsupported"], "FIX_QR_CHECKSUM": prepared["badChecksum"],
                "FIX_QR_BLOCKED": prepared["blockedCard"], "FIX_PDF_DIGEST": hashlib.sha256(fixture.read_bytes()).hexdigest(),
            }), encoding="utf-8")

            forwarded = []
            try:
                for port in (main_port, phr_port):
                    spec = f"tcp:{port}"
                    adb(prefix, "reverse", "--no-rebind", spec, spec)
                    forwarded.append(spec)
                if scope == "all":
                    await push_picker_fixture(prefix, fixture, device_fixture)
                    adb(prefix, "shell", "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                        "-d", "file://" + device_fixture, check=False)
                await device(vault_env, prefix, flutter, defines, config, tag, fixture_name, other.id)
                require_device_completion(prefix, tag + ".native-passed")
                finished = read_app(prefix, tag + ".backup")
                if finished.returncode or not finished.stdout:
                    raise RuntimeError("The device did not export an encrypted backup")
                try:
                    envelope = json.loads(finished.stdout)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    raise RuntimeError("The private Android test mailbox did not contain a JSON envelope") from None
                if not isinstance(envelope, dict) or envelope.get("version") != "1.0":
                    raise RuntimeError("Unexpected device backup envelope format")
                # A slow Android build can outlive the host's initial access token.
                enrolled = require(
                    await client.get("/auth/me", headers=await login(patient_user)), 200,
                )["patient_public_key"]
                web_input.write_text(json.dumps({
                    "fixture": JOURNEY, "origin": origin, "envelope": json.dumps(envelope),
                    "publicKey": enrolled, "passphrase": passphrase,
                }), encoding="utf-8")
                await asyncio.to_thread(subprocess.run, ["node", str(browser), "verify", str(web_input), str(web_output)],
                                        check=True, timeout=120)
                adb(prefix, "shell", "am", "force-stop", PACKAGE)
                await device(vault_env, prefix, flutter, defines, config, tag, fixture_name, other.id, restart=True)
                require_device_completion(prefix, tag + ".restart-passed")
                print(f"ANDROID-003-FIX native checks ({scope}), browser compatibility and restart passed.",
                      flush=True)
            finally:
                for path in (defines, config, web_input, web_output, fixture):
                    path.unlink(missing_ok=True)
                for spec in forwarded:
                    cleanup_adb(prefix, "reverse", "--remove", spec)
                if scope == "all":
                    cleanup_adb(prefix, "shell", "rm", "-f", device_fixture)
                mailbox_files = ["cache/" + tag + suffix for suffix in
                                 (".backup", ".expire", ".expired", ".fixture", ".fixture.tmp", ".ready",
                                  ".native-passed", ".restart-passed")]
                if not cleanup_adb(prefix, "shell", "run-as", PACKAGE, "rm", "-f", *mailbox_files):
                    print("Android test mailbox cleanup could not complete", flush=True)
