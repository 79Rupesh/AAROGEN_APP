# AAROGEN existing project audit

7 December 2026. The baseline is the working tree under `medconnect-india/`, including uncommitted portal, API, Docker and revision 0018 changes. The root README is a label. The application README and LIMS delivery report describe how to run the current system.

| Area inspected | Current implementation and evidence | Migration concern |
| --- | --- | --- |
| Web | React, TypeScript, Next.js App Router and Tailwind. The tree contains 124 page entry points. Shared auth, API and vault code lives in `frontend/src/lib`. Browser tests cover sign-in, role selection, mobile layouts and the card. | Router, same-origin rewrites, cookies, CSP and crypto workers must have replacements before a Vite cutover. Keep the approved PNG under `frontend/public/branding/`. |
| Clinical API | FastAPI, Pydantic and SQLAlchemy; 127 documented operations on 113 paths. Authentication checks the user and active session. Lab reads require active membership, permissions and transaction-local RLS. Doctor access also depends on patient consent. | The patient router is mounted under both patient and laboratory prefixes. Inventory alias usage before removing routes. Several responses are untyped. |
| Database | PostgreSQL, distinct runtime/migration roles, Alembic revisions 0001 through 0018 at intake. The numeric card migration adds 0019. Clinical relationships use UUIDs. | Prisma introspection alone cannot reproduce RLS, grants, triggers or expression indexes. Avoid competing writers and migration histories. |
| Identity | Registration, household phone disambiguation, card, QR and recovery existed with Base32 identifiers. This delivery maps issued cards to numeric IDs and enforces immutability. | Independent accounts without verified common evidence still need assisted reconciliation. A telephone number can identify a household. |
| Clinical and financial workflow | Authenticated booking, order-level price snapshots, collection, payments, sample rejection/recollection, reviewed results, signed reports and consent revocation are exercised by the backend suite. | Branch-specific slots, online settlement, refunds and the full target permission model require more work. A displayed lab price alone cannot establish slot availability. |
| Reports and infrastructure | New signed encrypted payloads are persisted in PostgreSQL. Legacy encrypted files still have a mounted volume. Docker/Nginx and backup utilities exist. | Private object storage and production KMS/HSM, restore rehearsal with deployment keys and signed hardware acceptance are outstanding. |
| Gateway and notifications | ASTM/HL7 drivers, durable local buffer, HTTP sync and label generation exist. Notification code formats messages. | Device authentication/authorization, delivery callbacks, idempotency after a lost acknowledgement and physical interoperability need acceptance. |
| Other portals | Supplier, printing and platform administration have UI. Laboratory creation and professional verification have some administrative APIs. | Several screens explicitly report unavailable operations. Keep those boundaries visible until backend workflows exist. |
| Target clients | No Flutter pubspec, Vite application or Tauri configuration at intake. Earlier Android notes assessed Capacitor. | The approved Android target is Flutter. All clients must use the central service. |

## Preservation and refactoring

Preserve the entire Alembic sequence, patient UUIDs, printed aliases, lab MRNs, signed report versions and key capsules, audit/financial records, frontend vault implementation, edge gateway, test fixtures, brand assets and prior delivery evidence. Preserve pending Git changes, including the untracked revision 0018 and frontend library. A clean checkout must include those files before a release build.

The dual patient router mount and client routing are refactoring candidates after caller usage is known. This session consolidated the repeated recovery form logic and removed four unused imports/helper declarations reported by lint. Existing portal shells are candidates for gradual reuse through React Router.

No TODO or FIXME markers were found under the inspected API, UI and gateway source at intake. The gaps above were found by following handlers, schemas, persistence and tests. The historical reports describe earlier snapshots; this session's tests and limits are in [the test report](AAROGEN_TEST_REPORT.md).
