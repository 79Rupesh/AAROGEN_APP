# PERFORMANCE-001 | Load and coverage

**PARTIAL · TEST ONLY.** The highest repeat stage meeting the local read budget and resource checks was ten simulated patients. This sample is short. It does not establish sustained capacity.

backend/tests/performance001.py uses a closed-loop httpx ASGI transport inside the Python test process, a real disposable PostgreSQL cluster and independent synthetic accounts. Login, refresh, session, logout and denied replay are outside the paced read loop. Each concurrent user requests /api/v1/auth/me, /api/v1/patients/card and an empty /api/v1/patients/me/reports with 100 ms pacing after each response and a further 650 ms between cycles. The script checks identity, report ownership and expected HTTP status. No internet, mobile radio, TLS, browser or multi-process worker cost is included. The 60-report fixture is a separate workload.

|Stage|Requests|RPS|Flows|p95 ms|Host CPU|Outcome|
|---|---:|---:|---:|---:|---:|---|
|Initial 1|60|2.96|20|37.331|90.4%|Passed locally|
|Initial 10|120|28.28|40|112.013|98.0%|CPU stop|
|Repeat 1|60|2.94|20|31.173|32.2%|Passed locally|
|Repeat 10|120|25.59|40|179.760|49.5%|Passed locally|
|Repeat 25|300|48.79|100|350.864|57.5%|Latency stop|
|50, 100, 250, 500, 1,000|—|—|—|—|—|Blocked by earlier stop|

The repeat restarted at one after host contention subsided. At 25 users each endpoint exceeded 300 ms p95. Session, card and reports were 363.517, 358.247 and 311.667 ms. No unexpected response, timeout, business rejection or duplicate record in the paced reads. A zero count in 120 requests does not demonstrate a population error rate below 0.1%. The initial CPU stop and the repeat latency stop both remain in the record.

Stop on an unexpected status, request timeout, insufficient memory, stage CPU at least 95% or read p95 above 300 ms. The local harness checks 480 MiB available before entering a new stage and 320 MiB while active. It caps concurrency at 100 even if conditions improve. Larger loads require separately sized infrastructure. The 25-user run sampled 21 checkouts and 130.17 MiB end RSS. Monitor pool wait and event loop delay on an isolated server before resizing.

## Scenario coverage

|Scenario|Runtime evidence|Remaining|
|---|---|---|
|A authentication|Cookie and CSRF cycle, protected session, stale replay|Concurrent login and account recovery mix|
|B patients|Identity and list under paced load, separate tier-one history, LAB-002 booking|Large catalogue, home collection and write load together|
|C doctors|LAB-002 consent and competing notes and orders|Sustained permitted/denied medical history mix|
|D labs|LAB-002, CLINICAL-005 and gateway acceptance for sample, QC and reporting|Endurance with realistic role distribution|
|E finance|Five synthetic end-to-end flows and signed duplicate events|Simultaneous refund contenders under sustained load|
|F mixed|Individual actors, mock workers and local gateway exercised independently|Coordinated load across actors, hardware, notifications and background work|

Do not infer write, clinical or deployment capacity from the read loop. See [stability](AAROGEN_PERFORMANCE_001_STABILITY.md) for guard details.

## Interval samples

Every row is one measured stage or 60 paced workflows. The polling interval, scheduling and server time can extend elapsed wall time. Process CPU uses one logical core as 100%. RSS and handles are end snapshots.

|Run / interval|Users|Seconds|Requests|RPS|Flows/min|Median ms|p95 ms|p99 ms|Host CPU %|Process CPU %|RSS MiB|Handles|Pool peak / end|DB sessions|Blocked locks|Notice depth|Unexpected|Guard|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
|paced-run 1|1|20.267|60|2.96|59.21|14.26|37.331|171.045|90.4|6.86|76.79|210|1 / 0|2|0|0|0|clear|
|paced-run 2|10|4.244|120|28.28|565.51|37.767|112.013|139.53|98.0|40.13|55.5|219|10 / 0|11|0|0|0|CPU >=95%|
|soak-run 1|1|62.18|180|2.89|57.9|17.691|29.533|104.94|77.9|7.01|50.46|211|1 / 0|2|0|0|0|clear|
|soak-run 2|1|61.934|180|2.91|58.13|16.776|29.927|35.235|74.8|7.34|46.88|207|1 / 0|2|0|0|0|clear|
|soak-run 3|1|62.025|180|2.9|58.04|18.436|32.597|38.93|70.5|7.28|46.45|203|1 / 0|2|0|0|0|clear|
|soak-run 4|1|62.261|180|2.89|57.82|19.72|36.557|40.8|66.5|7.2|46.27|203|1 / 0|2|0|0|0|clear|
|soak-run 5|1|62.229|180|2.89|57.85|17.482|34.912|42.048|70.1|7.86|47.22|203|1 / 0|2|0|0|0|clear|
|soak-run 6|1|66.105|180|2.72|54.46|16.206|30.092|38.888|71.1|6.48|46.68|203|1 / 0|2|0|0|0|clear|
|soak-run 7|1|61.72|180|2.92|58.33|18.051|29.818|44.007|38.9|6.91|44.49|203|1 / 0|2|0|0|0|clear|
|soak-run 8|1|63.059|180|2.85|57.09|20.724|54.09|88.619|45.1|7.36|44.47|203|1 / 0|2|0|0|0|clear|
|soak-run 9|1|64.849|180|2.78|55.51|28.507|93.597|120.609|47.7|9.37|45.28|203|1 / 0|2|0|0|0|clear|
|soak-run 10|1|61.608|180|2.92|58.43|15.618|31.118|71.438|93.1|5.28|43.65|203|1 / 0|2|0|0|0|clear|
|soak-run 11|1|61.225|180|2.94|58.8|15.008|20.8|22.625|99.3|5.28|44.36|203|1 / 0|2|0|0|0|CPU >=95%|
|solo-run 1|1|20.382|60|2.94|58.88|21.166|31.173|146.814|32.2|8.51|127.68|210|1 / 0|2|0|0|0|clear|
|solo-run 2|10|4.689|120|25.59|511.86|66.969|179.76|286.872|49.5|40.66|129.03|219|10 / 0|11|0|0|0|clear|
|solo-run 3|25|6.149|300|48.79|975.72|149.227|350.864|406.156|57.5|67.08|130.17|218|21 / 0|11|0|0|0|p95 >300ms|
|quiet-run 1|1|60.41|180|2.98|59.59|13.925|22.94|47.947|63.8|5.95|50.46|207|1 / 0|2|0|0|0|clear|
|quiet-run 2|1|61.331|180|2.93|58.7|16.928|24.497|28.874|26.9|5.58|53.33|203|1 / 0|2|0|0|0|clear|
|quiet-run 3|1|61.415|180|2.93|58.62|17.815|25.332|29.344|16.5|6.03|53.56|199|1 / 0|2|0|0|0|clear|
|quiet-run 4|1|62.037|180|2.9|58.03|18.914|25.556|29.606|12.7|6.15|53.04|199|1 / 0|2|0|0|0|clear|
|quiet-run 5|1|61.901|180|2.91|58.16|18.175|25.389|27.372|10.0|6.94|51.44|199|1 / 0|2|0|0|0|clear|
|quiet-run 6|1|61.548|180|2.92|58.49|18.022|25.042|28.961|16.1|6.5|51.44|199|1 / 0|2|0|0|0|clear|
|quiet-run 7|1|61.948|180|2.91|58.11|18.858|31.542|78.55|18.2|6.63|51.4|199|1 / 0|2|0|0|0|clear|
|quiet-run 8|1|61.722|180|2.92|58.33|18.811|24.95|26.993|10.5|6.48|51.31|199|1 / 0|2|0|0|0|clear|
|quiet-run 9|1|62.062|180|2.9|58.01|19.015|25.486|29.578|11.9|6.77|51.2|199|1 / 0|2|0|0|0|clear|
|quiet-run 10|1|61.735|180|2.92|58.31|18.502|25.251|27.64|12.2|6.88|51.3|199|1 / 0|2|0|0|0|clear|
|quiet-run 11|1|62.228|180|2.89|57.85|19.232|25.464|26.786|8.2|7.21|51.31|199|1 / 0|2|0|0|0|clear|
|quiet-run 12|1|61.231|180|2.94|58.79|16.824|25.135|29.431|18.5|6.1|51.31|199|1 / 0|2|0|0|0|clear|
|quiet-run 13|1|61.19|180|2.94|58.83|15.592|25.471|34.639|25.6|5.39|51.26|199|1 / 0|2|0|0|0|clear|
|quiet-run 14|1|61.27|180|2.94|58.76|15.427|23.25|27.744|24.2|5.64|51.27|199|1 / 0|2|0|0|0|clear|
|quiet-run 15|1|36.274|107|2.95|57.89|15.218|24.282|29.622|21.5|5.56|51.59|199|1 / 0|2|0|0|1|HTTP 401|
|renewed-run 1|1|61.155|180|2.94|58.87|13.972|24.864|35.668|24.3|4.93|127.39|207|1 / 0|2|0|0|0|clear|
|renewed-run 2|1|60.588|180|2.97|59.42|15.728|23.604|27.143|43.4|6.14|53.04|203|1 / 0|2|0|0|0|clear|
|renewed-run 3|1|61.352|180|2.93|58.68|17.418|25.388|27.917|43.4|6.39|52.04|199|1 / 0|2|0|0|0|clear|
|renewed-run 4|1|62.091|180|2.9|57.98|20.204|25.581|31.377|12.3|7.93|51.36|199|1 / 0|2|0|0|0|clear|
|renewed-run 5|1|62.082|180|2.9|57.99|19.128|25.844|28.763|11.0|7.07|52.01|199|1 / 0|2|0|0|0|clear|
|renewed-run 6|1|61.846|180|2.91|58.21|17.514|29.561|75.57|12.2|6.97|51.95|199|1 / 0|2|0|0|0|clear|
|renewed-run 7|1|204.136|180|0.88|17.64|17.115|28.984|30.448|4.7|2.14|51.78|199|1 / 0|2|0|0|0|clear|
|renewed-run 8|1|62.316|180|2.89|57.77|19.733|31.889|36.253|14.2|7.32|51.82|199|1 / 0|2|0|0|0|clear|
|renewed-run 9|1|62.009|180|2.9|58.06|19.017|25.523|31.309|10.8|6.78|56.11|199|1 / 0|2|0|0|0|clear|
|renewed-run 10|1|61.558|180|2.92|58.48|17.82|25.337|28.431|18.7|6.14|55.89|199|1 / 0|2|0|0|0|clear|
|renewed-run 11|1|62.428|180|2.88|57.67|21.724|32.547|55.704|19.2|7.63|52.28|199|1 / 0|2|0|0|0|clear|
|renewed-run 12|1|62.393|180|2.88|57.7|21.746|29.712|35.86|9.9|7.39|52.39|199|1 / 0|2|0|0|0|clear|
|renewed-run 13|1|62.085|180|2.9|57.98|19.264|25.506|30.344|12.5|7.05|52.02|199|1 / 0|2|0|0|0|clear|
|renewed-run 14|1|62.187|180|2.89|57.89|19.113|25.555|26.631|8.7|7.36|51.93|199|1 / 0|2|0|0|0|clear|
|renewed-run 15|1|62.213|180|2.89|57.87|19.511|25.188|28.774|9.1|7.36|51.59|199|1 / 0|2|0|0|0|clear|
