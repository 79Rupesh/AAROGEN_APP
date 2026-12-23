# RELEASE-001 · Web applications

Two web applications remain in service in the synthetic harness. Both identify as 0.1.0. Output lives under `D:\AarogenDev\hp-local\release-001`. Packages and source are separate.

| Application | Built tree | Distributable | Coverage |
|---|---|---|---|
| Next.js | src/frontend/.next/standalone | packages/AAROGEN-Next-0.1.0-TEST-ONLY.zip, 22,069,857 bytes, 2,877 entries | Windows x64 Node runtime plus static files and public assets. 127 generated pages reported by build. |
| React/Vite | vite | packages/AAROGEN-Vite-0.1.0-TEST-ONLY.zip, 836,172 bytes, 4 entries | Static SPA. Provide history fallback and the authenticated API reverse proxy. |

## Ownership and routing

The local template in infrastructure/docker/nginx/nginx.staging.conf sends port 18443 to Vite and port 18444 to Next. Vite owns its home, login, registration and patient, doctor, lab and admin workspaces. Check frontend-vite/src/App.tsx for the precise route guards. Next owns the routes in frontend/src/app on its separate origin, including the home and privacy pages. Some paths overlap. A single public hostname and canonical routing plan require explicit review. No production host was allocated.

API requests use the same origin through Nginx to FastAPI. The protected metrics location, blocked internal paths, host checks, authentication rate limit and restricted Nest health endpoint remain. Built Next rewrites use http://backend:8000 internally, with arbitrary origins rejected. Development-only loopback proxy settings stay outside the public bundles.

## Rebuild and acceptance

Use fresh source mirrors excluding environment files and caches. Use Node 24.19.0. Install the synchronized lockfiles with `npm.cmd ci --ignore-scripts --no-audit --no-fund --prefer-offline` in each folder. The working checkout's existing node_modules and Next caches were preserved. For the new tool versions use a fresh installation. See [test report](AAROGEN_RELEASE_001_TEST_REPORT.md) for exact commands.

Type checks, separate lint commands, five frontend crypto checks, 69 Vite tests and both production builds exited 0. scripts/release001_web.py packaged only runtime files, checked selected sensitive markers, rejected public source maps and checked ZIP CRC. scripts/release001_links.py parsed 125 Next HTML files and one Vite shell. All 178 Next and two Vite distinct root-relative references matched packaged files or declared routes, including the underlying Next optimized images. These counts exclude links assembled dynamically in JavaScript.

The integrated Chromium smoke in frontend/e2e/release001-smoke.mjs ran against the built directories over disposable TLS through Nginx. Home, privacy, missing page, CSP headers, asset responses, unauthenticated patient redirect, patient sign-in, reload, forbidden admin API, logout and stale session rejection passed. The browser context was restricted to the two loopback origins and allowed their temporary certificates. Python independently validated the test root. This does not establish public certificate trust.

Vite warned about its 595.70 kB minified main chunk (173.66 kB gzip). Investigate route-level splitting and measure lower-end clients. Next still needs inline scripts under the present CSP. Investigate a nonce policy with functional retesting. Firefox and WebKit Playwright binaries were unavailable. Remaining work includes full interactive route coverage, accessibility, browser matrix, load tests and independent review of the final host and CSP.
