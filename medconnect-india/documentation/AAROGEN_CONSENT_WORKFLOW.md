# Patient-to-doctor consent

A doctor requests access using the public card reference, laboratory, purpose, scope and duration. A printed legacy reference resolves to the same UUID as the numeric card. The request begins pending. The patient reviews the request and can grant or revoke it. Doctor reports require the effective grant, correct scope/order, verification and the correct key capsule. Revocation stops subsequent authorized retrieval.

Keep the patient consent decision separate from staff access to the laboratory's own orders. Preserve the audit history through client and backend migration. Test patient-to-doctor encrypted report access, wrong recipient, expiry and revocation after a previously successful read. See [consent implementation](../backend/app/api/v1/consent.py) and [doctor key tests](../backend/tests/test_doctor_key_rewrapping.py).
