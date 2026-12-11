# AAROGEN ANDROID-003 home collection

**SANDBOX ONLY.** The booking view offers home collection when the branch publishes service PINs. The patient's PIN, approved tests and collection fee go through availability. The collection address is sent only with the confirmed home reservation. Appointment history omits private addresses and only displays status and booking details returned by the server.

The native app uses the same booking cancellation and rescheduling rules. Rescheduling requests ask for a service PIN to retrieve candidate slots. The server retains the original address and checks the original PIN for the final move. Backend collection, field custody, handoff and branch access are covered by the isolated LAB-002 tests. Native device acceptance of home creation and handoff remains listed separately in [E2E evidence](AAROGEN_ANDROID_003_E2E_REPORT.md).

