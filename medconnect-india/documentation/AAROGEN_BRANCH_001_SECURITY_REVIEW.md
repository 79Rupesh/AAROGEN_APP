# BRANCH-001 security review and approval record

**Review date · 8 December 2026. Approved for BRANCH-002 sandbox implementation.** Production database, permissions and endpoints remain unchanged; production activation requires separate approval. The lab is the outer tenant. Each protected staff operation also needs current authority for the site, purpose and record. Owners receive governance information. A clinician who also owns the lab must independently qualify for clinical access. The controls below are acceptance requirements for BRANCH-002.

## Threats, controls and proof required

| Risk | Required control | Acceptance evidence before activation |
| --- | --- | --- |
| A valid account submits another lab's UUID or uses a shared Permanent Health ID | Derive tenant from a verified session and active grant, check each nested reference by tenant, use composite FKs and forced RLS. Patient and doctor consent use recipient-bound paths. | Two labs share a synthetic patient. Try order, report, invoice, export and nested resource reads and writes with a permitted account from the other lab. All must deny without confirming object existence. |
| A staff member selects a different site, guesses a task or reuses a pooled connection | Require an active explicit site grant and an authorized origin or named, accepted task. Use transaction-local context, clear connections on checkout and reject missing scope. | Alternate A/B, clinical, governance and empty-context requests on the same pool. Handoffs must expose only the assigned record, stage and fields. |
| A legacy route, aggregate, event stream or background job reveals private records | Inventory every API, export, summary, report download and consumer. Recheck grants at execution and delivery. Suppress small and complementary cells, overlapping filters and differencing queries. | Test each entry point with excluded records, pagination, overlapping periods and cache reuse. A parallel lab-wide staff route blocks tenant activation. |
| A cached role or in-flight write survives revocation | Read live grants on fresh requests. Serialize revocation with sensitive writes on the same rows. Recheck time and authority after locks. End affected streams and queued deliveries. | One ordering must let the earlier authorized write commit before revocation. When revocation commits first, the payment or signing attempt must fail. Test expiry, reconnect and retry with the original token. |
| Staff promote themselves, transfer signing authority or reuse an outgoing owner's mandate | Separate governance, credential attestation, branch appointments, case assignment, site evidence and personal signing key. Bind elevated approvals to the active tenure. | Exercise self-grants, stale mandates, disputed transfer, expired credential, absent site proof, task withdrawal and replacement signer. Verify refused release and intact prior signatures. |
| Uncertain legacy origin acquires branch visibility | Keep unresolved/disputed records restricted. Require independent case review and event-specific evidence. Record all corrections as new revisions. | Compare signed bytes, digests, invoice amounts and original audit rows before and after attribution. Exercise a moved instrument, conflicting sources, an amendment and a stale decision. |
| An audit event discloses patient data or a mutation succeeds without evidence | Use a strict event allowlist, limited access, atomic success audit and a separate durable path for rejections. | Induce audit failure, a rejected mutation and an idempotent replay. Verify unchanged protected state on failure and one committed success event for one mutation. |

## Audit contract for every ownership and delegation change

| Field group | Required values and handling |
| --- | --- |
| Identity and scope | Event UUID, operation, actor user UUID, capacity, validated laboratory UUID, branch UUID and target user UUID. A lab-level ownership event has a null branch and explicit lab scope. A non-person target uses its typed opaque resource reference. For a handoff record both sites and the designated recipient. |
| Before and after | Allowlisted structured assignment fields including role/capability, case or appointment reference where applicable, effective interval, status and revision. Creation has an empty prior state. Revocation retains the closed grant and effective time. Capture outgoing and incoming tenure references for a transfer. |
| Decision | Record request time, decision time and effective time in UTC, initiator, decision actors and stages, approval state, policy version, structured reason and restricted evidence reference. Distinguish a nomination, pending approval, denial and effective change. Record the applied outcome only on commit. |
| Request and retries | Correlation ID, idempotency ID, authenticated client/channel and server-derived request metadata where justified. Accept transport metadata only from trusted infrastructure. Record denials using validated scope and a bounded reason code. Treat an unvalidated identifier as untrusted input. |

For example, revoking a technician's appointment at A records the actor, lab, A, the technician and grant revision, the transition from active to revoked, decision and effective times, the reason and the request ID. A pending nomination leaves the effective role unchanged. Neither event needs a patient name, Health ID, email, report text, clinical evidence, raw request body, bearer token, cookie, signing key or PDF. Keep restricted evidence out of the event payload.

Commit the grant change and successful audit insert in one database transaction. If either write fails, roll back both and deny the change. The current audit helper uses its caller's session, so rejected transactions need a separate durable, access-controlled denial sink with deduplication and rate controls. An unavailable sink must preserve the denial and raise an operational alert. Restrict update, delete and truncate for the runtime role. Grant case-limited audit reads to named reviewers, record privileged reads/exports, and protect backups. Agree retention, disposal, evidence custodians and restore procedures before collecting operational records. [Existing audit writer](../backend/app/services/audit.py) · [proposed database controls](AAROGEN_BRANCH_001_DATABASE_PROPOSAL.md).

## Evidence from the isolated review

The `--branch-review` runner initialized a fresh loopback PostgreSQL 18 cluster at existing migration head `0019_numeric_health_ids`. The transactional two-lab, three-branch constraint rehearsal passed. Six focused tests passed with five warnings from Windows asyncio deprecations and pytest collection of the mapped `TestOrder` class. The runner stopped the temporary cluster. The inspection read catalog and synthetic fixture aggregates only. [Runner](../backend-nest/test/run_parity.py) · [schema counts and joins](AAROGEN_BRANCH_001_EXISTING_SCHEMA_AUDIT.md).

| Same active credential | Observed result |
| --- | --- |
| Technician with assignments at A and B in the temporary decision model | Real FastAPI worklist returned 200. The model permitted A and B and denied missing branch and foreign lab. |
| A revoked and committed | A fresh decision with the same token denied A and permitted B. The model read the current authenticated profile and database grant. |
| Administrator disabled that technician's real lab membership through FastAPI | The same token received 403 on the real worklist. Its self-profile remained accessible and the modeled B decision denied access. |

Branch checks in this test use a temporary relation. Real lab revocation uses the application's existing session and membership paths. Production branch predicates, concurrency, jobs, exports, trusted workstation proof and rollback still need implementation-level tests. No production database, permission, migration or endpoint changed in this review. [Active-session regression](../backend/tests/test_branch_policy_review.py).

## Outstanding decisions and launch inputs

The project owner approved D1–D8 for the sandbox with the D5 clarification. Laboratory operations must nominate an ownership verifier, credential reviewers, records coordinators and recovery contacts. Before branch activation, the team must supply a verified site/roster inventory, trusted workstation and instrument placement evidence where used, review capacity, retention and audit-access rules, disclosure controls for overlapping aggregates, and an accountable emergency-work reconciliation process. Until a prerequisite is satisfied, the affected capability stays closed.

| Decision record | Value |
| --- | --- |
| Current disposition | **Approved for BRANCH-002 sandbox implementation (with D5 clarification)** |
| Approver, decision time and approval reference | Project Owner · 2026-12-08 · BRANCH-001 D1–D8 Sandbox Approval |
| D5 clarification | Branch Admin can void only unpaid invoices belonging to their explicitly assigned branch. Mandatory reason and permanent audit record required. Paid or partially paid invoices cannot be voided. Refunds and settlements require separate authorization. |
| Requested scope | D1–D8 for BRANCH-002 implementation in an isolated sandbox environment |
| Production activation | **Frozen / Unchanged.** Production database, permissions and endpoints remain unchanged; production activation requires separate approval. |

Production activation requires separate approval. [Decision register](AAROGEN_BRANCH_001_AUTHORIZATION_POLICY.md) · [API contracts](AAROGEN_BRANCH_001_API_PROPOSAL.md).
