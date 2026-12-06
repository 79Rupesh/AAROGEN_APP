# AAROGEN Browser Console & Network Warnings Report

## Status Summary
- `[✓] Fixed and verified` — Clean-browser (no extensions) console shows 0 errors and 0 warnings on public & auth entry routes.
- `[!] External Extension Cause` — `chrome-extension://efaidnbmnnnibpcajpcglclefindmkaj/.../AdobeClean-*.otf` and `data-darkreader-*` originate from Chrome browser extensions (Adobe Acrobat and Dark Reader), not AAROGEN.

## Font & Extension Investigation
1. **Typography in AAROGEN**:
   - `frontend/src/app/layout.tsx` loads `Inter` via `next/font/google` (`variable: "--font-inter"`).
   - `frontend/src/app/globals.css` uses `font-family: var(--font-inter), system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;`.
   - AAROGEN does **not** reference `AdobeClean` or any `chrome-extension://` URL anywhere in the codebase.
2. **Dark Reader Attributes**:
   - `data-darkreader-*` attributes are injected dynamically by the Dark Reader browser extension into the DOM prior to React hydration.
   - No `suppressHydrationWarning` blanket workarounds were added to AAROGEN.
3. **Clean-Browser Verification**:
   - Playwright Chromium (extensions disabled) on `http://127.0.0.1:3011` recorded `newConsoleErrors: []`, `newConsoleWarnings: []`, and `newFailedResponses: []` on `/`, `/login`, `/register`, and `/about` across desktop and mobile viewports.
