# AAROGEN — WEB-002-VERIFY Booking Integration

- `PatientBookingPage.tsx` integrates `GET /api/v1/laboratories`, `GET /api/v1/patients/me/booking/{laboratory_id}`, `POST /api/v1/patients/me/booking/{laboratory_id}` (with idempotent `request_id` UUID), and `GET /api/v1/patients/me/test-orders`.
- Backend catalog prices (`₹`) are rendered directly from the API without fabrication.
- Missing contracts (`appointment time slots`, `home collection scheduling`, `LAB-002`) are explicitly disclosed in the UI and not simulated.
