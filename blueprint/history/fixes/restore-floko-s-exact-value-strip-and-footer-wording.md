# Fix: Restore Floko's exact value strip and footer wording

**Type:** Fix
**Status:** verified
**Branch:** fix/restore-floko-s-exact-value-strip-and-footer-wording

## The problem

Features 26b and 27 reworded Floko's marketing copy under the old accurate-copy rule. The project plan now says public marketing copy matches the live Floko site exactly, including fee, listing and checkout claims (project-plan §3, §6 and §7). Three places still carry the reworded text:
- the homepage value strip in `frontend/app/pages/index.vue`
- the footer blurb, fee line and copyright in `frontend/app/components/AppFooter.vue`
- the meta title and descriptions in `frontend/nuxt.config.ts` and `frontend/app/app.vue`

## The fix

Replace the reworded copy with Floko's text, taken word for word from `blueprint/reference/floko-events/src/components/DirectoryClient.tsx`, `SiteFooter.tsx` and `app/layout.tsx`:

| Where | Now (Ren-true) | Floko text |
|---|---|---|
| Value strip, card 1 | badge "£0 to list"; heading "Free events stay free"; "Publishing an event costs nothing…" | badge "£0 Forever"; heading "Free External Listings"; "Already using your own website or Eventbrite? List your event free and we send local UK attendees straight to your booking page." |
| Value strip, card 2 | "Stripe checkout"; "Direct ticketing with QR check-in"; "Sell paid tickets through secure Stripe checkout…" | "3.5% + 35p per paid ticket"; "Fair Direct Ticketing"; "Half the ticket fee of Eventbrite UK (6.95% + 59p). Free events stay £0, and guests book in 30 seconds without creating an account." |
| Value strip, card 3 | already Floko's text | unchanged |
| Footer blurb | "The dedicated UK directory & ticketing platform…" | "The dedicated UK directory & fair-fee ticketing platform…" (rest unchanged) |
| Footer fee line | "£0 to list · Stripe checkout with QR check-in · Free events stay free." | "Free external listings forever · Direct UK ticketing at 3.5% + 35p per paid ticket · Zero forced attendee sign-up walls." |
| Copyright | "© {year} Floko Events · All times in UK time (Europe/London)." | "© {year} Floko Events Ltd · Registered in England & Wales (Company No. 17616803). All times in UK time (Europe/London)." |
| Default title, `og:title` (and `DEFAULT_TITLE` in `app.vue`) | "…Directory & Ticketing" | "Floko Events \| UK Business Networking Directory & Fair Ticketing" |
| Meta description | "…List free or sell tickets directly." | "…List free or sell direct tickets at 3.5% + 35p." |
| `twitter:description` | "…List free or sell tickets directly." | "Find UK business networking without the hunt. List free or ticket directly for less." |

Also:
- Update the comments that call the copy "Ren-true": the `index.vue` value-strip comment and the `AppFooter.vue` header comment.
- Layout, classes and colours stay as they are. This is a text-only change.

**Must not break:**
- Footer links and the "Floko Events home" logo link.
- The page-title template ("Page | Floko Events"). The homepage still shows the default title once, not "Default | Floko Events".
- The `og:description` and Twitter title, which already match Floko.

**Out of scope:**
- Making the claims true (fee modes, 44), and pages Ren doesn't have yet.
- Floko's manifest, Bing verification and "Floko Host" app name.
- Copy elsewhere that already matches Floko.

## Build steps

- [x] 1. **Restore the copy.** Apply the table to `index.vue`, `AppFooter.vue`, `nuxt.config.ts` and `app.vue`, and update the two comments. Then check the text against the live site (https://floko-events.vercel.app). The live text wins if it differs from the reference copy; note any difference in the handoff.
  - Done when the homepage HTML from `curl http://localhost:3000/`:
    - contains each Floko string from the table
    - contains none of "£0 to list", "Stripe checkout with QR check-in" or "Direct ticketing with QR check-in"
    - has a `<title>` that is exactly the Floko default title
  - and `/groups` still has the title "Networking Groups | Floko Events".
  - and `docker compose exec -T frontend npm run build` passes.

## Verify

- Open http://localhost:3000 and scroll to the value strip under the sponsor examples. The badges read "£0 Forever", "3.5% + 35p per paid ticket" and "Exeter & Devon First".
- The footer reads "…fair-fee ticketing platform…", the fee line "Free external listings forever · …", and "© 2026 Floko Events Ltd · Registered in England & Wales (Company No. 17616803)…".
- The browser tab on `/` reads "Floko Events | UK Business Networking Directory & Fair Ticketing".
- Compare the value strip and footer side by side with the live Floko site.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":4688,"specSha256":"4388ed6d0b9f4ce45ee2ff17677d7b07ffeabb1dc0f3e73520df4d6d3d54d451","branch":"refs/heads/fix/restore-floko-s-exact-value-strip-and-footer-wording","head":"4504c6f82bd95e182a0ae36e2bf7fb64f56025f1","baseRef":"refs/heads/main","baseCommit":"4504c6f82bd95e182a0ae36e2bf7fb64f56025f1","sourceTree":"9b7f633463c917334b659c7d5ed96767b73cf0e1","landing":"local-merge","absentOptional":[]} -->

## Findings

_No findings were raised or resolved for this fix._
