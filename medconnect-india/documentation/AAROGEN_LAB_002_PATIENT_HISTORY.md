# Patient report history

History joins the order and laboratory patient record to the permanent GlobalPatient UUID. The lab-booking sandbox enriches existing report summaries with attributed branch, pathologist, version and digest. Existing health ID aliases continue to identify the same patient in authorized intake.

The Patient Portal retrieves only the account's report envelope and capsule, unlocks the existing browser keystore and verifies Ed25519, AES-GCM and SHA-256 before displaying the PDF. Blob URLs are revoked when the viewer closes. The database acceptance scenario creates separate laboratories and verifies both reports remain accessible from the same patient identity.
