"""TEST ONLY. Reconcile OpenAPI against method/template observations without payloads."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys

from release001_inventory import contracts, ROOT


def guard_catalog():
    # Import only after contracts has pinned a non-connectable synthetic DB.
    from app.main import app
    from app.integration import create_app
    from fastapi.routing import _iter_routes_with_context
    mounted = create_app()
    def walk(dep):
        for child in dep.dependencies:
            yield getattr(child.call, "__name__", type(child.call).__name__)
            yield from walk(child)
    index = {}
    for owner, service in {"main": app, "edge": mounted, **mounted.state.owners}.items():
        for route, context in _iter_routes_with_context(service.routes):
            if not hasattr(route, "dependant"):
                continue
            effective = context or route
            for verb in route.methods:
                index[owner,verb,effective.path_format] = (
                    sorted(set(walk(effective.dependant))), route.name, route.endpoint.__module__, route.path_format)
    return index


def describe(obj):
    if not obj:
        return "none declared"
    if "$ref" in obj:
        return obj["$ref"].split("/")[-1]
    if obj.get("type") == "array":
        return "array of " + describe(obj.get("items"))
    return obj.get("type") or "inline"


def media(entry):
    return ", ".join(t + " " + describe(v.get("schema"))
                     for t,v in entry.get("content", {}).items()) or "none declared"


def md(value):
    return str(value).replace("|", "/").replace("\n", " ")



def client_check(links):
    def normal(path):
        return re.sub(r"\{[^}]+\}","{}",path.rstrip("/"))
    paths = defaultdict(set)
    for key in links:
        owner,verb,path = key.split()
        paths[normal(path)].add(verb)
    lines = ["", "## Static Vite endpoint comparison", "",
        "frontend-vite/src/lib/api/endpoints.ts literals and templates after /api/v1 resolution. Verbs shown are those advertised by FastAPI for a matching path, not proof of a call. A mismatch requires review of composition, aliases and guards. Computed clients outside this file still need individual contract tests.",
        "", "| Symbol | Client template | Contract methods |", "|---|---|---|"]
    parent=""
    matches=total=0
    for line in (ROOT/"frontend-vite/src/lib/api/endpoints.ts").read_text(encoding="utf8").splitlines():
        group=re.match(r"^  (\w+): \{",line)
        if group:
            parent=group[1]
        var=re.match(r"^\s+(\w+):",line)
        url=re.search(r'["\x60](/[^"\x60]+)["\x60]',line)
        if var and url:
            path=re.sub(r"\$\{[^}]*\}","{}",url[1]).split("?")[0]
            if not path.startswith(("/phr/","/sandbox/","/api/v1/")):
                path="/api/v1"+path
            verbs=paths.get(normal(path))
            total+=1
            matches+=bool(verbs)
            lines.append(f"| {parent}.{var[1]} | {path} | {', '.join(sorted(verbs)) if verbs else 'REVIEW'} |")
    print("client templates",matches,"of",total)
    return lines + ["", f"{matches} of {total} extracted templates have a path match."]


def verify_schema(spec):
    # Check every local schema pointer, path parameter and path verb.
    todo=[spec]
    while todo:
        item=todo.pop()
        if isinstance(item,dict):
            if "$ref" in item:
                assert item["$ref"].startswith("#/")
                dest=spec
                for segment in item["$ref"][2:].split("/"):
                    dest=dest[segment.replace("~1","/").replace("~0","~")]
            todo.extend(item.values())
        elif isinstance(item,list):
            todo.extend(item)
    for path,methods in spec["paths"].items():
        for name,op in methods.items():
            assert name in {"get","post","put","patch","delete","options","head"}
            assert op["responses"]
            declared={p["name"] for p in op.get("parameters",[]) if p["in"]=="path" and p["required"]}
            assert set(re.findall(r"\{(\w+)\}",path))==declared, path

def generate(root, out):
    index = guard_catalog()
    seen = defaultdict(Counter)
    tests = defaultdict(set)
    for file in sorted((root / "qa-final-traces").glob("qa-*.jsonl")):
        for line in file.read_text(encoding="utf8").splitlines():
            verb,path,module,name,code,n,test = json.loads(line)
            assert re.fullmatch(r"test_\w+",test) and 100 <= code < 600 and n>0
            key = verb,path,module,name
            seen[key][code] += n
            tests[key].add(test)
    docs = {f.stem[8:]: json.loads(f.read_text(encoding="utf8"))
            for f in (root/"qa-contracts").glob("openapi-*.json")}
    for spec in docs.values():
        verify_schema(spec)
    counts = defaultdict(Counter)
    distinct = defaultdict(Counter)
    links = {}
    lines = []
    with (root/"qa-contracts/api-routes.csv").open(encoding="utf8") as f:
        for owner,verb,path,operation in list(csv.reader(f))[1:]:
            if owner == "nest-parity":
                lines.append(f"| Nest | {verb} {path} | {operation} | Read-only parity suite, outside Python tracing | Separate process |")
                continue
            op = docs[owner]["paths"][path][verb.lower()]
            assert operation == op["operationId"] and op.get("responses")
            dep,name,module,local = index[owner,verb,path]
            # APIRoute.handle sees the original template before include_router.
            # Resolve the mount from FastAPI itself, never from a concrete URL.
            keys = [k for k in seen if k==(verb,local,module,name)]
            hits = sum((seen[k] for k in keys), Counter())
            covered = sorted({t for k in keys for t in tests[k]})
            distinct[verb,path].update(hits)
            counts[owner]["rows"] += 1
            counts[owner]["observed"] += bool(hits)
            counts[owner]["positive"] += any(200<=n<300 for n in hits)
            counts[owner]["negative"] += any(400<=n<500 for n in hits)
            params = [p["in"]+"."+p["name"]+("*" if p.get("required") else "") for p in op.get("parameters",[])]
            req = media(op.get("requestBody",{}))
            responses = [str(status)+" "+media(obj) for status,obj in op["responses"].items()]
            auth = sorted({s for security in op.get("security",[]) for s in security})
            indicators = sorted(set(auth+dep))
            result = ", ".join(f"{code} x{hits[code]}" for code in sorted(hits)) or "NOT EXECUTED in trace"
            fields = [owner,verb+" "+path, req+" "+", ".join(params)+" → "+", ".join(responses),
                      ", ".join(indicators) or "review handler / middleware", result]
            lines.append("| "+" | ".join(map(md,fields))+" |")
            links[owner+" "+verb+" "+path] = {"operation":operation, "handler":module,
                "dependency_names":dep, "security":auth, "parameters":params,
                "request":req, "responses":responses, "observed":dict(hits), "test_names":covered}
    summary = Counter()
    for statuses in distinct.values():
        pos,neg=any(200<=n<300 for n in statuses), any(400<=n<500 for n in statuses)
        summary.update(routes=1, observed=int(bool(statuses)),unseen=int(not statuses),
                       success=int(pos),rejection=int(neg),both=int(pos and neg),
                       server_error=int(any(n>=500 for n in statuses)))
    print(dict(summary), dict(counts), "dependency index",len(index))
    print("Unmatched template counts", len(set(seen)-{
        (verb,local,module,name) for (_,verb,_),(_,name,module,local) in index.items()}))
    intro = [
        "# QA-FINAL-001 · API evidence", "",
        "**PARTIAL · TEST ONLY.** The two Nest read-only calls overlap FastAPI. Main and mounted API are projections of many of the same handlers. One observed handler can therefore appear twice. Deduplicate by HTTP method and exact template for these totals.", "",
        f"{summary['routes']} distinct FastAPI method and path pairs. {summary['observed']} observed in process, {summary['success']} with 2xx, {summary['rejection']} with 4xx, {summary['both']} with both and {summary['server_error']} with 5xx. {summary['unseen']} have no matched response in this trace.", "",
        "| Projection | Operations | Observed | 2xx | 4xx |", "|---|---:|---:|---:|---:|",
        *[f"| {o} | {c['rows']} | {c['observed']} | {c['positive']} | {c['negative']} |" for o,c in sorted(counts.items())],
        "", "Coverage counts observations including retries and unsuccessful test attempts. A response alone does not establish correct behavior. Consult the test report for passing assertions. Child servers, Playwright, Nest, directly invoked domain services and Flutter use other processes. They do not contribute to these counts. Blank security metadata gives no permission to access a route.",
        "", "Parameters marked * are required. Dependency names include non-security resolvers. Full schemas and constraints are in regenerated OpenAPI under reports/qa-contracts. The JSON evidence in reports/qa-api.json gives matching test names. See backend/app for handler-specific ownership, grants, transaction and audit checks. Coverage of conflict handling, branch and tenant denial, consent, paging, filtering, validation and idempotency is limited to executed cases. No universal per-route guarantee.",
        "", "| Projection | Method and route | Body, parameters and responses | Security and dependencies | Observed HTTP codes |", "|---|---|---|---|---|", *lines]
    intro.extend(client_check(links))
    intro.extend([
        "", "## Scope of failures and projection differences","",
        "The schema audit checks local references and path variables. reports/api is the historical QA input. reports/qa-contracts is the corrected schema set. The sandbox access decision now documents its three or four required parameters. Only the isolated integration projection gains the five existing read contracts. Other schema changes fail comparison.",
        "", "Responses of 503 were observed in explicit unavailability or denial cases, including storage, grant audit failure, unavailable verification, worker readiness and branch revocation. Inspect test names in qa-api.json for individual outcomes. A denial can be an intended assertion. Missing-session tests cannot establish successful authorized use.",
        "", "The FastAPI method and template union is distinct from the count of projection rows. The database suite establishes the read-only Nest principal and tests the shared identity and health boundary. No general Nest mutation permission is implied."
    ])
    (root/"qa-api.json").write_text(json.dumps(links,indent=2),encoding="utf8")
    out.write_text("\n".join(intro)+"\n",encoding="utf8")


if __name__=="__main__":
    folder=Path(sys.argv[1]).resolve(strict=True)
    regenerated=folder/"qa-contracts"
    regenerated.mkdir(exist_ok=True)
    contracts(regenerated)
    for f in regenerated.iterdir():
        before=(folder/"api"/f.name).read_bytes()
        if f.name=="openapi-sandbox.json":
            old,new=json.loads(before),json.loads(f.read_bytes())
            for suffix in ("", "/{resource}"):
                path="/sandbox/laboratories/{lab_id}/branches/{branch_id}/access/{operation}"+suffix
                op=new["paths"][path]["get"]
                original=old["paths"][path]["get"]
                if "parameters" not in original:
                    params=op.pop("parameters")
                    assert [p["name"] for p in params]==re.findall(r"{(\w+)}",path)
                    assert all(p["in"]=="path" and p["required"] for p in params)
            if old==new:
                continue
        if f.name in {"openapi-api.json", "api-routes.csv"}:
            shared={"/api/v1/"+s for s in ("patients/me/profile","patients/me/test-orders",
                                            "consent/me","consent/me/history","laboratories")}
            if f.name.endswith(".json"):
                old,new=json.loads(before),json.loads(f.read_bytes())
                main=json.loads((folder/"api/openapi-main.json").read_bytes())
                for path in shared:
                    added=new["paths"].pop(path)
                    assert set(added)=={"get"}
                    assert added["get"]["responses"]==main["paths"][path]["get"]["responses"]
                    assert added["get"].get("security")==main["paths"][path]["get"].get("security")
                definitions=new["components"]["schemas"]
                for schema in set(definitions)-set(old["components"]["schemas"]):
                    assert definitions.pop(schema)==main["components"]["schemas"][schema]
                if old==new:
                    continue
            else:
                def rows(raw):
                    return {tuple(r) for r in csv.reader(raw.decode("utf8").splitlines())}
                old,new=rows(before),rows(f.read_bytes())
                if old<=new and {r[:3] for r in new-old}=={("api","GET",p) for p in shared} and len(new-old)==5:
                    continue
        if f.read_bytes() != before:
            raise ValueError("Schema drift, investigate before reporting")
    generate(folder,ROOT/"documentation/AAROGEN_QA_FINAL_001_API_COVERAGE.md")
