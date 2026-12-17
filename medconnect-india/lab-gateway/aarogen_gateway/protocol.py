"""TEST ONLY, deliberately narrow read-only dialects. No vendor protocol claims."""
import hashlib
import re
from dataclasses import dataclass

MAX_FRAME = 4096
PROFILES = {"ASTM-TEST-1": ("H", "O", "R", "L"), "HL7-TEST-1": ("MSH", "SPM", "OBX", "END")}
SAMPLE = r"BAR-[A-F0-9]{10}"
CODE = r"[A-Z0-9][A-Z0-9_-]{0,31}"
UNIT = r"[A-Za-z0-9%./*^_-]{1,32}"
SERIAL = r"TEST-ONLY-[A-Z0-9_-]{1,48}"


@dataclass(frozen=True)
class Reading:
    code: str
    raw: str
    unit: str | None


@dataclass(frozen=True)
class Frame:
    profile: str
    serial: str
    external: str
    version: int
    timestamp: int
    barcode: str
    readings: tuple[Reading, ...]
    digest: str


def require(pattern: str, value: str) -> str:
    if not re.fullmatch(pattern, value):
        raise ValueError("INVALID_FIELD")
    return value


def parse(source: bytes) -> Frame:
    if not 0 < len(source) <= MAX_FRAME or not source.isascii() or source.count(b"\r") > 19:
        raise ValueError("FRAME_LIMIT")
    lines = source.decode("ascii").split("\r")
    if not 4 <= len(lines) <= 19:
        raise ValueError("INVALID_RECORDS")
    head = lines[0].split("|")
    if len(head) != 7 or head[1] not in PROFILES or head[2] != "TEST ONLY":
        raise ValueError("UNSUPPORTED_PROFILE")
    first, sample, obs, last = PROFILES[head[1]]
    if head[0] != first or not lines[1].startswith(sample + "|") or lines[-1] != last + "|1":
        raise ValueError("UNSUPPORTED_RECORD")
    barcode = require(SAMPLE, lines[1].split("|", 1)[1])
    values = []
    for line in lines[2:-1]:
        fields = line.split("|")
        if len(fields) != 4 or fields[0] != obs:
            raise ValueError("INVALID_OBSERVATION")
        code = require(CODE, fields[1])
        if any(r.code == code for r in values):
            raise ValueError("AMBIGUOUS_OBSERVATION")
        raw = require(r"-?(?:0|[1-9][0-9]{0,8})(?:[.][0-9]{1,6})?", fields[2])
        unit = None if fields[3] == "~" else require(UNIT, fields[3])
        values.append(Reading(code, raw, unit))
    return Frame(head[1], require(SERIAL, head[3]), require(r"[A-F0-9]{32}", head[4]),
                 int(require(r"[1-9][0-9]{0,6}", head[5])), int(require(r"[1-9][0-9]{9}", head[6])),
                 barcode, tuple(values), hashlib.sha256(source).hexdigest())
