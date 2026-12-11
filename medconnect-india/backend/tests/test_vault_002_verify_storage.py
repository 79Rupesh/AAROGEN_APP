from uuid import uuid4
from io import BytesIO

import pytest

from app.phr.object_store import PrivateS3Store
from test_vault_002 import s3client, sealed  # noqa: F401


def test_wrong_tenant_rejected_before_provider_io(sealed):  # noqa: F811
    _, env, blob = sealed
    client = s3client()
    other = PrivateS3Store(client, "sandbox", uuid4())
    for operation in (
        lambda: other.put(env.key, blob),
        lambda: other.read(env.key, len(blob), env.cipher_digest),
        lambda: other.purge(env.key),
    ):
        with pytest.raises(ValueError):
            operation()
    client.put_object.assert_not_called()
    client.get_object.assert_not_called()
    client.get_paginator.assert_not_called()


def test_truncated_provider_response_closes_stream(sealed):  # noqa: F811
    _, env, blob = sealed
    client = s3client()
    store = PrivateS3Store(client, "sandbox", env.binding.tenant)
    short = BytesIO(blob[:-2])
    client.get_object.return_value = {
        "Body": short,
        "ContentLength": len(blob),
        "ContentType": "application/octet-stream",
        "Metadata": {"format": "vault2", "sha256": env.cipher_digest},
    }
    with pytest.raises(ValueError):
        store.read(env.key, len(blob), env.cipher_digest)
    assert short.closed


def test_lifecycle_scope_and_failed_version_removal(sealed):  # noqa: F811
    _, env, _ = sealed
    client = s3client()
    rule = client.get_bucket_lifecycle_configuration.return_value["Rules"][0]
    rule["Filter"] = {"Prefix": "unrelated/"}
    with pytest.raises(ValueError):
        PrivateS3Store(client, "sandbox", env.binding.tenant)
    rule["Filter"] = {"Prefix": "vault2/"}
    store = PrivateS3Store(client, "sandbox", env.binding.tenant)
    client.get_paginator.return_value.paginate.return_value = [
        {"Versions": [{"Key": env.key, "VersionId": "retained"}]}
    ]
    client.delete_object.side_effect = PermissionError("test retention")
    with pytest.raises(PermissionError):
        store.purge(env.key)
