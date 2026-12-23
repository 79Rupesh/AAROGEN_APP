# Clinical software governance SOP requirements

CLINICAL-ACCEPTANCE-001 · TEST ONLY · 21 December 2026 · **BLOCKED for operational use**

Each row is a separate proposed control document. Every row has version 0.1, status DRAFT, no effective date, no review date and no predecessor. Role labels are responsibilities to assign. Nobody has signed. No clinical procedure is specified.

| Document ID and topic | Owner | Independent reviewer | Required approver | Minimum software checks and evidence to retain |
|---|---|---|---|---|
| CA-01 Patient registration | Registration lead | Privacy lead | Operations head | Record notice, verified challenge, single internal ID allocation, recovery challenge and lookup audit. Stop on ambiguous identity. |
| CA-02 Identity correction | Records lead | Independent identity officer | Privacy lead | Verify requester and evidence, compare masked matches, flag duplicates, record reason, before and after, notify affected party. Prohibit silent joins and report transfers. |
| CA-03 Doctor verification | Credentialing lead | Registration specialist | Medical director | Verify identity, current registration, scope and evidence references externally, record decision, due date, expiry, adverse action and access denial. |
| CA-04 Laboratory verification | Onboarding lead | Quality lead | Operations head | Verify establishment, jurisdiction, owner tenure and actual branch evidence separately. Record suspensions. Check operational eligibility separately. |
| CA-05 Staff authorization | Branch lead | Independent credential reviewer | Lab director | Bind active user, qualification, branch, role, task, duration, grantor and revocation. Test expired and cross-branch denials. |
| CA-06 Order management | Operations lead | Records lead | Lab director | Check consent where required, ID, current offering, price snapshot, branch and request uniqueness. Record cancellation and blocked downstream work. |
| CA-07 Sample identity record | Intake lead | Quality lead | Lab director | Reconcile unique references, custody, identity exceptions, unresolved holds and incident decisions. Keep original links. |
| CA-08 Result import | Integration lead | Quality lead | Lab director | Approve mapping versions and units, bind device and site, check receipt, quarantine, replay and operator provenance. |
| CA-09 Result review | Technical lead | Pathologist | Medical director | Retain original observation, attributed corrections, explicit review, policy-directed escalation, responsible acknowledgment and disposition. No automated release. |
| CA-10 QC approval | Quality manager | Independent qualified reviewer | Lab director | Attach approved SOP version, scope and expiry. Exercise missing evidence, warnings, failures and revocation. Sign off each policy separately. |
| CA-11 Report signing | Signing professional | Security lead | Medical director | Confirm assignment, workstation proof, fresh authentication, approved key, reviewed PDF digest, signature and key revocation checks. |
| CA-12 Report release | Pathologist | Quality lead | Lab director | Recheck identity, source, review, QC and holds in the release transaction. Reconcile encrypted object, authorized recipient and generic notice. |
| CA-13 Report correction | Records lead | Assigned pathologist | Lab director | Reference exact immutable source, reason, independent disposition, recheck QC, new signature and object, verify current and historical visibility. |
| CA-14 Report withdrawal | Incident lead | Privacy lead and pathologist | Medical director | Hold suspected wrong identity, restrict access, preserve original, track incident, decision, authorized notices and residual downloaded copies. |
| CA-15 Consent | Privacy lead | Medical records lead | Governance lead | Verify requester, purpose, patient choice, scope, expiry and immediate revocation. Recheck every retrieval. |
| CA-16 Privacy requests | Privacy desk | Independent privacy officer | Governance lead | Verify identity and authority, track receipt and decision, scope export, check holds and prove fulfillment separately from case closure. |
| CA-17 Financial reconciliation | Finance lead | Independent accountant | Finance controller | Match invoice to order, reconcile receipt, provider event, ledger and refund. Investigate duplicates without changing clinical history. |
| CA-18 Security incidents | Incident lead | Security assessor | Authorized executive | Restrict access, preserve minimal evidence, triage impact, involve privacy/legal, document reporting decision, remediation and retest. |
| CA-19 Downtime | Service lead | Clinical safety lead | Operations head | Fail closed on uncertain authority, queue availability notices, preserve identifiers, reconcile pending work and duplicates before resuming. |
| CA-20 Backup and recovery | Infrastructure lead | Independent recovery tester | Security and operations heads | Authorize scoped recovery, protect key custody, verify signatures, consents, ACLs, policies and finance on isolated replay. Record measured loss and time against approved objectives. |

For each controlled revision store document ID, version, accountable named owner, independent reviewer, authorized approver, evidence links, signed digest, scope, training record, effective and review timestamps with timezone, status, superseded version and change rationale. Require approval before activation, preserve prior signed revisions and block expired, missing or revoked policy dependencies. Rehearse rollback, exception ownership and individual access withdrawal. Qualified personnel must supply all clinical content. This register does not activate any workflow.
