# AAROGEN Implementation Tracker — Baseline

| Domain | UI | API/data | Authorization/persistence | Baseline status | Blocking finding |
| --- | --- | --- | --- | --- | --- |
| Public website | Present | No contact-ticket flow | N/A | Partial | A-09, A-11 |
| Patient identity/recovery | Present | Present | Present in code/tests | Substantial; environment unverified | R-02, R-03 |
| Patient profile/photo | Present with unavailable banner | Missing | Missing | Incomplete | A-06 |
| Consent/reports | Present | Present | Consent/key-capsule controls present | Substantial; environment unverified | A-02, R-02 |
| Doctor profile/keys/consent/reports | Present | Present | Present in code | Substantial; environment unverified | R-02 |
| Doctor clinical actions | Present | Missing | Missing | Incomplete | A-05 |
| Lab registration/order/result/signing | Present | Present | Role/RLS code exists | Substantial; environment unverified | R-02 |
| Inventory/QC | Present | Present | Role/RLS code exists | Substantial; environment unverified | R-02 |
| Supplier portal | Present | Missing | Missing | Incomplete | A-03 |
| Printing partner portal | Present | Missing | Missing | Incomplete | A-03 |
| Platform administration | Present | Mostly missing | Missing dedicated boundary | Incomplete | A-04 |
| Brand assets/rebrand | Partial | N/A | N/A | Incomplete | A-09, A-10 |
| Production deployment | Config present | Unverified | Hard-coded DB passwords | Blocked | A-01, A-02, R-01 |
| Automated testing | 71 backend tests discoverable; E2E present | Environment-dependent | E2E stale | Partial | A-08, A-13, R-02 |

No implementation work is authorized by this tracker.

