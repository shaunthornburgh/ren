# Feature: Homepage hero and directory

**From build-plan:** feature 26a
**Build attempt:** 1
**Branch:** feature/homepage-hero-and-directory
**Status:** verified

## Goal

Make the top half of `/` match the Floko Events homepage exactly:
- Inter / Plus Jakarta Sans fonts
- the hero with its wording and photo collage
- instant search
- the full filter row: region, category, price, format, date, noise and room size, plus reset
- Floko's event card
- the directory section

It is fed by Ren's real upcoming events. The lower homepage sections are Feature 26b.

## Design reference

Visual source of truth: the local, gitignored `blueprint/reference/floko-events/` (live: https://floko-events.vercel.app). Port these into Vue with the same classes, spacing, sizes and text:

- `src/components/DirectoryClient.tsx`:
  - hero: the `<section className="floko-hero-wash">` through the end of its filter controls
  - directory: `<section aria-labelledby="directory-heading">`
- `src/components/EventCard.tsx`: the whole card.
- `src/lib/types.ts`: `REGIONS`, `CATEGORIES`, `NOISE_LEVELS`, `ROOM_SIZES`.
- `src/lib/digest-regions.ts`: `matchesRegionFilter` and `ONLINE_UK_WIDE_REGION`.
- `src/lib/format.ts`: `formatEventDateShort`, `formatEventTimeRange` and `formatFormatLabel`, with the `Europe/London` time zone. `src/lib/fees.ts`: `formatGBP` with `compactWhole`.
- `src/app/layout.tsx`: Inter as `--font-sans`, and Plus Jakarta Sans as `--font-display`.
- `public/images/community/*.jpg` (3 files) and `public/images/events/hero-networking.jpg`.

Feature 24 already maps the `floko-*` classes to Ren's `ren-*` classes with the same rules (`floko-hero-wash` becomes `ren-hero-wash`, and so on). Tailwind `shadow-floko` becomes `shadow-brand`.

## In scope

- **Fonts:**
  - Load Inter and Plus Jakarta Sans (weights 400–800, `display=swap`) through a Google Fonts `<link>` in `nuxt.config.ts` `app.head`, with a `preconnect`. No npm dependency.
  - Define `--font-sans` and `--font-display` in `main.css`.
  - Set Tailwind `fontFamily.sans` to `['var(--font-sans)', 'Inter', 'system-ui', 'sans-serif']`, which applies site-wide as Floko does.
- **Assets:** copy the 3 community photos and `hero-networking.jpg` into `frontend/public/images/community/` and `frontend/public/images/events/`, so they're served from `/images/...`.
- **Constants and helpers:**
  - `frontend/app/utils/directory.ts`, holding:
    - `REGIONS`, `CATEGORIES`, `NOISE_LEVELS`, `ROOM_SIZES`
    - `ONLINE_UK_WIDE_REGION` and `matchesRegionFilter`
    - `formatEventDateShort`, `formatEventTimeRange` and `formatFormatLabel`
    - `formatGBP(pence, { compactWhole })`
  - Values are copied verbatim. Nuxt auto-imports `utils/`.
- **Hero** (`pages/index.vue`), matching Floko:
  - 12-column grid: 7 columns of text and 5 columns of collage.
  - Pill badge: "Starting in Exeter & Devon · Built for UK Business Networking".
  - h1: "Find UK business networking <span class="ren-gradient-text">without the hunt</span>".
  - Subhead: "All your local business networking, finally in one place. From small roundtables to larger business events, find what suits you near you and book straight in."
  - Search box: placeholder "Search breakfast, women in business, property, AI...", `aria-label="Search networking events"`, and a clear button.
  - Collage: the 3 photos with Floko's alt texts and the overlay pill "Real local business networking across the UK".
- **Filter row**, exactly as Floko, with the same labels, order, `role="group"`/`aria-label` and `<select>` labels:
  - region pills: "All Regions" plus `REGIONS`
  - category pills: "All Categories" plus `CATEGORIES`
  - price segment: All Prices / Free / Paid
  - format segment: All Formats / In-Person / Online
  - date select: Any date / This week / Next 30 days
  - noise select and room-size select
  - "Reset filters", shown when any filter is active
  - Add `aria-pressed` to the pill and segment buttons, a Ren accessibility addition that doesn't change the look.
- **Filter behaviour on Ren events.** Ren events have no region, category, noise or room-size fields, so the client treats those as `null`:
  - Region: `matchesRegionFilter(null, region)`, which is false for any specific region.
  - Category, noise and size: anything other than "All" matches nothing.
  - Price:
    - Free means `min_price` is 0; Paid means `min_price` is greater than 0
    - a `null` `min_price` matches only All
  - Format: In-Person means `!is_online`; Online means `is_online`.
  - Date: Floko's rule, measured from `start_datetime`. "This week" means starting between 24 hours ago and 7 days from now; "Next 30 days" means the same window out to 30 days.
  - Search: title, description, and location or "online", case-insensitive.
- **Exact `EventCard.vue`**, ported from Floko's card with Ren fields:
  - **Cover:** `image_url`, falling back to `/images/events/hero-networking.jpg`. `aspect-[2/1]`, hover zoom, gradient overlay. Featured and Sample badges are left out because Ren has no such data.
  - **Badges:**
    - format badge (`formatFormatLabel`: "In-Person" or "Online")
    - the category badge is left out because Ren events have no category
  - **Title:** links to `/events/{id}`.
  - **Summary:** the event description, two lines.
  - **Metadata:**
    - Calendar row: `formatEventDateShort(start)` with the clock and `formatEventTimeRange(start, end)`
    - MapPin row: "Online" for online events, otherwise `location`, or "Location TBA"
    - the organiser and seats row is left out because Ren lacks the fields
    - the vibe strip is left out because Ren has no data for it
  - **Footer:**
    - price badge shown when `min_price` is present: "Free" (emerald) or `formatGBP(pence, { compactWhole: true })` (purple tint)
    - "Direct booking" label
    - gradient "Book Seat" button with a ticket icon, linking to `/events/{id}`
  - Calendar and profile pages pass events without `min_price`, so they show no price badge, as today.
- **Directory section:**
  - Heading: "All Upcoming UK Networking", or "Matching Events" when any filter is active.
  - Floko's count line, "Showing N event(s)" followed by:
    - " across the UK" when no region is selected
    - " online and UK-wide" when the region is "Online / UK-Wide"
    - " in {region} (plus Online / UK-Wide)" for any other region
  - Right-hand bordered pill: "Running a group? List your event", linking to `/dashboard/events/new`. This is Ren-true wording for Floko's "List free".
  - Grid: `sm:grid-cols-2 lg:grid-cols-3`.
  - Empty state:
    - "No events match those filters yet"
    - body: "Try widening your region or date filter, or list your own networking event in minutes."
    - buttons: "Show all events" (reset) and a gradient "List an event", linking to `/dashboard/events/new`
- **Data:** keep Feature 25's fetch, `/events?upcoming=true&limit=100` with `server: false`, and its loading and error-with-Retry states, restyled to fit. The count line is `aria-live="polite"`.
- **Replaced:** Feature 25's hero, filters, card and "How it works" section are replaced by the Floko structure. 26b owns the lower sections.

## Out of scope

- Feature 26b's lower sections: digest card, sponsor banner and examples, value strip, founder story.
- The featured events section. Ren has no `is_featured` data, so Floko's section would never render.
- Any backend or data-model change. Real category, region and room data come in Features 35–37.
- Header nav links for unbuilt pages, the footer, and other pages' styling (`/events` keeps its tabs but gets the new card).

## Build loop

- `workflow.stepReview: feature`: build every step, then present one final review packet.
- `workflow.checkpointCommits: disabled`: `/complete` makes the single feature commit.
- Independent review is `when-sensitive`. This change is frontend-only, with public read-only data and static assets, so the review is not expected to run.

## Build steps

- [x] 1. **Fonts, assets and helpers.** Load the fonts, set Tailwind `sans`, copy the 4 images, and add `utils/directory.ts`. Done when:
  - the frontend build passes
  - `/images/community/exeter-packed-room.jpg` returns 200
  - computed `font-family` on `body` starts with Inter
- [x] 2. **Exact `EventCard`.** Port the card as specified. Done when:
  - the build passes
  - `/` and `/events` cards show the format badge, short date with "UK" time range, location, price badge ("£12", "Free" or "£12.50"), "Direct booking" and "Book Seat"
  - calendar and profile cards render without a price badge
- [x] 3. **Hero and filter row.** Build the hero with its copy and collage, plus every filter control and reset, wired to the filtering rules. Done when:
  - the build passes
  - visually, the hero and filter row match the live Floko homepage at desktop and mobile widths
  - each region, category, noise and size choice shows the empty state
  - Free, Paid, In-Person and Online narrow Ren events correctly
  - "This week" and "Next 30 days" keep only events in those windows
  - Reset restores everything
- [x] 4. **Directory section.** Add the heading, count wording, list pill, grid, empty state and the restyled loading and error states. Done when:
  - the build passes
  - the heading and count text switch exactly as specified for no filter, a specific region, and "Online / UK-Wide"
  - the empty state's buttons reset the filters or open the create-event form

## Files / areas

- `frontend/nuxt.config.ts`: font links.
- `frontend/app/assets/css/main.css`: `--font-sans` and `--font-display`.
- `frontend/tailwind.config.js`: `fontFamily.sans`.
- `frontend/public/images/community/` (3 photos) and `frontend/public/images/events/hero-networking.jpg`: new assets.
- `frontend/app/utils/directory.ts`: new constants and helpers.
- `frontend/app/components/EventCard.vue`: exact card.
- `frontend/app/pages/index.vue`: hero, filters, directory.

## Data / contracts

- No API or schema changes. Uses `GET /api/v1/events?upcoming=true&limit=100` (`EventListRead`, with `min_price`).
- Prices: `pence = Math.round(parseFloat(min_price) * 100)`. Zero shows "Free"; otherwise `formatGBP(pence, { compactWhole: true })`.
- Times are shown in `Europe/London` with a " UK" suffix, as Floko does.

## Testing

- No test runner exists. Final check: `docker compose exec -T frontend npm run build`.
- Check by hand at http://localhost:3000/. The frontend uses the local API through `NUXT_PUBLIC_API_BASE`; if the container predates that setting, recreate it with `docker compose up -d frontend`.
- Compare side by side with https://floko-events.vercel.app at desktop width (about 1280px) and mobile width (about 390px).
- Report only browser evidence that was actually captured. Do not start a dev server.

## Notes for the AI

- Copy strings character for character from the reference, including "&", "·" and "–". Only the strings this spec lists as changed differ.
- Render user data with `{{ }}`. Image `alt` text for event covers is the event title.
- Keep the Ren wordmark header from Feature 24; the hero sits directly under it.
- Photos and copy are reused with the user's stated permission from the Floko author.
- Do not add npm dependencies. Use Boxicons for Floko's lucide icons with the nearest glyph:
  - `bx-search`, `bx-x`, `bx-calendar`, `bx-time-five`, `bx-map`
  - `bx-purchase-tag`, `bx-right-arrow-alt`, `bx-volume-full`

<!-- blueprint:completion {"schemaVersion":2,"specBytes":11388,"specSha256":"c7b89b7685a15249264923d86beaebc80b8e9a27460a2b0c8f6aeee6119c5c1e","branch":"refs/heads/feature/homepage-hero-and-directory","head":"1194042454454a8f35253342679f7089c5edf804","baseRef":"refs/heads/main","baseCommit":"1194042454454a8f35253342679f7089c5edf804","sourceTree":"942612c360367a226b4069aaee9d7f69c0026848","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this feature._
