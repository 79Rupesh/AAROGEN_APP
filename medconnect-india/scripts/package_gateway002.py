"""Create a deterministic TEST ONLY Python simulator zipapp, without bundling site packages."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT=Path(__file__).resolve().parents[1]/"lab-gateway"
FILES=("__init__.py","protocol.py","delivery.py","identity.py","simulator.py")


def build(output):
    with ZipFile(output,"x") as archive:
        archive.writestr(ZipInfo("__main__.py"),
                         "import runpy\nrunpy.run_module('aarogen_gateway.simulator',run_name='__main__')\n")
        for filename in FILES:
            name="aarogen_gateway/"+filename
            archive.writestr(ZipInfo(name),(ROOT/name).read_text(encoding="utf-8"))
        name="requirements-gateway002.lock"
        archive.writestr(ZipInfo(name),(ROOT/name).read_text(encoding="utf-8"))
    with ZipFile(output) as archive:
        if archive.testzip():
            raise RuntimeError("Archive integrity failure")
    print(output.name,output.stat().st_size,sha256(output.read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    build(parser.parse_args().output)
