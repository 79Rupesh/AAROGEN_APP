# Permanent Health ID

An AAROGEN Health ID is a string of 14 ASCII digits. The first 13 are sampled uniformly with Python's operating-system-backed `secrets.randbelow(10**13)` and padded with leading zeroes. The final digit is a Luhn check digit. This gives 10 trillion possible identifiers. Treat every digit as text in clients, spreadsheets and QR decoders. Authorization uses the authenticated account, tenant permissions and consent.

`global_patients.id` is the permanent internal UUID. `global_patients.permanent_patient_id` contains the public number once a card has been issued. `legacy_patient_id` stores the previous printed reference on the same row. Lab MRNs belong to `lab_patient_records` within a laboratory tenant.

Issuance locks the person row, uses a unique database index, retries only a collision on that index, and records an issuance event in the same transaction. A PostgreSQL check validates the numeric checksum. A trigger prevents reassignment or clearing of issued identifiers. Registration verifies its OTP. A signed-in account uses its existing UUID link. Unresolved lab matches require verified evidence before a new portal card can be linked.

Patient card, registration and successful recovery responses continue to return `permanent_patient_id` as a string. Old printed cards work at lab intake, staff QR resolution and doctor consent requests. The QR envelope keeps its existing version and issuer for scanner compatibility. Its payload carries the card reference and issuer metadata. Report content, names and credentials stay out of the envelope.

Recovery challenges a verified mobile contact, handles shared contacts, and returns the existing number. When a caller supplies a name and birth year, both must match. Contact changes and lost vault keys require separate workflows. See [the database migration plan](AAROGEN_DATABASE_MIGRATION_PLAN.md).
