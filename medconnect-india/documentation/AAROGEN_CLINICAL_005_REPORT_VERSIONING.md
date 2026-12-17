# Signed version history

The stable family is (tenant_id, order_id). A publication gets its own report UUID, integer version, signed timestamp, prior reference, immutable digest, signature, ciphertext, nonce and key capsule. Original sample results remain unchanged. A draft is a separate ledger identity. Only a successful publication materializes its UUID in diagnostic_reports.

The highest issued FINAL or AMENDED version is CURRENT if no stop exists. Earlier versions are SUPERSEDED and remain available only through authorized historical reads. ON_HOLD and WITHDRAWN suppress usability throughout the affected family. The exact source is recorded for each stop. This conservative TEST ONLY choice prevents fallback to an older report. No status is stamped onto the signed bytes.

The booking actor serializes writes by laboratory advisory transaction lock. Optimistic revision checks and unique database keys prevent lost updates. Release also takes result, signing key and order locks. Concurrent requests cannot both publish a successor. Immutable publication notices reference the same family and exactly the next version, preventing a cycle.

Source evidence includes the ordered verified results, sample, test, flags, recorded units/ranges, processing site, analyzer serial and patient association. Changes are overlays keyed by existing result IDs. V1 issued before the provenance extension remains readable. Its clinical amendment is blocked without reliable source evidence. Identity incident and withdrawal are still available to the authorized team.
