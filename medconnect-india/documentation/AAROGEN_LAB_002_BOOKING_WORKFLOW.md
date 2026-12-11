# LAB-002 · booking workflow

1. An authenticated patient selects a verified branch, appointment day, tests, collection method and returned time. The quote includes the collection fee.
2. Confirmation requires the server quote, an idempotency key and an active permanent identity. A changed quote or unavailable slot returns 409. A retry of the same request returns the existing booking.
3. An assigned receptionist uses the reference or Health ID to locate the booking. Check-in verifies the Health ID and locks the patient registration. It writes the clinical order, branch origin, samples, pending result placeholders, audit event and booking association in one transaction.
4. The desk can issue the existing invoice, record payment and collect an ordered branch sample. Workflow details distinguish payment, sample and signed report status. Check-in retries return the same order.

CONFIRMED can move to CANCELLED or CHECKED_IN. A reschedule retains CONFIRMED and stores an event. The schema reserves NO_SHOW. An automated no-show transition is outstanding. Duplicate invoices and payment receipts use the existing finance writer.
