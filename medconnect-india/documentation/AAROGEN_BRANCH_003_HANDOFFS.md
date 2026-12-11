# AAROGEN BRANCH-003 — Same-Lab Branch Handoffs (D5)

- Originating branch and receiving branch must belong to the same `laboratory_id`; cross-laboratory handoffs fail closed (`403`).
- Originating record origin must be in `ASSIGNED` state at the originating branch (`integration.py` `create_work_handoff` check).
- Receiving assignee must hold an active membership or pathologist assignment at `receiving_branch_id`.
- Receiving branch must explicitly acknowledge (`POST .../work-handoffs/{handoff_id}/acknowledge` → `ACCEPTED`) before downstream verification/signing proceeds.
- `GET /sandbox/laboratories/{lab_id}/branches/{branch_id}/handoffs` exposes incoming/outgoing handoffs only to authorized branch staff/pathologists (`WORKLIST`) or verified owners.
