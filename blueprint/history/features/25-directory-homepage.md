# Feature: Directory homepage

**From build-plan:** feature 25
**Build attempt:** 1
**Branch:** feature/directory-homepage
**Status:** verified

## Goal

Turn `/` into a Floko-style event directory. It has:
- a lavender hero with an instant search box
- a filter bar (format and price)
- every upcoming event in a richer `EventCard`

The search and filters update the list live. `/events` remains the full list, including past events, and gets the richer cards too.

## Design reference

- In the local, gitignored `blueprint/reference/floko-events/`:
  - `src/components/DirectoryClient.tsx`:
    - hero: `floko-hero-wash`, headline with a gradient span, subheading, rounded search box with a clear button
    - filter controls: segmented pills for price and format, and a "Reset filters" link
    - directory section: heading, "Showing N events" count, empty state with reset, 3-column grid
  - `src/components/EventCard.tsx`:
    - `floko-card` article, 2:1 cover image that zooms on hover
    - badges, bold title, two-line summary
    - date/time and location rows with icons
    - footer: price badge and a gradient CTA
- Port the look using the `ren-*` classes and tokens from Feature 24. Leave out Floko-only content:
  - region and category pills (Features 30 and 27)
  - noise and room-size selects (Feature 28)
  - the photo collage and its images, featured events, sponsors, newsletter
  - Floko's copy and its UK networking positioning

## In scope

- **Backend: upcoming filter.** `GET /api/v1/events` accepts an optional `upcoming: bool = false`.
  - When true, it returns only published events whose `end_datetime` is after the current server time (UTC), ordered by `start_datetime`, then `id`.
  - When false, behaviour is unchanged: all published events, ordered by `start_datetime`.
  - `skip` and `limit` (1–100) work as before.
- **Backend: lowest price.** `GET /api/v1/events` responds with a new `EventListRead` schema: `EventRead` plus `min_price: Decimal | None`.
  - `min_price` is the lowest `ticket_types.price` for the event, or `null` when it has no ticket types.
  - It is computed with one grouped query for the page of events, not per event.
  - Other endpoints that return `EventRead` (event detail, calendar, profile, admin) are unchanged.
- **Frontend types:** `EventListRead extends EventRead` with `min_price: string | null`, since the API serialises Decimal as a string.
- **Richer `EventCard.vue`**, taking `event: EventRead & { min_price?: string | null }` so the calendar and profile pages keep working without a price:
  - `<article>` with `ren-card`, rounded-2xl, a slight lift and `shadow-brand` on hover, and a full-height column.
  - Cover: `aspect-[2/1]`, `loading="lazy"`, a gentle hover zoom, and the existing placeholder image when `image_url` is null. `alt` is the event title.
  - Format badge: "Online" when `is_online`, otherwise "In person".
  - Title (h3, bold, turns purple on hover) and up to two lines of `description`, both rendered as text interpolation (never `v-html`).
  - Metadata rows:
    - date (`formatDate`) with a time range (`formatTime` start–end) and `bx-calendar`
    - location with `bx-map`: "Online" for online events, otherwise `location`, or "Location TBA"
  - Footer:
    - price badge, only when `min_price` is a string: "Free" (green) when it parses to 0, otherwise "From £X" using `formatPrice`
    - "Get tickets" gradient pill linking to `/events/{id}`
  - The title, image and CTA all link to the event, each with an accessible name. Remove the current invisible whole-card overlay link.
- **Homepage `/`** (`pages/index.vue`), rewritten:
  - **Hero** (`ren-hero-wash`, `max-w-6xl`):
    - an h1 with a `ren-gradient-text` span: "Discover events and book tickets *you'll love*"
    - the existing subheading
    - a search input (`type="search"`, `aria-label="Search events"`, `ren-input`-style rounded box with a search icon) and a clear button (`aria-label="Clear search"`) shown only when there is text
  - **Filter bar** below the search, as two segmented pill groups, each a `role="group"` with an `aria-label`, and the selected button marked `aria-pressed="true"`:
    - Price: All prices / Free / Paid
    - Format: All formats / In person / Online
  - A "Reset filters" button appears when any search text or filter is active, and clears them all.
  - **Data:** `useAsyncData` with `server: false` (the existing pattern) calling `/events?upcoming=true&limit=100`. All filtering happens on the client.
  - **Directory section:**
    - h2 "Upcoming events" with a live count, "Showing N event(s)", in an `aria-live="polite"` region
    - a grid of cards (`sm:grid-cols-2 lg:grid-cols-3`)
  - **Filter rules:**
    - Search matches the title, the description, or the location; online events match on the word "online" rather than their URL. Case-insensitive, trimmed.
    - Free means `min_price` is 0.
    - Paid means `min_price` is greater than 0.
    - Events with `min_price` null match only All prices.
    - In person means `!is_online`; Online means `is_online`.
  - **States:**
    - Loading: "Loading events…" placeholder.
    - Unexpected error: a `role="alert"` message, "We couldn't load events. Please try again.", with a Retry button that calls `refresh()`.
    - No upcoming events at all: "No upcoming events yet. Check back soon!"
    - Filters match nothing: "No events match those filters" plus a Reset filters button.
  - **"How it works":** keep the section, restyled with `ren-subtle` cards and tokens. Replace its `v-html` icons with Boxicons (`bx-calendar`, `bx-purchase-tag`, `bx-shield-quarter`, `bx-check-circle`).
- **`/events` page:** keep its search, tabs and behaviour. It uses the new cards and types its data as `EventListRead[]`, so prices appear there too. Its "View all"-style links are unchanged.

## Out of scope

- Region, category, room vibe and date filters, and any new event fields (Features 27, 28, 30).
- Featured events, sponsors, newsletter or digest, the photo collage, organiser name, seats left or sold out on cards.
- Server-side search, pagination or infinite scroll past 100 upcoming events.
- Restyling `/events`, the calendar or profile pages beyond the shared card; the event detail page (Feature 26).
- Syncing filters to the URL. Search from other pages (`/events?q=`) is unchanged.

## Build loop

- `workflow.stepReview: feature`: build every step, then present one final review packet.
- `workflow.checkpointCommits: disabled`: `/complete` makes the single feature commit.
- Independent review is `when-sensitive`. This change is public read-only data with no auth, payment, money-movement or schema change, so the review is not expected to run.

## Build steps

- [x] 1. **API: `upcoming` filter and `min_price`.**
  - Add `upcoming` to `list_events` and `crud.event.get_multi`. Pass `now` from the endpoint, using `datetime.now(timezone.utc)`, so a harness can control it.
  - Add a crud helper `min_prices(db, event_ids) -> dict[int, Decimal]`, built from one `GROUP BY event_id` query.
  - Add the `EventListRead` schema; the list endpoint builds its responses from it.

  Done when:
  - `docker exec ren-backend python -m compileall -q app` passes
  - a scratch harness against the dev DB shows, for one ended and one upcoming published event, and for events with no ticket types, a free type, and two paid types:
    - `upcoming=true` excludes the ended event and includes an in-progress one
    - the default list still includes the ended event
    - `min_price` is null, 0.00 and the lower price respectively
    - drafts never appear
  - harness data is removed afterwards
- [x] 2. **Types and richer `EventCard`.** Add `EventListRead` to `types/api.ts` and rebuild `EventCard.vue` as specified. Done when:
  - the frontend build passes
  - the calendar and profile pages still render their cards with no price badge
  - `/events` shows "Free" / "From £X" badges
- [x] 3. **Homepage hero, filters and directory.** Rewrite `pages/index.vue` with the hero, search and clear, the price and format groups, reset, the count, the grid, all states, and the restyled "How it works". Switch `/events` to `EventListRead`. Done when:
  - the build passes
  - on `/` only not-yet-ended events show, soonest first
  - typing filters live
  - the clear button and Reset restore the full list
  - Free, Paid, In person and Online each narrow the list according to the rules
  - the count matches the cards shown
  - the filters-match-nothing state appears for a nonsense query
  - with the backend unreachable (or a forced failed fetch), the alert and Retry appear

## Files / areas

- `backend/app/api/v1/events.py`: `list_events` (`upcoming`, `EventListRead`).
- `backend/app/crud/event.py`: the `get_multi` `upcoming`/`now` arguments, and `min_prices`.
- `backend/app/schemas/event.py`: `EventListRead`.
- `frontend/app/types/api.ts`: `EventListRead`.
- `frontend/app/components/EventCard.vue`: the richer card.
- `frontend/app/pages/index.vue`: the directory homepage.
- `frontend/app/pages/events/index.vue`: type change only.
- Unchanged, but check that cards still render: `pages/calendar/[slug].vue`, `pages/users/[id].vue`.

## Data / contracts

- No database or schema-script changes.
- `GET /api/v1/events?upcoming=<bool>&skip=<int>&limit=<1..100>`:
  - public and unauthenticated
  - returns `EventListRead[]`: every `EventRead` field plus `min_price` (a decimal string such as `"12.50"`, or `null`)
  - an invalid `upcoming` value is a 422, the FastAPI default
- "Upcoming" means `status = published` and `end_datetime > now (UTC)`.
- Price display:
  - `min_price` of `"0.00"` shows "Free"
  - a value above 0 shows "From " plus `formatPrice` (GBP)
  - `null` or a missing value shows no badge

## Testing

- No test runner or browser test setup exists. Final checks:
  - `docker compose exec -T frontend npm run build`
  - `docker exec ren-backend python -m compileall -q app scripts`
- Step 1 uses a scratch Python harness in the session scratchpad. It must clean up its rows and is not committed.
- Steps 2–3 are checked by hand in the running app at http://localhost:3000. The dev DB's seed events and ticket types cover the free, paid and online cases. Report browser evidence only when it was actually captured. Do not start a dev server.

## Notes for the AI

- Event description, title and location come from users. Render them only with `{{ }}`.
- Keep `server: false` on the data fetch. The app's other public pages load client-side, and auth tokens live in localStorage.
- Compare prices numerically (`parseFloat`), never as strings.
- Use the Feature 24 tokens (`var(--ink-secondary)`, `ren-card`, `ren-gradient-bg`, `ren-hero-wash`, `ren-input`, `brand-*`) rather than new `gray-*`/`purple-600` classes.
- Do not add a dependency, a URL-state library, or server-side search.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":10861,"specSha256":"3a9c57f526c9006b240945d870c145cba586241dcb4137602cac62645e91c917","branch":"refs/heads/feature/directory-homepage","head":"1dc65f5ace185e08abf0a31445e0d56c53cbc817","baseRef":"refs/heads/main","baseCommit":"1dc65f5ace185e08abf0a31445e0d56c53cbc817","sourceTree":"2db8cd177a4ec0201d137ed11f6fecd8e638cbad","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this feature._
