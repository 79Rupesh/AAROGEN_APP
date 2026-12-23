# PERFORMANCE-001 | Next.js and React/Vite

**P02 · smaller public payload verified, timing improvement unproven.** frontend-vite/src/App.tsx originally imported four authenticated portals at startup. Each now has a lazy import inside its original ProtectedRoute with an accessible loading status. The existing error boundary provides a page reload. No role, MFA, cookie, CSRF or authorizing API changed. The lab, patient, doctor and admin modules remain protected in the UI. Authorization must always be enforced server-side.

Seven fresh Chromium contexts per build opened /login and navigated to /register over an ephemeral local TLS origin. backend/tests/performance_edge.py checks the server chain separately. frontend/e2e/performance001.mjs blocks outside origins and service workers, checks CSP, assets, a visible form and errors. It measures FCP, LCP, a windowed shift score excluding recent input and a click-to-form interval. Event Timing exposes only qualifying interactions. The proxy is the longest qualifying event in each sampled interaction and excludes unsampled events. It is not field INP. Resource counts cover the document's resource entries at the measurement point. Cold browser contexts still use a warm OS and server.

- Initial Vite decoded JS fell from 600,756 to 356,825 bytes, a 40.6% reduction. Browser transfer fell from 175,517 to 115,384 bytes, a 34.3% reduction. The original build emitted a large chunk warning. The overall JS across all roles rose from 600,756 to 604,071 bytes due to splitting. The standard ZIP grew from 837,785 to 846,690 bytes (+1.06%). The PHR ZIP grew from 837,781 to 846,705 and the lab ZIP from 850,882 to 860,042. Preserving the small public payload trades extra chunk requests on first portal entry for fewer bytes before sign-in.
- Vite median LCP was 200 then 204 ms. Median transition was 62.525 then 72.085 ms. The login and registration forms do not import a portal during this transition. The unchanged Next control varied from 256 to 288 ms median LCP. No general speedup is claimed. Both sites stayed inside the local LCP and shift objectives. Device, field INP, fresh authenticated dashboard, hydration completion and throttled mobile evidence are still required.
- The unchanged standalone Next build fetched 23 scripts, 612,725 decoded bytes, with 33 total resources. Review shared client boundaries, fonts, middleware redirects, preload use and hydration on authenticated routes before any refactor. No evidence justified new static caching of private pages, new memoization, list virtualization or a Next rebuild.

The initial UI suite raced dynamic module compilation. Vite functional tests retain all assertions and wait for asynchronous DOM content using a 5 s jsdom allowance. This is independent of browser and API performance budgets. The earlier browser case also interrupted connectivity immediately on redirect, before the requested module loaded. frontend/e2e/qa-final001.mjs now waits for the actual menu before simulating the API outage. frontend/e2e/performance001-recovery.mjs separately interrupts the protected chunk, checks for the error boundary, retries by reload and checks that other workspaces stay unloaded, admin remains forbidden and logout invalidates access. See the execution ledger for the actual results.

Three Vite 0.1.0 production-mode bundles were generated under performance-001 on D. The mode names are standard, qa-final001 and lab002, respectively. All are unsigned TEST ONLY. Browser timing uses standard. The integrated protected browser run targets PHR with the existing Next standalone. No new Next, Android, Windows or gateway release was needed.

## Edge comparison

On the final sequential run all 88 Vite tests passed. All 77 runnable integration tests passed with Redis skipped. The dedicated module interruption, recovery and offline API checks passed through the packaged PHR variant on localhost.

|Target|Measure|n before / after|Median before|Median after|p95 before|p95 after|
|---|---|---|---:|---:|---:|---:|
|vite|resources|7 / 7|3|3|3|3|
|vite|scripts|7 / 7|1|1|1|1|
|vite|jsTransferBytes|7 / 7|175517|115384|175517|115384|
|vite|jsDecodedBytes|7 / 7|600756|356825|600756|356825|
|vite|ttfbMs|7 / 7|50.1|55.3|74.3|104.7|
|vite|fcpMs|7 / 7|200|204|280|360|
|vite|loadMs|7 / 7|142.9|141|229.5|243.5|
|vite|lcpMs|7 / 7|200|204|280|360|
|vite|maxShiftWindow|7 / 7|0|0|0|0|
|vite|registerMs|7 / 7|62.525|72.085|82.941|83.664|
|vite|eventProxyMs|6 / 4|16.0|16.0|16|24|
|next|resources|7 / 7|33|33|33|33|
|next|scripts|7 / 7|23|23|23|23|
|next|jsTransferBytes|7 / 7|197341|197341|197341|197341|
|next|jsDecodedBytes|7 / 7|612725|612725|612725|612725|
|next|ttfbMs|7 / 7|61.3|49.4|128|80.5|
|next|fcpMs|7 / 7|248|288|728|432|
|next|loadMs|7 / 7|332.9|368.2|779.1|540.2|
|next|lcpMs|7 / 7|256|288|740|440|
|next|maxShiftWindow|7 / 7|0|0|0|0|
|next|registerMs|7 / 7|74.47|66.972|97.749|152.896|
|next|eventProxyMs|7 / 7|24|24|32|40|
|/api/v1/ready|requestMs|20 / 20|8.921|5.728|21.215|14.43|
|/nest-health|requestMs|20 / 20|11.951|9.578|23.248|21.195|
