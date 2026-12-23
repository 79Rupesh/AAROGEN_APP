"""Verify the baseline, package the reviewed TEST ONLY backend inputs and seal the handover."""

from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from check_gateway002_export import check, SENSITIVE
from export_clean_source import export_source, _PERF2_CSV, _REVIEWED_CSV
from performance001_report import digest, ROOT, DOC, ledger
from performance002_report import BASE, LABEL, PREFIX, artifacts, read_runs, validate

REQUIRED = """AUDIT RESOURCE_BASELINE BOTTLENECK_ANALYSIS DATABASE REDIS_ACCEPTANCE LOAD_TEST
 CONCURRENCY ENDURANCE ANDROID WINDOWS WEB GATEWAY CAPACITY_PLAN DEFECT_REGISTER TEST_REPORT
 REMAINING_WORK CLOSURE""".split()


def backend_archive(new, output):
    """Pure source package. Never package settings, fixtures, exports or private data."""
    prefix = ROOT.name + "/backend/"
    with ZipFile(output, "x", ZIP_DEFLATED) as dest:
        for full in sorted(new.namelist()):
            if not full.startswith(prefix):
                continue
            path = full[len(prefix) :]
            if path in ("requirements.txt", "alembic.ini", "alembic/script.py.mako") or (
                path.startswith(("app/", "alembic/")) and path.endswith((".py", ".sql"))
            ):
                dest.writestr("backend/" + path, new.read(full))
    with ZipFile(output) as z:
        assert not z.testzip()
        for filename in (
            "backend/app/api/deps.py",
            "backend/app/api/v1/finance.py",
            "backend/alembic.ini",
            "backend/requirements.txt",
            "backend/app/main.py",
        ):
            assert z.read(filename) == (ROOT / filename).read_bytes()
        assert any("0037" in f for f in z.namelist())


def assemble(home):
    folder = home / "performance-002"
    docs = [DOC / (PREFIX + name + ".md") for name in REQUIRED] + [ROOT / _PERF2_CSV]
    assert len(docs) == 18 and digest(ROOT / _PERF2_CSV) == _REVIEWED_CSV[_PERF2_CSV]
    before = home / (BASE + "-source.zip")
    assert digest(before) == "76595d75312a6bb4877b5b8e9929dd67e38f9029dc63581c86219877eaf2af0d"
    assert (
        digest(home / "performance-001" / (BASE + "-evidence.zip"))
        == "2269825e3a4b549cd73dc853957afcf78766734620a2e4406deb6427bd080d5b"
    )
    result = folder / "reports/results.json"
    record = json.loads(result.read_text(encoding="utf8"))
    assert record["mode"] == "TEST ONLY" and not record["noCompletionMarker"]
    assert record["runs"] == ledger(folder / "logs") and record["artifacts"] == artifacts(home)
    assert all(record["data"][key] == val for key, val in read_runs(folder).items())
    validate(record)
    source = home / (LABEL + "-source.zip")
    evidence = folder / (LABEL + "-evidence.zip")
    package = folder / (LABEL + "-backend-TEST-ONLY.zip")
    sidecar = Path(str(source) + ".sha256")
    index = folder / "SHA256SUMS.txt"
    for p in (source, evidence, package, index, sidecar):
        if p.exists():
            raise FileExistsError(p)
    with TemporaryDirectory(dir=folder) as scratch:
        tmp = Path(scratch)
        candidate = tmp / source.name
        count, total = export_source(ROOT, candidate)
        assert count == total
        check(candidate)
        with ZipFile(candidate) as new, ZipFile(before) as old:
            baseline = set(old.namelist())
            current = set(new.namelist())
            assert len(baseline) == 1776 and len(current) == total and not baseline - current
            assert not new.testzip() and not old.testzip()
            diff = dict(
                added=sorted(current - baseline),
                modified=sorted(k for k in baseline if old.read(k) != new.read(k)),
            )
            for name in diff["added"] + diff["modified"]:
                assert new.read(name) == (ROOT.parent / name).read_bytes()
            for path in [
                *docs,
                DOC / "AAROGEN_PROJECT_CURRENT_STATUS.md",
                DOC / "AAROGEN_DEVELOPMENT_CHECKPOINT.md",
                Path(__file__).resolve(),
            ]:
                assert new.read(path.relative_to(ROOT.parent).as_posix()) == path.read_bytes()
            backend_archive(new, tmp / package.name)
        with ZipFile(tmp / evidence.name, "x", ZIP_DEFLATED) as z:
            for p in docs + [result]:
                data = p.read_bytes()
                if SENSITIVE.search(data):
                    raise ValueError("Review evidence " + p.name)
                z.writestr(p.name, data)
            z.writestr("source-delta.json", validate(diff))
            z.writestr(
                "packaging.json",
                validate(
                    {
                        p.name: dict(bytes=p.stat().st_size, sha256=digest(p))
                        for p in (candidate, tmp / package.name)
                    }
                ),
            )
        with ZipFile(tmp / evidence.name) as z:
            assert not z.testzip() and len(z.namelist()) == 21
        for path in (source, evidence, package):
            original = tmp / path.name
            with path.open("xb") as out:
                out.write(original.read_bytes())
            assert digest(path) == digest(original)
    with sidecar.open("x", encoding="ascii") as out:
        out.write(digest(source) + "  " + source.name + "\n")
    with index.open("x", encoding="ascii") as out:
        for p in (source, evidence, package):
            out.write(digest(p) + "  " + p.relative_to(home).as_posix() + "\n")
    for line in index.read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        path = home / name
        assert digest(path) == expected
        with ZipFile(path) as z:
            assert not z.testzip()
        print(name, path.stat().st_size, expected)
    print(total, "inputs", len(diff["added"]), "added", len(diff["modified"]), "modified")
    print("TEST ONLY. Production blocked.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    assemble(Path(sys.argv[1]).resolve(strict=True))
