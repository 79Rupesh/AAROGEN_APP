import asyncio
import base64
from io import BytesIO

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PIL import Image
import pytest

from app.phr.scanning import CloudScanner, Verdict, scan
from app.phr.vault import sha
from test_vault_002_api import api, DATA  # noqa: F401
from vault_fixtures import vault_env  # noqa: F401


@pytest.mark.asyncio
async def test_file_structure_extension_and_empty_input(api):  # noqa: F811
    def body(mime, data, name):
        return {
            "content_type": mime,
            "file_base64": base64.b64encode(data).decode(),
            "filename": name,
        }

    image = BytesIO()
    Image.new("RGB", (4, 4)).save(image, format="PNG")
    for mime, raw, filename in (
        ("application/pdf", b"%PDF-1.4\n%%EOF", "empty.pdf"),
        ("application/pdf", DATA, "scan.jpg"),
        ("image/png", image.getvalue()[:20], "scan.png"),
        ("image/jpeg", b"\xff\xd8\xffincomplete", "scan.jpg"),
        ("application/pdf", b"", "scan.pdf"),
    ):
        result = await api.upload(body=body(mime, raw, filename))
        assert result.status_code == 422
    assert not api.svc.stores
    assert (
        await api.upload(body=body("image/png", image.getvalue(), "scan.PNG"))
    ).status_code == 201


def test_scanner_requires_authentic_fresh_response_and_handles_timeout():
    key = Ed25519PrivateKey.generate()
    calls = []

    def respond(req):
        if len(calls) == 2:
            raise httpx.ReadTimeout("synthetic")
        challenge = req.headers["X-Scan-Challenge"]
        previous = calls[0] if calls else "not-issued"
        calls.append(challenge)
        sig = key.sign(f"aarogen/scan/v1:{previous}:{sha(DATA)}:CLEAN".encode())
        return httpx.Response(
            200,
            json={
                "verdict": "CLEAN",
                "sha256": sha(DATA),
                "signature": base64.b64encode(sig).decode(),
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        scanner = CloudScanner(client, "https://scanner.invalid", key.public_key())
        assert [scan(scanner, DATA) for _ in range(3)] == [Verdict.UNAVAILABLE] * 3
    assert len(set(calls)) == 2


@pytest.mark.asyncio
async def test_duplicate_rescan_reads_one_final_verdict(api):  # noqa: F811
    object.__setattr__(api.svc.vault, "scanner", lambda _: Verdict.PENDING)
    doc = (await api.upload()).json()["document_id"]
    calls = []

    def scanner(data):
        calls.append(sha(data))
        return Verdict.CLEAN

    object.__setattr__(api.svc.vault, "scanner", scanner)
    url = api.root + "/documents/" + doc + "/rescan"
    both = await asyncio.gather(
        *(api.client.post(url, headers=api.ph) for _ in range(2))
    )
    assert all(r.json()["scan_status"] == "CLEAN" for r in both)
    assert calls == [sha(DATA)]
