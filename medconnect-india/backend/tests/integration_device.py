"""TEST ONLY prebuilt emulator driver. No production target or trust-store changes."""
from base64 import b64encode
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from uuid import uuid4

from cryptography import x509


def folder():
    path = Path(os.environ["BIFIX_DEVICE_RUN"])
    if (not path.is_absolute() or path.resolve().parent != Path(tempfile.gettempdir()).resolve()
            or not re.fullmatch(r"aarogen-device-[a-f0-9]{32}", path.name)
            or path.resolve() != path):
        raise RuntimeError("Expected a dedicated temporary device directory")
    return path


def settings(root, pins):
    from integration_stage import ORIGIN
    return dict(AAROGEN_ENV="sandbox", AAROGEN_API_BASE_URL=ORIGIN,
                AAROGEN_BOOKING_BASE_URL=ORIGIN, AAROGEN_ANDROID003_FIXTURE_PORT="18443",
                BIFIX_ROOT=b64encode((root/"root.pem").read_bytes()).decode(),
                AAROGEN_SPKI_PINS=pins, BIFIX_PREBUILT="true", BIFIX_RESERVE="true",
                AAROGEN_CLINICAL005_LIVE="true",
                **{f"AAROGEN_ANDROID00{i}_LIVE": "true" for i in range(3, 8)})


def prepare():
    from integration_stage import issue
    root = folder()
    root.mkdir(mode=0o700)
    config = settings(root, issue(root))
    (root/"defines.json").write_text(json.dumps(config), encoding="utf-8")


def copy_tls(destination):
    if (os.environ.get("ENVIRONMENT") != "testing" or os.environ.get("BIFIX_HTTPS") != "1"
            or os.environ.get("AAROGEN_ANDROID005_EMULATOR") != "emulator-5556"):
        raise RuntimeError("Only the TEST ONLY staging emulator is allowed")
    root = folder()
    config = json.loads((root/"defines.json").read_text(encoding="utf-8"))
    pins = config["AAROGEN_SPKI_PINS"]
    if config != settings(root, pins):
        raise RuntimeError("Unexpected prebuilt test settings")
    cert = x509.load_pem_x509_certificate((root/"medconnect.crt").read_bytes())
    if datetime.now(timezone.utc) >= cert.not_valid_after_utc:
        raise RuntimeError("Rebuild the TEST ONLY APK with a fresh certificate")
    for name in ("medconnect.crt", "medconnect.key", "root.pem"):
        shutil.copyfile(root/name, destination/name)
    return pins


def exercise(device, payload, reserving, stack, defines, *, finance=None):
    """Launch a known debug APK twice, without compiling during a clinical flow."""
    package = "com.aarogen.health"
    mailbox = "cache/aarogen-lab002-18443.json"
    root = folder()
    expected = json.loads((root/"defines.json").read_text(encoding="utf-8"))
    if expected != defines | {"BIFIX_RESERVE":"true", "BIFIX_PREBUILT":"true"}:
        raise RuntimeError("Inconsistent Android test defines")

    def shell(*args, **options):
        return subprocess.run([*device, "shell", *args], capture_output=True, timeout=30, **options)

    package_path = shell("pm", "path", package, check=True).stdout.decode().strip()
    if not re.fullmatch(r"package:/data/app/[a-zA-Z0-9._=~/+-]+/base[.]apk", package_path):
        raise RuntimeError("Expected one installed test APK")
    digest = shell("sha256sum", package_path[8:], check=True).stdout.split()[0].decode()
    with (root/"device.apk").open("rb") as apk:
        if digest != hashlib.file_digest(apk, "sha256").hexdigest():
            raise RuntimeError("The installed test package has changed")
    nonce = uuid4().hex
    phase = finance or ("reserve" if reserving else "review")
    assert phase in {"reserve", "review", "pending", "recover", "receipt"}
    result = "cache/result-" + nonce
    shell("am", "force-stop", package, check=True)
    stack.callback(shell, "run-as", package, "rm", "-f", result, result+".tmp")
    data = json.loads(payload.read_bytes()) | dict(phase=phase, nonce=nonce)
    shell("-T", f"run-as {package} sh -c 'umask 077; cat > {mailbox}.tmp && mv {mailbox}.tmp {mailbox}'",
          input=json.dumps(data).encode(), check=True)
    print("TEST ONLY Android pinned HTTPS starting", phase, flush=True)
    try:
        began = time.monotonic()
        started = shell("am", "start", "-W", "-n", package+"/.MainActivity", check=True)
        for metric in re.findall(rb"(?:TotalTime|WaitTime): [0-9]+", started.stdout):
            print("TEST ONLY Android", phase, metric.decode(), flush=True)
        deadline = time.monotonic() + 360
        while time.monotonic() < deadline:
            status = shell("run-as", package, "cat", result)
            if status.returncode == 0:
                if status.stdout != (nonce+" PASS").encode():
                    raise RuntimeError("Android scenario failed: " + phase)
                print("TEST ONLY Android pinned HTTPS complete", phase,
                      "scenario ms", round((time.monotonic() - began)*1000), flush=True)
                memory = shell("dumpsys", "meminfo", package)
                pss = re.search(rb"TOTAL(?: PSS:)?\s+(\d+)", memory.stdout)
                if pss:
                    print("TEST ONLY Android PSS KiB", int(pss[1]), flush=True)
                return
            time.sleep(1)
        raise TimeoutError("Android scenario timed out: " + phase)
    finally:
        shell("am", "force-stop", package)
        shell("run-as", package, "rm", "-f", mailbox, mailbox+".tmp", result, result+".tmp")


if __name__ == "__main__":
    prepare()
