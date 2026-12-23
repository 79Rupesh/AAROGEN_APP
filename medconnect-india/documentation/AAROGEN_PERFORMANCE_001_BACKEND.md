# PERFORMANCE-001 | Backend and transaction results

**P01 · implemented and measured.** GET /api/v1/patients/me/reports in backend/app/booking/app.py first obtains an owner-filtered list from backend/app/api/v1/patients.py. Previously the enrichment repeated a tenant context change, a metadata read and a visibility read for every result. The fixed lab scan remains. This explains the 29-statement floor and 209 statements for 60 reports.

backend/app/booking/versioning.py groups this already filtered list by lab. It applies transaction-local tenant scope, binds at most 100 UUIDs per query and joins by both laboratory and order. Visibility fields and lifecycle derivation are shared with the individual protected read. Reassembly uses lab, order and report keys in the original order. Missing data fails with 404 and ambiguous attribution with 409. Protected content still rejects held and withdrawn reports. No result publication, encryption, signing, role, session or consent logic changed. This applies to the isolated booking application only.

## Findings

Separate clusters each used one warm-up and eleven measured calls. The 60-row median fell from 295.692 to 85.878 ms. In the stronger alternating comparison we kept the same fixture, identity, connection pool and ASGI process, warmed both paths and alternated their order over twelve pairs. Every decoded response matched. The 60-row median fell 69.0% from 156.367 to 48.464 ms. At one row the saving was small. For zero rows the median increased by 6.972 ms in the paired run. Both paths still execute 29 queries and issue no enrichment reads there. The separate run moved in the other direction. This is an unresolved timing variation on the shared host. Retest empty histories on a quiet runner before claiming a general improvement.

## Other operations

With mock transport, the initial cookie login, CSRF rotation, session, logout and denied replay took 376.236, 55.289, 29.400, 52.571 and 3.558 ms respectively. Only one cycle in this initial run. The five independent FINANCE-001 flows in backend/tests/performance001.py reuse the full assertions in backend/tests/test_finance_001.py. The median including fixture setup was 1,240.216 ms. The 120 underlying requests had median 27.355 and p95 68.652 ms. Expected outcomes included 75 successes, 10 unauthorized, 20 forbidden, 10 conflict and five invalid requests. Each synthetic scenario checks idempotent payment, signed callback rejection, duplicate handling, refund separation, balanced debits/credits, discrepancy detection, isolation and net collections. The workflow time includes password hashing and setup. It does not establish provider performance.

The Nest reader's 20 local TLS health requests per round produced medians 11.951 and 9.578 ms. There was no Nest change. Keep clinical decisions in FastAPI. Generic health probes cannot validate protected read or write capacity.

## Report list comparison

Each pair of columns gives the baseline and optimized values. Times are milliseconds. Positive saving means a lower median. Small samples make the tail measures sensitive to single requests.

|Protocol|Rows|Measure|n each|Median before|Median after|Saving|p95 before|p95 after|
|---|---:|---|---:|---:|---:|---:|---:|---:|
|separate runs|60|requestMs|11|295.692|85.878|70.96%|360.251|127.443|
|separate runs|60|queries|11|209|31|85.17%|209|31|
|separate runs|60|sqlMs|11|175.499|45.181|74.26%|202.752|67.817|
|separate runs|60|connectionMs|11|292.728|81.445|72.18%|354.872|122.133|
|separate runs|60|bytes|11|32571|32571|0.00%|32571|32571|
|separate runs|1|requestMs|11|88.907|28.438|68.01%|96.453|60.226|
|separate runs|1|queries|11|32|31|3.12%|32|31|
|separate runs|1|sqlMs|11|46.836|15.945|65.96%|53.711|35.005|
|separate runs|1|connectionMs|11|84.358|26.817|68.21%|92.559|57.718|
|separate runs|1|bytes|11|544|544|0.00%|544|544|
|separate runs|0|requestMs|11|86.88|29.404|66.16%|113.294|41.017|
|separate runs|0|queries|11|29|29|0.00%|29|29|
|separate runs|0|sqlMs|11|45.996|15.74|65.78%|59.485|22.989|
|separate runs|0|connectionMs|11|82.063|27.855|66.06%|107.582|39.47|
|separate runs|0|bytes|11|2|2|0.00%|2|2|
|alternating|60|requestMs|12|156.367|48.464|69.01%|503.859|144.055|
|alternating|60|queries|12|209.0|31.0|85.17%|209|31|
|alternating|60|sqlMs|12|92.558|25.703|72.23%|293.918|72.155|
|alternating|60|connectionMs|12|153.396|46.265|69.84%|496.411|136.804|
|alternating|60|bytes|12|32571.0|32571.0|0.00%|32571|32571|
|alternating|1|requestMs|12|48.879|48.572|0.63%|106.609|91.813|
|alternating|1|queries|12|32.0|31.0|3.12%|32|31|
|alternating|1|sqlMs|12|26.415|26.764|-1.32%|57.868|48.041|
|alternating|1|connectionMs|12|47.136|46.56|1.22%|102.297|85.079|
|alternating|1|bytes|12|544.0|544.0|0.00%|544|544|
|alternating|0|requestMs|12|55.655|62.627|-12.53%|93.242|124.398|
|alternating|0|queries|12|29.0|29.0|0.00%|29|29|
|alternating|0|sqlMs|12|28.958|32.619|-12.64%|47.932|61.213|
|alternating|0|connectionMs|12|52.894|59.498|-12.49%|85.704|115.026|
|alternating|0|bytes|12|2.0|2.0|0.00%|2|2|
