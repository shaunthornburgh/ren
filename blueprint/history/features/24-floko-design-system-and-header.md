# Feature: Floko design system and header

**From build-plan:** feature 24
**Build attempt:** 1
**Branch:** feature/floko-design-system-and-header
**Status:** verified

## Goal

Give Ren the Floko-inspired visual foundation:
- purple/magenta brand tokens as CSS variables for light and dark surfaces
- reusable card, input and gradient styles
- a sticky header with clear nav, a theme toggle that persists both light and dark, and a primary "List an event" call to action

Later features build their page redesigns on these tokens: 25 (Directory homepage) and 26 (Event detail refresh).

## Design reference

- The local, gitignored partner codebase `blueprint/reference/floko-events/`:
  - `src/app/globals.css`: token values (light `:root` and dark `[data-theme="dark"]`) and the `.floko-*` utility classes.
  - `tailwind.config.ts`: brand colour and shadow extensions.
  - `src/components/SiteHeader.tsx`:
    - a sticky, blurred, bordered header
    - pill nav links with a tinted active state
    - a round bordered theme button and a gradient CTA pill
    - a mobile menu toggled by a button with `aria-expanded`
- Use it for inspiration only. Port the look into Nuxt/Vue/Tailwind. Do not copy Floko's logo images, brand name, nav destinations or React code.

## In scope

- **Tokens** in `frontend/app/assets/css/main.css`:
  - The variables: `--bg-page`, `--bg-hero-top/bottom`, `--bg-surface`, `--bg-subtle`, `--bg-tint`, `--bg-tint-strong`, `--border`, `--border-strong`, `--ink`, `--ink-secondary`, `--ink-muted`, `--purple`, `--purple-dark`, `--magenta`, `--gradient-brand`, `--gradient-cta`, `--shadow-sm/md/lg`.
  - The reference's light values go on `:root` and its dark values on `html.dark`. Ren keeps its existing `dark` class strategy, so there is no `data-theme` attribute.
- **Component classes** in the same file, under `@layer components`, prefixed `ren-`:
  - `ren-card`, `ren-card-elevated`, `ren-subtle`, `ren-tint`
  - `ren-input`, with the purple focus ring
  - `ren-gradient-bg`, `ren-gradient-text`, `ren-hero-wash`
- **Tailwind extension** in `frontend/tailwind.config.js`:
  - `colors.brand`: `purple #8b2cf5`, `purple-dark #741de0` and `magenta #d93879`, plus `surface`/`subtle`/`border`/`ink`/`muted` mapped to the variables.
  - `boxShadow`: `brand` and `brand-lg`.
- **Page shell:**
  - The default layout root uses `var(--bg-page)` and `var(--ink)`, replacing its `dark:bg-gray-900`/`text-gray-900` classes.
  - The `html.dark` pre-paint background in `main.css` matches the dark `--bg-page`.
  - Existing pages keep their current Tailwind classes. Later features restyle them.
- **Header** (`AppHeader.vue`), restyled to match the reference:
  - **Bar:** `sticky top-0 z-40`, a bottom border in `var(--border)`, translucent `var(--bg-surface)` with backdrop blur, an `h-16` row, centred at `max-w-6xl`.
  - **Wordmark:** the existing ticket icon in a gradient tile (`ren-gradient-bg`) plus "ren". It links to `/` with `aria-label="Ren home"`.
  - **Nav links:** keep Ren's current links and visibility rules:
    - Home `/`, Events `/events`, My Tickets `/my-tickets`
    - Dashboard `/dashboard`, signed in only
    - Admin `/admin`, role `admin` only
  - **Nav styling:**
    - Links are pills inside `<nav aria-label="Main navigation">`.
    - The active link uses a `var(--bg-tint)` background, with `brand-purple-dark` text in light mode and `purple-300` in dark mode, and gets `aria-current="page"`.
    - Home is active only on exactly `/`; the other links are active on a prefix match.
  - **Primary CTA** "List an event":
    - A gradient pill with `bx-plus-circle`, linking to `/dashboard/events/new`.
    - Shown from `sm` up, for everyone.
    - Signed-out users can click it; the existing `auth` middleware then sends them to `/login?redirect=/dashboard/events/new`.
  - **Right side:** keeps `ThemeToggle`. Signed-in users see `NotificationBell` and `AccountMenu`; signed-out users see "Sign in", restyled as a bordered pill.
  - **Mobile (below `lg`):**
    - A round bordered menu button toggles the panel. It has `aria-expanded`, `aria-controls` and an "Open menu"/"Close menu" label.
    - The panel lists the nav links, then Settings and Sign out (signed in) or Sign in (signed out), then a full-width "List an event" gradient button.
    - The panel closes on route change and on Escape.
- **Skip link:** a visually hidden "Skip to content" link, first in the layout. It appears on focus and targets `<main id="main-content" tabindex="-1">`.
- **Theme toggle** (`ThemeToggle.vue`):
  - A round bordered button in the header style.
  - Its `aria-label` names the action: "Switch to dark mode" or "Switch to light mode".
  - It writes `localStorage.theme` as `'dark'` or `'light'`. Today, choosing light removes the key, so a computer set to dark mode flips the site back to dark on reload.
  - The pre-paint script in `nuxt.config.ts` already uses a stored value and falls back to `prefers-color-scheme` only when none is stored. Keep it unchanged.
  - Ignore localStorage failures.

## Out of scope

- Homepage hero, richer EventCard and filter bar (Feature 25).
- Event detail and booking card redesign (Feature 26).
- Restyling the dashboard, admin, account or other existing pages, or replacing `purple-600` and `gray-*` classes across the app.
- Floko's other nav destinations (Groups, Venues, Digest, Blog, Advertise) and the features behind them (36–40).
- Web fonts (Inter, Plus Jakarta Sans), logo image assets, a footer redesign, and hiding the header on the check-in page.
- Any backend change.

## Build loop

- `workflow.stepReview: feature`: build every step, then present one final review packet.
- `workflow.checkpointCommits: disabled`: no per-step commits. `/complete` makes the single feature commit.
- Independent review is `when-sensitive`. This change is UI-only, with no auth, payment or data boundary, so the review is not expected to run.

## Build steps

- [x] 1. **Tokens and component classes.** Add:
  - the light and dark variables
  - the `ren-*` classes
  - the Tailwind `brand` colours and shadows
  - the layout shell colours, including the aligned `html.dark` pre-paint background

  Done when:
  - the frontend build passes
  - in the running app, `getComputedStyle` on the layout root shows the light `--bg-page` (`#ffffff`) in light mode and the dark value (`#0c0a14`) in dark mode
- [x] 2. **Theme toggle.** Restyle `ThemeToggle.vue`, store `'light'` explicitly, and give it the action-describing `aria-label`. Done when:
  - the build passes
  - with the OS set to dark, choosing light and reloading stays light
  - choosing dark and reloading stays dark
  - the label changes with the state
- [x] 3. **Sticky header and nav.** Restyle `AppHeader.vue` as specified: the sticky translucent bar, gradient wordmark tile, pill nav with active state and `aria-current`, the "List an event" CTA and the restyled Sign in. Done when:
  - the build passes
  - the header stays visible while scrolling `/events`
  - the active link matches the route
  - the notification and account dropdowns still open above page content
  - the CTA takes a signed-out user to `/login?redirect=/dashboard/events/new` and a signed-in user to the create-event form
- [x] 4. **Mobile menu and skip link.** Build the button-toggled panel with `aria-expanded`/`aria-controls`, closing on route change and Escape, with the full-width CTA. Add the skip link and `id="main-content"` on `<main>`. Done when:
  - the build passes
  - at a narrow width the menu opens and closes from the button, from Escape, and by following a link
  - `aria-expanded` stays in sync with the panel's state
  - the first Tab after page load focuses "Skip to content", and activating it moves focus to the main content

## Files / areas

- `frontend/app/assets/css/main.css`: tokens, `ren-*` classes, the `html.dark` pre-paint colour.
- `frontend/tailwind.config.js`: `brand` colours and shadows.
- `frontend/app/layouts/default.vue`: shell colours, skip link, `main` id.
- `frontend/app/components/AppHeader.vue`: header, nav, CTA, mobile menu.
- `frontend/app/components/ThemeToggle.vue`: style, persistence, label.
- Unchanged, but check:
  - the dropdown z-index in `NotificationBell.vue` and `AccountMenu.vue` under the sticky header
  - the pre-paint script in `nuxt.config.ts`
  - `middleware/auth.ts`, which handles the CTA redirect

## Data / contracts

- No API, schema or stored server data changes.
- Browser storage: `localStorage.theme` is `'dark'` or `'light'`. When it is absent, the site follows the OS preference (the existing pre-paint behaviour, unchanged). Browsers that stored nothing for light keep working.
- Features 25–26 depend on the token names and `ren-*` class names, so keep them stable.

## Testing

- No test runner, linter or browser test setup exists. The final check is `docker compose exec -T frontend npm run build`.
- Check each step's runtime behaviour by hand in the running app at http://localhost:3000: scrolling, theme persistence, the menu, the skip link and the CTA redirect.
- Report browser evidence only when it was actually captured.
- Do not start a dev server; the Compose stack is already running.

## Notes for the AI

- Keep the `dark` class strategy. Tailwind `darkMode: 'class'` and the `dark:` utilities across the app depend on it.
- For icons, use the existing Boxicons stylesheet (`bx-plus-circle`, `bx-menu`, `bx-x`, `bx-moon`, `bx-sun`) or the inline SVGs already in the files. Add no icon dependency.
- Do not use Floko's name, logo or copy (such as "List Free") in Ren.
- Keep the header's existing auth logic (`useAuth`; `logout` then go home) and the nav visibility rules.
- Escape handling: add a `keydown` listener on mount, remove it on unmount, and act only while the menu is open.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":9801,"specSha256":"80a98da6d581ddeae65e7f65b045e469883fb84fbe71f9e5e29d31bbf7a087dd","branch":"refs/heads/feature/floko-design-system-and-header","head":"3285c1ffa8b6df34a7a70faae6aad58478ff45fe","baseRef":"refs/heads/main","baseCommit":"3285c1ffa8b6df34a7a70faae6aad58478ff45fe","sourceTree":"fbc9289c462c20abf993668b1af4ab8022e691fc","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this feature._
