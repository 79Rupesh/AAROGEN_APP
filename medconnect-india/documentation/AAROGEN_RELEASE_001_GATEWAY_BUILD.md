# RELEASE-001 · Gateway simulator

**TEST ONLY** · software verification only. The distributable is AAROGEN-GATEWAY-RELEASE-001-TEST-ONLY.pyz. Gateway source version 0.3.0. Run from the repository root using Python 3.14.6.

1. Run `python scripts/package_gateway002.py <unused-output.pyz>` twice with different output names. Both exited 0. SHA-256 matched and archive CRC was checked.
2. Run `python <output.pyz> --profile <name>` for ASTM-TEST-1, ASTM-TEST-2, HL7-TEST-1 and HL7-TEST-2. Each exited 0. This validates synthetic fixture parsing.
3. In lab-gateway run `python -m pytest -q -p no:cacheprovider`. Fourteen tests passed. Use AAROGEN_GATEWAY002_ONLY=1 in the disposable LAB-002 harness for API-level checks.

The zipapp contains the simulation entrypoint, five Python sources and requirements-gateway002.lock. Dependencies and provisioned keys are excluded. The nine locked Python distributions matched the local environment. Review their hashes, licenses and signed provenance before any external distribution.

aarogen_gateway/delivery.py owns the protected queue and retry handling. identity.py owns the device identity. protocol.py and simulator.py define the supported test profiles. backend/app/booking/gateway.py restricts receipt to the enrolled laboratory, branch and device, with source and mapping checks, duplicate tracking, quarantine and assigned review. Queued items and acknowledgments do not sign reports. Review machine status through the authorized branch interface. Preserve the queue and identity on shutdown. Test restart recovery before resuming dispatch.

No real USB, serial connection, analyzer, printer, equipment operation or hardware shutdown was exercised. The Python package is an offline simulator with delivery library code. No Windows service installation, clinical compatibility, continuous availability, on-site recovery or calibration claim is made.
