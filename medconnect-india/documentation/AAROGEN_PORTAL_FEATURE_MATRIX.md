# Portal feature matrix

| Portal | Existing live workflow | Target work and acceptance |
| --- | --- | --- |
| Patient | Card/QR, profile, booking, bills, report history and consent management | Branch-specific services, location, available slots and policies; Vite and Flutter parity. |
| Doctor | Enrollment/verification, access requests, approved patients, clinical entries, orders and shared reports | Equivalent consent, expiry, revocation and session guards in NestJS; Vite workflows. |
| Lab owner/admin | Lab membership, counts, catalog, inventory, QC and operational finance | Branch authorization and complete ownership/finance workflows. |
| Reception | Patient intake with local MRN, ordering, collections and invoicing | Branch slots, receipt printer and discount policy acceptance. |
| Technician | Worklist, specimens, entry/review and QC-related data | Device-backed reconciliation, rejection reasons and full target workflow parity. |
| Pathologist | Review, verification, enrolled-key signing and amendments | Managed signing keys, production verification and regulatory review. |
| Platform admin | Professional verification and limited lab administration | Complete platform-level support, audit and role administration. |
| Supplier and printing partner | Existing routes and components | End-to-end tenant-authorized supplier/printing operations and hardware acceptance. |

The workflow tests exercise a subset of each role. See [current evidence](AAROGEN_TEST_REPORT.md) and [backend permission definitions](../backend/app/api/deps.py).
