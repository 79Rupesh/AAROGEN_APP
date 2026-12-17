"""TEST ONLY. Repeated AAROGEN startup trials, no screenshots or raw diagnostic output."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import time
from android007_measure import PACKAGE, ROOT, adb, shell, measure, stability_events, sample


def summary(values):
    values = sorted(x for x in values if x is not None)
    return {"n": len(values), "median": statistics.median(values) if values else None,
            "p95": values[(95*len(values)-1)//100] if values else None}


def run(count, apk_path=None, expected_sha=None):
    if "AAROGEN_TEST_ONLY_API30" not in adb("emu", "avd", "name"):
        raise RuntimeError("Dedicated test emulator required")
    path = Path(apk_path) if apk_path else (ROOT / "apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk")
    expected = expected_sha or "2c89b0c7a7ea56837b150ba4a9528bb874624e97d011976536ab9ae19ba24657"
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    installed = shell("pm", "path", PACKAGE).removeprefix("package:")
    if digest != expected or (
            shell("sha256sum", installed).split()[0] != digest):
        raise RuntimeError("Installed artifact differs from reviewed build")
    print("verified", digest, "trials", count, flush=True)
    rows = []
    errors = 0
    totals = {"am_anr": 0, "am_crash": 0}
    start = time.monotonic()
    for idx in range(count):
        begin = int(shell("date", "+%s"))
        row = {"trial": idx+1, "start": begin}
        try:
            row.update(measure())
        except (RuntimeError, subprocess.SubprocessError, ValueError, IndexError) as exc:
            row["error"] = type(exc).__name__
            if isinstance(exc, RuntimeError): row["cause"]=str(exc)[:80]
            errors += 1
        finally:
            row["events"] = stability_events(adb("logcat", "-b", "events", "-v", "epoch", "-d"), begin)
            for key in totals:
                totals[key] += row["events"][key]
            row["available_kib"] = sample(r"MemAvailable:\s+(\d+)", shell("cat", "/proc/meminfo"))
            print("RUN", json.dumps(row), flush=True)
            rows.append(row)
        if sum(totals.values()) >= 3 or errors >= 3:
            break
        time.sleep(1)
    shell("am", "force-stop", PACKAGE)
    stats = {k: summary([row.get(k) for row in rows]) for k in ("cold","warm","hot","ready_upper","warm_ready","hot_ready")}
    stats.update(seconds=round(time.monotonic()-start,2), errors=errors, events=totals,
                 peak_kib=max((n for r in rows for n in r.get("pss_kb",[]) if n),default=None))
    stats["missing_total_ms"] = {k:[r["trial"] for r in rows if r.get(k) is None] for k in ("cold","warm","hot")}
    stats["am_timeouts"]=[(r["trial"],a["requested"]) for r in rows for a in r.get("launches",[]) if a["am_status"]=="timeout"]
    stats["timing_complete"] = not stats["am_timeouts"] and not any(stats["missing_total_ms"].values())
    print("SUMMARY", json.dumps(stats))
    if errors or any(totals.values()) or any(stats[k]["n"] != count for k in ("ready_upper","warm_ready","hot_ready")):
        raise SystemExit(1)
    if not stats["timing_complete"]:
        raise SystemExit(2)  # activity timings incomplete, independently measured readiness succeeded


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=20, choices=range(1, 31))
    parser.add_argument("--apk", default=None)
    parser.add_argument("--sha256", default=None)
    args = parser.parse_args()
    run(args.runs, apk_path=args.apk, expected_sha=args.sha256)
