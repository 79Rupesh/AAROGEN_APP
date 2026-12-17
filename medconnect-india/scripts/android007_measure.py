"""TEST ONLY. Compare two debug builds using one isolated AVD and no user data."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from xml.etree import ElementTree

DEVICE = "emulator-5556"
PACKAGE = "com.aarogen.health"
SDK = Path(os.environ["LOCALAPPDATA"])/"Android/Sdk"
ROOT = Path(__file__).resolve().parents[1]
BT = SDK/"build-tools/36.0.0"


def adb(*args):
    return subprocess.check_output([SDK/"platform-tools/adb.exe", "-s", DEVICE, *args],
                                   timeout=90, stderr=subprocess.STDOUT).decode(errors="replace").strip()


def shell(*args):
    return adb("shell", *args)


def sample(pattern, value):
    match = re.search(pattern, value)
    return int(match[1]) if match else None


def launch_record(raw, expected, same_process=True):
    """Keep am start timing separate from UI readiness and activity state."""
    status = re.search(r"(?m)^Status:\s*(\w+)", raw)
    state = re.search(r"(?m)^LaunchState:\s*(\w+)", raw)
    state = state[1] if state else "UNKNOWN"
    total = sample(r"(?m)^TotalTime:\s*(\d+)", raw)
    if not status or status[1] not in {"ok","timeout"} or not same_process:
        raise RuntimeError("Start failed or process changed")
    if state != expected and not (expected=="COLD" and state=="UNKNOWN" and total is None):
        raise RuntimeError("Unexpected activity state " + state)
    return {"state":state,"requested":expected,"am_status":status[1],"total_ms":total,
            "wait_ms": sample(r"(?m)^WaitTime:\s*(\d+)", raw),
            "missing": None if total is not None else "TotalTime omitted by activity manager"}


def launch(expected, *args, pid=None):
    start = time.perf_counter()
    raw = shell("am", "start", "-W", *args, "-n", PACKAGE+"/.MainActivity")
    result = launch_record(raw, expected, pid is None or shell("pidof", PACKAGE)==pid)
    result["command_ms"] = round((time.perf_counter()-start)*1000)
    for _ in range(6):
        raw = adb("exec-out", "uiautomator", "dump", "/dev/tty")
        xml = raw.partition("</hierarchy>")[0]
        if "<hierarchy" not in xml:
            continue
        nodes = ElementTree.fromstring(xml[xml.index("<hierarchy>"):]+"</hierarchy>") if "<hierarchy>" in xml else ElementTree.fromstring(xml[xml.index("<hierarchy "):]+"</hierarchy>")
        if any(n.get("package")==PACKAGE and n.get("enabled")=="true" and n.get("clickable")=="true"
               and "Sign in" in (n.get("content-desc","")+n.get("text","")) for n in nodes.iter("node")):
            break
    else:
        raise RuntimeError("Welcome not interactive")
    result["ready_upper_ms"] = round((time.perf_counter()-start)*1000)
    return result


def measure():
    shell("am", "force-stop", PACKAGE)
    if PACKAGE in shell("ps", "-A").split():
        raise RuntimeError("Cold start process still present")
    cold = launch("COLD")
    pid = shell("pidof", PACKAGE)
    if not pid.isdecimal():
        raise RuntimeError("Missing app process")
    def pss():
        return sample(r"TOTAL PSS:\s+(\d+)",shell("dumpsys","meminfo",PACKAGE))
    samples = [pss()]
    stats = shell("dumpsys","gfxinfo",PACKAGE)
    cpu = shell("dumpsys","cpuinfo")
    load = re.search(r"([0-9.]+)% \d+/com\.aarogen\.health:",cpu)
    warm = launch("WARM", "-f", "0x10008000", pid=pid)
    samples.append(pss())
    shell("input","keyevent","KEYCODE_HOME")
    def ticks():
        stat = shell("run-as",PACKAGE,"cat","/proc/"+pid+"/stat").split()
        return int(stat[13])+int(stat[14])
    try:
        before = ticks()
        time.sleep(3)
        background = ticks()-before
    except (subprocess.SubprocessError,ValueError,IndexError):
        background = None
    hot = launch("HOT", pid=pid)
    samples.append(pss())
    return dict(cold=cold["total_ms"], warm=warm["total_ms"], hot=hot["total_ms"],
                launches=[cold,warm,hot], ready_upper=cold["ready_upper_ms"],
                warm_ready=warm["ready_upper_ms"],hot_ready=hot["ready_upper_ms"],pss_kb=samples,
                frames=sample(r"Total frames rendered: (\d+)",stats),
                jank=sample(r"Janky frames: (\d+)",stats),
                cpu_pct=float(load[1]) if load else None, bg_ticks_3s=background)


def stability_events(log, started):
    # Return only counts. logcat -v epoch timestamps are from the device clock.
    counts = {"am_anr": 0, "am_crash": 0}
    for line in log.splitlines():
        timestamp = re.match(r"^\s*(\d+)(?:\.\d+)?\s", line)
        if not timestamp or int(timestamp[1]) < started:
            continue
        match = re.search(r"\b(am_anr|am_crash)\s*:\s*\[\d+,\d+," +
                          re.escape(PACKAGE) + r"(?:[:][^,]+)?,", line)
        if match:
            counts[match[1]] += 1
    return counts


def main(version):
    if version not in ("006","007") or "AAROGEN_TEST_ONLY_API30" not in adb("emu","avd","name"):
        raise RuntimeError("Designated test AVD required")
    if shell("getprop","sys.boot_completed")!="1":
        raise RuntimeError("Wait for AVD boot")
    apk=ROOT/("apps/android/build/verified/AAROGEN-ANDROID-"+version+"-debug.apk")
    with apk.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    if version=="006" and digest!="b30b2712de7a9b93c6678b1de404294d10db6747c5ef34aba4b682135492875d":
        raise RuntimeError("Unexpected baseline")
    print(adb("install","--no-streaming","-r",str(apk)).splitlines()[-1])
    remote=shell("pm","path",PACKAGE).removeprefix("package:")
    assert shell("sha256sum",remote).split()[0]==digest
    print(version,digest,apk.stat().st_size,shell("getprop","ro.product.cpu.abi"),
          shell("getprop","ro.build.version.sdk"),shell("getprop","ro.product.model"),
          shell("cat","/proc/meminfo").splitlines()[0],shell("wm","size"))
    started = int(shell("date", "+%s"))
    for i in range(3):
        print("SAMPLE",i,json.dumps(measure(),separators=(",",":")))
    print("apk_kb",shell("du","-k",remote).split()[0],"private_data_kb",shell("run-as",PACKAGE,"du","-sk",".").split()[0])
    events = stability_events(adb("logcat", "-b", "events", "-v", "epoch", "-d"), started)
    print("stability_events", json.dumps(events))
    print("crash_or_anr_markers", sum(events.values()))
    shell("am","force-stop",PACKAGE)
    if any(events.values()):
        raise RuntimeError("Review application ANR or crash events in this run")


if __name__ == "__main__":
    main(sys.argv[1])
