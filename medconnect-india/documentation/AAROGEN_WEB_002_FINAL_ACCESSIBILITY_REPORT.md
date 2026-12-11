# AAROGEN — WEB-002-FINAL-VERIFY Accessibility & Responsiveness Report

## 1. Playwright Viewport & Keyboard Audit
Executed Playwright (`v1.65.1`, Chromium headless) against `vite preview` (`http://127.0.0.1:4173`) across 3 viewports and 13 routes (`/` `/login` `/register` + all 10 `/patient/*` routes = 39 route-viewport combinations):

| Viewport | Dimensions | Horizontal Overflow (`scrollWidth > innerWidth`) | Skip Link & `<main id="main-content">` | Mobile Menu Button (`aria-expanded`) | First `Tab` Focus on `/login` |
| --- | --- | --- | --- | --- | --- |
| Mobile | `375x812` | `0 / 13` (`scrollWidth === 375`) | Present on all 10 patient routes | Present (`aria-expanded="false"`) | `A:Skip to main content` |
| Tablet | `768x1024` | `0 / 13` (`scrollWidth === 768`) | Present on all 10 patient routes | Present (`aria-expanded="false"`) | `A:Skip to main content` |
| Desktop | `1280x800` | `0 / 13` (`scrollWidth === 1280`) | Present on all 10 patient routes | Present (`lg:hidden`) | `A:Skip to main content` |

## 2. Semantic & Control Verification
- `PortalShell.tsx` provides `<a href="#main-content" className="skip-link">Skip to main content</a>`, `<nav aria-label="... navigation">`, and mobile drawer toggle with `aria-label` and `aria-expanded`.
- `EncryptedReportViewerModal.tsx` and `SecureDocumentViewerModal.tsx` use `role="dialog"`, `aria-modal="true"`, explicit `aria-label`, and `role="status"` / `ErrorState` announcements.
- Form inputs on `PatientProfilePage.tsx`, `PatientBookingPage.tsx`, and auth forms use explicit `<label htmlFor=...>`.
