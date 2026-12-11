# Download authorization and RLS review

The PHR sandbox reuses the platform JWT, CSRF and live-session checks. Only an authenticated owner, a verified doctor with applicable consent or an active permitted member of the source laboratory can receive document bytes. Lab access requires the issuing lab's grant and eligible released source. Branch-specific laboratory records remain closed to lab-wide membership. A Health ID or storage identifier confers no permission.

## Grant contract

The earlier HMAC covered the actor, document and second-level expiration and could be redeemed repeatedly. The replacement signs a random grant UUID, expiry, actor, login session, patient, storage tenant, document, role and current consent ID/version/purpose. The MAC has a download-specific domain. Only the opaque grant ID, expiry and MAC travel to the client. Old grant helpers are retained for PHR historical helper compatibility. The download route accepts only the new format. Independent authorized downloads each receive their own grant.

Before decryption and again at final release, the API checks current authorization and the grant. A PostgreSQL transaction advisory lock serializes redemption of that grant. The append-only successful download audit uses its UUID as the event ID. Audit and single use take effect in the same commit. A failed audit releases no bytes and a failed operation never earns a successful receipt. An already-used grant is denied. Separate tests cover three concurrent redeemers, a second real session for the same person, another document, changed consent purpose, an expired session, revocation during I/O and removal of source-lab permission.

## Catalog and source integrity

The audit found unrestricted source rows and UPDATE rights on purportedly immutable source/version records. The sandbox adds patient ownership and forced RLS for sources, revokes those UPDATE rights and qualifies parent/child foreign keys by patient. Existing uniquely attributable sources are backfilled. Unreferenced legacy sources without an owner remain invisible. An ambiguous linked source fails constraint validation and needs reviewed reconciliation. Schema setup verifies the testing environment and a local test/sandbox database before DDL.

A verified doctor with current DOCTOR consent may amend only their own doctor-authored source. A patient-upload verification requires a patient source and, for promotion, clean stored vault documents. Laboratory timeline/detail reads check eligible current membership and source lab/branch. A patient's grant cannot preserve lab access after removal of that membership.

RLS is tested using `medconnect_app_user`, with superuser and BYPASSRLS both false. All seven PHR tables have ENABLE and FORCE RLS. Missing or unrelated patient context returns no source rows. Rollback and pool reuse clear the transaction-local setting. Database constraints reject an inconsistent child/parent patient relationship. The service sets the RLS context after authenticating a request. A database credential capable of arbitrary application SQL is a trusted component and is outside the patient-facing authorization boundary. [Authorization tests](../backend/tests/test_vault_002_verify_authorization.py) · [RLS tests](../backend/tests/test_vault_002_verify_rls.py)
