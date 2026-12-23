# RELEASE-001 · Closure

**PARTIAL · 21 December 2026 · TEST ONLY. Production and staging deployments are blocked.** The authorized scope covers local synthetic software checks. No commercial delivery, accredited equipment validation or professional approval is implied.

## Evidence and boundaries

- [Audit](AAROGEN_RELEASE_001_AUDIT.md) and [implementation record](AAROGEN_RELEASE_001_IMPLEMENTATION.md) identify the starting revision, created and changed paths, runtime restrictions, dependencies and workflows. Existing functionality and historical reports remain in the same project. Verified all eight recorded storage junctions. The checked D web inputs matched 282 Next and 99 Vite files in the source tree.
- [Android](AAROGEN_RELEASE_001_ANDROID_BUILD.md) has four 0.10.6+18 artifacts with a test signer. The installed release APK refused unconfigured access. Sign-in was tested only on isolated debug builds. [Windows](AAROGEN_RELEASE_001_WINDOWS_BUILD.md) has five unsigned 0.4.8 packages with installed NSIS and restart evidence. MSI validation was limited to metadata.
- [Web](AAROGEN_RELEASE_001_WEB_BUILD.md) has two 0.1.0 packages. [Backend](AAROGEN_RELEASE_001_BACKEND_READINESS.md) retains authoritative FastAPI, restricted Nest, PostgreSQL 18.4 and schema head 0037_clinical_acceptance. [Gateway](AAROGEN_RELEASE_001_GATEWAY_BUILD.md) contains one 0.3.0 synthetic simulator. A separate evidence ZIP contains sanitized exit records, contracts, dependency inventories and four reports.
- The combined synthetic rerun passed Android registration and recovery, Windows check-in and invoicing, payment recovery, browser and gateway handoff, QC escalation, signed report revision, consent and restored-data checks. The first run encountered a network error during Android doctor review. Investigate this intermittency before any pilot. The separate unavailable-backend test kept the workspace locked.
- [Test report](AAROGEN_RELEASE_001_TEST_REPORT.md) separates direct results, overlapping suites, interruptions, skips and reruns. [Security scan](AAROGEN_RELEASE_001_SECURITY_SCAN.md) records initial npm findings, verified lockfile updates and unavailable independent tools. No malware-free or intrusion-proof claim is made.

## Integrity handover

The evidence ZIP contains 20 members, 91 run summaries and 478 operation rows including overlapping API surfaces. Some run records capture failed or interrupted attempts. Read their disposition in the test report. The ZIP is 101,760 bytes.

| File | SHA-256 |
|---|---|
| AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json | `c1761208d0713dc5fd070fdefa6471db7f5bf6bb544cdabad500be167c5b2e35` |
| SHA256SUMS.txt | `5a6152784fb8751b1f1f6e597a4b7f90315ab90d61f27151041258fc54a65fd1` |
| AAROGEN-Evidence-RELEASE-001-TEST-ONLY.zip | `3287012678498e2cd41768ae5a4c8b74038b1f594651470f92a99fde7b29801b` |

The [manifest](AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json) records 13 test artifacts. In the D release folder, keep packages, AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json and SHA256SUMS.txt together. The checksums cover all packages and the manifest. Verify from the medconnect-india directory.

```powershell
$root = 'D:\AarogenDev\hp-local'
python scripts/release001_manifest.py "$root\release-001\packages"
python scripts/check_gateway002_export.py "$root\AAROGEN-RELEASE-001-source.zip"
Get-FileHash -Algorithm SHA256 "$root\AAROGEN-RELEASE-001-source.zip"
Get-Content "$root\AAROGEN-RELEASE-001-source.zip.sha256"
```

The source digest is stored externally to avoid a self-reference. The repository had existing uncommitted edits. The source ZIP binds the actual working snapshot. The commit alone cannot reproduce it. File timestamps represent local output modification in UTC. Installed copies and ephemeral test drivers are documented separately. Do not distribute the release workspace, test profiles, emulator data, source mirrors, raw logs, installation backups or private verification inputs.

Independent validation is still required. See [defects](AAROGEN_RELEASE_001_DEFECT_REGISTER.md), [gates](AAROGEN_RELEASE_001_RELEASE_GATES.md), [remaining work](AAROGEN_RELEASE_001_REMAINING_WORK.md) and [current status](AAROGEN_PROJECT_CURRENT_STATUS.md). The proposed next milestone is RELEASE-002 for independent verification and controlled staging preparation. Keep production blocked.
