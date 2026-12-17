# AAROGEN GATEWAY 002 PROTOCOL ADAPTERS

13 December 2026 · TEST ONLY · Production BLOCKED

## G and I · Supported input

`lab-gateway/aarogen_gateway/protocol.py` accepts 1–4096 ASCII bytes, four to nineteen carriage-return-separated records and one to sixteen observations. Only the configured header, sample, observation and closing records are recognized. The source names are ASTM-TEST-1 (H, O, R, L) and HL7-TEST-1 (MSH, SPM, OBX, END). The header requires TEST ONLY, a fixture serial, a 32-character hex ID, positive mapping version and second timestamp. Missing fields, unknown profiles, controls, non-ASCII, duplicate observation codes, excess records and non-finite numbers are rejected. The explicit null-unit marker is accepted only for a matching catalog entry with no unit.

The normalized frame retains the source profile, external identity, serial, version, timestamp, sample reference, ordered codes, raw value strings, exact unit and SHA-256. Branch and tenant come from authenticated enrollment. PostgreSQL supplies receipt time. The original bytes are encrypted, including for server-side quarantine. Delayed messages retain source time.

`lab-gateway/tests/test_gateway002.py` exercises both parsers and malformed variants. `backend/tests/gateway002_acceptance.py` exercises matching and replay against PostgreSQL. The synthetic numeric value is reused from LAB-002. There are no ranges, interpretations or device commands here. Third-party ASTM/HL7 engines, pyserial and real network transports are deferred pending an approved model, grammar, licensing and offline security review.
