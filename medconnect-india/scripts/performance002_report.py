"""TEST ONLY. Prepare sanitized distributions, run ledger and stage tables on the private disk."""

import csv
import json
import math
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from check_gateway002_export import SENSITIVE
from performance001_report import digest, distributions, ledger, native

PREFIX = "AAROGEN_PERFORMANCE_002_"
LABEL = "AAROGEN-PERFORMANCE-002"
BASE = "AAROGEN-PERFORMANCE-001"
RUNS = {
    "host": "audit",
    "queue": "gateway",
    "failure": "pool",
    "browser": "web",
    "mixed": "mixed",
    "mixed2": "mixed",
    "mixed3": "mixed",
    "matched": "paired",
    "big": "tier2",
    "tier2": "tier2",
    "history1": "history",
    "history2": "history",
    "sustained": "endurance",
    **dict.fromkeys(("base", "base2", "before", "pooled", "joined", "confirm"), "paced"),
}


def artifacts(home):
    evidence = home / "performance-001" / (BASE + "-evidence.zip")
    with ZipFile(evidence) as z:
        assert not z.testzip()
        prior = json.loads(z.read("results.json"))["artifacts"]
    verified = {}
    for name, row in prior.items():
        assert Path(name).name == name and re.fullmatch(r"AAROGEN-[a-zA-Z0-9._-]+", name)
        candidates = [
            home / g / "packages" / name for g in ("release-001", "qa-final-001", "performance-001")
        ]
        (source,) = [f for f in candidates if f.is_file()]
        assert digest(source) == row["sha256"] and source.stat().st_size == row["bytes"]
        verified[name] = dict(
            path=source.relative_to(home).as_posix(), bytes=row["bytes"], sha256=row["sha256"]
        )
    return verified


def validate(data):
    raw = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False, sort_keys=True)
    if SENSITIVE.search(raw.encode()) or re.search(
        r"(?i)@|bearer |postgresql:|https?://|cookie|password|[a-f0-9]{8}-[a-f0-9]{4}-|-----BEGIN |[A-Z]:\\\\",
        raw,
    ):
        raise ValueError("Unexpected non-aggregate data")
    return raw + "\n"


def read_runs(folder):
    data = {}
    for tag, profile in RUNS.items():
        for file in sorted((folder / "results").glob(tag + "-*.json")):
            kind = file.stem[len(tag) + 1 :]
            if (
                re.fullmatch(r"(stage|minute)\d+", kind)
                and (folder / "results" / (tag + "-run.json")).exists()
            ):
                continue
            if not re.fullmatch(
                r"run|host|history|paired|pool|mixed|financial|verifier|https|browser|batch(100|500|1000)|(stage|minute)\d+",
                kind,
            ):
                raise ValueError("Unexpected output type")
            value = json.loads(file.read_text(encoding="utf8"))
            assert value["mode"] == "TEST ONLY"
            data[file.stem] = {"profile": profile, "utc": value["utc"], "result": value["result"]}
    return data


def tables(home):
    folder = home / "performance-002"
    dest = folder / "reports"
    dest.mkdir(exist_ok=True)
    data = read_runs(folder)
    runs = ledger(folder / "logs")
    record = dict(
        mode="TEST ONLY",
        data=data,
        runs=runs,
        artifacts=artifacts(home),
        noCompletionMarker=sorted(
            p.stem for p in (folder / "logs").glob("*.log") if not p.with_suffix(".exit").exists()
        ),
    )
    if (folder / "logs/gui.exit").exists():
        samples = native(home, folder / "logs")
        data["gui-current"] = samples.pop("windows")
        from performance001_report import log, stats

        measurements = log(folder / "logs/gui.log")
        data["gui-current"]["webViewStartMs"] = stats(
            [
                int(ms)
                for ms in re.findall(r"TEST ONLY local WebView started ms (\d+)", measurements)
            ]
        )
        data["historical"] = samples
    (dest / "results.json").write_text(validate(record), encoding="utf8")
    with (dest / (PREFIX + "BENCHMARKS.csv")).open("w", encoding="utf8", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(("metric", "n", "min", "median", "p90", "p95", "p99", "max"))
        for row in distributions(data):
            assert re.fullmatch("[A-Za-z][A-Za-z0-9_./-]+", row[0])
            assert all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in row[1:])
            w.writerow(row)

    def table(file, heading, cols, rows):
        def render(row):
            return "|" + "|".join(str(x) for x in row) + "|"

        lines = ["## " + heading, "", render(cols.split()), render(["---"] * len(cols.split()))]
        lines.extend(render(row) for row in rows)
        (dest / (file + ".md")).write_text("\n".join(lines) + "\n", encoding="utf8")

    table(
        "ledger",
        "Run ledger",
        "Run Exit Seconds Passed Failed/errors Skipped Deselected",
        (
            [r[k] for k in ("id", "exit", "seconds", "passed", "failed", "skipped", "deselected")]
            for r in runs
        ),
    )
    table(
        "artifacts",
        "Previously packaged files rechecked on D",
        "Relative-path Bytes SHA-256",
        (r.values() for r in record["artifacts"].values()),
    )
    for duration in (True, False):
        rows = []
        for tag, mode in RUNS.items():
            if mode != ("endurance" if duration else "paced"):
                continue
            for i, x in enumerate(
                data.get(tag + "-run", {}).get("result", {}).get("stages", []), 1
            ):
                p = x["profile"]
                t = x["requestMs"]
                rows.append(
                    [
                        tag + "." + str(i),
                        x["users"],
                        x["seconds"],
                        t["n"],
                        x["counts"].get("200", 0),
                        x["unexpected"],
                        x["rps"],
                        x["flowsPerMin"],
                        *(t.get(k, "—") for k in ("median", "p90", "p95", "p99", "maximum")),
                        x["hostCpuPct"],
                        x["after"]["rssMiB"],
                        p["minAvailableMiB"],
                        x["peakCheckedOut"],
                        p["newPhysical"],
                        x["waitingLocks"],
                        x["outboxRows"],
                        ", ".join(x["stop"]) or "clear",
                    ]
                )
        table(
            "minutes" if duration else "stages",
            "Measured intervals" if duration else "Measured reader stages",
            "Run.step Users Seconds N OK Unexpected RPS Flows/min p50 p90 p95 p99 Max CPU% RSS-MiB Free-min Pool-peak New Locks Outbox Stop",
            rows,
        )
    print("Profiles", len(data), "runs", len(runs), "pending", record["noCompletionMarker"])
    print("CSV", digest(dest / (PREFIX + "BENCHMARKS.csv")))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    tables(Path(sys.argv[1]).resolve(strict=True))
