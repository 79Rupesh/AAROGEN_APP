# MedConnect India — Frontend Design System

## Color Tokens
- **Primary Navy:** `#123D50`
- **Secondary Teal:** `#087E8B`
- **Background:** `#F3F8FA`
- **Surface:** `#FFFFFF`
- **Primary Text:** `#172B36`
- **Secondary Text:** `#647782`
- **Soft Accent / Success Tint:** `#DDF4EA`
- **Semantic Status:** Accessible Emerald (`success`), Amber (`warning`), Rose (`error`), Info (`#E1EEF4` / `#123D50`).

## Typography & Radii
- **Font:** `Inter` via `next/font/google` (`--font-inter`) with `system-ui` fallback.
- **Radii:** `10px–14px` (`rounded-xl` / `rounded-2xl`) across cards, inputs, modals, and buttons.
- **Accessibility:** Visible `:focus-visible` ring (`2px solid #087E8B`), `prefers-reduced-motion` support, semantic landmarks, and non-color-only status pills (`StatusBadge`).

## Iconography (`src/lib/icons.tsx`)
- Centralized `AppIcon` wrapper over `lucide-react` with standardized sizes:
  - Sidebar / Nav: `18px`
  - Buttons: `16px`
  - Feature cards: `24px`
