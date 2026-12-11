# AAROGEN ANDROID-003 security and privacy

- FastAPI bearer validation, role, tenant, branch and consent checks remain authoritative. Existing browser CSRF remains in the browser contract.
- Refresh secrets and encrypted key backups use Android-backed secure storage. Session changes abort scoped requests and remove private widgets. No clinical data is queued for offline replay.
- The transport validates origins, disables redirects and bounds response size. LAB and PHR use explicit loopback debug origins. The production manifest's network policy remains strict.
- No broad file access is requested. The Android system picker yields a short-lived URI bound to the selected patient. Upload is explicit. Server malware scanning and one-use download authorization remain in force.
- The app omits raw server bodies from errors and uses `FLAG_SECURE` for the native window. The Health ID copy marks content sensitive. PDF page data is ephemeral and the Android cache file is unlinked before it contains plaintext.
- Independent mobile security review, physical-device tests, production session and provider drills and production clinical approval remain pending.

