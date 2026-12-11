# AAROGEN ANDROID-003 patient dashboard

`apps/android/lib/features/patient/patient_dashboard.dart` adds the Home, Book tests, Medical records and Profile navigation. Home reads card, recent reports, prescriptions, samples and pending consent independently. Upcoming bookings and the in-app appointment notification entry appear when the LAB sandbox is configured.

Profile includes the current account name, phone and email where supplied, separate Health Card and consent views, and the actual editable `PatientProfile` fields. Recovery remains available via the existing sign-in flows. Legal links use the configured legal origin. There are no provider delivery or reminder assumptions.

`patient_widgets.dart` renders service-specific loading, empty and retry states. Clinical rows and statuses come from the backend.

