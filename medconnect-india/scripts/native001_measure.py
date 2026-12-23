"""TEST ONLY. Measure installed local artifacts on the designated API 30 AVD."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from xml.etree import ElementTree

import android007_measure as device


def blocked_screen():
    # The unconfigured artifact must stop at the configuration guard.
    for _ in range(5):
        raw = device.adb("exec-out", "uiautomator", "dump", "/dev/tty")
        match = re.search(r"<hierarchy.*?</hierarchy>", raw, re.DOTALL)
        if not match:
            continue
        nodes = ElementTree.fromstring(match[0]).iter("node")
        labels = [node.get("content-desc", "") + node.get("text", "") for node in nodes
                  if node.get("package") == device.PACKAGE]
        if any("Sign in" in label or "Digital Health Card" in label for label in labels):
            raise RuntimeError("Unexpected access on unconfigured build")
        if any("App configuration is unavailable." in label for label in labels):
            return
    raise RuntimeError("Could not verify configuration guard")


def guard_launch(expected, *flags):
    start = time.monotonic()
    raw = device.shell("am", "start", "-W", *flags, "-n", device.PACKAGE + "/.MainActivity")
    result = device.launch_record(raw, expected)
    blocked_screen()
    result["visible_upper_ms"] = round((time.monotonic() - start) * 1000)
    result["pss_kb"] = device.sample(r"TOTAL PSS:\s+(\d+)", device.shell("dumpsys", "meminfo", device.PACKAGE))
    return result


def guard_trial():
    device.shell("am", "force-stop", device.PACKAGE)
    cold = guard_launch("COLD")
    pid = device.shell("pidof", device.PACKAGE)
    if not pid.isdecimal():
        raise RuntimeError("Missing app process")
    stats = device.shell("dumpsys", "gfxinfo", device.PACKAGE)
    warm = guard_launch("WARM", "-f", "0x10008000")
    device.shell("input", "keyevent", "KEYCODE_HOME")
    time.sleep(3)
    hot = guard_launch("HOT")
    if device.shell("pidof", device.PACKAGE) != pid:
        raise RuntimeError("Activity process changed")
    return dict(launches=[cold, warm, hot],
                frames=device.sample(r"Total frames rendered: (\d+)", stats),
                jank=device.sample(r"Janky frames: (\d+)", stats))


def main(mode, apk, expected):
    if mode not in {"guard", "welcome"} or not re.fullmatch("[A-F0-9]{64}", expected):
        raise ValueError("Expected guard or welcome, test APK and uppercase SHA-256")
    device.SDK = Path(os.environ["ANDROID_HOME"])
    if device.adb("emu", "avd", "name").splitlines()[0] != "AAROGEN_TEST_ONLY_API30":
        raise RuntimeError("Unexpected AVD")
    with Path(apk).open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest().upper() != expected:
            raise RuntimeError("Unexpected file")
    package = device.shell("pm", "path", device.PACKAGE)
    match = re.fullmatch(r"package:(/data/app/[a-zA-Z0-9._=~/+-]+/base[.]apk)", package)
    if not match or device.shell("sha256sum", match[1]).split()[0].upper() != expected:
        raise RuntimeError("Unexpected installation")
    started = int(device.shell("date", "+%s"))
    try:
        for index in range(3):
            sample = guard_trial() if mode == "guard" else device.measure()
            print("TEST ONLY", mode, index + 1, json.dumps(sample), flush=True)
    finally:
        events = device.stability_events(device.adb("logcat", "-b", "events", "-v", "epoch", "-d"), started)
        print("TEST ONLY stability", json.dumps(events), flush=True)
        device.shell("am", "force-stop", device.PACKAGE)
    if any(events.values()):
        raise RuntimeError("Android stability event detected")


if __name__ == "__main__":
    main(*sys.argv[1:])
