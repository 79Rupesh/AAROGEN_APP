# AAROGEN — WEB-001 Design System

## 1. Color Palette (Approved Tokens)
- Primary Blue: `#0756B8` (`--aarogen-blue`, hover `#054799`)
- Accent Cyan: `#12B8DC` (`--aarogen-cyan`)
- Accent Green: `#45B936` (`--aarogen-green`)
- Deep Navy: `#102B4E` (`--aarogen-deep-navy`)
- App Background: `#F5F9FC` (`--aarogen-bg`)
- Card Surface: `#FFFFFF` (`--aarogen-surface`)
- Muted Surface: `#EEF5F9` (`--aarogen-surface-muted`)
- Primary Ink: `#172B36` (`--aarogen-ink`)
- Muted Ink: `#647782` (`--aarogen-muted`)
- Subtle Border: `#D9E4E9` (`--aarogen-border`)

## 2. Branding & Accessibility
- Logo asset: `frontend-vite/public/branding/aarogen-logo.png` (copied directly from `frontend/public/branding/aarogen-logo.png`).
- Keyboard & Screen Reader Support: `.skip-link` to `#main-content`, `:focus-visible` 2px `#0756B8` outline, `role="alert"` on error banners, `role="status"` on loading states, and `aria-expanded` / `role="dialog"` on mobile navigation drawer.
- Semantic Verification Badges (`VerificationStatusBadge`): Explicitly distinguishes `VERIFIED`, `UNVERIFIED`, `PENDING`, `REJECTED`, and `AMENDED` medical records.
