"""TEST ONLY provider boundaries. All senders and callbacks remain offline."""
import hashlib
import hmac
import secrets
import time
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.notifications import Receipt, confirm_test_receipt, payload, run_once
from app.services.provider_readiness import prepare_notice, worker_transport


@pytest.fixture
def isolated(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "testing")
    monkeypatch.setenv("INTEGRATION_JOB", "TEST_ONLY")
    monkeypatch.setenv("NOTICE_DELIVERY_MODE", "synthetic")


@pytest.mark.parametrize("channel", ["push", "sms", "email"])
@pytest.mark.parametrize("language", ["en", "hi"])
def test_privacy_and_stable_retries(isolated, channel, language):
    ref, target, job = uuid4(), uuid4(), uuid4()
    fields = payload(ref, language)
    notice = prepare_notice(channel, target, fields, job)
    assert str(target) not in repr(notice) and str(job) not in repr(notice)
    assert str(ref) not in repr(notice)
    if channel == "push":
        assert notice.body == {"message": {"data": {"ref": str(ref)}}}
    else:
        assert notice.body == {"text": fields["message"]}
    client = worker_transport()
    requests = dict(channel=channel, target=target, payload=fields, idempotency=job)
    assert client.submit(**requests) == client.submit(**requests) == Receipt(
        "PROVIDER_ACCEPTED", "TEST_ONLY_" + job.hex
    )


@pytest.mark.parametrize("env,role,mode", [
    ("production", "TEST_ONLY", "synthetic"), ("staging", "TEST_ONLY", "synthetic"),
    ("testing", "", "synthetic"), ("testing", "TEST_ONLY", "live"),
    ("testing", "TEST_ONLY", "disabled"), ("testing", "TEST_ONLY", "unrecognized"),
])
def test_worker_cannot_dispatch_externally(monkeypatch, isolated, env, role, mode):
    client = worker_transport()
    for key, value in (("ENVIRONMENT",env), ("INTEGRATION_JOB",role), ("NOTICE_DELIVERY_MODE",mode)):
        monkeypatch.setenv(key, value)
    with pytest.raises(RuntimeError):
        worker_transport()
    with pytest.raises(RuntimeError):
        client.submit(channel="push", target=uuid4(), payload=payload(uuid4(), "en"), idempotency=uuid4())


def test_rejects_extra_fields_and_arbitrary_text():
    fields = payload(uuid4(), "en")
    for extra in ({"diagnosis": "TEST ONLY"}, {"message":"TEST ONLY private"},
                  {"ref":"https://invalid.example"}, {"ref":None}):
        with pytest.raises(ValueError):
            prepare_notice("push", uuid4(), fields | extra, uuid4())
    with pytest.raises(ValueError):
        prepare_notice("unrecognized", uuid4(), fields, uuid4())


def test_callback_malformed_signatures_never_reach_db(isolated):
    db, secret, now, job = Mock(), secrets.token_bytes(32), int(time.time()), str(uuid4())
    db.transaction.side_effect = AssertionError("Unexpected DB access")
    signed = hmac.new(secret, f"{now}.{job}.DELIVERED".encode(), hashlib.sha256).hexdigest()
    for ident, stamp, sig in ((job,now,"é"*64),(job,now+600,signed),("bad\n",now,signed),
                              (job,None,signed),(job,now,None),(str(uuid4()),now,signed)):
        assert not confirm_test_receipt(db, ident, stamp, sig, secret)


def test_malformed_provider_reply_closed_and_redacted(isolated, caplog):
    from unittest.mock import MagicMock
    db, sender = MagicMock(), Mock()
    lease = str(uuid4())
    job = dict(job=str(uuid4()), channel="email", target=str(uuid4()), ref=str(uuid4()),
               language="hi", lease=lease)
    for bad in (None, Receipt("PROVIDER_ACCEPTED", "TEST ONLY sensitive"),
                Receipt("FAILED","TEST ONLY sensitive"), TimeoutError("TEST ONLY sensitive")):
        # Claim, lease-bound authorization, completion each have different rows.
        db.execute.return_value.fetchone.side_effect = [(job,), (True,), (True,)]
        sender.submit.reset_mock()
        sender.submit.side_effect = bad if isinstance(bad, Exception) else None
        sender.submit.return_value = bad
        assert run_once(db, sender)
        sender.submit.assert_called_once()
        assert db.execute.call_args.args[1] == (lease, "FAILED", None)
    assert "TEST ONLY sensitive" not in caplog.text
    for denied in ((False,), (None,), (job,), None):
        sender.submit.reset_mock()
        db.execute.return_value.fetchone.side_effect = [(job,), denied, (True,)]
        assert run_once(db, sender)
        sender.submit.assert_not_called()
        assert db.execute.call_args.args[1] == (lease, "PERMANENT_FAILURE", None)
