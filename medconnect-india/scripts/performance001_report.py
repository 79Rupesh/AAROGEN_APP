"""Summarize performance-001 local TEST ONLY runs. No raw logs or request bodies."""

from collections import Counter
import csv
from hashlib import file_digest
import json
import math
from pathlib import Path
import re
import statistics
import sys
from zipfile import ZipFile

from qa_final001_report import results

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "AAROGEN_PERFORMANCE_001_"
DOC = ROOT / "documentation"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def log(path):
    data = path.read_bytes()
    return data.decode("utf16" if data.startswith(b"\xff\xfe") else "utf8", errors="replace")


def stats(values):
    a = sorted(values)
    if not a:
        return dict(n=0)
    return dict(
        n=len(a),
        minimum=a[0],
        median=statistics.median(a),
        p90=a[math.ceil(0.9 * len(a)) - 1],
        p95=a[math.ceil(0.95 * len(a)) - 1],
        p99=a[math.ceil(0.99 * len(a)) - 1],
        maximum=a[-1],
    )


def native(home, runs):
    prior = home / "logs"
    text = log(prior / "r01-guard.log")
    assert "END guard exit=0" in text
    trials = [json.loads(m) for m in re.findall(r"TEST ONLY guard \d+ (\{[^\r\n]+\})", text)]
    assert len(trials) == 3
    android = {
        s: {
            k: stats(
                [
                    r[k]
                    for t in trials
                    for r in t["launches"]
                    if r["requested"] == s and r.get(k) is not None
                ]
            )
            for k in ("total_ms", "visible_upper_ms", "pss_kb")
        }
        for s in ("COLD", "WARM", "HOT")
    }
    android.update(frames=sum(t["frames"] for t in trials), jank=sum(t["jank"] for t in trials))
    combo = log(prior / "qaf1-combo.log")
    assert "END combo exit=0" in combo

    def numbers(pattern, source):
        return stats([int(i) for i in re.findall(pattern, source)])

    out = {
        "releaseGuard": android,
        "qaAndroidDebug": {
            "launchMs": numbers(r"Android \w+ TotalTime: (\d+)", combo),
            "pssKiB": numbers(r"Android PSS KiB (\d+)", combo),
        },
    }
    for key, path in [("qaWindows", prior / "qaf1-gui.log"), ("windows", runs / "gui.log")]:
        if path.exists():
            data = log(path)
            out[key] = {
                name: numbers(p, data)
                for name, p in [
                    ("actionsMs", r"TEST ONLY action ms \w+ (\d+)"),
                    ("mainBytes", r"native RSS bytes (\d+)"),
                    ("childrenBytes", r"children RSS sum (\d+)"),
                    ("loginUpperMs", r"login UI upper bound ms (\d+)"),
                    ("domMs", r"login DOM ms (\d+)"),
                    ("interactiveMs", r"interactive ms (\d+)"),
                ]
            }
    return out


def packages(home):
    out = {}
    for group in ("release-001", "qa-final-001", "performance-001"):
        for path in sorted((home / group / "packages").iterdir()):
            if not path.name.startswith("AAROGEN-") or "Evidence" in path.name:
                continue
            data = dict(bytes=path.stat().st_size, sha256=digest(path))
            if path.suffix in (".zip", ".aab", ".apk", ".pyz"):
                with ZipFile(path) as z:
                    assert not z.testzip()
                    if path.suffix == ".apk":
                        sizes = Counter()
                        images = Counter()
                        for member in z.infolist():
                            name = member.filename
                            groupname = (
                                name.split("/")[1]
                                if name.startswith("lib/")
                                else "fonts"
                                if name.endswith((".ttf", ".otf"))
                                else "dex"
                                if name.endswith(".dex")
                                else "other"
                            )
                            sizes[groupname] += member.compress_size
                            if name.endswith((".png", ".jpg", ".webp")):
                                images[(member.CRC, member.file_size)] += 1
                        data.update(
                            compressed=dict(sizes),
                            possibleImageDuplicates=sum(n - 1 for n in images.values()),
                        )
                    if path.name.startswith("AAROGEN-Vite"):
                        files = [f for f in z.infolist() if f.filename.endswith(".js")]
                        data["allJsBytes"] = sum(f.file_size for f in files)
                        data["scriptCount"] = len(files)
            out[path.name] = data
    return out


def ledger(folder):
    rows = []
    for file in sorted(folder.glob("*.exit"), key=lambda p: p.stat().st_mtime):
        key, code, seconds = re.fullmatch(
            r"END ([A-Za-z0-9]+) exit=(-?\d+) elapsed=(\d+)s", file.read_text().strip()
        ).groups()
        assert key == file.stem
        body = file.with_suffix(".log")
        content = re.sub(r"\x1b\[[;\d]*m", "", log(body))
        values = results(content)
        rows.append(
            dict(
                id=key,
                exit=int(code),
                seconds=int(seconds),
                passed=values[0],
                failed=values[1],
                skipped=values[2],
                deselected=values[3],
                sha256=digest(body),
            )
        )
    return rows


def distributions(node, prefix=""):
    if isinstance(node, list):
        for i, r in enumerate(node):
            yield from distributions(r, prefix + f".{i + 1}")
    if isinstance(node, dict):
        if "p95" in node:
            yield [
                prefix,
                *[node[k] for k in ("n", "minimum", "median", "p90", "p95", "p99", "maximum")],
            ]
        else:
            for name, val in sorted(node.items()):
                yield from distributions(val, prefix + "." + name if prefix else name)


def collect(home):
    folder = home / "performance-001"
    dest = folder / "reports"
    dest.mkdir(exist_ok=True)
    data = {}
    for stem in (
        "before-history",
        "after-history",
        "paced-run",
        "soak-run",
        "money-finance",
        "micro-components",
        "edge-before",
        "edge-after",
        "alternated-paired",
        "solo-run",
        "quiet-run",
        "renewed-run",
    ):
        file = folder / "results" / (stem + ".json")
        if file.exists():
            item = json.loads(file.read_text(encoding="utf8"))
            assert item["mode"] == "TEST ONLY"
            data[stem] = item
    data["native"] = native(home, folder / "logs")
    unfinished = []
    for path in (folder / "logs").glob("*.log"):
        if not path.with_suffix(".exit").is_file():
            unfinished.append(dict(id=path.stem, sha256=digest(path)))
    summary = dict(
        mode="TEST ONLY", data=data, artifacts=packages(home), runs=ledger(folder / "logs")
    )
    summary["noCompletionMarker"] = sorted(unfinished, key=lambda item: item["id"])
    raw = json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True)
    if re.search(
        r"(?i)@|bearer |postgresql:|https?://|cookie|password|(?:[a-f0-9]{8}-){1}[a-f0-9]{4}-", raw
    ):
        raise ValueError("Review non-aggregate evidence")
    (dest / "results.json").write_text(raw + "\n", encoding="utf8")
    with (dest / (PREFIX + "BENCHMARKS.csv")).open("w", newline="", encoding="utf8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["metric", "n", "min", "median", "p90", "p95", "p99", "max"])
        for row in distributions(data):
            assert re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.\-/]+", row[0])
            assert all(type(x) in (int, float) and math.isfinite(x) for x in row[1:])
            writer.writerow(row)
    print("Aggregate profiles", len(data), "completed runs", len(summary["runs"]))
    return summary, dest


def tables(home):
    summary, dest = collect(home)

    def write(title, lines):
        (dest / (title + ".md")).write_text("\n".join(lines) + "\n", encoding="utf8")

    lines = [
        "## Execution ledger",
        "",
        "Private logs on D under performance-001/logs. The JSON records SHA-256 for each log. Counts are local to each invocation and can overlap. A dash indicates no test summary. Exit codes alone do not mean that load budgets passed.",
        "",
        "|Run|Exit|Seconds|Passed|Failed or errors|Skipped|Deselected|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary["runs"]:
        lines.append("|{id}|{exit}|{seconds}|{passed}|{failed}|{skipped}|{deselected}|".format(**r))
    write("ledger", lines)
    lines = [
        "## Package inventory",
        "",
        "Sizes in bytes. Android 0.10.6+18 carries a test signer. Windows 0.4.8 is unsigned. Web ZIPs and the gateway Python archive are unsigned. Hashes and archive CRCs check file integrity only. See the earlier release and QA manifests for build configuration, installation scope and previous approvals.",
        "",
        "|Artifact|Bytes|SHA-256|",
        "|---|---:|---|",
    ]
    for name, item in summary["artifacts"].items():
        lines.append(f"|{name}|{item['bytes']}|{item['sha256']}|")
    write("artifacts", lines)

    def result(name):
        return summary["data"][name]["result"]

    a, b = result("before-history"), result("after-history")
    comparisons = [("separate runs", a["cases"], b["cases"])]
    if "alternated-paired" in summary["data"]:
        pairs = result("alternated-paired")["cases"]
        comparisons.append(
            (
                "alternating",
                *[
                    {k: v[variant] for k, v in pairs.items()}
                    for variant in ("baseline", "optimized")
                ],
            )
        )
    lines = [
        "## Report list comparison",
        "",
        "Each pair of columns gives the baseline and optimized values. Times are milliseconds. Positive saving means a lower median. Small samples make the tail measures sensitive to single requests.",
        "",
        "|Protocol|Rows|Measure|n each|Median before|Median after|Saving|p95 before|p95 after|",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, left, right in comparisons:
        for count in ("60", "1", "0"):
            for key in ("requestMs", "queries", "sqlMs", "connectionMs", "bytes"):
                u, v = left[count][key], right[count][key]
                saving = 100 * (1 - v["median"] / u["median"])
                lines.append(
                    f"|{label}|{count}|{key}|{u['n']}|{u['median']}|{v['median']}|{saving:.2f}%|{u['p95']}|{v['p95']}|"
                )
    write("backend", lines)
    lines = [
        "## Query plan samples",
        "",
        "EXPLAIN followed by eight EXPLAIN ANALYZE calls with buffers. Plan nodes and block counts refer to the last sample. These are subqueries representing the access patterns. Total request SQL and connection occupancy are in the backend report.",
        "",
        "|Run|Query|Rows|Median ms|p95 ms|Shared hits / reads|Plan|",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for tag, profile in [("before", a), ("after", b)]:
        for name, plan in profile["plans"].items():
            v = plan["executionMs"]
            lines.append(
                f"|{tag}|{name}|{plan['rows']}|{v['median']}|{v['p95']}|{plan['sharedHits']} / {plan['sharedReads']}|{' → '.join(plan['nodes'])}|"
            )
    write("plans", lines)
    lines = [
        "## Edge comparison",
        "",
        "|Target|Measure|n before / after|Median before|Median after|p95 before|p95 after|",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    a, b = result("edge-before"), result("edge-after")
    for target in ("vite", "next", "/api/v1/ready", "/nest-health"):
        for field in (
            ["requestMs"]
            if target.startswith("/")
            else [
                "resources",
                "scripts",
                "jsTransferBytes",
                "jsDecodedBytes",
                "ttfbMs",
                "fcpMs",
                "loadMs",
                "lcpMs",
                "maxShiftWindow",
                "registerMs",
                "eventProxyMs",
            ]
        ):
            stats2 = [
                x[target] if field == "requestMs" else x[target].get(field, {}) for x in [a, b]
            ]
            lines.append(
                f"|{target}|{field}|"
                + " / ".join(str(t.get("n", 0)) for t in stats2)
                + "|"
                + "|".join(str(t.get(k, "—")) for k in ("median", "p95") for t in stats2)
                + "|"
            )
    write("web", lines)
    lines = [
        "## Interval samples",
        "",
        "Every row is one measured stage or 60 paced workflows. The polling interval, scheduling and server time can extend elapsed wall time. Process CPU uses one logical core as 100%. RSS and handles are end snapshots.",
        "",
        "|Run / interval|Users|Seconds|Requests|RPS|Flows/min|Median ms|p95 ms|p99 ms|Host CPU %|Process CPU %|RSS MiB|Handles|Pool peak / end|DB sessions|Blocked locks|Notice depth|Unexpected|Guard|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---|",
    ]
    for profile in ("paced-run", "soak-run", "solo-run", "quiet-run", "renewed-run"):
        if profile not in summary["data"]:
            continue
        for i, r in enumerate(result(profile)["stages"], 1):
            t = r["requestMs"]
            vals = [
                profile + " " + str(i),
                r["users"],
                r["seconds"],
                t["n"],
                r["rps"],
                r["flowsPerMin"],
                t["median"],
                t["p95"],
                t["p99"],
                r["hostCpuPct"],
                r["processCorePct"],
                r["after"]["rssMiB"],
                r["after"]["handles"],
                f"{r['peakCheckedOut']} / {r['endCheckedOut']}",
                r["connections"],
                r["waitingLocks"],
                r["outboxRows"],
                r["unexpected"],
                ", ".join(r["stop"]) or "clear",
            ]
            lines.append("|" + "|".join(map(str, vals)) + "|")
    write("intervals", lines)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Reporting requires assertions")
    tables(Path(sys.argv[1]).resolve(strict=True))
