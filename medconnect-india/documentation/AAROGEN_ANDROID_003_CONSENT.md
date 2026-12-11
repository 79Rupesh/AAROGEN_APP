# AAROGEN ANDROID-003 consent and audit

`patient_consent.dart` displays requesting doctor or lab, purpose, disclosing lab, scope, creation, expiry and current status from `GET /api/v1/consent/me`. A pending request can be approved or rejected after explicit confirmation. An active grant can be revoked. Clinical access can be selected only for a verified doctor with full-history scope and still requires FastAPI approval.

The audit view uses the authorized `GET /api/v1/consent/me/history` projection and displays event type and time plus actor or purpose when the contract supplies them. It avoids rendering raw audit details. Server enforcement and consent expiry remain authoritative. Revocation controls subsequent access. Existing copies cannot be recalled through the app. Native rewrapping to share a decryption capsule with a doctor is still handled by the existing web workflow.

