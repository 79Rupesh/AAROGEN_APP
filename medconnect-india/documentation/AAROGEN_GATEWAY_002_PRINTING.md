# AAROGEN GATEWAY 002 PRINTING

13 December 2026 · TEST ONLY · Production BLOCKED

## T · Virtual document proofs

`backend/app/booking/virtual_print.py` has one printer, TEST_ONLY_VIRTUAL. Each job requires explicit confirmation, one or two copies, a permitted type and a server-authorized subject/reference. The desktop PrintAllowlist IPC permits only receptionist LABEL, BARCODE, INVOICE and RECEIPT requests. Submission and cancellation require the job UUID and current actor/session. The five-minute sandbox proof window is operational and has no bearing on clinical validity.

| Input | Authoritative check | Output |
| --- | --- | --- |
| LABEL, BARCODE | Current branch PAY access, checked-in booking, exact order and current sample status | QR of the existing barcode. Label also carries order and site references |
| INVOICE | Exact non-void invoice in the scoped booking | Test proof of invoice ID and totals |
| RECEIPT | Existing receipt in that invoice | Receipt reference, paid amount and mode |
| REPORT | Browser workstation SIGN, assigned order, current lifecycle, latest signed version and digest | Virtual identity proof only. No clinical PDF or report content enters a spooler |

Each proof is an in-memory PNG with TEST ONLY markings. The database stores job state, subject, reference, digest and authorization metadata. Re-render and recheck on submit. A previous successful digest requires explicit reprint confirmation. Cancellation and failure are terminal. Multiple pending jobs cannot silently become duplicate prints. The API does not accept arbitrary document bytes, filenames, URLs, raw ZPL or printer destinations.

PostgreSQL tests cover permissions, copy limits, wrong references, cancellation, repeat submission, reprint, changed state and audit. The 0.3.0 installed workflow previews and submits synthetic documents. The browser requests a signed V1 identity proof and verifies a failed stale submission after V2. See the test report for hold and withdrawal checks.

No Windows spooler job or physical output was generated. Windows spool directories, driver caches, printer memory, retained jobs and network queues can preserve copies despite cancellation. Before any real output, approve label fields, media, readability, operator release controls, restricted queue ACLs, driver provenance, encryption, retention and incident response. Deletion cannot guarantee erasure.
