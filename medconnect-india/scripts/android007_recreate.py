"""TEST ONLY. Compare Android warm launches after Back with CLEAR_TASK recreation."""
import json
import re
import time

from android007_measure import PACKAGE, adb, shell, sample, stability_events


def main():
    if "AAROGEN_TEST_ONLY_API30" not in adb("emu", "avd", "name"):
        raise RuntimeError("Test AVD required")
    apk = shell("pm", "path", PACKAGE).removeprefix("package:")
    if shell("sha256sum", apk).split()[0] not in {
        "2c89b0c7a7ea56837b150ba4a9528bb874624e97d011976536ab9ae19ba24657",
        "c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c",
    }:
        raise RuntimeError("Use only the reviewed synthetic build")
    started = int(shell("date", "+%s"))
    flags = ("am", "start", "-W", "-n", PACKAGE+"/.MainActivity")
    shell("am", "force-stop", PACKAGE)
    shell(*flags)
    failed = False
    try:
        for index in range(6):
            time.sleep(3)
            pid = shell("pidof", PACKAGE)
            begin = int(shell("date", "+%s"))
            shell("input", "keyevent", "KEYCODE_BACK")
            time.sleep(2)
            result = shell(*flags)
            state = re.search(r"LaunchState:\s+([A-Z]+)", result)
            events = adb("logcat", "-b", "events", "-v", "epoch", "-d")
            destroyed = any("wm_on_destroy_called" in line and PACKAGE in line and
                            int(line.strip().split(".")[0]) >= begin
                            for line in events.splitlines() if re.match(r"^\s*\d+\.", line))
            record = dict(cycle=index+1, android_state=state[1] if state else None,
                          same_process=shell("pidof", PACKAGE) == pid,
                          destroyed=destroyed, ms=sample(r"TotalTime: (\d+)",result))
            diagnostics=adb("logcat","-d","-v","epoch","--pid="+pid)
            record["plugin_errors"]=sum(
                1 for line in diagnostics.splitlines()
                if re.search("MissingPluginException|already registered with this FlutterEngine|RejectedExecutionException|Activity has leaked",line)
            )
            failed |= not (record["destroyed"] and record["same_process"] and not record["plugin_errors"])
            print(json.dumps(record),flush=True)
        counts=stability_events(adb("logcat","-b","events","-v","epoch","-d"),started)
        print("CONTROL",json.dumps(counts),flush=True)
        if failed or any(counts.values()):
            raise SystemExit(1)
    finally:
        shell("am", "force-stop", PACKAGE)


if __name__ == "__main__":
    main()
