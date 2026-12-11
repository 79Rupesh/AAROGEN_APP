# AAROGEN ANDROID-003 Digital Health Card

`PatientCard` accepts a 14-digit string and only renders the expected active backend registry payload. The QR has `v`, `type`, `pid` and `issuer`. The app checks that the card and QR identify the same patient and drops unexpected keys before rendering. Suspended, revoked, missing or invalid payloads suppress the QR.

`patient_dashboard.dart` renders it with `qr_flutter` and provides an explicit copy action through `MainActivity.kt`. Android marks the clip sensitive. The existing staff resolver is `POST /api/v1/patients/qr/resolve` in `backend/app/api/v1/patients.py`. Backend resolution coverage is `backend/tests/test_numeric_health_id.py` and `test_phase5_patient_identity.py`. Native contract coverage is `apps/android/test/patient003_test.dart`.

