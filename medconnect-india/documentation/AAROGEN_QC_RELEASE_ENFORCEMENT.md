# QC release enforcement

`quality.py` resolves the active, applicable version by test, analyzer and branch specificity. Results and control runs must reference the bound branch analyzer. The evaluator selects the latest run per required control level and applies the approved frequency, validity, acceptance interval and dispositions. Missing, expired, failed and revoked evidence holds review or release. Warning acceptance requires its configured, independently approved disposition and records the rule and run.

`bench.py` gates technician review. `release.py` evaluates again before verification, before verified PDF generation and during the final signed-release transaction. Policy changes, revocation and releases take the same laboratory lock. Final evidence links the result, policy version, QC runs and report. Legacy diagnostic writes and verified PDF endpoints reject orders with branch attribution. Legacy clinical workflows retain their existing entry points.
