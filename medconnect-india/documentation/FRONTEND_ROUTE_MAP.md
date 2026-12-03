# MedConnect India — Frontend Route Map

## Public Routes
- `/` — Public landing page (10-section order: Navbar, Hero, Trust/Capabilities, Services Overview, How It Works, Role Workspaces, Security & Privacy, FAQ, CTA, Footer).
- `/about` — Platform mission and architecture overview.
- `/services` — Accurate capability catalog (Live vs. Phase 6).
- `/contact` — Support channels and Patient ID recovery link.
- `/privacy` — Zero-knowledge & consent privacy policy.
- `/terms` — Terms of service and practitioner verification notice.
- `/faq` — Frequently asked questions.

## Auth & Recovery Routes
- `/login` — Split-screen login with `PasswordField` visibility toggle (`HttpOnly` cookies + CSRF).
- `/register` — Patient (OTP + Permanent ID), Doctor, and Laboratory registration tabs.
- `/patient/recover` — Self-service OTP + demographic Patient ID recovery.

## Role Portals
- `/patient` — 11-section Patient Portal (Overview, My Health ID, Digital Health Card, Diagnostic Reports, Test History, Doctor Access, Manage Doctor Access, Family Profiles [honest unavailable], Notifications, Help & Support, Profile & Settings).
- `/dashboard/doctor` — 9-section Doctor Portal (Overview, My Profile + X25519 Key Vault, Verification Status, Consent Requests, Authorized Patients, Shared Reports, Report History, Notifications, Settings).
- `/dashboard/lab-admin` — 16-section Lab Owner/Admin Portal.
- `/dashboard/pathologist` — 8-section Pathologist Portal.
- `/dashboard/technician` — 9-section Technician Portal (with honest Lab Gateway hardware status).
- `/dashboard/receptionist` — 8-section Receptionist Portal (registration, blind-index lookup, order creation).
- `/dashboard/supplier` — 8-section Supplier Portal (Phase 6 unavailable state).
- `/dashboard/printing-partner` — 7-section Printing Partner Portal (Phase 6 unavailable state + scoped security notice).
- `/platform` — 12-section Platform Admin Console (real `/laboratories` governance, least-privilege no-PHI).
- `/lab` — Full Laboratory Clinical Workbench.
