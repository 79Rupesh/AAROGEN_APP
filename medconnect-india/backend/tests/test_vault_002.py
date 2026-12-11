"""Synthetic, offline provider contracts and failure injection."""

import base64
from dataclasses import replace
from io import BytesIO
import json
import secrets
from unittest.mock import MagicMock
from uuid import uuid4

from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import ClientError
from botocore.session import Session
from botocore.stub import Stubber
from cryptography.exceptions import InvalidTag
import httpx
import pytest

from app.phr.kms import ManagedKMS, TenantKeys
from app.phr.object_store import PrivateS3Store, check_key, namespace
from app.phr.scanning import ClamAV, CloudScanner, Verdict, scan
from app.phr.vault import DocumentBinding, sha
from vault_fixtures import MemoryStore, services

from vault_fixtures import synthetic_pdf

DATA = synthetic_pdf()


@pytest.fixture
def sealed():
    svc = services()
    patient = uuid4()
    b = DocumentBinding(
        patient,
        patient,
        uuid4(),
        uuid4(),
        1,
        "PATIENT_UPLOADED",
        "application/pdf",
        len(DATA),
        sha(DATA),
    )
    env, blob = svc.vault.seal(b, DATA)
    svc.vault.store_for(patient).put(env.key, blob)
    return svc, env, blob


def test_fresh_nonce_dek_key_and_roundtrip(sealed):
    svc, env, blob = sealed
    other, payload = svc.vault.seal(env.binding, DATA)
    assert env.nonce != other.nonce and len(base64.b64decode(env.nonce)) == 12
    assert env.capsule != other.capsule and env.key != other.key and blob != payload
    assert DATA not in blob and svc.vault.open(env) == DATA
    for key in (other.key + "/../x", "vault2/" + namespace(uuid4()) + "/" + "a" * 48):
        with pytest.raises(ValueError):
            check_key(env.binding.tenant, key)


@pytest.mark.parametrize(
    "field,value",
    [
        ("tenant", uuid4()),
        ("document", uuid4()),
        ("patient", uuid4()),
        ("record", uuid4()),
        ("version", 2),
        ("mime", "image/png"),
        ("digest", "0" * 64),
        ("size", 3),
        ("provenance", "LAB_SIGNED"),
    ],
)
def test_binding_tampering(sealed, field, value):
    svc, env, blob = sealed
    with pytest.raises((ValueError, InvalidTag)):
        svc.vault.verify(
            replace(env, binding=replace(env.binding, **{field: value})), blob
        )


@pytest.mark.parametrize(
    "damage",
    [
        "ciphertext",
        "tag",
        "nonce",
        "capsule",
        "digest",
        "key",
        "key-timeout",
        "storage-timeout",
        "revoked",
    ],
)
def test_integrity_and_dependencies_fail_closed(sealed, damage):
    svc, env, blob = sealed
    store = svc.vault.store_for(env.binding.tenant)
    if damage in ("ciphertext", "tag"):
        index = -1 if damage == "tag" else 0
        changed = bytearray(blob)
        changed[index] ^= 1
        store.objects[env.key] = bytes(changed)
        if damage == "tag":
            env = replace(env, cipher_digest=sha(changed))
    elif damage == "nonce":
        env = replace(env, nonce="AA==")
    elif damage == "capsule":
        env = replace(env, capsule={"v": 1, "blob": "!"})
    elif damage == "digest":
        env = replace(env, cipher_digest="0" * 64)
    elif damage == "key":
        svc.kms.keys.clear()
    elif damage == "revoked":
        svc.kms.revoked.add((env.binding.tenant, 1))
    elif damage == "key-timeout":
        svc.kms.timeout = True
    else:
        store.failure = "read"
    with pytest.raises(
        (ValueError, InvalidTag, KeyError, PermissionError, TimeoutError)
    ):
        svc.vault.open(env)


def test_backup_rotation_recovery_restore(sealed):
    svc, env, blob = sealed
    tenant = env.binding.tenant
    backup = MemoryStore(tenant)
    svc.vault.backup(env, backup)
    assert backup.objects[env.key] == blob
    svc.kms.current[tenant] = 2
    rotated = svc.vault.rewrap(env)
    assert svc.vault.open(rotated) == DATA and rotated.capsule["v"] == 2
    store = svc.vault.store_for(tenant)
    store.purge(env.key)
    with pytest.raises(KeyError):
        svc.vault.open(rotated)
    external_recovery_copy = svc.kms.keys.pop((tenant, 1))
    with pytest.raises(KeyError):
        svc.vault.restore(env, backup)
    assert not store.objects
    svc.kms.keys[tenant, 1] = external_recovery_copy
    svc.kms.revoked.add((tenant, 1))
    with pytest.raises(PermissionError):
        svc.vault.restore(env, backup)
    svc.vault.restore(rotated, backup)
    assert sha(svc.vault.open(rotated)) == env.binding.digest
    store.purge(env.key)
    svc.kms.revoked.clear()
    svc.vault.restore(env, backup)
    assert svc.vault.open(env) == DATA
    backup.objects[env.key] = blob[:-1]
    with pytest.raises(ValueError):
        svc.vault.restore(env, backup)


def test_managed_kms_offline_sdk_contract(monkeypatch):
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    client = Session().create_client(
        "kms",
        region_name="us-east-1",
        endpoint_url="https://kms.invalid",
        config=Config(signature_version=UNSIGNED),
    )
    tenant = uuid4()
    key = "arn:aws:kms:us-east-1:000000000000:key/" + str(uuid4())
    adapter = ManagedKMS(client, {tenant: TenantKeys(3, {3: key})})
    dek = secrets.token_bytes(32)
    ctx = sha(b"synthetic binding")
    with Stubber(client) as stub:
        stub.add_response(
            "encrypt",
            {"KeyId": key, "CiphertextBlob": b"wrapped"},
            {"KeyId": key, "Plaintext": dek, "EncryptionContext": {"vault2": ctx}},
        )
        stub.add_response(
            "decrypt",
            {"KeyId": key, "Plaintext": dek},
            {
                "KeyId": key,
                "CiphertextBlob": b"wrapped",
                "EncryptionContext": {"vault2": ctx},
            },
        )
        capsule = adapter.wrap(tenant, ctx, dek)
        assert adapter.unwrap(tenant, ctx, capsule) == dek
        with pytest.raises(KeyError):
            adapter.unwrap(uuid4(), ctx, capsule)
        stub.assert_no_pending_responses()


def s3client():
    c = MagicMock()
    c.meta.endpoint_url = "https://private.invalid"
    c.get_public_access_block.return_value = {
        "PublicAccessBlockConfiguration": dict.fromkeys(
            [
                "BlockPublicAcls",
                "IgnorePublicAcls",
                "BlockPublicPolicy",
                "RestrictPublicBuckets",
            ],
            True,
        )
    }
    c.get_bucket_policy_status.return_value = {"PolicyStatus": {"IsPublic": False}}
    c.get_bucket_ownership_controls.return_value = {
        "OwnershipControls": {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]}
    }
    rule = {
        "Effect": "Deny",
        "Principal": "*",
        "Action": "s3:*",
        "Condition": {"Bool": {"aws:SecureTransport": "false"}},
        "Resource": ["arn:aws:s3:::sandbox", "arn:aws:s3:::sandbox/*"],
    }
    c.get_bucket_policy.return_value = {"Policy": json.dumps({"Statement": [rule]})}
    c.get_bucket_versioning.return_value = {"Status": "Enabled"}
    c.get_bucket_lifecycle_configuration.return_value = {
        "Rules": [
            {
                "Status": "Enabled",
                "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 2},
            }
        ]
    }
    return c


@pytest.mark.parametrize(
    "failure",
    [
        "http",
        "acl",
        "public",
        "versioning",
        "transport",
        "expiry",
        "multipart_cleanup",
        "ownership",
    ],
)
def test_s3_preflight(failure):
    c = s3client()
    if failure == "http":
        c.meta.endpoint_url = "http://private.invalid"
    elif failure == "acl":
        c.get_public_access_block.return_value["PublicAccessBlockConfiguration"][
            "IgnorePublicAcls"
        ] = False
    elif failure == "public":
        c.get_bucket_policy_status.return_value["PolicyStatus"]["IsPublic"] = True
    elif failure == "versioning":
        c.get_bucket_versioning.return_value = {}
    elif failure == "transport":
        c.get_bucket_policy.return_value = {"Policy": '{"Statement":[]}'}
    elif failure == "ownership":
        c.get_bucket_ownership_controls.return_value = {
            "OwnershipControls": {"Rules": []}
        }
    elif failure == "expiry":
        c.get_bucket_lifecycle_configuration.return_value["Rules"][0]["Expiration"] = {
            "Days": 1
        }
    else:
        c.get_bucket_lifecycle_configuration.return_value = {"Rules": []}
    with pytest.raises(ValueError):
        PrivateS3Store(c, "sandbox", uuid4())


def test_s3_multipart_abort_retry_and_versioned_deletion(sealed):
    _, env, _ = sealed
    c = s3client()
    store = PrivateS3Store(c, "sandbox", env.binding.tenant, 5 << 20)
    payload = bytes((5 << 20) + 1)
    c.create_multipart_upload.return_value = {"UploadId": "synthetic"}
    c.upload_part.side_effect = TimeoutError()
    with pytest.raises(TimeoutError):
        store.put(env.key, payload)
    c.abort_multipart_upload.assert_called_once()
    c.upload_part.side_effect = [{"ETag": "x"}, {"ETag": "y"}]
    store.put(env.key, payload)
    assert c.complete_multipart_upload.call_args.kwargs["IfNoneMatch"] == "*"
    c.get_paginator.return_value.paginate.return_value = [
        {
            "Versions": [
                {"Key": env.key, "VersionId": "a"},
                {"Key": env.key + "suffix", "VersionId": "b"},
            ],
            "DeleteMarkers": [{"Key": env.key, "VersionId": "c"}],
        }
    ]
    store.purge(env.key)
    assert [call.kwargs["VersionId"] for call in c.delete_object.call_args_list] == [
        "a",
        "c",
    ]


def test_s3_conditional_retry_and_metadata(sealed):
    _, env, blob = sealed
    c = s3client()
    store = PrivateS3Store(c, "sandbox", env.binding.tenant)
    c.put_object.side_effect = ClientError(
        {"ResponseMetadata": {"HTTPStatusCode": 412}, "Error": {}}, "PutObject"
    )
    resp = {
        "Body": BytesIO(blob),
        "ContentType": "application/octet-stream",
        "ContentLength": len(blob),
        "Metadata": {"format": "vault2", "sha256": sha(blob)},
    }
    c.get_object.return_value = resp
    store.put(env.key, blob)
    assert resp["Body"].closed
    resp.update(Body=BytesIO(blob), Metadata={})
    with pytest.raises(ValueError):
        store.read(env.key, len(blob), sha(blob))
    assert resp["Body"].closed


@pytest.mark.parametrize(
    "reply,expected",
    [
        (b"stream: OK\0", Verdict.CLEAN),
        (b"stream: Synthetic FOUND\0", Verdict.INFECTED),
        (b"stream: ERROR\0", Verdict.UNAVAILABLE),
        (b"stream: OK", Verdict.UNAVAILABLE),
    ],
)
def test_clamd_frames(monkeypatch, reply, expected):
    sock = MagicMock()
    sock.__enter__.return_value = sock
    sock.makefile.return_value = BytesIO(reply)
    monkeypatch.setattr("socket.AF_UNIX", 1, raising=False)
    monkeypatch.setattr("socket.socket", lambda *a: sock)
    assert scan(ClamAV("synthetic.sock"), DATA) == expected
    assert sock.sendall.call_args_list[0].args == (b"zINSTREAM\0",)
    assert sock.sendall.call_args_list[-1].args == (bytes(4),)


@pytest.mark.parametrize(
    "verdict,matching,result",
    [
        ("PENDING", True, Verdict.PENDING),
        ("CLEAN", True, Verdict.CLEAN),
        ("CLEAN", False, Verdict.UNAVAILABLE),
        ("INFECTED", True, Verdict.INFECTED),
        ("unknown", True, Verdict.UNAVAILABLE),
    ],
)
def test_https_scanner_digest_and_verdict(verdict, matching, result):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    signer = Ed25519PrivateKey.generate()
    def respond(req):
        assert req.content == DATA
        msg = f"aarogen/scan/v1:{req.headers['X-Scan-Challenge']}:{sha(DATA)}:{verdict}".encode()
        return httpx.Response(
            200, json={"sha256": sha(DATA) if matching else "", "verdict": verdict, "signature": base64.b64encode(signer.sign(msg)).decode()}
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert (
            scan(CloudScanner(client, "https://scanner.invalid/scan", signer.public_key()), DATA) == result
        )
    assert scan(None, DATA) == Verdict.UNAVAILABLE


@pytest.mark.parametrize(
    "mime,data",
    [
        ("application/pdf", b"bad"),
        ("text/plain", DATA),
        ("image/jpeg", DATA),
        ("application/pdf", b"%PDF-" + bytes(50)),
    ],
)
def test_file_validation(sealed, mime, data):
    from fastapi import HTTPException

    svc, env, _ = sealed
    v = replace(svc.vault, max_bytes=32)
    with pytest.raises(HTTPException):
        v.seal(replace(env.binding, mime=mime, size=len(data), digest=sha(data)), data)


def test_dual_control_recovery(sealed):
    import time
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.exceptions import InvalidSignature
    from app.phr.key_recovery import RecoveryRequest, recover_missing

    svc, env, _ = sealed
    tenant = env.binding.tenant
    request = RecoveryRequest(
        uuid4(), tenant, 1, "isolated-key-1", int(time.time()) + 300
    )
    identities = {name: Ed25519PrivateKey.generate() for name in ("a", "b")}
    trusted = {name: k.public_key() for name, k in identities.items()}
    approvals = {name: k.sign(request.message()) for name, k in identities.items()}
    escrow = AESGCM(AESGCM.generate_key(bit_length=256))
    nonce = secrets.token_bytes(12)
    archived = escrow.encrypt(nonce, svc.kms.keys.pop((tenant, 1)), b"isolated-key-1")

    class Custodian:
        def __init__(self):
            self.consumed = set()

        def restore_missing(self, r, approvers):
            ref = (r.tenant, r.version)
            if (
                r.request_id in self.consumed
                or r.provider_key != "isolated-key-1"
                or ref != (tenant, 1)
                or ref in svc.kms.revoked
                or ref in svc.kms.keys
            ):
                raise PermissionError()
            svc.kms.keys[ref] = escrow.decrypt(nonce, archived, r.provider_key.encode())
            self.consumed.add(r.request_id)

    custody = Custodian()
    with pytest.raises(PermissionError):
        recover_missing(request, {"a": approvals["a"]}, trusted, custody)
    with pytest.raises(PermissionError):
        recover_missing(
            request,
            dict.fromkeys(trusted, approvals["a"]),
            dict.fromkeys(trusted, trusted["a"]),
            custody,
        )
    with pytest.raises(InvalidSignature):
        recover_missing(replace(request, tenant=uuid4()), approvals, trusted, custody)
    with pytest.raises(PermissionError):
        recover_missing(replace(request, expires_at=0), approvals, trusted, custody)
    svc.kms.revoked.add((tenant, 1))
    with pytest.raises(PermissionError):
        recover_missing(request, approvals, trusted, custody)
    svc.kms.revoked.clear()
    recover_missing(request, approvals, trusted, custody)
    assert svc.vault.open(env) == DATA
    with pytest.raises(PermissionError):
        recover_missing(request, approvals, trusted, custody)


def test_private_s3_offline_sdk_contract(sealed, monkeypatch):
    from botocore.response import StreamingBody

    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    _, env, blob = sealed
    client = Session().create_client(
        "s3",
        region_name="us-east-1",
        endpoint_url="https://s3.invalid",
        config=Config(signature_version=UNSIGNED),
    )
    baseline = s3client()
    bucket = {"Bucket": "sandbox"}
    expected = {"Bucket": "sandbox", "Key": env.key}
    metadata = {"format": "vault2", "sha256": sha(blob)}
    with Stubber(client) as stub:
        for operation in (
            "get_public_access_block",
            "get_bucket_policy_status",
            "get_bucket_ownership_controls",
            "get_bucket_policy",
            "get_bucket_versioning",
            "get_bucket_lifecycle_configuration",
        ):
            result = getattr(baseline, operation).return_value
            stub.add_response(operation, result, bucket)
        store = PrivateS3Store(client, "sandbox", env.binding.tenant)
        stub.add_response(
            "put_object",
            {},
            {
                **expected,
                "ContentType": "application/octet-stream",
                "Metadata": metadata,
                "Body": blob,
                "IfNoneMatch": "*",
            },
        )
        store.put(env.key, blob)
        stub.add_response(
            "get_object",
            {
                "Body": StreamingBody(BytesIO(blob), len(blob)),
                "ContentLength": len(blob),
                "ContentType": "application/octet-stream",
                "Metadata": metadata,
            },
            expected,
        )
        assert store.read(env.key, len(blob), sha(blob)) == blob
        stub.assert_no_pending_responses()
