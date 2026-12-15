# Feature: Homepage lower sections

**From build-plan:** feature 26b
**Build attempt:** 1
**Branch:** feature/homepage-lower-sections
**Status:** verified
**Revision:** 3 (header, digest region selector, footer, list-CTA wording). Revision 2: The user found the first build didn't match Floko: the Featured section was missing, a sponsor banner sat in its place, and the cards were thinner than Floko's.

## Goal

Finish the Floko homepage port. Below the 26a hero and filters, `/` gains:
- the Friday digest card (visual only)
- Floko's "Featured Networking Events" block (3 static Floko events)
- the four sponsor example cards
- the value strip
- the founder story

Event cards on `/` gain Floko's full card structure. Each section copies Floko's layout. The wording is Floko's unless it would make a claim that is false for Ren; those strings are replaced (listed below).

## Design reference

- Local Floko source (gitignored): `blueprint/reference/floko-events/`
  - `src/components/DirectoryClient.tsx`: lines 350-446 (main container, digest, featured block) and 505-618 (sponsor examples, value strip, founder)
  - `src/components/EventCard.tsx` (full card, `highlighted` variant, external vs direct footer)
  - `src/components/NewsletterCard.tsx`
  - `src/components/SponsorExamplesSection.tsx`
  - `src/components/DigestRegionSelector.tsx`: closed trigger look only
  - `src/lib/sample-data.ts` `SAMPLE_SPONSORS`
- Live: https://floko-events.vercel.app/ (scroll below the hero). Live order inside the main container, checked 2026-12-14: digest card, Featured Networking Events, All Upcoming UK Networking, sponsor examples, value strip, founder story. Live Floko shows **no** sponsor banner, because it only renders with a real active sponsor.
- The user has permission to reuse Floko's copy, photos, logos and sponsor examples.

## In scope

The page order inside the main container matches Floko:

1. Digest card
2. Featured Networking Events
3. Directory (26a filters and states unchanged; cards upgraded, see below)
4. Sponsor examples
5. Value strip
6. Founder story

**Digest card** (visual only): port of `NewsletterCard`.
- Badge "Friday Morning Regional Digest"; h2 "Never miss a local networking event again"; Floko's paragraph verbatim.
- Region control: a native `<select>` styled like Floko's closed trigger (map-pin icon, `ren-input`, chevron). Label "Choose your Friday Round-Up areas"; options `REGIONS`; default "Exeter & Devon".
- "First name (optional)" input; required "Work email address" input (`type=email`); "Send Me Friday Digest" button.
- Footer: "100% opt-in · Unsubscribe in 1 click anytime · Privacy Policy".
- Submit calls `preventDefault` and sends nothing: no network request, no storage of any kind.
  - After a valid submit, the fields clear.
  - A notice appears in a `role="status"` live region: "Digest signups open soon — thanks for your interest."
  - The browser's own required/email validation still blocks invalid input.

**No sponsor banner.** The banner from revision 1 is removed so the order matches live Floko. It returns with real sponsor data in feature 31.

**Featured Networking Events** (user decision: Floko's 3 featured events, static):
- h2 "Featured Networking Events" (`id="featured-heading"`), and on the right "Feature your group →" (no-page rule: `/advertise`).
- `grid gap-5 md:grid-cols-3` of 3 cards in Floko's `highlighted` style (`ren-card-elevated ring-1 ring-[#8b2cf5]/25`), each with a "Featured" badge on the photo.
- Shown only when no directory filter is active, like Floko.
- Static data, in `FEATURED_LISTINGS` in `utils/directory.ts`:

| Title | Category | Summary | When (UK) | Where | Organiser | Room vibe | Price | Photo | View Event → |
|---|---|---|---|---|---|---|---|---|---|
| The Really Useful Network - Exeter | Morning Events | Join us at The RUN - a refreshing, low-pressure business network focused on real support, collaboration, and growth. | Fri 11 Dec 2026 09:00–11:00 | Exeter Racecourse, Exeter | The Really Useful Network | Lively buzz · Medium (15-40) · Relaxed open chat | £30 | `/images/sponsors/run-event-banner.jpg` | https://www.eventbrite.co.uk/o/the-really-useful-network-90282815603 |
| Coffee & Connect December | Breakfast & Coffee | This month's guest speaker is Tamar HR, specialist in helping businesses across the South West to get the best from their employees. | Tue 15 Dec 2026 08:30–09:30 | Exeter Science Park, Exeter | Exeter Science Park | Lively buzz · Medium (15-40) · Relaxed open chat | £5 | `/images/events/featured-coffee-connect.jpg` | https://www.eventbrite.co.uk/o/exeter-science-park-51128631533 |
| Exeter Notworking Networking February 2027 | Afternoon Events | For our 25th NETWORKING event, we’re heading back to The Stand Off in Exeter on Thurs 11th Feb, the very spot where it all kicked off. | Thu 11 Feb 2027 14:30–18:00 | The Stand Off, Exeter | Notworking Networking | Loud bar / social · Big Room (40+) · Relaxed open chat | £30 | `/images/events/featured-notworking.webp` | https://nwclub.co.uk/ |

- All three are In-Person and External site. "View Event" and the photo/title open the organiser URL in a new tab (`rel="noopener noreferrer"`): these events have no Ren page. Photos match Floko's. With the user's approval, Coffee & Connect was downloaded from Eventbrite's CDN (resized to a 1200px JPEG), and Notworking was extracted from the WebP embedded in Floko's event page.

**Event card** (`EventCard.vue`, used on `/`, `/events`, calendar and profile pages): Floko's full structure.
- Photo with an optional "Featured" badge; category pill + format pill; title; summary; date/time row; location row; organiser row; room-vibe strip; footer with price, "Direct booking"/"External site", and "Book Seat" (direct) or "View Event ↗" (external, bordered).
- Ren events (user decision: neutral placeholders until features 35-37): category "Networking", organiser "Ren organiser", room vibe "Room vibe coming soon". They stay direct: "Direct booking" and "Book Seat" to `/events/{id}`. No featured badge and no seats-left text (Ren's list has no sold count).

**Sponsor examples:** port of `SponsorExamplesSection` with all four cards.
- The cards (Adopstar, The Really Useful Network, Exeter Science Park, RUN Exeter event) keep their logos, photos, prices, chips and "Example" tags.
- Heading becomes "See how your business stands out on Ren".
- External CTAs keep Floko's URLs, with `target="_blank" rel="noopener noreferrer"`:
  - "Visit adopstar.com"
  - "Enquire for event hire"
  - "Book your place"

**Value strip:** same 3-column `ren-card-elevated` layout and badge colours, with Ren-true copy (below).

**Founder story:** Nicky Dunn's story with Floko → Ren.
- The "Read more about Ren" CTA follows the no-page rule.
- "List an event" links to `/dashboard/events/new`.

**No-page rule:** a CTA whose Floko destination does not exist in Ren is a non-interactive `<span>` with the same pill or link styling, no `href` and no `role="button"`. This applies to:
- `/advertise` ("Feature your group →", "Book a slot from £10")
- `/about` ("Read more about Ren")
- `/groups/the-really-useful-network` ("View group & upcoming dates")
- `/privacy` (digest footer "Privacy Policy")

**Images:** copy Floko's 4 sponsor images to `frontend/public/images/sponsors/`, plus `featured-coffee-connect.jpg` and `featured-notworking.webp` to `frontend/public/images/events/`.

## Revision 3 (user request: full-homepage side-by-side must match)

- **Header** (`AppHeader.vue`): Floko's nav in Floko's order: Events `/`, Groups `/groups`, Venues `/venues`, Friday Digest `/digest`, Blog `/blog`, Advertise `/advertise`, Organiser Portal `/dashboard`. Then the theme toggle and a "List Free" gradient button (mobile menu: "List Your Event Free"), both to `/dashboard/events/new`. Ren wordmark kept. No desktop Sign in button, as on Floko; signed-out users reach login via Organiser Portal or when booking. My Tickets, Dashboard and Admin (admins only) move into `AccountMenu.vue`; the mobile menu keeps My Tickets, Settings and Sign out for signed-in users.
- **Placeholder routes:** `ComingSoonPage.vue` plus thin pages for `/groups`, `/venues`, `/digest`, `/blog`, `/advertise`, `/about`, `/terms`, `/privacy`, `/exeter`, `/plymouth` and `/devon`, each with "Coming soon", a title, a one-line blurb and "Browse upcoming events". Now that they exist, "Feature your group →", "Book a slot from £10", "Read more about Ren" and the digest "Privacy Policy" become links. "View group & upcoming dates" stays plain text (no group detail page).
- **Digest region selector** (`DigestRegionSelector.vue`, a port of Floko's compact mode), replacing the native select:
  - a multi-select listbox with the quick pick "Both Exeter & Devon + Bristol & Somerset", checkboxes, "Popular" next to Exeter & Devon, and a footer ("Pick at least 1 area" / "1 regional copy every Friday" / "N regional copies every Friday") with Done
  - the trigger summary ("A + B", "A + N more") and an "N copies" chip
  - the "Both Exeter & Bristol" pill and Floko's helper text
  - closes on outside click or Escape
  - Submit with no area shows "Please choose at least one area for your Friday Round-Up." (`role="alert"`), which clears once an area is picked. With more than one area the button reads "Send Me N Friday Digests". Still visual only.
- **Footer** (`AppFooter.vue`): Floko's full-width footer layout and columns (Directory, Organisers, Local Hubs). Ren-true wording:
  - blurb: "directory & ticketing platform" instead of "fair-fee ticketing"
  - fee line: "£0 to list · Stripe checkout with QR check-in · Free events stay free." instead of 3.5% + 35p and no sign-up walls
  - "About Ren"
  - copyright line: "© {year} Ren · All times in UK time (Europe/London)." instead of Floko's company registration
- **List-CTA wording** now matches Floko, consistent with "List Free": "Running a group? List free", empty state "List an Event Free", founder "List an event free".

## Out of scope

- Any digest backend, subscriber storage, emails, or multi-select region dropdown (feature 32).
- Real sponsors, sponsor data, or advertise page (feature 31); groups/about/privacy pages.
- A real featured flag, sponsor banner or sponsor data (feature 31). The featured listings are static and will show past dates once they pass, just as live Floko currently does.
- Any change to the 26a hero, filters or the events API. Real category, organiser and vibe data (features 35-37).

## Build loop

`workflow.stepReview: feature`, `checkpointCommits: disabled`: build all steps, run the final build once, and present one review packet. `/complete` makes the single commit.

## Build steps

- [x] 1. **Assets.** Copy `adopstar-logo.png`, `run-logo.png`, `exeter-science-park.jpg` and `run-event-banner.jpg` from the reference into `frontend/public/images/sponsors/`.
  - Done when: `curl -so /dev/null -w '%{http_code}' http://localhost:3000/images/sponsors/run-logo.png` returns 200 for each file.
- [x] 2. **Digest card.** Create `frontend/app/components/HomeDigestCard.vue` with the layout, copy and visual-only behaviour above. Mount it first in the main container of `pages/index.vue`.
  - Done when, in the browser:
    - the card renders with Floko's copy
    - submitting an empty email is blocked by native validation
    - a valid submit clears the fields, shows the status notice, and makes no network request (checked with the network panel or JS)
- [x] 3. **Sponsor banner.** *(Revision 2: superseded by step 6, which removes it.)*
- [x] 4. **Sponsor examples.** Create `frontend/app/components/SponsorExamples.vue`, a port of all four cards. Mount it after the directory section.
  - Done when:
    - all four cards render with their images loaded (`naturalWidth > 0`)
    - the three external CTAs have the correct `href`, `target` and `rel`
    - "Book a slot from £10" and "View group & upcoming dates" are not links
- [x] 5. **Value strip and founder story.** Add both sections to `pages/index.vue` after the sponsor examples, using the Ren-true copy.
  - Done when:
    - the text matches the contract below
    - "List an event" navigates to `/dashboard/events/new`, which redirects to login when signed out
    - "Read more about Ren" is not a link
    - `docker compose exec -T frontend npm run build` passes
    - a light- and dark-mode screenshot of the lower page is compared side by side with Floko
- [x] 6. **Section order.** Remove the sponsor banner from `pages/index.vue`.
  - Done when the main container's section headings read, in order: digest, Featured Networking Events, the directory heading, sponsor examples, value strip, founder (same as live Floko).
- [x] 7. **Full event card.** Extend `EventCard.vue` to Floko's structure: a Ren `event` or a static `listing`, plus a `highlighted` variant. Add `FEATURED_LISTINGS` and its type to `utils/directory.ts`, and add the 2 featured photos.
  - Done when:
    - a directory card on `/` shows "Networking", the format pill, organiser "Ren organiser", "Room vibe coming soon", the price, "Direct booking" and "Book Seat" linking to `/events/{id}`
    - `/events` still renders the cards with no console errors
- [x] 8. **Featured block.** Add the Featured Networking Events section between the digest card and the directory, hidden while any filter is active.
  - Done when:
    - 3 highlighted cards show "Featured", the category, "In-Person", organiser, room vibe, price, "External site" and "View Event"
    - each "View Event" has the organiser URL, `target="_blank"` and `rel="noopener noreferrer"`
    - "Feature your group →" is not a link
    - picking the Cornwall region hides the block, and "Show all events" brings it back
    - the build passes, and screenshots of digest → featured → directory are compared side by side with live Floko
- [x] 9. **Header and placeholder routes.** Done when the nav reads Events…Organiser Portal with Events marked `aria-current` on `/`, "List Free" is shown, and all 11 placeholder routes return 200.
- [x] 10. **Digest region selector.** Done when:
  - the "Both" pill selects 2 areas ("2 copies", "Send Me 2 Friday Digests")
  - the listbox shows 5 options with `aria-selected`
  - unticking all shows "Pick at least 1 area", and submitting then shows the area error
  - re-picking clears it, and Escape closes the menu
- [x] 11. **Footer and wording.** Done when the full-page side-by-side with live Floko matches top to bottom (header, hero, filters, digest, featured, directory, sponsor examples, value strip, founder, footer), apart from the agreed differences.

## Files / areas

- `frontend/public/images/sponsors/*` (new, 4 files)
- `frontend/app/components/HomeDigestCard.vue` (new)
- `frontend/app/components/SponsorExamples.vue` (new)
- `frontend/public/images/events/featured-coffee-connect.jpg`, `featured-notworking.webp` (new)
- `frontend/app/components/EventCard.vue`: full Floko structure, `listing` and `highlighted` props
- `frontend/app/utils/directory.ts`: `FeaturedListing` type and `FEATURED_LISTINGS`
- `frontend/app/pages/index.vue`: featured block, value strip and founder sections, and mount the two components
- Reuse: `REGIONS` from `frontend/app/utils/directory.ts`, plus the `ren-*` classes and CSS vars from `main.css`. Floko → Ren class mapping: `floko-tint` → `ren-tint`, `floko-card-elevated` → `ren-card-elevated`, `floko-gradient-bg` → `ren-gradient-bg`, `floko-input` → `ren-input`.

## Data / contracts

No API, schema or persisted-data changes.

**Changed strings** (everything else is Floko verbatim):

| Section | Floko | Ren |
|---|---|---|
| Sponsor banner | (only shown with a live sponsor) | removed |
| Featured link | Feature your group → (link to `/advertise#showcases`) | Feature your group → (not a link) |
| Card category / organiser / vibe (Ren events) | real data | Networking / Ren organiser / Room vibe coming soon |
| Examples heading | See how your business stands out on Floko | See how your business stands out on Ren |
| Value 1 badge | £0 Forever | £0 to list |
| Value 1 title | Free External Listings | Free events stay free |
| Value 1 body | Already using your own website or Eventbrite? … | Publishing an event costs nothing, and free events stay £0 for your guests. |
| Value 2 badge | 3.5% + 35p per paid ticket | Stripe checkout |
| Value 2 title | Fair Direct Ticketing | Direct ticketing with QR check-in |
| Value 2 body | Half the ticket fee of Eventbrite UK … without creating an account. | Sell paid tickets through secure Stripe checkout. Guests get QR tickets by email, and you scan them in at the door. |
| Value 3 | Exeter &amp; Devon First / Regional B2B Discovery / body | unchanged |
| Founder badge | Why Floko Exists | Why Ren Exists |
| Founder story | …I built Floko Events so anyone… | …I built Ren so anyone… (rest verbatim) |
| Founder byline | Founder of Floko Events (Exeter, Devon) | Founder of Ren (Exeter, Devon) |
| Founder links | Read more about Floko / List an event free | Read more about Ren (non-link) / List an event (→ `/dashboard/events/new`) |
| Digest button | Send Me {n} Friday Digests / Send Me Friday Digest | Send Me Friday Digest (single region only) |
| Digest result | API success / error messages | Digest signups open soon — thanks for your interest. |

## Testing

There is no test runner, so checks are manual.
- Run `docker compose exec -T frontend npm run build`.
- Run browser JS checks on http://localhost:3000/ (local API) for each done-when, including confirming the digest submit makes no network request.
- Take screenshots compared side by side with floko-events.vercel.app, at desktop and mobile widths.

## Notes for the AI

- Icons: use the Boxicons font already loaded (`bx`, `aria-hidden="true"`), as 26a does.
- Static text only: no user-controlled text is rendered in these sections, and nothing uses `v-html`.
- The example cards use Floko's fixed light interiors (`bg-white`, `text-slate-900`) in both themes, exactly as Floko does. Keep the `dark:` border/background on the outer card.
- Keep the 26a directory section's filters and states unchanged; only the card component changes.
- Don't add a `/privacy` route or any digest endpoint.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":18292,"specSha256":"be9ea09129e605b1330dac3eeabeea12bbe2676a6dba3d2319e31f1f8be2c6ad","branch":"refs/heads/feature/homepage-lower-sections","head":"f5ad109b723b35cdb25fcba06cfbcf7d6b41ba6d","baseRef":"refs/heads/main","baseCommit":"f5ad109b723b35cdb25fcba06cfbcf7d6b41ba6d","sourceTree":"f9ed0539ee67786aec7196f0e3fed17ac8d6f8b4","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this feature._
