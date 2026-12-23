# PERFORMANCE-002 | Web and loopback network

**TEST ONLY · four isolated local Chromium contexts per case · repeat navigation permits reuse.** backend/tests/performance002_edge.py and frontend/e2e/performance002.mjs use the isolated HTTPS environment. Keep route splitting and the existing Content Security Policy. The Vite PHR login loaded no portal script, the authorized dashboard loaded one and platform overview returned 403. After logout the session returned 401. The separate integration run emitted 138 QAF_ROUTE records and exercised route fallback, recovery and protected navigation.

|Screen|LCP median ms|Visible median ms|JS transfer bytes|JS decoded bytes|
|---|---:|---:|---:|---:|
|Vite login fresh|188|198.570|115378|356826|
|Vite login repeat|100|104.629|115378|356826|
|Vite dashboard repeat|534|416.785|150370|462860|
|Next login fresh|1062|1617.944|159005|505532|
|Next login repeat|1432|2175.383|159005|505532|

The click-to-dashboard median was 919.996 ms and maximum 946.483. The measured layout shift sums were zero. Visibility, LCP and the scripted interaction use different clocks and boundaries. The click sample does not establish INP. Neither login saw zero-transfer scripts on repeat. Lower Vite LCP is an observation under variable load. Next repeat was slower. A cache benefit and an internet performance improvement remain unproven. The earlier 600,756 to 356,825 byte Vite change measured a different build comparison.

## Network control

Twelve sequential reads per path on a logged-in client, local CA, 150 ms gaps. HTTPS p95 in ms was 131.572 for /api/v1/auth/me, 152.154 for /api/v1/patients/card, 66.372 for /api/v1/patients/me/reports and 34.270 for /nest-health. This includes Nginx, client and service scheduling. Do not subtract ASGI percentiles to claim transport cost. The browser harness changed, so existing application bundles were preserved. Test real staging cache headers, realistic bandwidth, independent consent changes and additional role dashboards before public claims.
