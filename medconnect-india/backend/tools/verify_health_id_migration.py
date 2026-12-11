"""Rehearse revision 0019 against a dedicated test database at revision 0018.

From backend, set AAROGEN_MIGRATION_TEST_URL to its migration-role SQLAlchemy URL.
All fixture data and DDL, including the representative lab MRN, are rolled back.
"""

import importlib.util
import os
import sys
import uuid
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
from app.services import health_id_v1


def main():
    url = make_url(os.environ["AAROGEN_MIGRATION_TEST_URL"])
    if not url.database or not url.database.endswith("_test"):
        raise ValueError("Supply a dedicated database with a name ending in _test")
    spec = importlib.util.spec_from_file_location("card_revision", backend / "alembic/versions/0019_numeric_health_ids.py")
    revision = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(revision)
    with create_engine(url, hide_parameters=True).connect() as db, db.begin() as transaction:
        if db.scalar(text("SELECT version_num FROM alembic_version")) != revision.down_revision:
            raise ValueError("Expected the 0018 schema")
        if db.scalar(text("SELECT EXISTS (SELECT FROM global_patients) OR EXISTS (SELECT FROM laboratories)")):
            raise ValueError("Use an empty test installation")
        with Operations.context(MigrationContext.configure(db)):
            revision.upgrade()
            revision.downgrade()
            legacy = "MC-P-22222-22222-22222-22222-222222-2"
            ids = {k: uuid.uuid4() for k in ("patient", "unissued", "lab", "record", "order_id")}
            db.execute(text("INSERT INTO global_patients (id, permanent_patient_id) VALUES (:patient, :legacy), (:unissued, NULL)"),
                       {**ids, "legacy": legacy})
            db.execute(text("INSERT INTO laboratories (id,name,code,license_number) VALUES (:lab,'Test','TEST','TEST')"), ids)
            db.execute(text("SELECT set_config('app.current_tenant_id', CAST(:lab AS text), true)"), ids)
            db.execute(text("""INSERT INTO lab_patient_records (id,tenant_id,global_patient_id,lab_mrn,full_name_encrypted)
                               VALUES (:record,:lab,:patient,'TEST-MRN','fixture')"""), ids)
            db.execute(text("""INSERT INTO test_orders (id,tenant_id,lab_patient_record_id,order_number)
                               VALUES (:order_id,:lab,:record,'TEST-ORDER')"""), ids)
            revision.upgrade()
            mapped = db.execute(text("""SELECT p.permanent_patient_id, p.legacy_patient_id, r.lab_mrn
                FROM global_patients p JOIN lab_patient_records r ON r.global_patient_id=p.id
                JOIN test_orders o ON o.lab_patient_record_id=r.id
                WHERE o.id=:order_id AND r.id=:record AND p.id=:patient"""), ids).one()
            assert health_id_v1.valid(mapped[0]) and mapped[1:] == (legacy, "TEST-MRN")
            assert db.scalar(text("SELECT permanent_patient_id IS NULL FROM global_patients WHERE id=:unissued"), ids)
            assert db.scalar(text("""SELECT count(*) FROM audit_events WHERE event_type='HEALTH_ID_MIGRATED'
                                     AND details->>'global_patient_id'=CAST(:patient AS text)"""), ids) == 1
            try:
                revision.downgrade()
            except RuntimeError as exc:
                assert "Issued Health IDs exist" in str(exc)
            else:
                raise AssertionError("Downgrade would discard an issued identifier")
            assert db.scalar(text("SELECT permanent_patient_id FROM global_patients WHERE id=:patient"), ids) == mapped[0]
        transaction.rollback()
    print("Passed empty downgrade, historical card mapping, FK/MRN retention, audit, and populated downgrade protection.")


if __name__ == "__main__":
    main()
