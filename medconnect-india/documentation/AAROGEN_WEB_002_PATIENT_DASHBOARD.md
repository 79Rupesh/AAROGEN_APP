# AAROGEN — WEB-002 Patient Dashboard & Identity

## 1. Patient Dashboard (`PatientDashboardPage.tsx`)
- Displays welcome header, permanent 14-digit Health ID badge, and Digital Card shortcut.
- Summary metrics (`Diagnostic Reports`, `Clinical & Rx Entries`, `Active Consents`, `Diagnostic Orders`) are computed strictly from live backend API responses (`Promise.allSettled` across `/patients/card`, `/patients/me/reports`, `/consent/me`, `/patients/me/medical-history`, `/patients/me/test-orders`, `/consent/me/history`) with zero fabricated statistics.
- Explicit empty states render whenever a patient has no reports, clinical entries, consents, or activity.

## 2. Digital Health Card (`PatientHealthCardPage.tsx`)
- Displays patient name, permanent 14-digit Health ID, blood group, gender/DOB, contact details, card status, and print action (`window.print()`).
- QR reference section displays opaque `/patients/qr/resolve` notice only; no medical records or authentication secrets are embedded in QR payloads.

## 3. Profile & Security (`PatientProfilePage.tsx`)
- Verified identity fields (full name, 14-digit Health ID, email, blood group) are read-only.
- Editable contact fields (`phone_number`, `address`, `emergency_contact`) persist via `PUT /api/v1/patients/me/profile`.
- Session security panel documents `HttpOnly` cookie + CSRF + 15-minute inactivity auto-logout and provides immediate sign-out.
