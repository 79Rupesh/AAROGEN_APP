"""Standalone TEST ONLY fixture generator. No sockets or physical devices."""
import argparse
import time
from uuid import uuid4

from .protocol import ORDERED, PROFILES, parse


def message(barcode="BAR-0000000000", readings=(("FIXTURE", "11", "TEST"),), *,
            profile="ASTM-TEST-1", serial="TEST-ONLY-ANALYZER", external=None, version=1, stamp=None,
            order=None, status="F"):
    h, s, r, end = PROFILES[profile]
    if (profile in ORDERED) != (order is not None) or (order is None and status != "F"):
        raise ValueError("Profile and order mismatch")
    external = uuid4().hex.upper() if external is None else external
    stamp = int(time.time()) if stamp is None else stamp
    lines = [f"{h}|{profile}|TEST ONLY|{serial}|{external}|{version}|{stamp}",
             f"{s}|{barcode}" + (f"|{order}" if order is not None else "")]
    suffix = f"|{status}" if order is not None else ""
    lines.extend(f"{r}|{code}|{value}|{unit if unit is not None else '~'}{suffix}" for code, value, unit in readings)
    return ("\r".join([*lines, end + "|1"])).encode("ascii")


def fixtures(profile):
    """Offline, reproducible TEST ONLY corpus. Scope and transport faults use the test runner."""
    options = dict(profile=profile, stamp=1700000000, external="A"*32)
    if profile in ORDERED:
        options["order"] = "00000000-0000-4000-8000-000000000001"
    raw = message(**options)
    return {"valid": raw, "duplicate": raw, "malformed": raw[:-1],
            "conflict": raw.replace(b"|11|", b"|12|"),
            "unknown_sample": message("BAR-FFFFFFFFFF", **{**options, "external":"B"*32}),
            "unknown_code": message(readings=(("UNKNOWN","11","TEST"),), **{**options, "external":"C"*32}),
            "wrong_device": message(serial="TEST-ONLY-OTHER", **{**options, "external":"D"*32})}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=tuple(PROFILES), default="HL7-TEST-1")
    args = cli.parse_args()
    frame = parse(fixtures(args.profile)["valid"])
    print("TEST ONLY", frame.profile, len(frame.readings), "observation(s) validated, offline")
