"""QA-FINAL-001. Offline source discovery and scoped TEST ONLY acceptance evidence."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "documentation"
PREFIX = "AAROGEN_QA_FINAL_001_"
V = "VERIFIED WITH LIMITATIONS"
P = "PARTIAL"
N = "NOT EXECUTED"
ENV = {"Next":"Packaged Next, Chromium 1280x780, TLS, anonymous",
       "Vite":"Chromium, disposable accounts and local API, sandbox only where enabled",
       "Android":"TEST ONLY API 30 x64 emulator, loopback TLS, Flutter",
       "Windows":"Installed Windows 11 x64, WebView2, local synthetic API"}
LAB = {"LabPortal":"", "AppointmentDesk":"intake","QualityPolicies":"quality-policies",
       "ClinicalAdministration":"clinical-administration","LabFinancePage":"finance",
       "AssignedClinicalWork":"intake","Corrections":"intake",
       "LabGovernancePage":"governance catalog inventory audit","BranchDirectoryCard":"governance",
       "LabOwnerDashboardPage":"","TechnicianDashboardPage":"collection worklist qc",
       "PathologistDashboardPage":"verification","BranchAdminDashboardPage":"orders",
       "ReceptionistDashboardPage":"intake orders"}
DOCTOR = dict(zip("DoctorPortal DoctorDashboardPage DoctorAppointmentsPage DoctorPatientsPage DoctorConsentPage DoctorRecordsPage DoctorOrdersPage DoctorReportsPage DoctorSettingsPage DoctorEncryptedReportModal DoctorVerification".split(),
                  ["","","appointments","patients","consent","records","orders","reports","settings","reports",""], strict=True),
              DoctorClinicalEntryPage="consultations notes prescriptions")
PATIENT = dict(zip("PatientPortal PatientDashboardPage PatientAppointments PatientBookingPage PatientConsentPage PatientAccessHistoryPage PatientBillingPage PatientDocumentsPage PatientHealthCardPage PatientLabReportsPage PatientPrescriptionsPage PatientProfilePage PatientTimelinePage SecureDocumentViewerModal EncryptedReportViewerModal".split(),
                   ["","","booking","booking","consent","access-history","billing","documents","health-id","reports","prescriptions","profile","timeline","documents reports","reports"], strict=True))
EXTRA = {
    "PatientAccessHistoryPage":("Patient / own data","PatientConsentPage.tsx","View the access log"),
    "SecureDocumentViewerModal":("Patient / verified document access","SecureDocumentViewerModal.tsx","Open authorized protected document and close viewer"),
    "EncryptedReportViewerModal":("Patient / key proof and current version","EncryptedReportViewerModal.tsx","Verify and decrypt the authorized version"),
}
DESK = {"Sign in and MFA":"main","Role and site picker":"main","Inbox":"main","Settings":"main",
        "Operations":"operations","Booking desk":"operations","Virtual printing":"operations",
        "Home visits":"operations","Bench":"operations","Corrections":"operations",
        "Finance":"operations","Reconciliation":"operations"}


def read(p):
    return (ROOT / p).read_text(encoding="utf-8-sig")


def screen_keys():
    app = ROOT/"frontend/src/app"
    for f in sorted(app.rglob("page.tsx")):
        parts = [s for s in f.parent.relative_to(app).parts if not s.startswith("(")]
        route = "/" + "/".join(parts)
        yield "Next",f,route,route
    pages = ROOT/"frontend-vite/src/pages"
    for f in sorted(pages.rglob("*.tsx")):
        if f.stem.endswith((".test", ".spec")):
            continue
        if f.stem == "AdminPortal":
            for path in re.findall(r'href:\s*"(/admin[^"]*)"',read(f)):
                yield "Vite",f,path.split("/")[-1] if path!="/admin" else "Overview",path
            continue
        ids = [f.stem]
        if "export function PatientAccessHistoryPage(" in read(f):
            ids.append("PatientAccessHistoryPage")
        for name in ids:
            public = {"HomePage":"/","RegisterPage":"/register","LoginPage":"/login"}
            if name in public:
                route=public[name]
            else:
                prefix = f.parent.name
                look={"doctor":DOCTOR,"patient":PATIENT,"lab":LAB}[prefix]
                routes=look[name].split() or [""]
                portal=read(pages/prefix/(prefix.title()+"Portal.tsx"))
                for suffix in routes:
                    if suffix:
                        assert f'path="{suffix}"' in portal or f'href="/{prefix}/{suffix}"' in portal or f'href:"/{prefix}/{suffix}"' in portal,(name,suffix)
                route=", ".join(("/"+prefix+"/"+suffix).rstrip("/") for suffix in routes)
            yield "Vite",f,name,route
    for f in sorted((pages.parent/"components").rglob("*Modal.tsx")):
        yield "Vite",f,f.stem,", ".join("/patient/"+s for s in PATIENT[f.stem].split())+" (dialog)"
    for f in sorted((ROOT/"apps/android/lib").rglob("*.dart")):
        if f.stem in {"main","widgets","patient_widgets","theme"}:
            continue
        if f.stem in {"app","app_guard"} or ("features" in f.parts and re.search(
                r"\b(?:Widget|StatefulWidget|StatelessWidget|Scaffold|State<|AlertDialog)\b",read(f))):
            yield "Android",f,f.stem,"Flutter / "+f.stem
    for panel,stem in DESK.items():
        f=ROOT/f"apps/desktop/src/{stem}.tsx"
        assert f.is_file()
        yield "Windows",f,panel,"Tauri / "+stem+" / "+panel


def role_group(app,name,role):
    if app=="Next":
        return {"admin":"Platform admin","lab-admin":"Lab admin","lab":"Lab shared",
                "collection":"Phlebotomist","Public or shared shell":"Public / shared"}.get(role,role.capitalize())
    if name in {"BranchAdminDashboardPage"}:return "Branch admin"
    if name in {"LabOwnerDashboardPage","Reconciliation"}:return "Lab owner"
    if name in {"TechnicianDashboardPage","Bench"}:return "Technician / collection"
    if name in {"PathologistDashboardPage"}:return "Pathologist"
    if name in {"ReceptionistDashboardPage","Booking desk","Virtual printing"}:return "Receptionist"
    if name=="Home visits":return "Phlebotomist"
    for key in ["Patient","Doctor","Admin","Public"]:
        if role.startswith(key):
            return {"Admin":"Platform admin","Public":"Public / shared"}.get(key,key)
    if role in ("Device user","Authenticated user","Authorized recipient","Signed-in workspace"):
        return "Public / shared"
    return "Lab shared"


def evidence_logs(folder):
    log={}
    for f in sorted(folder.glob("qaf1-*.log")):
        data=f.read_bytes()
        body=data.decode("utf16" if data.startswith(b"\xff\xfe") else "utf8",errors="replace")
        log[f.stem[5:]]=body
    return log


def accepted(log,*names):
    return any(re.search(r"^END \S+ exit=0 elapsed=",log.get(n,""),re.M) for n in names)


def runtime(log):
    rows={}
    for key,text in sorted(log.items()):
        for line in re.findall(r'QAF_ROUTE (\{[^\n]+\})',text):
            r=json.loads(line)
            rows[r["app"],r["path"]]=dict(r,run=key)
    return rows

def status(app,name,route,log,web,defects):
    if app=="Vite" and name in {
            "DoctorDashboardPage","DoctorPatientsPage","DoctorConsentPage","DoctorRecordsPage",
            "DoctorClinicalEntryPage","DoctorReportsPage","DoctorSettingsPage",
            "DoctorAppointmentsPage","QualityPolicies","ClinicalAdministration"}:
        for tag in sorted(log,reverse=True):
            if not tag.startswith("roles"):
                continue
            rows=[json.loads(x) for x in re.findall(r'QAF_WORKSPACE (\{[^\n]+\})',log[tag])]
            targets=set(route.split(", "))
            seen=[r for r in rows if r["path"] in targets]
            if seen and any(r["exceptions"] or r["status"]>=400 or r["codes"] or
                            not r["heading"] or r["redirect"] for r in seen):
                return "FAILED",tag+" · authenticated entry assertion, review workspace markers"
            if seen and targets=={r["path"] for r in seen}:
                if name=="QualityPolicies":
                    if {r.get("capability") for r in seen}=={"DRAFT","APPROVE"}:
                        return V,tag+" · separate QC grants, authorized branch data and mandatory scope denials"
                    return P,tag+" · incomplete role pair"
                if name=="ClinicalAdministration":
                    return P,tag+" · branch administration entry and technician denial"
                return P,tag+" · signed-in Chromium entry and heading, no API errors observed"
    if app=="Android" and accepted(log,"patientdevice"):
        if name in {"documents_screen","patient_consent"}:
            return V,"patientdevice · emulator picker, secure viewer and consent actions, TEST ONLY"
        if name in {"health_card_scanner","patient_vault"}:
            return P,"patientdevice · synthetic QR images and vault operations, no physical optical scan or full panel review"
    if app=="Vite" and name in {"SecureDocumentViewerModal","PatientDocumentsPage"}:
        for tag in sorted(log,reverse=True):
            if tag.startswith("integration") and accepted(log,tag) and "QAF_VAULT" in log[tag]:
                return V,tag+" · stored document reload and authorized PDF bytes, simulated storage and scanner"
    if app in {"Next","Vite"} and (app,route) in web and name!="PatientAppointments":
        row=web[app,route]
        tag=row["run"]
        if row.get("incomplete"):
            return P,tag+" interrupted navigation"
        if row["errors"] or row["status"]>=400:
            return "FAILED",tag+" browser exception or HTTP error"
        if app=="Next":
            if route=="/register" and "QAF_LABELS" in log[tag] and not row["unnamed"]:
                return V,tag+" accessible labels, focus and OTP mode selection only"
            return P,tag+" anonymous route only, no protected operations"
        if row["redirect"] or not row["content"] or row["assets"] or row["overflow"] or row["alert"] or row["apiErrors"]:
            return P,tag+" limited render, review browser metrics"
        if "QAF_MENU" in log[tag] and name in {"LoginPage","PatientPortal","PatientBillingPage","PatientDashboardPage"}:
            return V,tag+" session and navigation, synthetic account only"
        return P,tag+" small viewport, entry state only"
    if app=="Vite" and accepted(log,"lab") and name in {
            "PatientAppointments","AppointmentDesk","DoctorOrdersPage","DoctorPortal","DoctorVerification",
            "LabPortal","AssignedClinicalWork","EncryptedReportViewerModal"}:
        return P,"lab · lab002-browser.mjs, appointment / intake / order / review / decryption subset"
    if app=="Vite" and accepted(log,"admin","admin2","admin3") and name in {
            "Overview","laboratories","doctors","privacy","support","grants","security","finance","users","branches","health"}:
        return P,"admin Chromium, see capability and action assertions"
    if app=="Windows" and accepted(log,"gui","gui2"):
        if name in {"Sign in and MFA","Role and site picker","Inbox","Settings","Finance","Reconciliation"}:
            return V,"gui · installed client, selected session, role, notice and financial actions"
        if name in {"Operations","Home visits","Bench","Booking desk"}:
            return P,"gui · installed desktop001.mjs, selected role and workspace entry"
    if app=="Windows" and name=="Corrections" and accepted(log,"operations","operations2"):
        return P,"desktop002.mjs · case and changes review"
    if accepted(log,"combo","combo2","combo3"):
        if app=="Android" and name in {
                "auth_screen","patient_dashboard","finance_screen","doctor_workspace","clinical_records","private_pdf",
                "access_panels","clinical_panels","lab_workspace","clinical_work",
                "operations","booking_screen","medical_records","notice_center"}:
            return P,"stage_device TEST ONLY emulator flow, selected interactions"
        if app=="Windows" and name=="Virtual printing":
            return P,"installed TEST ONLY workflow subset"
        if app=="Vite" and name in {"PatientAppointments","AppointmentDesk","AssignedClinicalWork",
                                      "Corrections","DoctorVerification","LabPortal","LabFinancePage"}:
            return P,"sandbox Chromium workflow subset"
    return N,"No mapped runtime evidence in this run"


def test_files():
    out={}
    for d in ("apps/android/test","apps/android/integration_test","frontend/e2e","frontend-vite/src",
              "apps/desktop/src","backend/tests","lab-gateway/tests","backend-nest/test"):
        for f in (ROOT/d).rglob("*"):
            if f.is_file() and f.suffix in {".dart",".mjs",".py",".ts",".tsx",".rs"}:
                if d in {"frontend-vite/src","apps/desktop/src"} and ".test." not in f.name:
                    continue
                out[f.relative_to(ROOT).as_posix()]=read(f)
    return out


def generate(logs,output=DOC):
    log=evidence_logs(logs)
    web=runtime(log)
    matrix=read(DOC/"AAROGEN_NATIVE_ACCEPTANCE_001_WORKFLOW_MATRIX.md")
    # Reuse descriptions as hints only after independently identifying source and route.
    previous={}
    for line in matrix.splitlines():
        if line.startswith(("| frontend","| apps/")):
            path,name,role,api,action,_,_,note=[p.strip() for p in line.split("|")[1:-1]]
            key=path,name.replace("/(auth)/","/")
            assert key not in previous
            previous[key]=(role,api,action,note)
    assert len(previous)==211
    tests=test_files()
    rows=[]
    counted=set()
    for app,f,name,route in screen_keys():
        path=f.relative_to(ROOT).as_posix()
        key=path,name
        assert key not in counted
        counted.add(key)
        text=read(f)
        if key in previous:
            role,api,action,note=previous[key]
        else:
            role,_,action=EXTRA[name]
            api="See endpoint symbols and protected viewer service"
            note="Previously grouped under parent"
        if app=="Vite" and name=="PatientAccessHistoryPage":
            text=text.split("export function PatientAccessHistoryPage(")[-1]
        if app=="Vite" and name=="PatientConsentPage":
            text=text.split("export function PatientAccessHistoryPage(")[0]
        tokens=sorted(set(re.findall(r"\bendpoints\.\w+\.\w+",text)))
        if tokens:
            api=", ".join(tokens)
        identifiers = sorted(set(re.findall(r"(?:class|function)\s+([A-Z][A-Za-z0-9_]*)",text)))
        aliases=[name] if app=="Vite" else []
        if app=="Android":
            aliases.extend(identifiers)
        if app in {"Next","Vite"} and len(route)>2 and "," not in route:
            aliases.extend([q+route+q for q in ('"',"'")])
        refs=sorted(p for p,s in tests.items() if any(x in s for x in aliases))
        defects={"LoginPage":"QF05 QF07","RegisterPage":"QF06 QF08","PatientPortal":"QF02 QF03 QF04",
                 "DoctorPortal":"QF02 QF04","LabPortal":"QF04 QF09 QF10","Overview":"QF01 QF04"}.get(name,"")
        if app=="Next" and route=="/register":
            defects="QF11"
        if name in {"PatientDashboardPage","PatientProfilePage","PatientTimelinePage","PatientBookingPage",
                    "PatientConsentPage","PatientAccessHistoryPage"}:
            defects="QF12"
        if name=="PatientTimelinePage":
            defects="QF12 QF14 QF15"
        if name=="PatientPrescriptionsPage":
            defects="QF14"
        if name=="PatientLabReportsPage":
            defects="QF14 QF16"
        if name in {"PatientDocumentsPage","SecureDocumentViewerModal"}:
            defects="QF16"
        if name=="QualityPolicies":
            defects="QF17"
        st,evidence=status(app,name,route,log,web,defects)
        rec={"application":app,"identifier":name,"route":route,"role":role_group(app,name,role),
             "permission":role,"api_or_resolver":api,"expected":action,
             "status":st,"evidence":evidence,"defect":defects or "None linked",
             "environment":ENV[app],"source":path,"limitation":note or "See platform report",
             "test_references":", ".join(refs) or "No direct static match"}
        row=dict(rec,symbols=identifiers,
                 source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                 control_tokens=len(re.findall(r"<(?:button|input|textarea|Button|Link|select)\b|(?:Button|TextField|InkWell|ListTile|DropdownMenu)\(",text)))
        if name!="PatientAppointments" and (app,route) in web:
            row["browser"]=web[app,route]
        if app=="Vite":
            for tag,body in log.items():
                if tag.startswith("roles"):
                    markers=[json.loads(x) for x in re.findall(r'QAF_WORKSPACE (\{[^\n]+\})',body)]
                    matches=[r for r in markers if r["path"] in route.split(", ")]
                    if matches and name!="DoctorEncryptedReportModal":
                        row.setdefault("workspace_checks",{})[tag]=matches
        rows.append(row)
    assert not (set(previous)-counted), sorted(set(previous)-counted)
    assert {s for p,s in counted-set(previous)}==set(EXTRA)
    # Keep supporting components searchable separately. These are not additional pages.
    files=[]
    visible={r["source"] for r in rows}
    for scope,suffix in {"frontend/src":{".tsx",".ts"},"frontend-vite/src":{".tsx",".ts"},
              "apps/android/lib":{".dart"},"apps/desktop/src":{".tsx",".ts"},
              "apps/desktop/src-tauri/src":{".rs"},"backend/app":{".py"},
              "backend/alembic/versions":{".py"},"backend-nest/src":{".ts"},
              "lab-gateway/aarogen_gateway":{".py"}}.items():
        for f in sorted((ROOT/scope).rglob("*")):
            path=f.relative_to(ROOT).as_posix()
            if f.suffix not in suffix or path in visible or ".test." in path or "/test/" in path:
                continue
            text=read(f)
            files.append({"source":path,"scope":scope,
                          "symbols":sorted(set(re.findall(r"^(?:export (?:default )?)?(?:async )?(?:class|function|def|pub fn|fn)\s+([a-zA-Z]\w*)",text,re.M))),
                          "endpoint_symbols":sorted(set(re.findall(r"\bendpoints\.\w+\.\w+",text)))})
    info={"scope":"TEST ONLY · QA-FINAL-001","count":len(rows),"previous":len(previous),
          "newly_counted":sorted(EXTRA),"removed":[],"renamed":[],
          "corrected_route_group":"Drop Next (auth) for login, register, reset-password",
          "convention":"One page source or named panel. Shared utilities and route aliases are not additional screens. A static test reference is a search hint, not runtime evidence.",
          "screens":rows,"supporting_source_index":files}
    info["functional_components"] = [
        dict(application=app,identifier=label,role=role,permission=grant,
             route=path,expected=expected,evidence=tests,status=P,defect=defect,
             environment="Isolated PostgreSQL on loopback, TEST ONLY. See API_COVERAGE and TEST_REPORT.")
        for app,label,role,grant,path,expected,tests,defect in (
            ("FastAPI","Clinical and account services","Patient, professional, laboratory staff",
             "Session, role, subject and branch as required per handler","/api/v1, /sandbox, /phr",
             "Validate ownership, state, consent and release","auth, branch3, lab, field, vault, combo","QF12 QF13"),
            ("NestJS","Read-only integration","Constrained reader","Reader grants and session",
             "backend-nest/src","Read allowed projections only","tauth, integration","None linked"),
            ("PostgreSQL","RLS, migrations and ledger","Application and restricted worker",
             "Separate grants and tenant context","backend/alembic/versions",
             "Enforce integrity, audit and recovery","branch3, staging, integration, combo","None linked"),
            ("Gateway","Synthetic device pipeline","Bound workstation",
             "Current binding and assigned capability","lab-gateway/aarogen_gateway",
             "Validate ingress and print eligibility","gateway, gatewayagain, combo","See intermittent incident"),
            ("Providers","Delivery, payment and storage fixtures","Test adapters only",
             "Server provider configuration","backend/app/services, backend/app/phr",
             "Reject unauthorized delivery and preserve retries","android, vault, ANDROID006, integration","QF16"),
            ("Administration","Governance and approvals","Platform admin and scoped reviewers",
             "Specific capability, separation of actors","backend/app/api/v1/admin.py",
             "Constrain decisions, preserve history","admin2, CLINICAL004, CLINICAL005","QF01 QF04"),
        )
    ]
    for group in ("application","role"):
        info[group]={}
        for label in sorted({r[group] for r in rows}):
            group_counts=Counter(r["status"] for r in rows if r[group]==label)
            info[group][label]=group_counts
            print(label,dict(group_counts))
    (output/(PREFIX+"SCREEN_INVENTORY.json")).write_text(json.dumps(info,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    with (output/(PREFIX+"ACCEPTANCE_MATRIX.csv")).open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rec),extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            assert not any(str(row[k]).lstrip().startswith(("=","+","-","@")) for k in rec)
            writer.writerow(row)
    print(len(rows),"screens,",len(files),"supporting sources,",len(web),"browser routes")


if __name__=="__main__":
    generate(Path(sys.argv[1]).resolve(strict=True))
