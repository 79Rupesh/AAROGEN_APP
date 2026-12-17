"""Run only the isolated synthetic outbox. No outbound adapter is loaded."""
import os
import signal
import threading
from urllib.parse import urlsplit
import psycopg
from app.services.notifications import poll, run_once
from app.services.provider_readiness import worker_transport


def main():
    url = os.environ["MOBILE_TEST_WORKER_URL"]
    parsed = urlsplit(url)
    if (os.environ.get("ENVIRONMENT") != "testing" or os.environ.get("INTEGRATION_JOB") != "TEST_ONLY"
            or parsed.username != "aarogen_notification_worker" or parsed.hostname != "127.0.0.1"
            or parsed.path != "/aarogen_auth004_test" or parsed.query or parsed.fragment):
        raise RuntimeError("Unapproved worker configuration")
    transport = worker_transport()
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    with psycopg.connect(url, autocommit=True, connect_timeout=4) as db:
        if not db.execute("""SELECT NOT rolsuper AND NOT rolbypassrls AND NOT rolcreaterole
                AND NOT has_table_privilege(current_user,'public.users','SELECT')
                AND current_user='aarogen_notification_worker' FROM pg_roles WHERE rolname=current_user""").fetchone()[0]:
            raise RuntimeError("Unexpected worker privileges")
        if os.environ.get("TEST_WORKER_ONCE") == "1":
            print("TEST ONLY synthetic job processed",run_once(db,transport),flush=True)
        else:
            poll(db, transport, stop)


if __name__ == "__main__":
    main()
