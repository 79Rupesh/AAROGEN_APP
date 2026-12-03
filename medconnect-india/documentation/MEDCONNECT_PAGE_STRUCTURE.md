# MedConnect India — Page Structure & Route Map

- `/` (`src/app/page.tsx`): Public landing page with header, Hero (`Connected Healthcare. Simplified for Everyone.`), 4 Platform Benefits cards, How It Works workflow, Platform Features, role sections (`For Patients`, `For Doctors`, `For Laboratories`, `Healthcare Partners`), Security & Privacy section, and Footer.
- `/login`, `/register`: Cookie-authenticated login and OTP-verified patient registration.
- `/patient` (`src/app/patient/page.tsx`): Patient Portal — Digital Health Card & QR, Diagnostic Reports (browser decryption + Ed25519 verification), Manage Doctor Access (consent + zero-knowledge key re-wrapping), Help & Support, ID Recovery modal.
- `/patient/recover`: Self-service OTP + demographic Patient ID recovery.
- `/dashboard/doctor` (`src/app/dashboard/doctor/page.tsx`): Doctor Portal — Overview, My Profile (with X25519 Key Vault + PoP enrollment/rotation/revocation), Consent Requests, Authorized Patients, Shared Reports (browser decryption + Ed25519 verification), Report History, Notifications, Settings.
- `/dashboard/lab-admin`, `/dashboard/technician`, `/dashboard/pathologist`, `/dashboard/receptionist`: Role-specific laboratory dashboards backed by live tenant APIs (`/patients`, `/catalog`, `/reagents`, `/resources`, `/qc/lots`) and `/lab` workbench.
- `/dashboard/supplier`, `/dashboard/printing-partner`: Phase 6 partner portals clearly marked under development until backend B2B APIs exist.
- `/platform`: Platform Operations Admin console (least-privilege tenant overview, no patient PHI exposed).
