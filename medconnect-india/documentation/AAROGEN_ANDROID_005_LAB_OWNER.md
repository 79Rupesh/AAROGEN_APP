# ANDROID-005 | Laboratory owner

The LAB_ADMIN membership and the live OWNER decision are required. The application exposes each returned site, code, verification and activation status, the current schedule, staff list, publication status, invoices and QC policy summary. A pending application supplies a reason and evidence reference and always requests an unverified site. Staff assignment uses an existing user UUID and a constrained role. Revocation targets the specific assignment. Password confirmation and server checks apply. Independent activation and professional credentialing stay outside this application.

The owner sees the selected day's published tests and prices on active scheduled sites. Changes are effective-dated and resubmit the server's offer properties. Missing publication is displayed explicitly. The dashboard does not derive revenue, utilization or private order counts from partial pages. The inventory action reads authorized laboratory stock, lots and expiry, subject to the separate inventory permission.

Implementation is in apps/android/lib/features/lab/operations.dart and backend/app/booking/staff.py. See test_android005_staff_boundaries for pending site creation, prohibited self-verification, roster, cross-lab denial and audit. Owner role possession alone is insufficient for a case, sample or patient chart.

Limitations include first-site bootstrap where no branch exists, full invitations and membership changes, package authoring, nonpublished services, operational alerts, order and revenue rollups and inventory movements. Sign-off on actual operations remains open.
