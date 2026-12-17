# ANDROID-005 | Remaining work and release gates

| Area | Status | Required evidence or contract |
| --- | --- | --- |
| Six workspaces | VERIFIED WITH LIMITATIONS | Current operational views, server grants, automated widget and device coverage. Complete touch traversal for all roles, accessibility review, low-memory and hardware tests are outstanding |
| CLINICAL-004 | PARTIAL | Updated source passes synthetic clinical acceptance. Original binary failed configuration. Full browser consultation and prescription authoring and full touch-only authoring remain unverified |
| Owner and administration | PARTIAL | First branch bootstrap for a lab with no sites, invitation and full account management, credential lifecycle, packages and preparation metadata, privacy-protected order and revenue summaries and paginated operational history |
| Reception and billing | PARTIAL | Separate approved desk registration and duplicate verification, standalone or doctor-linked intake, authorized discounts and receipt rendering. No live provider transactions or settlement |
| Field and bench | PARTIAL | Field acceptance, on-premises collector assignment, label printer, optics, recollection and professional SOP approval. No hardware or vendor command interface |
| QC and laboratory reports | VERIFIED WITH LIMITATIONS | TEST ONLY policy acceptance, binding, custody, review, signed encrypted release. Production SOPs, independent clinical review and on-site workstation controls are required. Unattested mobile signing is blocked |
| Inventory and staff notifications | PARTIAL | Existing lab-level list and patient notifications. Branch inventory attribution, audited receiving and consumption, a staff event feed and provider receipts need accepted contracts. Stock and delivery statuses must stay server-authoritative |
| Infrastructure and security | PARTIAL | Independent assessment, hosted scanning evidence, production MFA and Redis acceptance, TLS and real pins, device integrity and key custody, backup and restore, approved PHR storage, private S3, managed KMS, live malware scanning, SMS and SMTP |
| Physical Android | NOT EXECUTED | Authorized phone required for camera permission, QR and sample scans, secure storage, session recovery, network transitions, device integrity and startup measurements |
| Production | BLOCKED | Remaining clinical, provider, hardware, licensed diagnosis catalog, legal, privacy and operational controls plus explicit release authorization |

## Next milestone

**CLINICAL-005 — Laboratory report correction and amendment governance** is recommended next. It remains unimplemented here. Doctor prescription amendments do not confer laboratory amendment authority. Retain original signed bytes and every prior version. The following are required capabilities for future contracts. They are not existing HTTP routes.

1. An authorized correction request ties the source report ID, expected version and digest to a reason, requester, laboratory, branch and idempotency key. Preserve denial and supersession history.
2. A restricted reviewer can inspect the original and proposed changes and record a disposition, professional identity and evidence without editing the original. Required independent review and separation of duties must be approved.
3. The workstation rechecks the named assignment, credential, session, QC and current recipient. It prepares a new version with the prior version link, reason, exact PDF digest and canonical signing payload.
4. Atomic release validates the new signature, enforces optimistic concurrency, wraps new recipient material and commits the version chain, audit and notification event. Reject stale or duplicate release without altering history.
5. Patient and consent-eligible doctor history must clearly label superseded reports, expose permitted versions, enforce revocation and avoid duplicate timeline records. Verify two simultaneous amendments, interrupted publication, tampering, wrong branch, missing evidence and revoked access.

GATEWAY-002 remains the separate analyzer and vendor milestone. No release activity is authorized by this report.
