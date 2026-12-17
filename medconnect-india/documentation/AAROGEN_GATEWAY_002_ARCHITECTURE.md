# AAROGEN GATEWAY 002 ARCHITECTURE

13 December 2026 · TEST ONLY · Production BLOCKED

## E · Boundaries

1. `aarogen_gateway.simulator` produces synthetic bytes. `protocol.parse` bounds and normalizes the two fixture profiles.
2. `delivery.Outbox` encrypts and leases outbound messages. `identity` wraps the independent Windows current-user keys. `Worker` can post only to a literal loopback test port and the machine's canonical route.
3. `backend/app/booking/app.py` registers `gateway.py` and `virtual_print.py` only on the isolated booking app. `backend-nest/test/run_parity.py` supplies the local package path, isolated credentials and random test keys. Existing NestJS has no clinical write authority.
4. `0029_gateway_002.py` adds FORCE RLS to machine, mapping, receipt, frame, slot and print_job. The analyzer key includes a generated live bit. Revocation invalidates registration by the database foreign key. The runtime role may insert and read scoped rows, update selected lifecycle columns and cannot delete them.
5. `bench.receive` records the receiving site and assigned result IDs in the clinical receipt transaction. A staff member with current OPERATE authority accepts a staged observation through the existing result service. The same user must pass the existing assigned technical review gate. Final verification and signing remain independently authorized.
6. `apps/desktop/src-tauri/src/commands.rs` exposes typed commands to `src/operations.tsx`. Device monitoring, barcode resolution and proof generation never expose arbitrary filesystem, URL, hardware or command parameters.

The simulator uses a single machine per active serial and profile. A multi-observation frame must match every observation. Partial matches are quarantined as a whole. The sandbox has no serial listener, printer driver, internet sync destination, privileged service or automatic report release.
