"""TEST ONLY. Check a previously installed, checksum-matched debug APK over ADB."""
import hashlib
import json
import os
import re
import shlex
import subprocess
import time
import xml.etree.ElementTree as xml
from pathlib import Path


def verify_package(adb, serial, port, fixture, stack, *, staff=False):
    if os.environ.get("ENVIRONMENT") != "testing" or not re.fullmatch(r"emulator-\d+", serial):
        raise RuntimeError("A local test emulator is required")
    package = "com.aarogen.health"
    cmd = [adb, "-s", serial]
    version = "005" if staff else "004"
    artifact = Path(__file__).resolve().parents[2] / f"apps/android/build/verified/AAROGEN-ANDROID-{version}-debug.apk"
    if staff and os.environ.get("AAROGEN_CLINICAL005_INSTALLED")=="1":
        artifact=artifact.with_name("AAROGEN-CLINICAL-005-debug.apk")
    if staff and os.environ.get("AAROGEN_ANDROID006_INSTALLED") == "1":
        artifact=artifact.with_name("AAROGEN-ANDROID-006-debug.apk")
    current = staff and os.environ.get("AAROGEN_ANDROID007_INSTALLED") == "1"
    if current:
        artifact = artifact.with_name("AAROGEN-ANDROID-007-debug.apk")
    with artifact.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()

    def adb_call(*args, data=None):
        result = subprocess.run([*cmd, *args], input=data, capture_output=True, timeout=90)
        if result.returncode:
            raise RuntimeError("Device operation failed")
        return result.stdout.decode("utf-8", errors="replace")

    # Camera is exercised only on the explicitly designated synthetic emulator.
    probe_camera = current and os.environ.get("AAROGEN_ANDROID007_CAMERA") == "1"
    if probe_camera:
        assert adb_call("emu", "avd", "name").splitlines()[0] == "AAROGEN_TEST_ONLY_API30"
        camera = "android.permission.CAMERA"
        granted = "android.permission.CAMERA: granted=true" in adb_call("shell","dumpsys","package",package)
        if not granted:
            adb_call("shell","pm","grant",package,camera)
            stack.callback(subprocess.run, [*cmd,"shell","pm","revoke",package,camera],check=False)
        assert "android.permission.CAMERA: granted=true" in adb_call("shell","dumpsys","package",package)

    installed = adb_call("shell", "pm", "path", package).strip().removeprefix("package:")
    assert adb_call("shell", "sha256sum", installed).split()[0] == digest
    for local in (8000, 8001):
        spec = f"tcp:{local}"
        adb_call("reverse", "--no-rebind", spec, f"tcp:{port}")
        stack.callback(subprocess.run, [*cmd, "reverse", "--remove", spec], check=False)
    stack.callback(subprocess.run, [*cmd, "shell", "am", "force-stop", package], check=False)
    launch = adb_call("shell", "am", "start", "-S", "-W", "-n", package + "/.MainActivity")
    print("TEST ONLY installed launch", " ".join(
        line for line in launch.splitlines() if line.startswith(("Status:", "WaitTime:", "TotalTime:"))
    ), flush=True)
    account = json.loads(fixture.read_text(encoding="utf-8"))
    assert account["doctor"].endswith("@example.in")

    def hierarchy():
        doc = adb_call("exec-out", "uiautomator", "dump", "/dev/tty")
        start, end = doc.find("<hierarchy"), doc.find("</hierarchy>")
        if min(start, end) < 0:
            return []
        return list(xml.fromstring(doc[start:end + len("</hierarchy>")]).iter("node"))

    def bounds(node):
        return tuple(map(int, re.findall(r"\d+", node.get("bounds"))))

    def locate(label, edit=None, *, actionable=False):
        nodes = []
        for attempt in range(8):
            screen = hierarchy()
            wait = next((n for n in screen if n.get("resource-id") == "android:id/aerr_wait"), None)
            if wait is not None:
                tap(wait)
                continue
            nodes = [n for n in screen if n.get("package") == package]
            if edit is not None:
                boxes = [n for n in nodes if n.get("class") == "android.widget.EditText"]
                if len(boxes) > edit:
                    return boxes[edit]
            else:
                for node in reversed(nodes):
                    if actionable and node.get("clickable") != "true":
                        continue
                    labels = (node.get("text", "") + "\n" + node.get("content-desc", "")).splitlines()
                    if label in labels:
                        return node
                    if label == "Unread" and any(line.startswith("Unread") for line in labels):
                        return node
                    if staff and label in ("Receptionist", "Site ") and any(
                        line.startswith(label) for line in labels
                    ):
                        return node
                if label in ("Notifications", "Preferences and help") and nodes:
                    width, height = bounds(nodes[0])[2:]
                    buttons = sorted([n for n in nodes if n.get("clickable") == "true"
                                      and bounds(n)[3] < height / 6 and bounds(n)[0] > width * .45],
                                     key=lambda n: bounds(n)[0])
                    if len(buttons) >= 2:
                        return buttons[0] if label == "Notifications" else buttons[-1]
                if staff and label == "Account" and nodes:
                    width, height = bounds(nodes[0])[2:]
                    actions = [n for n in nodes if n.get("clickable") == "true"
                               and bounds(n)[3] < height / 4 and bounds(n)[2] > width * .88]
                    if actions:
                        return max(actions, key=lambda n: bounds(n)[2])
                # API 30 may omit Flutter tooltips in XML. In the locked,
                # single-workspace fixture logout is the only app bar button.
                if label == "Sign out" and nodes:
                    width, height = bounds(nodes[0])[2:]
                    top = [n for n in nodes if n.get("class") == "android.widget.Button"
                           and n.get("clickable") == "true" and bounds(n)[3] < height / 5
                           and bounds(n)[0] > width * .7]
                    if len(top) == 1:
                        return top[0]
                if ((label in ("Verify", "Sign in", "Receptionist", "Site ") and attempt == 2)
                        or (label in ("0.8.0 +9", "0.9.0 +10") and attempt in (1, 3, 5))):
                    scroller = next((n for n in nodes if n.get("scrollable") == "true"), None)
                    if scroller is not None:
                        x, y, right, bottom = bounds(scroller)
                        middle = str((x + right) // 2)
                        adb_call("shell", "input", "swipe", middle, str(bottom - 40),
                                 middle, str(y + 40), "400")
            time.sleep(1)
        # Only report structure. View text can contain contacts and private data.
        controls = [(n.get("class", "").split(".")[-1], n.get("bounds"))
                    for n in nodes if n.get("clickable") == "true"]
        raise RuntimeError(f"Expected private app control unavailable at {label}, controls={controls}")

    def tap(node):
        x, y, right, bottom = bounds(node)
        adb_call("shell", "input", "tap", str((x + right) // 2), str((y + bottom) // 2))
        time.sleep(.7)

    def fill(label, index, value):
        tap(locate(label, index))
        # Synthetic credentials stay out of host command arguments and logs.
        adb_call("shell", data=("input text " + shlex.quote(value) + "\n").encode())
        time.sleep(.3)
        if "mInputShown=true" in adb_call("shell", "dumpsys", "input_method"):
            adb_call("shell", "input", "keyevent", "KEYCODE_BACK")
            time.sleep(.7)

    def check_private_state():
        # Inspect only the designated test app. Do not persist or log preference contents.
        if not current:
            return
        paths = adb_call("shell", "run-as", package, "find", ".", "-type", "f").splitlines()
        if any(path.lower().endswith((".pdf", ".pem", ".key")) or "aarogen-render-" in path for path in paths):
            raise RuntimeError("Unexpected retained document or key file")
        checked = 0
        for path in paths:
            if not re.fullmatch(r"\./shared_prefs/[\w.-]+\.xml", path):
                continue
            raw = adb_call("exec-out", "run-as", package, "cat", path)
            if any(marker in raw for marker in (email, account["password"], account["staff"]["3"]["code"],
                                                "%PDF-", "BEGIN PRIVATE KEY", "eyJhbGciOi")):
                raise RuntimeError("Private test marker in readable preferences")
            checked += 1
        print(f"TEST ONLY private file and preference marker checks passed, xml={checked}", flush=True)
    tap(locate("Sign in", actionable=True))
    print("TEST ONLY packaged APK opened the sign-in form.", flush=True)
    email = account["staff"]["3"]["email"] if staff else account["doctor"]
    assert email.endswith("@example.in")
    fill("Email", 0, email)
    fill("Password", 1, account["password"])
    tap(locate("Sign in", actionable=True))
    if staff:
        tap(locate("Receptionist"))
        locate("Verify laboratory session")
        print("TEST ONLY packaged staff role and step-up challenge reached.", flush=True)
        fill("Factor", 0, account["staff"]["3"]["code"])
        tap(locate("Verify"))
        locate("Choose an authorized branch")
        tap(locate("Site "))
        locate("Booking desk")
        locate("Scan Health ID")
        print("TEST ONLY packaged staff MFA, branch, booking desk and scan control passed.", flush=True)
        check_private_state()
        if current or os.environ.get("AAROGEN_ANDROID006_INSTALLED") == "1":
            tap(locate("Notifications"))
            locate("Unread")
            locate("Reminders")
            tap(locate("Preferences and help"))
            locate("Notification preferences")
            locate("0.9.0 +10" if current else "0.8.0 +9")
            locate("Up to date" if current else "Update available")
            print("TEST ONLY installed Android settings and current build policy verified.", flush=True)
            adb_call("shell", "input", "keyevent", "KEYCODE_BACK")
            locate("Unread")
            adb_call("shell", "input", "keyevent", "KEYCODE_BACK")
            locate("Booking desk")
            print("TEST ONLY packaged staff authorized inbox passed.", flush=True)
        if probe_camera:
            for cycle in range(2):
                scan = locate("Scan Health ID")
                start = time.monotonic()
                tap(scan)
                close = locate("Close scanner")
                elapsed = round(1000*(time.monotonic()-start))
                status = adb_call("shell","dumpsys","media.camera")
                # Only inspect the active-client section, never save the dump.
                active = package in status.partition("Active Camera Clients:")[2].partition("Allowed user")[0].split("Camera service events")[0][:800]
                print(f"TEST ONLY scanner control cycle={cycle} upper_ms={elapsed} active_marker={active}",flush=True)
                tap(close)
                locate("Scan Health ID")
        tap(locate("Account"))
        tap(locate("Sign out"))
        locate("Sign in")
        check_private_state()
        print("TEST ONLY packaged staff logout verified.", flush=True)
        return
    locate("Verify doctor session")
    print("TEST ONLY packaged APK reached the doctor step-up challenge.", flush=True)
    fill("Factor", 0, account["code"])
    tap(locate("Verify"))
    locate("Verified doctor")
    print("TEST ONLY packaged APK reached the verified dashboard.", flush=True)
    tap(locate("Patients"))
    locate("Authorized patients")
    locate("Patient search", 0)
    print("TEST ONLY packaged APK opened the authorized patient list.", flush=True)
    tap(locate("Sign out"))
    locate("Sign in")
    print("TEST ONLY packaged APK checksum, login, MFA, dashboard, patients and logout verified.", flush=True)
