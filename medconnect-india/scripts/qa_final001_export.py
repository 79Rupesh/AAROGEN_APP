"""Assemble reviewed QA-FINAL-001 source and sanitized evidence. Never update RELEASE-001."""
import argparse
from hashlib import file_digest, sha256
from pathlib import Path
import json
from zipfile import ZipFile, ZIP_DEFLATED
from check_gateway002_export import check, SENSITIVE
from export_clean_source import export_source, _QA_MATRIX, _QA_MATRIX_SHA256

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "AAROGEN_QA_FINAL_001_"
LABEL = "AAROGEN-QA-FINAL-001"


def digest(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def assemble(home):
    qa = home / "qa-final-001"
    docs = sorted((ROOT/"documentation").glob(PREFIX+"*"))
    source = home / f"{LABEL}-source.zip"
    report = qa / f"{LABEL}-evidence.zip"
    index = qa / "SHA256SUMS.txt"
    sidecar = Path(str(source)+".sha256")
    for f in (source, report, index, sidecar):
        if f.exists():
            raise FileExistsError(f)
    assert len(docs)==16 and digest(ROOT/_QA_MATRIX)==_QA_MATRIX_SHA256
    inventory=json.loads((ROOT/f"documentation/{PREFIX}SCREEN_INVENTORY.json").read_text(encoding="utf8"))
    for row in inventory["screens"]:
        assert digest(ROOT/row["source"])==row["source_sha256"],row["source"]
    packages=[qa/"packages"/name for name in (
        "AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R3-TEST-ONLY.zip",
        "AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R3-TEST-ONLY.zip",
        "AAROGEN-Vite-0.1.0-QA-FINAL-001-LAB-R3-TEST-ONLY.zip",
        "AAROGEN-Next-0.1.0-QA-FINAL-001-TEST-ONLY.zip",
    )]
    for p in packages:
        with ZipFile(p) as z:
            assert not z.testzip()
    records=json.loads((qa/"reports/qa-runs.json").read_text(encoding="utf8"))
    assert all(digest(home/"logs"/f"qaf1-{r['id']}.log")==r["sha256"] for r in records)
    count,total=export_source(ROOT,source)
    assert count==total
    check(source)
    previous=home/"AAROGEN-RELEASE-001-source.zip"
    assert digest(previous)=="544a053ce4fb1b32319fa986699043fd523e8c1e0c71e0d6debdf1c8ee766578"
    with ZipFile(source) as z, ZipFile(previous) as old:
        assert not z.testzip() and len(z.namelist())==total
        for file in docs+[ROOT/"documentation/AAROGEN_PROJECT_CURRENT_STATUS.md",ROOT/_QA_MATRIX]:
            assert z.read(file.relative_to(ROOT.parent).as_posix())==file.read_bytes()
        original=set(old.namelist())
        current=set(z.namelist())
        assert not original-current, sorted(original-current)
        diff={"added":sorted(current-original),"modified":sorted(
            n for n in original if sha256(z.read(n)).digest()!=sha256(old.read(n)).digest())}
        for name in diff["added"]+diff["modified"]:
            assert z.read(name)==(ROOT.parent/name).read_bytes()
    with ZipFile(report,"x",compression=ZIP_DEFLATED,compresslevel=6) as z:
        for path in docs + [qa/"reports/qa-runs.json",qa/"reports/qa-api.json",
                            qa/"reports/qa-contracts/api-routes.csv"]:
            data=path.read_bytes()
            if SENSITIVE.search(data):
                raise ValueError("Unexpected sensitive content")
            z.writestr(path.name,data)
        z.writestr("source-delta.json",json.dumps(diff,indent=2))
    with ZipFile(report) as z:
        assert not z.testzip() and len(z.namelist())==20
    with sidecar.open("x",encoding="ascii") as s:
        s.write(digest(source)+"  "+source.name+"\n")
    with index.open("x",encoding="ascii") as out:
        for f in [source,report,*packages]:
            result=digest(f)
            out.write(result+"  "+f.relative_to(home).as_posix()+"\n")
            print(f.name,f.stat().st_size,result)
    print(total,"source files",len(diff["added"]),"added",len(diff["modified"]),"modified")
    for line in index.read_text(encoding="ascii").splitlines():
        expected,path=line.split("  ",1)
        assert digest(home/path)==expected
    print("TEST ONLY. CRC and SHA-256 verified. Production BLOCKED.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("storage",type=Path)
    assemble(parser.parse_args().storage.resolve(strict=True))
