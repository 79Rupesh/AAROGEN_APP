# VAULT-002 antivirus integration

The prior PHR hook recognized a synthetic marker and could return CLEAN with no scanner. The vault now accepts an explicit scanner. An absent scanner, timeout, malformed reply, truncated ClamAV frame or unrecognized outcome yields UNAVAILABLE. Only a recognized CLEAN verdict permits a grant for a stored document. Clinical verification remains a separate decision.

| Verdict | Sandbox action |
| --- | --- |
| PENDING | Persist encrypted quarantine. Deny download and clinical verification. The patient owner may request another scan. |
| UNAVAILABLE | Keep encrypted quarantine and report scanner unavailability. The owner can retry the same scan route after recovery. |
| CLEAN | Permit token issuance subject to source, authorization, consent and storage checks. A patient upload remains clinically unverified. |
| INFECTED | Reject an initial upload and record a denial. If a quarantined document is found infected on retry, retain it as rejected under retention policy and deny release. |

`ClamAV` streams memory chunks using the clamd INSTREAM protocol over a local protected socket with bounded replies and a timeout. It requires a supported local socket, a running trusted daemon, up-to-date definitions and a stream limit matching the upload limit. Its tests use synthetic framed replies. [ClamD protocol](https://docs.clamav.net/manual/Usage/ClamdProtocol.html)

`CloudScanner` targets an explicitly selected private HTTPS service and requires an authenticated, certificate-verifying HTTP client supplied by the operator. It sends document bytes only inside the configured scan boundary, disables redirects and accepts a verdict only if the service echoes the exact plaintext digest. A pending service must support retrying or looking up repeated submissions by digest. Provider-specific jobs, credentials, privacy terms and retention require acceptance before enabling this adapter.

`POST .../documents/{id}/rescan` locks the document and processes only PENDING or UNAVAILABLE stored uploads. Provider exceptions, response text and document bytes are excluded from the response and audit record. This milestone exercised mock scanning and a mock HTTPS transport. A live ClamAV engine or cloud malware service was not configured or tested. [Scanner code](../backend/app/phr/scanning.py)
