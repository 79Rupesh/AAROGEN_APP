"""Static operation index. Run at repository root. No connection, credentials or patient data."""
import ast
import csv
from pathlib import Path
import re

APP = Path("backend/app")
OUT = Path("documentation/AAROGEN_CLINICAL_OPERATIONS.csv")
METHODS = {"get", "post", "put", "delete", "patch", "head"}
BASE = "/labs/{lab}/branches/{site}"
ROOT = "/api/v1"
PREFIX = {"laboratories": "/laboratories", "resources": "/laboratories",
          "diagnostics": "/laboratories", "inventory": "/laboratories", "qc": "/laboratories"}
for mod in ("consent", "doctors", "auth", "providers", "admin", "finance"):
    PREFIX[mod] = "/" + mod
PEOPLE = {
    "auth":"account holder / challenge", "patients":"patient / authorized desk",
    "admin":"subject / capability admin", "finance":"billing / independent reviewer",
    "providers":"authorized operator", "clinical_entries":"doctor / patient", "clinical_004":"doctor / patient / verifier",
    "billing":"desk / patient", "consent":"patient / doctor", "doctors":"doctor / reviewer",
    "diagnostics":"lab staff / patient", "qc":"lab staff", "health":"health probe",
    "inventory":"lab staff", "resources":"tenant member", "laboratories":"lab admin / member",
    "virtual_print":"assigned staff", "staff":"staff", "safety":"technician / assigned reviewer",
    "gateway":"machine / technician / reviewer / manager", "release":"pathologist / enrollment admin",
    "home":"assigned collector / dispatch", "mobile":"authenticated recipient", "quality":"QC authority",
    "bench":"technician", "handoffs":"dispatch", "corrections":"assigned author / reviewer",
}


def literal(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op,ast.Add):
        return literal(node.left) + literal(node.right)
    if isinstance(node,ast.Name) and node.id=="BASE":
        return BASE
    if isinstance(node,ast.Constant) and isinstance(node.value,str):
        return node.value
    raise ValueError(ast.unparse(node))


def keywords(call, name):
    return [kw.value for kw in call.keywords if kw.arg==name]


def collect():
    result=set()
    sources=sorted(p for folder in ["api/v1","booking","phr","branch_sandbox"]
                   for p in (APP/folder).glob("*.py"))
    special={}
    for file in [APP/"booking/app.py",APP/"integration.py"]:
        for call in ast.walk(ast.parse(file.read_text(encoding="utf-8-sig"))):
            if (isinstance(call, ast.Call) and isinstance(call.func,ast.Call) and call.args
                    and isinstance(call.args[0],ast.Attribute) and isinstance(call.func.func,ast.Attribute)
                    and call.func.func.attr in METHODS):
                special.setdefault(call.args[0].attr,[]).append((call.func.func.attr,literal(call.func.args[0])))
    for path in sources:
        tree=ast.parse(path.read_text(encoding="utf-8-sig"))
        parent=path.parent.name
        mod=path.stem
        prefixes=[""]
        if parent=="v1":
            prefixes=[ROOT+PREFIX.get(mod,"")]
            if mod=="patients":
                prefixes=[ROOT+"/laboratories",ROOT+"/patients"]
        if parent=="booking":
            prefixes=[ROOT+literal(v) for c in ast.walk(tree) if isinstance(c,ast.Call)
                      and ast.unparse(c.func)=="APIRouter" for v in keywords(c,"prefix")]
        for fn in ast.walk(tree):
            if not isinstance(fn,(ast.AsyncFunctionDef,ast.FunctionDef)):
                continue
            routes=[]
            for deco in fn.decorator_list:
                if not (isinstance(deco,ast.Call) and isinstance(deco.func,ast.Attribute)
                        and deco.func.attr in METHODS and deco.args):
                    continue
                is_full=ast.unparse(deco.func.value)=="app"
                service="integrated" if parent!="v1" or mod in {
                    "clinical_entries","clinical_004","health","admin","finance","auth"} else "main router"
                for prefix in ([""] if is_full else prefixes):
                    routes.append((service,deco.func.attr,prefix+literal(deco.args[0])))
            if parent=="v1":
                routes.extend(("integrated",m,url) for m,url in special.get(fn.name,[]))
            if parent=="branch_sandbox" and fn.name in {
                    "create_branch","assign_branch_staff","revoke_branch_staff","void_unpaid_invoice"}:
                routes.extend(("integrated + staff guard",m,ROOT+"/lab-booking"+url)
                              for _,m,url in tuple(routes))
            if not routes:
                continue
            calls=set()
            audit=set()
            tables=set()
            for node in ast.walk(fn):
                if isinstance(node,ast.Call):
                    name=ast.unparse(node.func)
                    if re.fullmatch(r"[\w.]+",name) and not name.startswith(("str.","dict.")):
                        calls.add(name)
                    if "audit" in name or "event" in name:
                        args=list(node.args)+[k.value for k in node.keywords if k.arg in ("action","event_type","event")]
                        audit.update(ast.unparse(x) for x in args if isinstance(x,ast.Constant)
                                     and isinstance(x.value,str) and re.fullmatch("[A-Z0-9_]+",x.value))
                        audit.add(name)
                if isinstance(node,ast.Constant) and isinstance(node.value,str):
                    tables.update(re.findall(r"(?i)\b(?:from|join|update|into)\s+([a-z_][\w.]*)",node.value))
            for service,verb,url in routes:
                guards = [ast.unparse(v) for d in fn.decorator_list if isinstance(d,ast.Call)
                          for v in keywords(d,"dependencies")]
                role=PEOPLE.get(mod,{"booking":"patient / staff / doctor","phr":"patient / authorized contributor",
                                    "branch_sandbox":"owner / delegated branch role"}.get(parent,"review handler"))
                result.add((service,verb.upper(),url,path.as_posix()+"#L"+str(fn.lineno),fn.name,role,
                            " ".join([ast.unparse(fn.args).replace("\n"," "),*guards]),", ".join(sorted(tables)) or "see models / helpers",
                            ", ".join(sorted(calls)),", ".join(sorted(audit)) or "trace helper / gap"))
    result.add(("Nest read-only","GET","/api/v1/auth/me","backend-nest/src/auth/controller.ts",
                "me","session holder","read-only parity route","session and user","inspect auth service","trace helper / gap"))
    return sorted(result)


if __name__=="__main__":
    records=collect()
    with OUT.open("w",encoding="utf8",newline="") as out:
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["surface","method","path","source","handler","role family (see guards)",
                         "input types and dependencies","SQL dependencies","validation and service calls","direct audit references"])
        writer.writerows(records)
    print(len(records), "route declarations")
