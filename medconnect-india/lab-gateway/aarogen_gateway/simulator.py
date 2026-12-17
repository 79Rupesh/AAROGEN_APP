"""Standalone TEST ONLY fixture generator. No sockets or physical devices."""
import argparse
import time
from uuid import uuid4

from .protocol import PROFILES, parse


def message(barcode="BAR-0000000000", readings=(("FIXTURE", "11", "TEST"),), *,
            profile="ASTM-TEST-1", serial="TEST-ONLY-ANALYZER", external=None, version=1, stamp=None):
    h, s, r, end = PROFILES[profile]
    lines = [f"{h}|{profile}|TEST ONLY|{serial}|{external or uuid4().hex.upper()}|{version}|{stamp or int(time.time())}",
             f"{s}|{barcode}"]
    lines.extend(f"{r}|{code}|{value}|{unit if unit is not None else '~'}" for code, value, unit in readings)
    return ("\r".join([*lines, end + "|1"])).encode("ascii")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=tuple(PROFILES), default="HL7-TEST-1")
    args = cli.parse_args()
    frame = parse(message(profile=args.profile))
    print("TEST ONLY", frame.profile, len(frame.readings), "observation(s) validated, offline")
