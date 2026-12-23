# RELEASE-001 · Defect register

Keep prior clinical, hardware, privacy and professional registers open until their owners approve closure. This register covers release engineering.

| ID | Status | Finding, action and evidence |
|---|---|---|
| R01-01 | RESOLVED locally | Next production builds previously allowed a loopback fallback. Built rewrite now requires the internal backend service. API routing and Chromium smoke passed. |
| R01-02 | RESOLVED locally | Staging template could finish after a notice. Explicit gate denies deployment, checks revision and blocks startup and protected routes. Nine release tests and five CLI decisions checked. Hosted run still pending. |
| R01-03 | RESOLVED locally | Android distribution posture lacked an explicit production lock. Updated application configuration and tests. Release-mode test APK rejected access in nine measured launches. |
| R01-04 | RESOLVED locally | Web lockfiles reported critical development dependencies. Updated only the relevant locks and Vite test tool. New clean installs passed tests and audits. Refresh older local node_modules from those locks. |
| R01-05 | RESOLVED locally | Android source mirror lacked the Python TLS fixture and stale test registration prevented release compilation. Corrected mirror and mode regeneration. All four packages built. |
| R01-06 | RESOLVED locally | OpenAPI job lacked the gateway path. Corrected import and checked five contracts. The profile checker confused debugger support with debug network exceptions. Enforced strict profile policy. |
| R01-07 | RESOLVED locally | Earlier package verification and welcome build were interrupted. Fresh logs signed2 and welcomeBuild2 both ended 0. Packaged optimized image references are checked at their underlying asset paths. |
| R01-08 | OPEN | UI timing variance. A 30,092 ms hot guard UI observation on the emulator, high initial login readiness on Windows and a 595.70 kB Vite chunk warrant investigation. Do not infer physical-device budgets. |
| R01-09 | OPEN | All 46 AUTH-004 skips accounted for, 31 require the dedicated vault runner and 15 require later schemas. These suites ran separately. Redis-dependent integration skipped once per run because the executable was absent. Obtain a supervised Redis integration result. |
| R01-10 | BLOCKED | No approved signing, payment or clinical authority. No production allow path. See [gate register](AAROGEN_RELEASE_001_RELEASE_GATES.md). |
| R01-11 | OPEN | Browser matrix, workstation MSI lifecycle, physical devices and equipment, long soak, real network changes and formal visual accessibility review incomplete. |
| R01-12 | OPEN | Independent supply-chain checks, transitive locks, full SBOM validation, restrict inline scripts, private infrastructure and disaster recovery evidence remain. See [scan report](AAROGEN_RELEASE_001_SECURITY_SCAN.md). |
| R01-13 | RESOLVED locally | The branch review still expected a branch-free public schema. The current catalog is now explicitly allowlisted with forced RLS checks. Six tests and subsequent cross-table assertions passed. |
| R01-14 | RESOLVED locally | The doctor test expected access before independent verification. The new fixture asserts 403 before approval and for self-review, then 200 after a separate authorized MFA review. No production authentication change. The current-head account suite returned 0. |
| R01-15 | OPEN for reliability | The first combined attempt reached signed report review. The emulator returned an API network failure fetching the doctor profile during vault access. A single stack trace cannot establish a root cause. Investigate connection reuse and network transitions in a sustained test. |
| R01-16 | RESOLVED locally | API 30 UIAutomator omitted login field hints. The offline runner verifies the login form and password mask before sending test-only text. A connection error and locked workspace were observed. |

The second full combined run passed with the same driver. Keep R01-15 open for intermittent transport behavior. No clinical operation was changed to accept a failed request.
