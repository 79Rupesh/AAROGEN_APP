# HARDWARE-001 · Compatibility register

21 December 2026 · TEST ONLY · Production BLOCKED

## Physical compatibility and non-purchasing requirements

No verified manufacturer, model, firmware version or official interface specification was supplied for any row. Each of those fields is unverified for every category. No physical interface was exercised. The following are requirements for later review, with no commitment to any supplier.

| Category | Software evidence or compatibility requirement | Physical acceptance |
|---|---|---|
| Hematology | Require official result, sample identity, unit and status semantics per model | BLOCKED |
| Biochemistry | Require documented observation identity, precision, units and exception semantics | BLOCKED |
| Immunoassay | Require documented value types and flags. Text, limits and qualitative values fall outside this parser | BLOCKED |
| Urine | Require documented result types. No categorical or microscopy equivalence assumed | BLOCKED |
| Coagulation | Require model-specific observation and unit mapping approval | BLOCKED |
| Other laboratory systems | No other profile verified. Require licensed interface documentation, supported firmware and de-identified conformance samples | BLOCKED |
| Barcode scanners | Simulated bounded keyboard input with Enter, exact sample identity, repeat handling and focus recovery | BLOCKED |
| QR scanners | Simulated approved patient card envelope or Health ID. Require faithful text delivery and explicit authorization | BLOCKED |
| Label printers | Virtual PNG proof with Code 128, QR and readable sample reference. Require independent layout, readability and privacy checks | BLOCKED |
| Receipt printers | Virtual booking, invoice, receipt and completed refund proofs. Require fidelity, authorization and reprint traceability | BLOCKED |
| Authorized workstation | Managed, supported OS, approved browser and enrolled signing identity. Windows WebView cannot sign | BLOCKED |
| Gateway host | Managed Windows user profile, isolated DPAPI store, restricted local storage, signed requests, verified TLS and recovery plan | BLOCKED |

## Parser contract

The names describe synthetic dialects only. There is no manufacturer protocol agreement, full ASTM implementation, HL7 v2 conformance claim, serial transport, MLLP listener or device-control interface. See `lab-gateway/aarogen_gateway/protocol.py` and `simulator.py`.

| Exact profile | Record order | Association and source status | Fixture |
|---|---|---|---|
| ASTM-TEST-1 | H O R+ L | Barcode, order resolved by backend, no status field | VERIFIED |
| HL7-TEST-1 | MSH SPM OBX+ END | Barcode, order resolved by backend, no status field | VERIFIED |
| ASTM-TEST-2 | H O R+ L | Barcode and explicit order UUID, F required | VERIFIED |
| HL7-TEST-2 | MSH SPM OBX+ END | Barcode and explicit order UUID, F required | VERIFIED |

Only ASCII, 1–4096 bytes, CR between records, pipe fields, one sample, 1–16 unique observations and a trailer with literal 1 are supported. Header fields are record, profile, literal TEST ONLY, TEST-ONLY- serial, 32 uppercase hex message ID, positive mapping version and ten-digit source time. Sample reference is BAR- plus ten uppercase hex digits. Version 2 requires canonical nonzero lowercase order UUID. Observation fields are record, code, decimal text, unit or explicit absent marker ~, and for version 2 the literal F. Decimal text permits optional minus, one to nine integer digits without leading padding, optionally one to six fractional digits. Values remain source text. F never grants review or release.

The gateway validates profile, serial, scope, mapping version, unit, receipt, sample, order, expected observation and pending state. No unit conversions, range assumptions, clinical interpretation, inferred test equivalence or automatic patient creation. Backend timestamps and assigned identifiers supplement original encrypted evidence. Unsupported content is rejected or retained for review. The simulator's fixed timestamps support reproducibility only. No clinical expiration window is implied.

Machine display, manufacturer and model entries are limited to TEST ONLY metadata. TEST_ONLY_STAGED records software staging only. Last contact and queue depth come from the last authenticated submission. Neither establishes continuous connectivity or current physical readiness.
