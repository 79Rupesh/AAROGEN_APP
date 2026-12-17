# Doctor dashboard and profile

Home displays the authenticated doctor's name and professional verification, counts returned by GET /api/v1/doctors/me, consent events and shortcuts. Patient names and clinical content appear only after opening the protected lists. Patients includes active grants plus pending and historical requests. Clinical work restricts its list to full-history grants with clinical permission.

The read-only profile shows the registration number, specialization, clinic, email and phone where present. Doctor identity cannot be self-approved. The profile also provides language choice, device signals, vault management, session listing, ending another owned session and logout. Password recovery remains on the shared account screen.

The backend supplies no qualification field, unified appointment calendar or live push stream. Appointment controls are unavailable. Recent order references are scoped to the chosen patient and branch. The dashboard deliberately omits patient-identifying previews. In-app notifications use GET /api/v1/doctors/notifications. Live delivery is blocked pending provider acceptance.
