# Feature: Rebrand Ren to Floko

**From build-plan:** feature 27
**Build attempt:** 1
**Branch:** feature/rebrand-ren-to-floko
**Status:** verified

## Goal

Make the public product read as **Floko Events** everywhere a visitor or attendee sees it:
- header and footer logo
- browser tab titles and meta
- favicon
- the remaining "Ren" copy
- the email sender name

Routes, CSS class names (`ren-*`), container names and backend identifiers stay as they are. Everything must follow the plan's accurate-copy rule: visual parity never brings back claims that aren't true.

## Design reference

- Logos: `blueprint/reference/floko-events/public/brand/`
  - `floko-logo-nav-light.png`: dark ink, for light mode
  - `floko-logo-nav-dark.png`: white ink, for dark mode
  - `floko-events-app-icon.png`: favicon and apple-touch icon
  - `og.png` in `blueprint/reference/floko-events/public/`: the share image
- Floko header logo: `src/components/SiteHeader.tsx` (`h-8 sm:h-9 w-auto`, alt "Floko Events", link label "Floko Events home"). Footer logo: `src/components/SiteFooter.tsx` (`h-8 w-auto`).
- Floko metadata: `src/app/layout.tsx` (title default + template `%s | Floko Events`, description, Open Graph, Twitter).
- Live: https://floko-events.vercel.app

## In scope

**Logo** in `AppHeader.vue` and `AppFooter.vue`:
- Replace the gradient ticket tile and "ren" text with Floko's nav logo, light and dark variants.
- Show the light logo by default and the dark logo when `html.dark` is set, using Tailwind `dark:hidden` / `hidden dark:block`. This matches Floko's `.logo-light` / `.logo-dark` switch.
- Header logo: `h-8 sm:h-9 w-auto`. Footer logo: `h-8 w-auto`. Each `<img>` has `alt="Floko Events"`, `width="142" height="36"`, and the link `aria-label="Floko Events home"`.

**Favicon:** `/brand/floko-events-app-icon.png` as `icon` and `apple-touch-icon` in `nuxt.config.ts`. Ren has no favicon today.

**Titles and meta** in `nuxt.config.ts`:
- `title`: "Floko Events | UK Business Networking Directory & Ticketing". Floko's own title ends "& Fair Ticketing"; "Fair" is a fee claim, so it is dropped under the accurate-copy rule.
- `titleTemplate`: a page title becomes "{title} | Floko Events"; with no page title, the default above is used.
- `description`: "Find local UK business networking events across Exeter, Devon, the South West and online without the hunt. List free or sell tickets directly." This is Floko's wording minus "at 3.5% + 35p".
- Open Graph: `og:site_name` "Floko Events", `og:title` = the default title, `og:description` "Find local UK business networking events without the hunt. Starting in Exeter & Devon, built for the UK.", `og:type` website, `og:locale` en_GB, `og:image` `/og.png`.
- Twitter: `twitter:card` summary_large_image, `twitter:title` "Floko Events | UK Business Networking", `twitter:description` "Find UK business networking without the hunt. List free or sell tickets directly.". Floko's "ticket directly for less" is a fee comparison, so it's reworded.
- `ComingSoonPage.vue` sets just `title` and relies on the template; drop its own "· Ren" suffix.

**Copy changes** (every public "Ren" string the repo has today):

| Where | Now | New |
|---|---|---|
| `register.vue` | Join Ren to discover events and book tickets. | Join Floko Events to discover events and book tickets. |
| `SponsorExamples.vue` heading | See how your business stands out on Ren | See how your business stands out on Floko (Floko verbatim) |
| `index.vue` founder badge | Why Ren Exists | Why Floko Exists (verbatim) |
| `index.vue` founder story | …I built Ren so anyone… | …I built Floko Events so anyone… (verbatim) |
| `index.vue` founder byline | Founder of Ren (Exeter, Devon) | Founder of Floko Events (Exeter, Devon) (verbatim; true for Nicky Dunn) |
| `index.vue` founder link | Read more about Ren | Read more about Floko (verbatim) |
| `AppFooter.vue` | About Ren | About Floko (verbatim) |
| `AppFooter.vue` copyright | © {year} Ren · All times in UK time (Europe/London). | © {year} Floko Events · All times in UK time (Europe/London). No "Ltd" or company number (accurate-copy rule). |
| `about.vue` | About Ren / The story behind Ren… | About Floko / The story behind Floko… |
| `EventCard.vue` placeholder organiser | Ren organiser | Event organiser |

**Email sender name:** the default `EMAILS_FROM_NAME` in `backend/app/core/config.py` and `.env.example` changes "Ren" → "Floko Events". That also changes the reset subject to "Reset your Floko Events password". This is a display string, not an identifier. Production's env var, if set, needs the same change; note it in the handoff.

**Stale feature numbers** in code comments (a gap the overview flagged), updated to the current plan:
- "Feature 31" → 32
- "Feature 32" → 33
- "Features 28-32" → 29-33
- "Feature 28" → 29
- "Features 35-37" → 36-38

## Out of scope

- Renaming routes, `ren-*` CSS classes, Docker services (`ren-backend`, `ren-db`), backend `PROJECT_NAME`/API docs title, the API root message, the DB, or repo/package names.
- `EMAILS_FROM_EMAIL` (an address on a domain the user controls; env-specific).
- Restoring false claims (3.5% + 35p, "half the Eventbrite fee", "book without an account", free external listings, "Floko Events Ltd", company number), per the plan.
- Floko's `manifest.webmanifest`, "Floko Host" PWA name, and the Bing verification meta. These are Floko-site-specific and not mentioned in the plan.
- Code comments that use "Ren" for the codebase or data (e.g. "Ren events have no category data"). They describe the code, not public copy.
- The build-plan intro text (user-owned).

## Build loop

`workflow.stepReview: feature`, `checkpointCommits: disabled`: build all steps, run the final build once, and present one review packet. `/complete` makes the single commit.

## Build steps

- [x] 1. **Brand assets.** Copy `floko-logo-nav-light.png`, `floko-logo-nav-dark.png` and `floko-events-app-icon.png` to `frontend/public/brand/`, and `og.png` to `frontend/public/og.png`.
  - Done when each returns 200 from `http://localhost:3000`.
- [x] 2. **Logo in header and footer.** Swap the wordmark in `AppHeader.vue` and `AppFooter.vue` for the light/dark logo pair.
  - Done when, in the browser:
    - light mode shows the dark-ink logo
    - dark mode (`html.dark`) shows the white-ink logo
    - exactly one logo `<img>` is visible at a time in each place
    - the link's accessible name is "Floko Events home"
- [x] 3. **Titles, meta and favicon.** Update `nuxt.config.ts` (title, titleTemplate, description, OG/Twitter, icons) and `ComingSoonPage.vue`.
  - Done when:
    - `/` has the default title
    - `/groups` has "Networking Groups | Floko Events"
    - the `<head>` contains the description, `og:site_name`, `og:image` and the favicon links
    - no "3.5%" or "Fair Ticketing" appears in the `<head>`
- [x] 4. **Copy and email sender.** Apply the copy table, plus the `EMAILS_FROM_NAME` default in `config.py` and `.env.example`.
  - Done when:
    - `grep -rnw Ren frontend/app --include=*.vue` finds only code comments
    - the homepage shows "Why Floko Exists", "Founder of Floko Events (Exeter, Devon)", "See how your business stands out on Floko" and "© {year} Floko Events"
    - `docker exec ren-backend python -m compileall -q app scripts` passes
- [x] 5. **Comment renumbering and final check.** Update the stale feature numbers.
  - Done when:
    - `grep -rn "Feature" frontend/app` shows only current numbers
    - `docker compose exec -T frontend npm run build` passes
    - a light and dark screenshot of the header and footer is compared side by side with live Floko

## Files / areas

- `frontend/public/brand/` (new: 3 PNGs), `frontend/public/og.png` (new)
- `frontend/app/components/AppHeader.vue`, `AppFooter.vue`, `ComingSoonPage.vue`, `SponsorExamples.vue`, `EventCard.vue`, `HomeDigestCard.vue`, `DigestRegionSelector.vue`
- `frontend/app/pages/index.vue`, `register.vue`, `about.vue`
- `frontend/app/utils/directory.ts` (comment only)
- `frontend/nuxt.config.ts`
- `backend/app/core/config.py` (`EMAILS_FROM_NAME` default), `.env.example`

## Data / contracts

No API, schema or persisted-data changes. Only one backend value changes: the email `From` display name and reset subject, through the existing `EMAILS_FROM_NAME` setting.

## Testing

There is no test runner.
- Run `docker compose exec -T frontend npm run build` and `docker exec ren-backend python -m compileall -q app scripts`.
- In the browser (local API): check the logo in each theme, the `<head>` title and meta on `/` and `/groups`, the favicon link, and the copy strings.
- Compare screenshots side by side with floko-events.vercel.app.
- The email sender change is checked by reading the config only. No email is sent.

## Notes for the AI

- Theme: Ren toggles `html.dark` (Tailwind `darkMode: 'class'`), so use `dark:` variants for the logo swap rather than Floko's `data-theme`.
- Keep the header's `focus-visible:ring` on the logo link.
- Nuxt `titleTemplate` can be a function in `app.head`, so a missing title falls back to the default.
- The backend container reads `EMAILS_FROM_NAME` from env when set. The default only applies when it isn't, and `.env.example` documents it. Don't edit the real `.env`.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":9282,"specSha256":"322ac9fd696cd52de94a50dfbbbb9bd5d1622c76475bedcf92128aa9a311e2d3","branch":"refs/heads/feature/rebrand-ren-to-floko","head":"750d37daae2a0946d9e4633bd26c12b15be8642a","baseRef":"refs/heads/main","baseCommit":"750d37daae2a0946d9e4633bd26c12b15be8642a","sourceTree":"3abb16303ed4a8f6bf87280a64b921bbfaa1ea60","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this feature._
