# VAULT-002 failure and concurrency matrix

| Scenario | Expected result | Sandbox evidence |
| --- | --- | --- |
| Same idempotency key, same request | One document and one immutable object | Concurrent API test |
| Same idempotency key, changed request | 409 and no second object | API authorization tests |
| Storage timeout before put | Encrypted staged outbox remains retryable, no release | Failure tests |
| Ambiguous object acknowledgement | Conditional retry verifies the existing ciphertext | Storage adapter tests |
| Multipart part failure | Multipart abort is attempted, lifecycle cleanup remains required | Storage tests |
| Missing or corrupted object | Generic 503/409, no bytes returned | Fault matrix tests |
| KMS timeout, missing or revoked version | Release fails closed | KMS and API tests |
| Scanner unavailable or pending | Quarantine remains unavailable for download | Antivirus and API tests |
| Malware verdict | Upload is rejected or quarantined as rejected | Scanner tests |
| Unauthenticated scanner reply | Verdict is unavailable | Signed verdict tests |
| Database rollback before outbox commit | No metadata or remote object | Rollback test |
| Database failure after remote write | Durable staged intent permits reconciliation | Rollback and retry test |
| Audit insertion failure | Download response contains no document bytes | Audit failure test |
| Concurrent grant redemption | One 200 and remaining requests 403 | Atomic redemption test |
| Consent revoked while object is read | Final authorization check withholds bytes | Revocation race test |
| Session revoked or expired while object is read | Final session check withholds bytes | Session race test |
| Object deleted while object is read | Final metadata check withholds bytes | Download mutation test |
| Key rotation during read | Changed capsule fails old snapshot release and a fresh grant can reopen | Concurrency test |
| Duplicate rescan | One scanner call and one final verdict | Antivirus concurrency test |
| Partial backup | Missing manifest/object cannot be restored | Backup tests |
| Corrupt encrypted catalog backup | Authentication fails before restore | Backup authentication test |
| Repeated restore | Immutable write is idempotent and digest remains identical | Restore tests |
| Recovery approval replay | Custodian transaction must consume the ticket exactly once | KMS custody test |
| Wrong tenant or object key | Adapter rejects before provider access | Storage tests |
| Missing RLS context | No PHR rows are visible to restricted role | RLS tests |
| Forged patient/tenant relation | Composite patient foreign key rejects the row | RLS constraint test |
| Request body timeout or active capacity | 408/413/429 and active counter returns to zero | Resource-limit tests |

## Safe recovery

A staged document is reconciled using its original idempotency request and immutable manifest. A failed purge is retried only after the metadata tombstone has removed access. Restore stays offline until the catalog, objects, current consent, session state, deletion tombstones, legal holds and scanner state are reconciled. A missing authorized KEK or incomplete manifest makes recovery impossible until an independently approved custody process supplies the exact version.

## Performance observations

Synthetic seal/open probes covered 4 KiB, 1 MiB and 10 MiB. The previous run printed peak Python allocations of approximately 136 KiB, 4.9 MiB and 48.9 MiB respectively. These measurements exclude native allocations and child-process RSS. The implementation intentionally keeps bounded document bytes in memory for scan and AEAD verification. Provider-side multipart transfers and deployment quotas remain acceptance work.

## Verification command

```powershell
$env:PG_BINDIR='D:\Program Files\PostgreSQL\18\bin'
$env:PYTHONPATH="$env:TEMP\aarogen-vault-verify-pdf-deps"
python backend-nest/test/run_parity.py --vault002
```

The runner creates a fresh loopback PostgreSQL cluster, applies the pinned 19-revision lineage, prints PostgreSQL 18.4/database/schema evidence, executes the original regressions plus all nine independent suites, compares the public catalog before and after, then stops the cluster.

**Final Run Observed (2026-12-08):** `98 passed, 4 warnings in 64.95s` · `Public relation/column/ACL snapshot matched before and after VAULT-002.`
