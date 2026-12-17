# AAROGEN DESKTOP 002 FIX TEST REPORT

13 December 2026 · TEST ONLY · Production BLOCKED

## Acceptance method

PowerShell from the repository root, using the installed EXE and the disposable parity runner

```powershell
$env:PYTHONUNBUFFERED='1'
$env:AAROGEN_DESKTOP002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\install-fix002\aarogen-desktop.exe'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

Exit 0, 1 passed and 9 deselected in 263.76 s. This was the coordinated installed UI case. Separate full suite results belong to [the project regression record](AAROGEN_GATEWAY_002_TEST_REPORT.md).

| Area | Evidence | Verdict |
| --- | --- | --- |
| Owner | Installed WebView2 login, MFA, explicitly selected site, staff, catalog, published summary status and inventory response | VERIFIED WITH LIMITATIONS. Small-group analytics and empty inventory can yield no detail |
| Branch Admin | Installed branch switch, invoices, password confirmation, unpaid fixture void and VOIDED state, REQUESTED correction count | VERIFIED. Per-booking queue for this role is permission dependent. No new grants |
| Reception | Installed card resolution, separate cancellation, identity-checked intake, clinical order, generated barcode collection, invoice, payment and PAID readback | VERIFIED in sandbox |
| Collector | Assigned work, scoped address, in-window identity check, collection, handoff | VERIFIED |
| Technician | Active policy display, receipt, repeated receipt rejected, LAB-002 fixture entry, review with QC, later browser verification | VERIFIED |
| Pathologist | Assigned review metadata and REQUESTED correction visible. Empty clinical cases and corrections detail, BROWSER_WORKSTATION_REQUIRED and no sign control | VERIFIED WITH LIMITATIONS. Native signing BLOCKED |
| Direct IPC negatives | Unauthorized site work request. Unknown native signing operation rejected. Authenticated signing authority also excluded by command schema | VERIFIED WITH LIMITATIONS |
| Browser and API fixtures | Patient booking, supplemental bookings, D7, test handoffs and policy, QC run, assigned verification, V1 signing, encrypted patient PDF, authorized Doctor and denied access after withdrawal, superseded V1 fields intact after V2 | VERIFIED in sandbox |
| Device drivers, production endpoints, Authenticode | Physical interface absent, clinical deployment prohibited | BLOCKED |

First run exited 1 at void. D7 confirmation was missing in the client. The rebuilt client prompts for the current password and uses the existing session confirmation endpoint before submission. Second run exited 1 expecting clinical correction details on an unattested client. The server correctly withheld them. Final test requires the authorized metadata and absence of clinical rows. No workstation credentials were issued to this app. Browser-authorized detail remains outside the native UI.
