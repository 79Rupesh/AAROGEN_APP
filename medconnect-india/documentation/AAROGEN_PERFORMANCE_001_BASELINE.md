# PERFORMANCE-001 | Reproduction and baseline

**TEST ONLY · Windows 11 Pro build 26300 · 22–23 December 2026.** Intel Core 3 100U, 6 physical cores and 8 logical processors. Physical RAM 8,020,664 KiB with about 811 MiB available at initial audit. Free bytes at audit were 66,501,775,360 on C and 91,058,814,976 on D. The shared workstation had variable CPU and memory pressure. Times include scheduling. Native profiles and the different dates are labelled separately.

Python 3.14.6, FastAPI 0.142.4, SQLAlchemy 2.0.51, httpx 0.28.1, psutil 7.2.2, PostgreSQL 18.4, Alembic head 0037_clinical_acceptance, Node 24.19.0. Local compiled Vite and Next builds, headless Chromium, ephemeral loopback HTTPS with Nginx and a Nest reader. No external benchmark library, paid provider or production signing. Use the repository lockfiles and existing prepared toolchains.

## Reproduction

Run from medconnect-india in a fresh PowerShell session. D:/AarogenDev/hp-local is the private local root. The existing scripts/Use-AarogenDev.ps1 configures local binaries and caches. The parity runner provisions a fresh SCRAM PostgreSQL cluster, applies migrations and tears it down. Do not supply a database address, exported secrets, a physical device, a permanent TLS certificate or production settings. Use a new alphanumeric identifier on each invocation.

~~~powershell
.\scripts\Measure-Performance001.ps1 -Profile paired -RunId compare01
.\scripts\Measure-Performance001.ps1 -Profile history -RunId history01
.\scripts\Measure-Performance001.ps1 -Profile components -RunId components01
.\scripts\Measure-Performance001.ps1 -Profile finance -RunId finance01
.\scripts\Measure-Performance001.ps1 -Profile load -RunId paced01
~~~

Read the stop field and exit code before considering any further stage. Run endurance separately only with headroom. It targets fifteen intervals of sixty flows with pacing. The wrapper returns 2 for a budget stop. The original parity exit 0 means collection succeeded. Database measurements require normal Python assertions. No -O or PYTHONOPTIMIZE. Rerun paired to compare both query paths without replacing any working application code. For separate historical builds use the verified QA source in a private copy with the new measurement harness only. The exact local measurement dependencies are listed in backend/requirements-performance001-test.txt.

For edge, use the same dependencies in both trees. Run node node_modules/vite/bin/vite.js build --outDir <unused absolute folder> inside frontend-vite. The prior App.tsx creates performance-001/vite-before and the current one creates vite-after. Use --mode qa-final001 and --mode lab002 for vite-phr and vite-lab. Keep qa-final-001/src/next-fixed/.next/standalone from QA, backend-nest/dist, the Nginx executable, Chromium and ports 18443/18444 available. Run the wrapper with -Profile edge and an unused ID. Never overwrite the reference outputs. Repackage with python scripts/release001_web.py vite <build> <new-zip>.

The first endurance runs used a fixed test bearer. The final endurance harness instead signs in once and rotates the session before token expiry. Reproduce with .\scripts\Measure-Performance001.ps1 -Profile endurance -RunId smoke01. For the second attempt's failure details see [stability](AAROGEN_PERFORMANCE_001_STABILITY.md).

## Reading results

Each private results/<id>-<kind>.json carries UTC time and aggregate distributions, without tokens, queries or records. The fixed milestone IDs are enumerated in scripts/performance001_report.py. Run python scripts/performance001_report.py D:\AarogenDev\hp-local to reconstruct the tables from the retained runs. The evidence ZIP contains results.json and the source delta. [CSV](AAROGEN_PERFORMANCE_001_BENCHMARKS.csv) uses milliseconds for request, event, SQL and operation durations, bytes for payloads and RSS counters marked Bytes, KiB for PSS, and counts or dimensionless scores otherwise. Stages use one-based indices in execution order. P90, p95 and p99 are nearest-rank values. With fewer than 20 observations p95 is the maximum. A single action is a sample only. Timing bounds have no independent engineering waiver.
