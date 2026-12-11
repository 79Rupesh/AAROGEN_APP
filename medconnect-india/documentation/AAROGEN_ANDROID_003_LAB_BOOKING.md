# AAROGEN ANDROID-003 laboratory discovery and booking

**SANDBOX ONLY.** Configure the loopback `AAROGEN_BOOKING_BASE_URL` for an independent LAB-002 service. `booking_repository.dart` calls the actual directory, branch catalog, availability and booking routes from `backend/app/booking/app.py`.

`booking_screen.dart` supports search, paged results, verified branch selection, dated catalog, test selection, a server-generated INR quote and slot selection. The reservation sends the exact quoted total, selected slot and UUID request ID. After an uncertain response the screen retains the exact pending request for retry. History uses the own-patient list. Cancellation and rescheduling use explicit server actions and patient-entered reasons.

Server availability, posted schedules, pricing, capacity, cancellation rules and shared selection validation are authoritative. Live payment and production booking are outside this release. See [E2E evidence](AAROGEN_ANDROID_003_E2E_REPORT.md).

