"""Reconstruct a payload-free report from QA-FINAL-001 runner markers."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys
import json
from qa_final001_screens import evidence_logs, DOC, PREFIX

runner = "python -u backend-nest/test/run_parity.py "
lab = runner + "--lab002"
web = "npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000"
target = "npm.cmd test -- src/test/qaFinal001.test.tsx --maxWorkers=1 --no-file-parallelism"
drv = 'flutter.bat build apk --debug --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\\defines.json" -t integration_test/stage_device.dart'
commands = {
    "contracts":'python scripts/release001_inventory.py contracts "$qa\\reports\\api"',
    "preflight":"python scripts/staging_preflight.py --allow-testing",
    "manifest":"python scripts/test_release001_manifest.py",
    "apkmeasure":"python scripts/test_android007_measure.py",
    "gateway":"lab-gateway · python -m pytest -q -p no:cacheprovider",
    "staging":"python backend/tests/run_staging001_acceptance.py",
    "auth": runner+"--auth004", "branch":runner+"--branch-review", "vault":runner+"--vault002",
    "android":runner+"--android002",
    "patientdevice":runner+"--android003-fix · AAROGEN_ANDROID003_FIX_SCOPE=all, emulator-5556",
    "phrviewer":"npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism",
    "pub":"flutter.bat pub get --offline --enforce-lockfile",
    "analyze":"flutter.bat analyze --no-pub",
    "flutter":"flutter.bat test --no-pub --reporter expanded --concurrency=1",
    "driver":drv,"newdriver":drv,
    "admin":"python -u backend/tests/run_admin001_chromium.py",
    "before":target,"vqa":target,"navbefore":target,
    "vci":"npm.cmd ci --offline --ignore-scripts --no-audit --no-fund",
    "vlint":"npm.cmd run lint","vts":"npm.cmd run typecheck","vtest":web,
    "lab":lab,"field":lab+' · -k "field_custody or qa_final or named_bench"',
    "phrbefore":"npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism",
    "phrtest":"npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism",
    "phrtype":"npm.cmd run typecheck","phrlint":"npm.cmd run lint","vquality":"npm.cmd run lint",
    "vtypes":"node node_modules/typescript/bin/tsc --noEmit -p tsconfig.app.json",
    "vfull":web,
    "vaccept":'npm.cmd run build -- --mode qa-final001 --outDir "$qa/vite-accepted"',
    "vapackage":'python scripts/release001_web.py vite "$qa/vite-accepted" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-TEST-ONLY.zip"',
    "directory":runner+"--backend-integration · -k qa_final",
    "standard":"npm.cmd run build -- --outDir $qa/vite-standard",
    "standardpack":"python scripts/release001_web.py vite $qa/vite-standard $qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-TEST-ONLY.zip",
    "gui":"AAROGEN_DESKTOP001_ONLY=1, NATIVE_ACCEPTANCE_001=1, BIFIX_HTTPS=1 · "+lab,
    "dtest":"apps/desktop · npm.cmd test","dweb":"apps/desktop · npm.cmd run build",
    "drust":"cargo.exe test --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol",
    "dlint":"cargo.exe clippy --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol --all-targets -- -D warnings",
    "ntest":"node test_keystore_crypto.mjs","nlint":"npm.cmd run lint",
    "nts":"node node_modules/typescript/bin/tsc --noEmit --incremental false",
    "nprep":'python scripts/release001_web.py prepare "$qa\\src\\next-fixed"',
    "newnext":"npm.cmd run build",
    "npackage":'python scripts/release001_web.py next "$qa\\src\\next-fixed\\.next" "$qa\\packages\\AAROGEN-Next-0.1.0-QA-FINAL-001-TEST-ONLY.zip"',
    "navcontract":"node --experimental-strip-types --input-type=module -e [12 role decisions]",
    "integration":runner+"--backend-integration · QA_FINAL_WEB=1",
    "combo":lab+" · emulator, gateway and TLS profile below",
    "operations":"AAROGEN_DESKTOP002_LIVE=1 · "+lab+" -k chromium",
    "roles":"QA_FINAL_ROLES=1 · "+lab+" · -s -rs -k chromium",
    "qcview":"npm.cmd test -- src/test/qaFinalQuality.test.tsx --maxWorkers=1 --no-file-parallelism",
    "labvite":'npm.cmd run build -- --mode lab002 --outDir "$qa/vite-lab002-r3"',
    "labpackage":'python scripts/release001_web.py vite "$qa/vite-lab002-r3" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-LAB-R3-TEST-ONLY.zip"',
    "exporttests":"python scripts/test_export_clean_source.py",
}
for suffix,name in [("",""),("-final","final")]:
    commands[name+"vite"]='npm.cmd run build -- --outDir "$qa\\vite'+suffix+'"'
    commands[name+"vpack"]='python scripts/release001_web.py vite "$qa\\vite'+suffix+'" "$qa\\packages\\AAROGEN-Vite-0.1.0-QA-FINAL-001'+suffix.upper()+'-TEST-ONLY.zip"'
for k in ("SECURITY001","CLINICAL004","CLINICAL005","GATEWAY002","ANDROID006"):
    commands[k]="AAROGEN_"+k+"_ONLY=1 · "+lab
for k in ("vaccept","vapackage","standard","standardpack"):
    commands[k+"2"]=(commands[k].replace("vite-accepted","vite-accepted-r2")
                    .replace("vite-standard","vite-standard-r2")
                    .replace("-PHR-TEST-","-PHR-R2-TEST-")
                    .replace("-STANDARD-TEST-","-STANDARD-R2-TEST-"))
    commands[k+"3"]=commands[k+"2"].replace("-r2","-r3").replace("-R2-","-R3-")
for alias,key in dict(tauth="auth",tvault="vault",nci="vci",ncrypto="ntest",ntypes="nts",gatewayagain="GATEWAY002",
                      exportnew="exporttests",navfixed="navcontract",finalvts="vts",finalvlint="vlint",finalvtest="vtest").items():
    commands[alias]=commands[key]


def results(log):
    # Exclude stack trace lines that can contain assertion text or input.
    passed=failed=skip=deselected=0
    unit=False
    for line in log.splitlines():
        line=line.strip()
        if line=="ALL 5 FRONTEND CRYPTO AUDIT TESTS PASSED SUCCESSFULLY.":
            unit=True
            passed+=5
        if re.match(r"^(?:\d+ (?:passed|failed|skipped|errors?|deselected|warnings?, \d+ errors?)|Tests\s+\d+ (?:failed|passed))",line):
            for n,label in re.findall(r"(\d+) (passed|failed|skipped|errors?|deselected)",line):
                unit=True
                if label=="passed":passed+=int(n)
                elif label=="skipped":skip+=int(n)
                elif label=="deselected":deselected+=int(n)
                else:failed+=int(n)
        m=re.match(r"^(?:[ℹ#]\s*)?(pass|fail|skipped) (\d+)$",line)
        if m:
            unit=True
            if m[1]=="pass":passed+=int(m[2])
            if m[1]=="fail":failed+=int(m[2])
            if m[1]=="skipped":skip+=int(m[2])
        m=re.search(r"\+(\d+)(?: ~(\d+))?: All tests passed",line)
        if m:
            unit=True
            passed+=int(m[1])
            skip+=int(m[2] or 0)
        m=re.match(r"^Ran (\d+) tests?",line)
        if m and "\nOK" in log:
            unit=True
            passed+=int(m[1])
        m=re.match(r"^test result: \w+\. (\d+) passed. (\d+) failed. (\d+) ignored",line)
        if m:
            unit=True
            passed+=int(m[1])
            failed+=int(m[2])
            skip+=int(m[3])
    return (passed,failed,skip,deselected) if unit else ("—",)*4


def generate(folder, failed_console=None):
    raw=evidence_logs(folder)
    records=[]
    for name,data in raw.items():
        marker=re.findall(r"^END (\S+) exit=(\d+) elapsed=(\d+)s",data,re.M)
        origin="log"
        if not marker and failed_console and failed_console[0]==name:
            # A failed run whose marker was emitted to stdout during a Windows file lock.
            assert len(failed_console)==3 and int(failed_console[1])>0 and results(data)[1]>0
            marker=[failed_console]
            origin="console (file lock)"
        if not marker:
            print("No completion marker",name)
            continue
        assert len(marker)==1 and name==marker[0][0]
        source=folder/("qaf1-"+name+".log")
        _,rc,elapsed=marker[0]
        key=name if name in commands else name.rstrip("0123456789")
        result=results(data)
        if int(rc) and result==("—",)*4:
            print("Runner failure",name)
        records.append(dict(id=name,exit=int(rc),seconds=int(elapsed),marker=origin,
            passed=result[0],failed=result[1],skipped=result[2],deselected=result[3],
            command=commands[key],sha256=sha256(source.read_bytes()).hexdigest()))
    records.sort(key=lambda x:(folder/("qaf1-"+x["id"]+".log")).stat().st_mtime)
    lines=["# QA-FINAL-001 · Run ledger","","**TEST ONLY · 21–22 December 2026.** Timings are elapsed Windows wall seconds including process startup, contention and interruptions. They are not latency benchmarks. Each row is a run. Many suites repeat tests. Do not add their counts as unique coverage. A dash means the command did not emit a unit count. A zero exit for a script means its own assertions completed. The exit status takes precedence over partial totals.","",
        "Local evidence is under D:/AarogenDev/hp-local/logs/qaf1-<id>.log. The sanitized run index with full file digests is under qa-final-001/reports/qa-runs.json. Raw logs, live values, temporary TLS fixtures and user identifiers are excluded from the exports.","",
        "| ID | Exit | Seconds | Pass | Fail or error | Skip | Deselected | Invocation |",
        "|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in records:
        lines.append("| "+" | ".join(str(r[k]) for k in ["id","exit","seconds","passed","failed","skipped","deselected"])+" | "+r["command"]+" |")
    result=Counter(r["exit"] for r in records)
    print("Exit counts",result)
    lines.extend(["", "## Reproduction and exceptions","",
        "Run in the repository with scripts/Use-AarogenDev.ps1 and existing local dependencies. Set TEMP, TMP and TMPDIR to the isolated D test-databases directory. The parity runner provisions disposable PostgreSQL and migrates it. Never point the tests at a personal, staging or production cluster. For QA_FINAL_TRACE use an existing qa-final-traces directory only with aarogen_auth004_test. The branch-review mode uses a different disposable database and runs without tracing.",
        "", "The original admin server was not ready before its deadline. The first Vite suite had three timed-out DOM lookups. The first gateway workflow lacked samples after a long interruption. Its original status was not recorded. Setup now checks HTTP status before accessing samples. branch2 failed before assertions because the observer rejected the other database. The retry uses the original branch profile. before and navcontract are deliberate reproductions. navbefore ran after the navigation correction. The two six-role decisions in src/test/qaFinal001.test.tsx reproduce the 12 pairs. The first Vite package is superseded. The first Android driver certificate expired and was replaced.",
        "", "Use offline frozen dependencies in D mirrors of frontend-vite, frontend and apps/android. ntest, nts and nlint refer to the prior Next mirror. ncrypto, ntypes and nlint2 target the updated build. Use scripts/release001_web.py to package the output after each build. RELEASE001_WEB_ROOT points to qa-final-001. Use only local Chromium and the verified Nginx executable. The second web run expects src/next-fixed/.next/standalone and vite-final.",
        "", "Native tests use an empty AAROGEN_TEST_ONLY_API30 on emulator-5556. Use backend/tests/integration_device.py to issue a new temporary certificate for a fresh directory under TEMP named aarogen-device-<32 lowercase hex digits>. Set BIFIX_DEVICE_RUN to that path, build integration_test/stage_device.dart and verify device.apk by digest before and after install. The combo profile sets PYTEST_ADDOPTS to -s -rs -k chromium. Set BIFIX_HTTPS, NATIVE_ACCEPTANCE_001, AAROGEN_CLINICAL005_BROWSER, AAROGEN_CLINICAL005_LIVE, AAROGEN_ANDROID006_LIVE, AAROGEN_ANDROID007_LIVE, AAROGEN_GATEWAY002_LIVE, NATIVE_PAYMENT_FAILURES, CA001_LIVE and NATIVE_ANDROID_SIGNUP to 1. Set AAROGEN_ANDROID005_EMULATOR and AAROGEN_ANDROID_TEST_EMULATOR to emulator-5556. Use AAROGEN_TEST_ANDROID_ROOT for the verified mirror and AAROGEN_DESKTOP_TEST_EXE for the isolated installed TEST ONLY executable. Keep the loopback TLS port exclusive.",
        "", "AUTH-004 uses its own schema rehearsal and separate Nest tests. Its skips include tests reserved for other profiles. Dedicated vault, Android, clinical, branch and integration runs are recorded independently. Redis service testing requires an available binary. Neither a skip nor a deselection counts as a pass."])
    lines.extend(["", "## Interpretation of the additional runs", "",
        "integration counted page entry and identified patient API errors without asserting every response. integration2 added strict API assertions and stopped at the timeline. phrbefore contains four deliberate reproductions. The corrected QA web build uses vite-accepted with mode qa-final001. Normal builds do not enable the sandbox PHR client.",
        "", "Android host tests and emulator integration output may appear alongside a pytest summary in one row. AUTH totals combine Python regression, one diagnostic and Nest. See qa-runs.json for per-run digests. Local source paths and invocation strings use the D mirrors described above."])
    lines.extend(["", "The initial phrviewer test could not open a stored document. The amended listing and viewer passed phrviewer2. vfull then caught loss of the original file name in the upload confirmation. The second build preserves the original name in the local confirmation while the list comes from the server. Its two R2 ZIPs supersede the earlier QA Vite candidates. Use vite-accepted-r2 for the final loopback test. The QA vault uses vault_fixtures.services only in the explicit disposable web test.",
        "", "The patientdevice profile runs both native and restart tests using the existing TEST ONLY emulator after closing the combined test and verifying the package. The Android host executable is the integration test build. The Windows operations profile sets BIFIX_HTTPS, AAROGEN_CLINICAL005_BROWSER and AAROGEN_DESKTOP002_LIVE to 1 with the test executable above."])
    lines.extend(["", "Integration3 used the initial QA candidate. Integration4 used R2 and completed the browser checks, but the new billing projection test supplied incomplete TEST ONLY settings. Settings validation rejected it. The directory run used the existing api_env fixture with the isolated origin and host allowlists. Integration5 reruns the full integration selection against R2. Redis outage handling and the missing real Redis server are separate results.",
        "", "The roles run sets QA_FINAL_ROLES=1 and PYTEST_ADDOPTS to -s -rs -k chromium for the existing isolated laboratory browser fixture. It reuses the normal doctor and lab sign-in and step-up flows. Workspace markers contain only static route names and outcomes. No independent professional review or physical device is represented by a marker."])
    lines.extend(["", "The initial roles assertion treated all 403s as unexpected. The test actor had only branch-specific DRAFT authority. The UI concealed the evidence denial as an empty result. qcview reproduces the false empty state. The revised role test requires the specific 403s and positive responses for independent DRAFT and APPROVE roles, with no extra permissions. R3 includes the QC display correction and an additional lab002 sandbox package.",
        "", "The first roles run emitted its failed marker to the console while Windows prevented append to its log. To reproduce this ledger for the archived logs only, pass roles,1,94 as a second argument. The log retains its original failed pytest summary. The process exit and elapsed seconds come from the terminal. All other markers are read from files."])
    lines.extend(["", "vfull3 ran alongside the lab browser. Two web003VerifySecurity lookups failed to reach the requested report and decrypt control before their DOM waits ended. Those attempts did not complete the denial and integrity assertions. vfull4 repeats the full command without changing the tests, timing or security expectations. Keep both results for stability review."])
    (DOC/(PREFIX+"TEST_REPORT.md")).write_text("\n".join(lines)+"\n",encoding="utf8")
    (folder.parent/"qa-final-001/reports/qa-runs.json").write_text(json.dumps(records,indent=2),encoding="utf8")


if __name__=="__main__":
    generate(Path(sys.argv[1]).resolve(strict=True),sys.argv[2].split(",") if len(sys.argv)==3 else None)
