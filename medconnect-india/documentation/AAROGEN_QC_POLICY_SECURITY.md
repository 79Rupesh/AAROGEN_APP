# Quality policy security

Quality configuration lives in the existing booking sandbox. Policies specify the laboratory, optional branch, optional bound analyzer and optional test, required controls, frequency, validity, acceptance, explicit warning and failure dispositions, effective and review dates, and SOP reference and version. RLS checks live session, tenant and scoped quality grant or named clinical assignment.

Revision 0024 installs `backend/app/booking/quality_access.sql`, enforces independent lifecycle transitions and preserves superseded versions and prior QC decisions. Approved policy content is immutable. A partial unique index allows one active version per exact scope. Auditor records include the responsible actor and time. Branch analyzer binding can be revoked without losing prior run or report references. Draft and approval capabilities are independently provisioned by the sandbox custodian.

Quality Policy screens let managers create policies, submit for independent decision and inspect branch evidence. Synthetic control values and acceptance intervals appear only in TEST ONLY fixtures.
