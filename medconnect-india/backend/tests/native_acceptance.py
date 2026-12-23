"""TEST ONLY. Invoked exclusively by the HTTPS LAB-002 disposable runner."""
import json
import os
from pathlib import Path
import shutil

import psycopg

from integration_device import exercise


def payment_phase(world, device_id, stack, fixture, phase, password):
    from integration_device import folder
    assert os.environ["ENVIRONMENT"] == "testing"
    assert os.environ["NATIVE_ACCEPTANCE_001"] == "1" and device_id == "emulator-5556"
    flags = json.loads((folder() / "defines.json").read_text())
    assert flags["AAROGEN_API_BASE_URL"] == "https://127.0.0.1:18443"
    assert flags["BIFIX_PREBUILT"] == "true"
    payload = dict(patient=world.users[0].email, password=password, number=world.native_refs["number"])
    payload["checkoutFaults"] = os.environ.get("NATIVE_PAYMENT_FAILURES") == "1"
    with fixture.open("x", encoding="utf-8") as f:
        json.dump(payload, f)
    try:
        exercise([shutil.which("adb"), "-s", device_id], fixture, True, stack, flags, finance=phase)
    finally:
        fixture.unlink(missing_ok=True)


def checkout(world, folder: Path, stack, *, device_id, root, ident, order, fixture, password, env):
    from desktop001_acceptance import launch
    lab, site = world.lab.id, world.sites[0].id
    with psycopg.connect(world.admin) as db:
        [(invoice, number)] = db.execute("""
            SELECT i.id,o.order_number FROM lab_invoices i
            JOIN test_orders o ON o.id=i.order_id
            JOIN booking_sandbox.bookings b ON b.order_id=i.order_id AND b.lab=i.tenant_id
            WHERE b.id=%s AND i.order_id=%s AND i.tenant_id=%s AND b.site=i.branch_id
              AND b.site=%s AND b.patient=%s""",
            (ident, order, lab, site, world.patients[0].id)).fetchall()
    world.native_refs["number"] = number
    payment_phase(world, device_id, stack, fixture, "pending", password)
    faults = os.environ.get("NATIVE_PAYMENT_FAILURES") == "1"
    with psycopg.connect(world.admin) as db:
        orders = db.execute("""
            SELECT id,status,amount_minor FROM finance_payment_orders
            WHERE invoice_id=%s AND tenant_id=%s AND branch_id=%s AND global_patient_id=%s
            ORDER BY status""",
            (invoice, lab, site, world.patients[0].id)).fetchall()
        expected = [("FAILED", 10050), ("PENDING", 10050)] if faults else [("PENDING", 10050)]
        assert [(status, amount) for _, status, amount in orders] == expected
        po = orders[-1][0]
        assert not db.execute("SELECT 1 FROM lab_payments WHERE invoice_id=%s", (invoice,)).fetchone()
        if faults:
            assert orders[0][0] != po
            print("TEST ONLY Android failed attempt and separate pending order, no payment posted", flush=True)
    payment_phase(world, device_id, stack, fixture, "recover", password)
    with psycopg.connect(world.admin) as db:
        states = {(po, "CAPTURED")}
        if faults:
            states.add((orders[0][0], "FAILED"))
        assert set(db.execute("SELECT id,status FROM finance_payment_orders WHERE invoice_id=%s",
                              (invoice,)).fetchall()) == states
        assert db.execute("SELECT request_id,amount*100 FROM lab_payments WHERE invoice_id=%s",
                          (invoice,)).fetchall() == [(po, 10050)]
        assert db.execute("""SELECT payment_order_id,status,amount_minor,requested_by
                          FROM finance_refund_requests WHERE invoice_id=%s""",
                          (invoice,)).fetchall() == [(po, "REQUESTED", 1000, world.users[0].id)]
    if faults:
        print("TEST ONLY Android capture reply lost, retry reconciled and refund dismissal verified", flush=True)
    print("TEST ONLY Android restarted, same order, one payment and refund request committed", flush=True)
    profile = folder / "finance-profile"
    profile.mkdir()
    launch(world, profile, None, shared_port=18443, stage="finance", test_root=root)
    with psycopg.connect(world.admin) as db:
        assert db.execute("SELECT status,reviewed_by FROM finance_refund_requests WHERE invoice_id=%s",
                          (invoice,)).fetchall() == [("UNDER_REVIEW", world.users[2].id)]
    env["NATIVE_APPROVER"] = world.users[8].email


def verify_finance(conn, world):
    rows = conn.execute("""
        SELECT b.patient, i.branch_id, p.amount*100-r.amount_minor, r.status, r.requested_by,
               r.reviewed_by, r.approved_by, po.id = p.request_id
        FROM booking_sandbox.bookings b JOIN lab_invoices i ON i.order_id=b.order_id AND i.branch_id=b.site
        JOIN lab_payments p ON p.invoice_id=i.id
        JOIN finance_payment_orders po ON po.invoice_id=i.id AND po.tenant_id=b.lab
          AND po.id=p.request_id
        JOIN finance_refund_requests r ON r.payment_order_id=po.id AND r.invoice_id=i.id
        WHERE b.lab=%s AND b.reference=%s""", (world.lab.id, world.native_refs["integrated"])).fetchall()
    assert rows == [(world.patients[0].id, world.sites[0].id, 9050, "COMPLETED",
                     world.users[0].id, world.users[2].id, world.users[8].id, True)]
    states = conn.execute("""SELECT po.status, p.id IS NOT NULL
        FROM booking_sandbox.bookings b JOIN lab_invoices i ON i.order_id=b.order_id AND i.branch_id=b.site
        JOIN finance_payment_orders po ON po.invoice_id=i.id AND po.tenant_id=b.lab
        LEFT JOIN lab_payments p ON p.invoice_id=i.id AND p.request_id=po.id
        WHERE b.lab=%s AND b.reference=%s ORDER BY po.status""",
        (world.lab.id, world.native_refs["integrated"])).fetchall()
    expected = [("PARTIALLY_REFUNDED", True)]
    if os.environ.get("NATIVE_PAYMENT_FAILURES") == "1":
        expected.insert(0, ("FAILED", False))
    assert states == expected
    jobs = conn.execute("""SELECT j.kind,j.state FROM gateway_test.print_job j
        JOIN booking_sandbox.bookings b ON b.id=j.booking AND j.lab=b.lab AND j.site=b.site
        WHERE b.lab=%s AND b.site=%s AND b.reference=%s AND j.finished IS NOT NULL""",
        (world.lab.id, world.sites[0].id, world.native_refs["integrated"])).fetchall()
    assert sorted(jobs) == [("BARCODE", "CANCELLED")] + [
        (kind, "VIRTUAL") for kind in ("BOOKING", "INVOICE", "LABEL", "RECEIPT", "REFUND")]
    print("TEST ONLY booking, invoice, label, receipt, refund and cancelled barcode verified")
    journals = conn.execute("""SELECT sum(debit_minor),sum(credit_minor) FROM finance_ledger_entries
              WHERE tenant_id=%s GROUP BY journal_id""", (world.lab.id,)).fetchall()
    assert len(journals) >= 2 and all(a == b and a > 0 for a, b in journals)
    print("TEST ONLY identity, branch, net 9050 minor units, independent actors and journal balance passed")
