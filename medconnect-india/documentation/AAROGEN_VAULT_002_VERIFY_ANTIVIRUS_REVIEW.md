# File validation and antivirus review

Previously, new uploads could pass the file-type gate with a recognized prefix and structurally invalid contents. The new seal path validates a PDF's catalog and first page with a strict reader. PNG/JPEG inputs must parse, verify and decode as a supported single-frame image within the pixel limit. An optional filename must have an extension matching the declared MIME type. The filename is excluded from object metadata and the stored request fingerprint contains a digest. Synthetic valid fixtures now use ReportLab or Pillow.

The parser receives bounded bytes on stdin in a separate child process with a 12-second deadline. stdout and stderr are discarded. No plaintext temporary file is required. Missing parser dependencies and timeouts fail closed. The new runtime dependencies are isolated in the sandbox requirements. Full-memory parsing, child-process overhead and the lack of a hard Windows child-memory quota remain review items.

| Scanner control | Verified boundary |
| --- | --- |
| ClamAV | Offline INSTREAM framing, complete CLEAN and FOUND replies, truncation and daemon errors. The live daemon, signatures and operational freshness have not been verified. |
| Cloud verdict authenticity | A pinned Ed25519 public key verifies a signature over the per-request challenge, exact SHA-256 and verdict. A digest alone can no longer mark bytes clean. The response is size-bounded and redirects are disabled. The acceptance tests use an HTTPX mock transport and generated keys. |
| Failure and quarantine | Stale or unauthenticated replies, timeouts, missing scanners and invalid statuses yield UNAVAILABLE. A pending upload stays quarantined. Concurrent rescans serialize on the document and a terminal verdict is reused. An infected retry leaves a rejected document. |
| Safe specimens | The EICAR-marker fixture exercises synthetic policy behavior. A valid PDF, a PNG, truncated image structures, an unreadable PDF, empty input, unsupported MIME and filename mismatches are covered. No live malware was used. |

The cloud service must receive the challenge in `X-Scan-Challenge` and sign the ASCII string `aarogen/scan/v1:{challenge}:{sha256}:{verdict}`. The response includes the digest, verdict and base64 signature. Provision and rotate the verification key independently of the service response. [Adapters](../backend/app/phr/scanning.py) · [Independent antivirus tests](../backend/tests/test_vault_002_verify_antivirus.py)
