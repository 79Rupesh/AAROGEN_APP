import base64
from dataclasses import replace
from unittest.mock import patch
import secrets
from uuid import uuid4
import tracemalloc
import time

from cryptography.exceptions import InvalidTag
import pytest

from app.phr.vault import DocumentBinding, sha
from test_vault_002 import sealed  # noqa: F401
from vault_fixtures import services, synthetic_pdf


def test_authentication_of_valid_length_nonce_and_wrong_dek(sealed):  # noqa: F811
    svc, env, blob = sealed
    nonce = bytearray(base64.b64decode(env.nonce))
    nonce[0] ^= 1
    with pytest.raises(InvalidTag):
        svc.vault.verify(replace(env, nonce=base64.b64encode(nonce).decode()), blob)
    with patch.object(svc.kms, "unwrap", return_value=secrets.token_bytes(32)):
        with pytest.raises(InvalidTag):
            svc.vault.verify(env, blob)


def test_digest_checked_after_successful_decryption(sealed):  # noqa: F811
    svc, env, blob = sealed
    # Inject a bad post-decryption return to exercise the independent final plaintext digest gate.
    with patch(
        "app.phr.vault.decrypt_aes_gcm",
        return_value=b"%PDF-" + b"x" * (env.binding.size - 5),
    ):
        with pytest.raises(ValueError, match="Plaintext integrity"):
            svc.vault.verify(env, blob)


def test_document_sizes_and_peak_allocation(tmp_path, monkeypatch):
    svc = services()
    patient = uuid4()
    monkeypatch.chdir(tmp_path)
    for target in (4096, 1 << 20, svc.vault.max_bytes):
        data = synthetic_pdf(padding=target - 2000)
        # PDF permits trailing whitespace. Stay below one line of padding for the parser.
        data = data + b" " * (target - len(data))
        assert len(data) == target
        b = DocumentBinding(
            patient,
            patient,
            uuid4(),
            uuid4(),
            1,
            "PATIENT_UPLOADED",
            "application/pdf",
            target,
            sha(data),
        )
        tracemalloc.start()
        start = time.perf_counter()
        try:
            env, blob = svc.vault.seal(b, data)
            svc.vault.store_for(patient).put(env.key, blob)
            assert svc.vault.open(env) == data
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        print(
            f"VAULT_PERF bytes={target} peak_python_bytes={peak} elapsed_s={time.perf_counter() - start:.3f}"
        )
    assert list(tmp_path.iterdir()) == []
