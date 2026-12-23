"""TEST ONLY. Check unavailable-service UX on the dedicated emulator and a known welcome APK."""

from pathlib import Path
import hashlib
import os
import re
import socket
import subprocess
import sys
import time
from xml.etree import ElementTree

PACKAGE = "com.aarogen.health"


def adb(*args):
    return (
        subprocess.check_output(
            [
                Path(os.environ["ANDROID_HOME"]) / "platform-tools/adb.exe",
                "-s",
                "emulator-5556",
                *args,
            ],
            timeout=70,
        )
        .decode(errors="replace")
        .strip()
    )


def screen():
    raw = adb("exec-out", "uiautomator", "dump", "/dev/tty")
    xml = re.search(r"<hierarchy.*?</hierarchy>", raw, re.S)
    if not xml:
        return []
    return [
        n
        for n in ElementTree.fromstring(xml[0]).iter("node")
        if n.get("package") == PACKAGE and n.get("enabled") == "true"
    ]


def label(n):
    return " ".join(n.get(k, "") for k in ("text", "content-desc", "hint"))


def tap(n):
    l, t, r, b = map(int, re.findall(r"\d+", n.get("bounds")))
    if r <= l or b <= t:
        raise ValueError("Missing visible control")
    adb("shell", "input", "tap", str((l + r) // 2), str((t + b) // 2))
    time.sleep(0.6)


def control(test):
    for _ in range(6):
        for node in screen():
            if test(node):
                return node
    raise RuntimeError("Control unavailable on TEST ONLY welcome build")


def main(apk, digest):
    if not __debug__ or not re.fullmatch("[A-F0-9]{64}", digest):
        raise ValueError("Expected SHA-256 and enabled assertions")
    assert adb("emu", "avd", "name").splitlines()[0] == "AAROGEN_TEST_ONLY_API30"
    assert adb("shell", "getprop", "ro.kernel.qemu") == "1"
    with Path(apk).open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest().upper() == digest
    installed = adb("shell", "pm", "path", PACKAGE)
    assert re.fullmatch(r"package:/data/app/[a-zA-Z0-9._=~/+-]+/base[.]apk", installed)
    assert adb("shell", "sha256sum", installed[8:]).split()[0].upper() == digest

    # Reserve the emulator's loopback target without listening or starting a server.
    with socket.socket() as target:
        target.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        target.bind(("127.0.0.1", 18081))
        adb("shell", "am", "force-stop", PACKAGE)
        adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")

        def sign_in(n):
            return n.get("clickable") == "true" and "Sign in" in label(n)

        tap(control(sign_in))
        # API 30 omits the Flutter field hints in the UIAutomator dump.
        # Require the login form and its password masking before typing.
        for index, text in (
            (0, "release001@example.invalid"),
            (1, "OnlySynthetic001"),
        ):
            control(sign_in)
            fields = [n for n in screen() if n.get("class") == "android.widget.EditText"]
            assert [f.get("password") for f in fields] == ["false", "true"]
            tap(fields[index])
            adb("shell", "input", "text", text)
            time.sleep(0.4)
            if "mInputShown=true" in adb("shell", "dumpsys", "input_method"):
                adb("shell", "input", "keyevent", "KEYCODE_BACK")
        tap(control(sign_in))
        expected = (
            "Check your connection and try again.",
            "The request timed out.",
            "The service is temporarily unavailable.",
        )
        for _ in range(12):
            nodes = screen()
            assert not any("Digital Health Card" in label(n) for n in nodes)
            if any(msg in label(n) for msg in expected for n in nodes):
                print(
                    "TEST ONLY unavailable backend error shown, workspace stayed locked"
                )
                break
        else:
            raise RuntimeError("Offline state not confirmed")
        adb("shell", "am", "force-stop", PACKAGE)


if __name__ == "__main__":
    main(*sys.argv[1:])
