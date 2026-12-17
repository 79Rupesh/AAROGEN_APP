# ANDROID-005 | Specimen and order trace

1. Use the selected branch and booking reference to retrieve the reservation. Check-in reuses the registered patient and original selection. The order and authoritative sample barcodes come back through the workflow.
2. For branch collection, confirm a specific ORDERED barcode. For a home reservation, assign a collector. Only the assigned visit can request its address. A 30 second UI timeout limits display. Collection verifies the permanent ID and visit window. Failure requires a reason. A successful field collection still requires a separate handoff.
3. Administrative dispatch identifies the order, destination branch, named worker, role-specific purpose and expiry. Acceptance by the destination is separate from specimen receipt. A clinical task is not a physical custody assertion.
4. The receiving technician uses the assigned bench list. Local scanning validates the syntax and requires a worklist match. The backend rechecks current assignment, sample, handoff and state. Duplicate receipt and unrelated samples are denied. The laboratory can record a rejection with reason.
5. Source, barcode, parameter and unit accompany saved results. Technical review names the returned result IDs. Corrections, verification and release remain subject to separate server decisions.

The implementation uses backend/app/booking/{app,home,handoffs,bench,release}.py and apps/android/lib/features/lab/{operations,clinical_work,health_card_scanner}.dart. Existing transactions retain actor and server event attribution. There is no offline custody ledger. Physical label conformity, tube inspection, printer acceptance and vendor transport tests are outstanding.
