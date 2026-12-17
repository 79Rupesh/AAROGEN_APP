# TEST ONLY end-to-end report | CLINICAL-005

## Reproduction

Start from the project root with the locally installed PostgreSQL tools, Python environment, two frontend dependency sets, Chromium, Android platform tools and Flutter. Reserve the dedicated local AAROGEN_TEST_ONLY_API30 emulator. The driver creates its own synthetic database, isolated API and browser services and temporary ADB port forwarding. Each variant uses a fresh process environment.

```powershell
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

The selected integration test completed with exit 0, one passed and nine deselected in 333.08 seconds. The nested Flutter test also exited 0. The separate browser-only run with AAROGEN_CLINICAL005_BROWSER=1 and the same test filter passed in 47.43 seconds.

| Chronology | Executed evidence |
|---|---|
| V1 | Real Chromium booking, collection, staff workflow, analyzer-bound synthetic QC and review, key enrollment, signed PDF release, patient decryption, authorized Doctor capsule, initial revocation and a newly approved synthetic grant |
| Native prerequisites | Existing ANDROID-005 roles, sign-in, MFA, branch selection, desk, handoff, collection, QC, technical review, workstation denial, Doctor dashboard and patient selection, consultation, order and prescription verification |
| Before correction | The Patient and Doctor vaults verified and rendered V1 on the emulator. The test disposed each PDF and checked the byte buffer. It exercised wrong capsule, revoked signer, modified ciphertext, version and signature paths. |
| Correction | After both views, a fresh technician session submitted the assigned source, digest and version through LabRepository. Chromium waited for REQUESTED, loaded the new case, confirmed the reviewer session, accepted, saved and submitted a synthetic change, revalidated QC, prepared the PDF, unlocked the workstation signing key and signed V2. |
| Publication | The browser checked unchanged V1 digest, signature and ciphertext, V1 SUPERSEDED and V2 CURRENT. It opened and verified the amended patient PDF. The Doctor capsule was denied before separate patient rewrapping and was available afterward. |
| Native V2 | The Doctor history for that order returned exactly one current and one superseded version. The test matched the prior digest and source, rendered V2 as Patient and Doctor, rejected a changed lineage reference, checked clearing, revoked consent, verified denied subsequent access and logged out. |

The emulator exercised actual Flutter views, repository calls, cryptography and native PDF images. Automated interactions with the new technician form are separately covered by a mocked widget test. The synchronized run called the live technician repository. It did not tap every new control on an installed device.

The separate restricted database suite checks competing saves and releases, unauthorized release, cross-site, cross-laboratory and patient isolation, retained evidence, missing workstation, stale reauthentication, storage rollback and the audit count. Withdrawal and identity holds each use their own synthetic case. Both authorized histories return warnings and protected retrieval returns 410. Repeated activation attempts fail. This is software evidence only. No clinical SOP approval, external delivery or physical-device result is implied.


## Packaged APK

In a fresh process set AAROGEN_ANDROID005_EMULATOR=emulator-5556, AAROGEN_ANDROID005_INSTALLED=1, AAROGEN_CLINICAL005_INSTALLED=1, AAROGEN_CLINICAL005_BROWSER=1 and PYTEST_ADDOPTS=-s -k chromium. Run python -u backend-nest/test/run_parity.py --lab002. Leave the synchronized live flag unset. The browser created and signed a second version. The separate checksum-matched debug app passed its real staff login, factor, branch, booking desk, scan control and logout checks. This tested the packaged application's backend connectivity. The real PDF and V2 checks ran in the integration binary as detailed above.
