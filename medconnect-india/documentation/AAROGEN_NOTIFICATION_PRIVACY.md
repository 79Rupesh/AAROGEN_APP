# ANDROID-006 | Minimum disclosure

The external payload allowlist in `backend/app/services/notifications.py` contains only an opaque inbox reference and a fixed general account update in English or Hindi. Target UUID and job idempotency key are internal transport metadata. Never concatenate source events, error bodies, URLs, patient identity, staff names, medical results, prescription details, addresses, tokens, credentials or OTPs into a provider message. Even general app usage can be sensitive. Review metadata and processor retention before activation. Android channels request secret lock-screen visibility.

Detailed kinds and times are shown only through an authenticated, scoped inbox. The app does not persist that list. Navigation sends an ID to the server and does not carry a grant or PDF. Prefer the authenticated current report status even when opening a historical notice. Never attach private logs, screenshots or records to support requests.

## Recall boundary

A withdrawal or hold is durable even with optional channels off. The clinical ledger and current report authorization remain authoritative. A read marker, attempted delivery or provider receipt cannot establish that a patient understood a recall. Keep the affected family blocked according to the clinical workflow. The designated laboratory authority must assess impact, identify affected recipients via authorized records, apply its approved direct-contact and escalation SOP, document attempts and acknowledgments, handle unreachable recipients through its escalation chain and record independent closure. No invented deadlines or automated clinical decisions. Governance and independent approval remain required.
