# AAROGEN BRANCH-003 — Ownership Governance (D1 & D6)

- **D1 Single Verified Owner:** `SandboxOwnerTenure` enforces one active verified owner per laboratory (`409` on duplicate active owner claim; self-nomination blocked `403`).
- **D1 Ownership Transfer & Recovery:** Standard transfer requires incoming owner `ACCEPT` + independent platform reviewer `APPROVE`. Outgoing-owner-unavailable (`RECOVERY_UNAVAILABLE`) requires two distinct independent platform reviewers (`403` on same reviewer).
- **D6 Historical Branch Attribution:** `POST /sandbox/laboratories/{lab_id}/legacy-attributions/{record_origin_id}/resolve` keeps `LEGACY_UNASSIGNED` whenever `conflicting_evidence=True` or non-authoritative evidence has `< 2` distinct sources or lacks a second distinct reviewer (`reviewer_2_id != actor.user_id`). Signed reports and amendments in `SandboxSignedReport` are never modified.
