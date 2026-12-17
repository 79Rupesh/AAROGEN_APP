# CLINICAL-005 API matrix | isolated booking service

The base B is `/api/v1/lab-booking/labs/{lab}/branches/{site}`. Path identifiers are UUIDs. C is `B/corrections/{order}`. The source of truth is `backend/app/booking/corrections.py`. See also `app.py` for session and peer limits and `staff.py` for MFA.

All B routes require an active authenticated session and active laboratory staff membership with current MFA for that lab. Tenant context is set by the server. Branch eligibility and named assignments are live database decisions. All B routes share the existing booking limit of 180 requests per hashed peer address per minute, persisted in PostgreSQL. Excess returns 429 with Retry-After 60. Session confirmation shares that bucket. No new external Redis validation is claimed. Responses use no-store.

| HTTP route | Input | Output | Additional authority and scope | Audit |
|---|---|---|---|---|
| GET B/corrections | offset 0..100000 | Up to 50 latest issued order summaries with family, order_number, source, version, stage, request_id, revision | WORKLIST and named processing or on-site signing authority per case | CORRECTION_QUEUE_VIEWED |
| GET C | Order UUID | Role, family, source and digest, lifecycle, request revision, original results, proposed changes, notice, QC trace and recent history | Current correction_role for this issued order. Held and withdrawn cases suppress original results | CORRECTION_COMPARED |
| POST C | OpenRequest, Decision, Draft, Advance or Publish below | request_id, revision, stage and operation-specific output | Named actor and stage matrix below. Clinical decisions require the independent authorized signing workstation and fresh five-minute password confirmation | CORRECTION_ followed by resulting stage. Denied commands produce CORRECTION_DENIED or AMENDMENT_SIGNATURE_DENIED |
| GET B/operations | Site | Existing operational object plus corrections array with stage and total | OWNER or delegated VOID authority. Only counts in the correction component | Existing operational access audit |
| GET B/review-tasks | Site | Up to 50 assignment records including correction_stage | WORKLIST, current term, credential and matching assigned VERIFY task. No result fields | LAB_REVIEW_TASKS_VIEWED |
| POST /api/v1/lab-booking/labs/{lab}/session/confirm | Account password | Existing confirmation | Current user, laboratory and session. Does not confer assignment or signing rights | Existing reauthentication audit |

## Command bodies

* REQUEST supplies UUID request_id, source UUID, positive source_version, 64 lower-case hexadecimal digest, category, reason and optional support up to 600 characters. Only a named technician with accepted PROCESS work may open an eligible latest report.
* Subsequent commands use request_id and the current strict integer revision in 1..10000. Decision actions CLARIFY, ANSWER, ACCEPT, REJECT, APPROVE and WITHDRAW require a reason. Reasons and notices are 3..400 characters. ANSWER is for the original author. Other decisions require an independent reviewer.
* SAVE takes notice and up to 100 unique changes with result_id, value of 1..64 characters and explicit ResultFlag. Only the author can save or SUBMIT. No patient, unit, analyzer, permission or reviewer identity can be assigned by input.
* PREPARE returns challenge, digest, message and base64 PDF. RELEASE requires challenge, digest and 88-character base64 signature. Both require the approving pathologist and matching live evidence. RELEASE adds report_id, version and digest. Consult [the transition table](AAROGEN_CLINICAL_005_CORRECTION_WORKFLOW.md) for every permitted source state.
* 401 covers retired sessions, 403 missing authority, 404 unavailable resource, 409 conflicts and failed evidence, 410 protected recall, 422 invalid input and 400 a failed signature. No raw input is returned on schema errors.

## Existing recipient routes extended

| Route | Input and response | Scope and controls |
|---|---|---|
| GET /api/v1/patients/me/reports | Own history list | Active patient, matched ownership and issued versions only |
| GET /api/v1/patients/reports/{report_id}/encrypted | EncryptedReportResponse, including tenant, order, issuance and lifecycle | Owned patient capsule. Refuses holds or withdrawals |
| GET /api/v1/doctors/reports | Optional consent_id, authorized history list | Current Doctor, patient, tenant and active applicable scope |
| GET /api/v1/doctors/reports/{report_id}/encrypted and GET /api/v1/doctors/reports/{report_id}/capsule | Protected report or Doctor capsule with current metadata | Fresh authorization on every retrieval. Decryption needs a valid matching key and per-version capsule |
| POST /api/v1/consent/{consent_id}/capsules | Existing recipient-bound capsule collection | Approving patient, current grant, correct report and Doctor key. Held objects denied |

Summaries include version, latest_version, lifecycle and signed issuance metadata when applicable. Protected retrieval emits REPORT_VERSION_ACCESSED on the sandbox path. Other consent and list audit and authentication rules are inherited. No new endpoint-specific rate or MFA override is added to recipient routes. The booking IP bucket does not cover these paths. Hosted session, MFA, API gateway and Redis acceptance are separate release gates.


## Notification projections

GET /api/v1/lab-booking/me/notifications merges previous booking events with recipient-safe notices after verified patient ownership. It accepts offset 0..100000 and returns up to 50 id, kind, created_at and reference objects. The reference for a report is a generic instruction. It inherits the booking peer limit and the authenticated self-service session.

GET /api/v1/doctors/notifications returns up to 50 authorized consent or report events with id, event_type, created_at and details. The sandbox reuses require_doctor_session and the current authorized report query on every refresh. Correction details are empty. Doctor grant expiry, scope and revocation apply before projection. There is no extra per-route limiter or separate read receipt. Both feeds use persistent source events with existing transition audit. No recipient-supplied lab or report identifier selects the events.
