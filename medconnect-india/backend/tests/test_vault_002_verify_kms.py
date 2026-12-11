from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
import sqlite3
import time
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest

from app.phr.kms import ManagedKMS, TenantKeys
from app.phr.key_recovery import RecoveryRequest, recover_missing


def test_key_registry_rejects_invalid_wrap_input_and_foreign_capsule():
    tenant, other = uuid4(), uuid4()
    client = Mock()
    client.meta.endpoint_url = "https://kms.invalid"
    kms = ManagedKMS(
        client, {tenant: TenantKeys(0, {0: "test"}), other: TenantKeys(2, {2: "other"})}
    )
    with pytest.raises(ValueError):
        kms.wrap(tenant, "binding", bytes(32))
    with pytest.raises(ValueError):
        kms.wrap(other, "binding", b"short")
    client.encrypt.assert_not_called()
    with pytest.raises(KeyError):
        kms.unwrap(other, "independent-binding", {"v": 1, "blob": "AA=="})
    client.decrypt.assert_not_called()


def test_recovery_rollback_and_concurrent_exactly_once_audit(tmp_path):
    # External synthetic custody database. It stores key handles and approval IDs only.
    path = tmp_path / "custody.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE recovered (handle TEXT PRIMARY KEY)")
        db.execute(
            "CREATE TABLE audit (ticket TEXT PRIMARY KEY, first TEXT, second TEXT)"
        )
    request = RecoveryRequest(
        uuid4(), uuid4(), 1, "test-handle", int(time.time()) + 120
    )
    keys = {name: Ed25519PrivateKey.generate() for name in ("operator-a", "operator-b")}
    approvals = {name: key.sign(request.message()) for name, key in keys.items()}
    registry = {name: key.public_key() for name, key in keys.items()}

    class Custodian:
        fail = True

        def restore_missing(self, ticket, approvers):
            with sqlite3.connect(path) as db:
                db.execute("INSERT INTO recovered VALUES (?)", (ticket.provider_key,))
                if self.fail:
                    raise OSError("Synthetic audit outage")
                db.execute(
                    "INSERT INTO audit VALUES (?,?,?)",
                    (str(ticket.request_id), *approvers),
                )

    custodian = Custodian()

    def do_recovery():
        try:
            recover_missing(request, approvals, registry, custodian)
            return True
        except sqlite3.IntegrityError:
            return False

    with pytest.raises(OSError):
        do_recovery()
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM recovered").fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM audit").fetchone() == (0,)
    custodian.fail = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(lambda _: do_recovery(), range(4))) == 1
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT * FROM audit").fetchall() == [
            (str(request.request_id), *sorted(keys))
        ]


def test_mock_never_replaces_lost_material_under_old_version():
    from vault_fixtures import MockKMS
    from secrets import token_bytes

    kms, tenant = MockKMS(), uuid4()
    kms.wrap(tenant, "context", token_bytes(32))
    kms.keys.pop((tenant, 1))
    with pytest.raises(KeyError):
        kms.wrap(tenant, "another-context", token_bytes(32))
    assert (tenant, 1) not in kms.keys
