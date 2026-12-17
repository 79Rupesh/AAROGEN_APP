# Server-authorized workspaces

| Display | Required workspace response | Available view |
|---|---|---|
| Owner | Active LAB_ADMIN and owner | Laboratory and branch directory with verification, staff, published statistics, current catalog when available, invoices, corrections and handoffs |
| Branch admin | LAB_ADMIN, active assignment and branch_admin | Branch operations, authorized staff or dispatch, booking publication with profile permission |
| Reception | Active assigned RECEPTIONIST | Queue and paging, 14-digit Health ID validation, booking status, payment and order linkage, samples and report versions |
| Collection | Active assigned PHLEBOTOMIST | Assigned or collected home visits with reference, collection phase and appointment window |
| Bench | Active assigned TECHNICIAN | Assigned sample receipt, parameter, technical state, latest QC outcome and analyzer serial |
| Review | Active assigned PATHOLOGIST | Review handoffs, corrections, authorized case status and available QC/report metadata. Signing unavailable |

Discovery is not authorization for a mutation. Actions are server checked. Empty lists never imply a passed QC result or granted permission. Reports and patient history are not exposed through a generic viewer. The visits contract filters handed-off visits out of the active list. There is no inferred handoff completion or separate historical collection ledger. Administrative metrics can be unpublished. The existing operations response can omit staff or handoffs. Desktop operational writes and hardware work are outside DESKTOP-001.
