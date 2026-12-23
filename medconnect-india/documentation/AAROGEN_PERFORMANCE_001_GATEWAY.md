# PERFORMANCE-001 | Equipment, documents and providers

**PARTIAL · TEST ONLY.** scripts/performance001_components.py ran locally in 6.364 s using 1.641 process CPU seconds. Process RSS sampled 109.31 then 118.27 MiB across the combined run. These are endpoint samples, not a peak or a hardware reading.

|Synthetic path|n|Median ms|p95 ms|
|---|---:|---:|---:|
|Protocol parse|1024|0.011|0.047|
|Encrypted queue insert|64|10.266|17.049|
|Replay detection|64|9.680|14.281|
|Claim|64|10.407|14.936|
|Local ACK write|64|10.515|14.030|
|PDF fixture creation|7|23.229|124.911|
|Ed25519 sign|7|2.422|3.295|
|Signature verification|7|1.158|1.412|
|Vault seal|7|382.966|650.937|
|Vault open|35|6.681|7.920|

Peak depth 64. Reopening the outbox took 3.392 ms once. All 64 unique claims matched their original bytes and digest. All 64 repeated inserts were detected. The SQLite queue ended with 64 local acknowledgements and occupied 69,632 bytes. This measures local persistence. No physical device or remote acknowledgement rate was tested. The 14 gateway unit checks and nine API acceptance cases cover synthetic handling including the competing replay test in backend/tests/gateway002_acceptance.py. Real instrument mapping, cable behavior and sustained queue throughput under disconnect need a controlled hardware run.

The PDF fixture was 1,049,880 bytes and ciphertext was 1,049,896 bytes. The test signs, verifies, rejects changed bytes, encrypts, stores, reopens, compares and purges using isolated vault fixtures. Median fixture put and ciphertext read were 0.020 and 0.500 ms. The seal includes fixture validation and protection work. Isolate scanner, key service, serialization and encryption costs before changing that path. No plaintext cache, new key lifecycle or signature shortcut. Network transfer rates, native rendering time and peak memory remain open.

The worker adapter handled 100 each synthetic SMS, push and email calls. Median submissions were 0.006, 0.007 and 0.006 ms respectively. Every submission was repeated with its original idempotency key and checked. No outbound requests or real provider traffic. Preserve bounded worker concurrency, retry limits, idempotency and quarantine. Backlog under sustained failure, cleanup tasks, delivery retries after worker restart and real-provider timeouts require more testing.
