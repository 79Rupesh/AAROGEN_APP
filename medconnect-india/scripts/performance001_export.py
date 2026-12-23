"""Create immutable TEST ONLY performance handover from reviewed inputs."""

from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from check_gateway002_export import check, SENSITIVE
from export_clean_source import export_source, _PERF_CSV, _REVIEWED_CSV
from performance001_report import digest, ROOT, PREFIX, DOC

LABEL = "AAROGEN-PERFORMANCE-001"


def assemble(home):
    folder = home / "performance-001"
    docs = [
        DOC / (PREFIX + name + ".md")
        for name in (
            "AUDIT",
            "BASELINE",
            "BACKEND",
            "DATABASE",
            "CACHE",
            "ANDROID",
            "WINDOWS",
            "WEB",
            "GATEWAY",
            "LOAD_TEST",
            "STABILITY",
            "CAPACITY_PLAN",
            "MONITORING",
            "DEFECT_REGISTER",
            "TEST_REPORT",
            "REMAINING_WORK",
            "CLOSURE",
        )
    ]
    docs += [ROOT / _PERF_CSV]
    assert all(p.is_file() for p in docs)
    assert digest(ROOT / _PERF_CSV) == _REVIEWED_CSV[_PERF_CSV]
    before = home / "AAROGEN-QA-FINAL-001-source.zip"
    assert digest(before) == "acaf9654be12b4175bfd19bd95b8ab31c0fdc5f7b2da01ca71ce62b1d086e2b0"
    result = folder / "reports/results.json"
    record = json.loads(result.read_text(encoding="utf8"))
    assert record["mode"] == "TEST ONLY"
    assert all(digest(folder / "logs" / (r["id"] + ".log")) == r["sha256"] for r in record["runs"])
    packages = [
        folder / "packages" / f"AAROGEN-Vite-0.1.0-PERFORMANCE-001-{mode}-TEST-ONLY.zip"
        for mode in ("STANDARD", "PHR", "LAB")
    ]
    for path in packages:
        assert digest(path) == record["artifacts"][path.name]["sha256"]
        with ZipFile(path) as archive:
            assert not archive.testzip() and "index.html" in archive.namelist()
    source = home / (LABEL + "-source.zip")
    evidence = folder / (LABEL + "-evidence.zip")
    index = folder / "SHA256SUMS.txt"
    sidecar = Path(str(source) + ".sha256")
    for file in (source, evidence, index, sidecar):
        if file.exists():
            raise FileExistsError(file)
    with TemporaryDirectory(dir=folder) as tmp:
        candidate = Path(tmp) / source.name
        count, total = export_source(ROOT, candidate)
        assert count == total
        check(candidate)
        with ZipFile(candidate) as new, ZipFile(before) as old:
            baseline = set(old.namelist())
            current = set(new.namelist())
            assert len(current) == total and not baseline - current
            diff = {
                "added": sorted(current - baseline),
                "modified": sorted(name for name in baseline if old.read(name) != new.read(name)),
            }
            for name in diff["added"] + diff["modified"]:
                assert new.read(name) == (ROOT.parent / name).read_bytes()
            for path in [*docs, DOC / "AAROGEN_PROJECT_CURRENT_STATUS.md"]:
                assert new.read(path.relative_to(ROOT.parent).as_posix()) == path.read_bytes()
        report = Path(tmp) / evidence.name
        with ZipFile(report, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for file in docs + [result]:
                data = file.read_bytes()
                if SENSITIVE.search(data):
                    raise ValueError("Review aggregate evidence")
                archive.writestr(file.name, data)
            archive.writestr("source-delta.json", json.dumps(diff, indent=2))
        with ZipFile(report) as archive:
            assert not archive.testzip() and len(archive.namelist()) == 20
        for temp, output in [(candidate, source), (report, evidence)]:
            with output.open("xb") as out:
                out.write(temp.read_bytes())
            assert digest(output) == digest(temp)
    with sidecar.open("x", encoding="ascii") as out:
        out.write(digest(source) + "  " + source.name + "\n")
    with index.open("x", encoding="ascii") as out:
        for path in [source, evidence, *packages]:
            out.write(digest(path) + "  " + path.relative_to(home).as_posix() + "\n")
    for line in index.read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        file = home / name
        assert digest(file) == expected
        with ZipFile(file) as z:
            assert not z.testzip()
        print(file.name, file.stat().st_size, expected)
    print(total, "files", len(diff["added"]), "added", len(diff["modified"]), "modified")
    print("TEST ONLY. Production blocked.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    assemble(Path(sys.argv[1]).resolve(strict=True))
