from dataclasses import replace
from uuid import uuid4

import pytest

from app.phr.vault import sha
from test_vault_002 import DATA, sealed  # noqa: F401
from vault_fixtures import MemoryStore


def test_partial_archive_and_interrupted_restore_can_be_reconciled(sealed):  # noqa: F811
    svc, env, blob = sealed
    source = svc.vault.store_for(env.binding.tenant)
    archive = MemoryStore(env.binding.tenant)
    second, blob2 = svc.vault.seal(replace(env.binding, document=uuid4()), DATA)
    source.put(second.key, blob2)
    svc.vault.backup(env, archive)
    target = MemoryStore(env.binding.tenant)
    restore = replace(svc.vault, store_for=lambda _: target)
    with pytest.raises(KeyError):
        restore.restore(second, archive)
    assert not target.objects
    svc.vault.backup(second, archive)
    target.failure = "put"
    with pytest.raises(TimeoutError):
        restore.restore(env, archive)
    target.failure = ""
    restore.restore(env, archive)
    restore.restore(env, archive)
    restore.restore(second, archive)
    assert target.objects == {env.key: blob, second.key: blob2}
    assert sha(restore.open(env)) == env.binding.digest and restore.open(second) == DATA
