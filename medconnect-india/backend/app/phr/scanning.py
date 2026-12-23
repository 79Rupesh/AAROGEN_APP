"""Sandbox scanner contracts. Only an explicit clean verdict can permit release."""

import base64
import hashlib
import json
import secrets
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import socket
import struct
from enum import StrEnum
from typing import Callable

import httpx

from app.phr.object_store import https_endpoint


class Verdict(StrEnum):
    PENDING = "PENDING"
    CLEAN = "CLEAN"
    INFECTED = "INFECTED"
    UNAVAILABLE = "UNAVAILABLE"


Scanner = Callable[[bytes], Verdict]


def scan(scanner: Scanner | None, data: bytes) -> Verdict:
    try:
        return Verdict(scanner(data)) if scanner else Verdict.UNAVAILABLE
    except Exception:
        return Verdict.UNAVAILABLE


class ClamAV:
    def __init__(self, socket_path: str, timeout: float = 10):
        self.path, self.timeout = socket_path, timeout

    def __call__(self, data: bytes) -> Verdict:
        with socket.socket(getattr(socket, "AF_UNIX"), socket.SOCK_STREAM) as sock:
            sock.settimeout(self.timeout)
            sock.connect(self.path)
            sock.sendall(b"zINSTREAM\0")
            for offset in range(0, len(data), 65536):
                chunk = data[offset : offset + 65536]
                sock.sendall(struct.pack("!I", len(chunk)) + chunk)
            sock.sendall(bytes(4))
            with sock.makefile("rb") as reader:
                reply = bytearray()
                while len(reply) < 1024:
                    byte = reader.read(1)
                    if not byte:
                        return Verdict.UNAVAILABLE
                    if byte == b"\0":
                        break
                    reply.extend(byte)
                else:
                    return Verdict.UNAVAILABLE
            if reply == b"stream: OK":
                return Verdict.CLEAN
            if reply.startswith(b"stream: ") and reply.endswith(b" FOUND"):
                return Verdict.INFECTED
            return Verdict.UNAVAILABLE


class CloudScanner:
    """Private HTTPS verdict service; inject a certificate-verifying, authenticated client."""

    def __init__(
        self, client: httpx.Client, endpoint: str, verdict_key: Ed25519PublicKey
    ):
        https_endpoint(endpoint)
        self.client, self.endpoint, self.verdict_key = client, endpoint, verdict_key

    def __call__(self, data: bytes) -> Verdict:
        challenge = secrets.token_hex(24)
        with self.client.stream(
            "POST",
            self.endpoint,
            content=data,
            headers={
                "Content-Type": "application/octet-stream",
                "X-Scan-Challenge": challenge,
            },
            follow_redirects=False,
            timeout=10,
        ) as response:
            response.raise_for_status()
            reply = bytearray()
            for chunk in response.iter_bytes(4096):
                if len(reply) + len(chunk) > 8192:
                    return Verdict.UNAVAILABLE
                reply.extend(chunk)
        body = json.loads(reply)
        if body.get("sha256") != hashlib.sha256(data).hexdigest():
            return Verdict.UNAVAILABLE
        outcome = Verdict(body["verdict"])
        signed = f"aarogen/scan/v1:{challenge}:{body['sha256']}:{outcome.value}".encode(
            "ascii"
        )
        self.verdict_key.verify(
            base64.b64decode(body["signature"], validate=True), signed
        )
        return outcome


def quarantine_and_scan_upload(
    mime: str,
    data: bytes,
    scanner: Scanner | None,
    *,
    max_bytes: int = 64 << 20,
) -> tuple[Verdict, str]:
    """Validates MIME/structure and scans bytes; never marks unscanned or invalid uploads CLEAN."""
    from app.phr.file_validation import InvalidDocument, inspect_upload

    if not isinstance(data, (bytes, bytearray)) or len(data) == 0 or len(data) > max_bytes:
        return Verdict.INFECTED, "INVALID_SIZE"
    try:
        inspect_upload(mime, bytes(data))
    except InvalidDocument:
        return Verdict.INFECTED, "INVALID_DOCUMENT_STRUCTURE"
    except RuntimeError:
        return Verdict.UNAVAILABLE, "PARSER_UNAVAILABLE"

    verdict = scan(scanner, bytes(data))
    if verdict == Verdict.CLEAN:
        return Verdict.CLEAN, "CLEAN"
    if verdict == Verdict.INFECTED:
        return Verdict.INFECTED, "MALWARE_DETECTED"
    return Verdict.UNAVAILABLE, "SCANNER_UNAVAILABLE"
