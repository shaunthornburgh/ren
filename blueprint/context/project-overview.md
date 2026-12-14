# Ren - Project Overview

<!-- blueprint:source-hash 1abffc8dc2eb2c33199e6b6edf0f39c2d03b0c19418438ab85a5b51c42f88443 -->

> Event ticketing for independent organizers and communities: run calendars of
> events, sell tickets through Stripe, and check guests in by QR code.

## Problem

Independent organizers and communities need a simple way to publish events, sell
tickets, and run the door without the cost and complexity of large ticketing
platforms. Attendees need one place to discover events, buy tickets, and keep
track of the tickets they hold.

Every public page must match Floko Events exactly (layout, spacing, colours,
typography, components and sections) while staying on the Ren stack.

## Users

Hosting is Luma-style (Feature 19): any signed-in user can host. The role no
longer controls who can create calendars and events.

- **Attendees** - discover events, buy tickets, follow calendars, and present a
  QR ticket at the door. Browsing is anonymous. Buying, following, My Tickets,
  and hosting need sign-in.
- **Hosts** - any signed-in user. Registration creates a personal calendar
  automatically. Hosts own calendars and events, sell tickets, manage and
  message guests, check guests in, and can add co-hosts to each event.
- **Admins** (`admin`) - platform operators. The role bypasses ownership checks
  in the API, and the admin area (Feature 16) manages users, roles, and events.

Roles: `customer` (default at registration), `organizer`, `admin`. `organizer` is
still a valid role an admin can assign, but it no longer grants or gates
anything.

## Usage model

- Internet-facing: public event pages and real payments via Stripe.
- Any signed-in user can create events and sell paid tickets. There is no
  vetting step yet.
- Real trust boundaries:
  - authentication, and the admin role
  - calendar and event ownership, and co-host (manager) permissions
  - Stripe webhook signature verification
  - file uploads
  - ticket check-in codes

## Features

In build-plan order. Features 1-25 are shipped; 26 is next. Items 26-34 are
the Floko visual-parity port, page by page (static/placeholder content where
Ren has no data yet); 35-43 wire real data behind it; 44-49 are the remaining
pre-existing roadmap.

1. ✅ **Auth and users** - email/password register/login, JWT, three roles.
2. ✅ **Events** - host CRUD with draft/published/cancelled status, public listing and detail.
3. ✅ **Ticket types** - priced tiers per event with quantity and max per order.
4. ✅ **Orders** - order creation with inventory reservation; My Orders.
5. ✅ **Stripe payments** - Checkout Session plus webhook fulfilment that issues tickets. *(Headline: paid ticketing.)*
6. ✅ **Guest event views** - public event pages and booking UI.
7. ✅ **Organizer dashboard** - manage events, ticket types, guests, hosts, questions, messages.
8. ✅ **Calendars** - calendars with slug pages, followers, new-event notifications.
9. ✅ **Event agendas and FAQ** - agenda items and reorderable FAQ per event.
10. ✅ **Notifications** - in-app bell and list; follower emails.
11. ✅ **User profiles** - profile editing, avatars, public profile pages.
12. ✅ **Event images** - upload and remove cover images.
13. ✅ **Geocoded locations** - Places Autocomplete on the form, map embed on the event page.
14. ✅ **Event search** - search input on the events listing.
15. ✅ **QR tickets and check-in** - per-ticket codes, QR in My Tickets, door scan with stats.
16. ✅ **Admin area** - UI for admins to manage users, roles, and events.
17. ✅ **Organizer analytics** - sales, revenue, and attendance reporting on the dashboard.
18. ✅ **Ticket emails** - order confirmation email with QR tickets after payment.
19. ✅ **Luma-style hosting** - personal calendar at registration; any signed-in user can host.
20. ✅ **Refunds and cancellations** - Stripe refunds for paid orders; event cancellation for ticket holders.
21. ✅ **Forgot password** - password reset via email.
22. ✅ **Discount codes** - per-event percent/fixed promo codes with max uses and expiry.
23. ✅ **Waitlist** - per-ticket-type waitlist; everyone waiting is notified (email + in-app) when stock frees up.
24. ✅ **Floko design system and header** - brand tokens, `ren-*` classes, sticky header, theme toggle, "List an event" CTA.
25. ✅ **Directory homepage** - hero, search, price/format filters, richer EventCard, upcoming events with `min_price`.
26. **Homepage exact match** - Floko homepage layout, hero, filters, digest section and cards exactly; Ren data where it exists, placeholders elsewhere.
    - 26a. **Homepage hero and directory** - fonts, hero, full filter row, exact EventCard, directory with Ren events.
    - 26b. **Homepage lower sections** - digest card (visual only), sponsor banner and examples, value strip, founder story, Ren-true wording.
27. **Event detail exact match** - Floko event page layout, booking card and sections exactly.
28. **Groups page** - groups listing and detail pages (static UI first if needed).
29. **Venues page** - venues listing and detail pages (static UI first if needed).
30. **Blog** - blog listing and post pages.
31. **Advertise and sponsors** - advertise page and sponsor sections.
32. **Friday digest** - digest signup and page.
33. **Organiser portal styling** - organiser login, dashboard and related pages in Floko's organiser UI.
34. **Auth pages styling** - login, register, forgot/reset password.
35. **Categories and tags** - real category data behind the category filters.
36. **Room vibe** - room size, noise level and style fields; wire the existing filter UI.
37. **City and region hubs** - city/region pages and real region filtering.
38. **Event privacy** - private/unlisted (link-only or invite-only) vs public events.
39. **Organiser followers** - follow organisers, alongside calendar follows.
40. **Event comments** - comments on event pages with moderation.
41. **Recurrence** - recurring event series.
42. **Early bird pricing** - time-limited lower price on ticket types.
43. **Fee modes** - pass-to-attendee vs absorb (optional low-fee display).
44. **Payouts** - host payout tracking and status (or Stripe Connect onboarding).
45. **Invoices** - downloadable invoices/receipts for completed orders.
46. **Profile social links** - website and social links on profiles.
47. **Add-ons** - optional purchasable extras attached to an event or order.
48. **Invitations** - invite specific people to an event by email or link.
49. **Message templates** - reusable templates for host-to-guest emails.

## Data model

The models are SQLAlchemy 2.0 classes in `backend/app/models/`. Every table has
an integer `id`, and most have `created_at`/`updated_at` (timestamptz). Foreign
keys cascade on delete unless noted. These shapes are shipped and locked; later
features extend them through idempotent scripts in `backend/scripts/`.

### User (`users`)

- `email` (str, unique), `hashed_password` (str), `full_name`, `display_name` (str?)
- `role` (enum `customer` | `organizer` | `admin`, default `customer`; only `admin` changes access)
- `is_active` (bool, default true), `bio` (text?), `avatar_url` (str?)
- `password_changed_at?`, `password_reset_sent_at?` (timestamptz; Feature 21 reset flow)
- has many calendars, events (as organizer), orders, tickets, calendar follows, notifications

### Calendar (`calendars`) / CalendarFollower (`calendar_followers`)

- Calendar: `name`, `slug` (str, unique, public in `/calendar/[slug]`), `description?`, `image_url?`, `is_public` (bool, default true), `owner_id` -> User; has many events
- Personal calendar: created in the same transaction as the user at registration. It is named after the trimmed `full_name`, or "Personal" when that is empty, and is never derived from the email. The slug comes from the name, with `-2`, `-3`, and so on added when it is already taken. It is public, and the owner can rename it or make it private.
- CalendarFollower: `calendar_id`, `user_id`; unique (`calendar_id`, `user_id`)

### Event (`events`)

- `title`, `description?`, `start_datetime`, `end_datetime` (timestamptz)
- `location?` (str), `is_online` (bool), `lat`/`lng` (float?), `image_url?`, `capacity?` (int)
- `status` (enum `draft` | `published` | `cancelled`)
- `organizer_id` -> User (the creating host), `calendar_id` -> Calendar (must be owned by the creator; admins bypass)
- has many ticket types, agenda items, FAQ items, messages, registration questions, hosts

### EventHost (`event_hosts`)

- `event_id`, `user_id?` -> User (SET NULL), `email`, `name?`
- `role` (enum `manager` - can manage the event once linked | `host` - display only)
- `status` (enum `pending` - invited by email | `accepted` - linked to an account), `show_on_page` (bool)
- unique (`event_id`, `email`)

### TicketType (`ticket_types`)

- `event_id`, `name`, `description?`, `price` (numeric 10,2), `quantity_available` (int), `max_per_order` (int)

### Order (`orders`) / OrderItem (`order_items`)

- Order: `user_id`, `status` (enum `pending` -> `paid` | `cancelled` | `refunded`), `total_amount` (numeric),
  `stripe_session_id` (unique?), `stripe_payment_intent_id?`, `refunded_amount` (numeric), `refunded_at?`,
  `discount_code_id?` -> DiscountCode (SET NULL, indexed), `discount_amount` (numeric)
- Lifecycle:
  - created `pending`, with inventory reserved
  - becomes `paid` on the Stripe webhook, which issues the tickets and sends the confirmation email once
  - becomes `cancelled` when the session expires or payment fails, which releases the inventory
  - becomes `refunded` via a Stripe refund (Feature 20); free (£0) orders are issued and set `paid` at creation
- OrderItem: `order_id`, `ticket_type_id`, `quantity`, `unit_price` (numeric 10,2)

### DiscountCode (`discount_codes`)

- `event_id`, `code` (str 40, uppercase; unique per event), `kind` (enum `percent` | `fixed`), `amount` (numeric 10,2)
- `max_uses?` (int), `uses_count` (int, default 0), `expires_at?`, `is_active` (bool)

### WaitlistEntry (`waitlist_entries`)

- `ticket_type_id`, `user_id`, `created_at`; unique (`ticket_type_id`, `user_id`)
- entries are deleted when the waiter is notified that stock is available

### Ticket (`tickets`)

- `order_id`, `ticket_type_id`, `owner_id` -> User
- `status` (enum `valid` | `used` | `cancelled`), `code` (str, unique, check-in QR payload), `checked_in_at?`

### Event content

- AgendaItem (`agenda_items`): `event_id`, `start_time`, `end_time?`, `title`, `description?`, `speaker_name?`, `location?`, `sort_order`
- EventFaqItem (`event_faq_items`): `event_id`, `question`, `answer`, `sort_order`
- RegistrationQuestion (`registration_questions`): `event_id`, `label`, `field_type` (enum `text` | `textarea` | `url`), `required`, `sort_order`
- RegistrationAnswer (`registration_answers`): `order_id`, `question_id`, `value`; unique (`order_id`, `question_id`)

### Messaging

- EventMessage (`event_messages`): `event_id`, `sent_by_id` -> User (SET NULL), `subject`, `body`, `recipient_count`
- Notification (`notifications`): `user_id`, `type` (enum `event_published` | `waitlist_available`), `title`, `message?`,
  `event_id?`/`calendar_id?` (SET NULL), `is_read`

### Files

- Avatars and event images on local disk under `backend/uploads/`; models store the URL.

> Planned data (categories, room vibe, privacy, regions, and later items) is
> not defined in the plans; each `/feature` spec defines it via the model +
> idempotent script pattern. Visual-parity pages use static/placeholder content
> until the data exists.

## Tech stack

- **Python 3.12 + FastAPI** - REST API under `/api/v1`, docs at `/docs`
- **SQLAlchemy 2.0 (`Mapped`) + Pydantic v2 + pydantic-settings** - models, schemas, config
- **PostgreSQL 16** - tables via `Base.metadata.create_all` on startup; column changes as idempotent scripts in `backend/scripts/`
- **JWT (python-jose) + passlib/bcrypt** - auth; token in browser localStorage
- **Stripe Checkout + webhook** - payments and ticket fulfilment
- **SMTP via `smtplib`** - email, console logging fallback in dev
- **Google Maps Places Autocomplete + Maps Embed** - location entry and display (browser key)
- **Nuxt 4 (Vue 3, TypeScript) + `@nuxtjs/tailwindcss` (Tailwind v3) + Boxicons** - frontend
- **`qrcode` / `jsqr`** - render ticket QR codes, scan at the door
- **Docker Compose** - db, backend, frontend with hot reload

## Monetization

> TODO: not decided. Plan lists per-ticket platform fee or organizer subscription as options.

## UI/UX

Every public page must match Floko Events exactly: Floko is the pixel-level
visual target, not an inspiration. Keep Ren's backend, routes, auth and data
model; where Floko shows sections or filters Ren has no data for, build the
same UI with static/placeholder content and wire real data later.

- Brand: purple/magenta (`#8b2cf5` / `#741de0` / `#d93879`) with gradient CTAs
- CSS variables for light and dark surfaces; light/dark theme persisted
- Sticky header, hero layouts, filter rows, card styles and section structure copied from Floko, with the same spacing, typography treatment and component patterns
- Header may keep Ren's wordmark and "List an event"; all other public UI matches Floko
- Host tools stay under `/dashboard` but adopt Floko's organiser/admin styling where equivalents exist
- Reuse Tailwind and Nuxt; no new CSS framework. Port the UI into Vue; do not copy Next.js or Supabase code
- References: live https://floko-events.vercel.app; local (gitignored) `blueprint/reference/floko-events/`

Routes:

- `/` - home; `/events`, `/events/[id]` - discovery, search, event detail and booking (discount code, waitlist)
- `/calendar/[slug]` - public calendar page with follow
- `/users/[id]` - public profile; `/account` - edit profile
- `/login`, `/register`, forgot/reset password pages
- `/my-tickets` - tickets with QR codes; `/notifications` - notification list
- `/dashboard` - host home; `/dashboard/calendars` (+ `new`, `[id]`)
- `/dashboard/events/new`, `/dashboard/events/[id]` - event management, discount codes, waitlist counts, analytics; `/dashboard/events/[id]/check-in` - QR door scan
- `/admin`, `/admin/events` - admin-only user, role, and event management

## Deployment

| Part | Target |
|---|---|
| Backend | Docker image -> Amazon ECR -> AWS ECS Express (`us-west-2`, service `ren-backend`) via `.github/workflows/deploy-backend.yml`, on push to `main` when backend files change |
| Frontend | AWS Amplify |
| Database | Production PostgreSQL, separate from the Docker Compose instance |
| Storage | Persistent storage required for `backend/uploads/` (avatars, event images) |

- Backend: `uvicorn app.main:app`; health check `GET /health`
- Frontend: `nuxt build` then `node .output/server/index.mjs` (or `nuxt generate`)
- Env vars: `DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`,
  `FRONTEND_URL`, `BACKEND_CORS_ORIGINS`, `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`,
  `STRIPE_WEBHOOK_SECRET`, `STRIPE_CURRENCY`, `EMAIL_ENABLED`, `SMTP_*`, `EMAILS_FROM_*`,
  `NUXT_PUBLIC_API_BASE`, `NUXT_PUBLIC_GOOGLE_MAPS_API_KEY`

## Open questions

- **Placeholder content vs Floko content** - parity pages need copy, images and sections Ren has no data for. The plan says "static/placeholder", but Floko's own copy, community photos, logos and UK-networking positioning are Floko's; confirm whether Ren may reuse them (partner permission) or must use its own placeholders.
- **Inert placeholder filters** - Floko's homepage has region, category, noise and size filters, a digest card, sponsors and featured events. Until 35-37 ship, decide whether placeholder filters are hidden, disabled, or visible-but-inert.
- **Nav destinations** - Floko's header links to Groups, Venues, Digest, Blog, Advertise and Organiser Portal; Ren's header keeps its own links. Decide whether the nav changes as pages 28-33 land.
- **Typography** - "same typography treatment" implies Floko's Inter / Plus Jakarta Sans fonts, which Ren does not load yet.
- **Fee modes (43) vs monetization** - pass-to-attendee vs absorb presumes a platform fee; §6 monetization is still undecided.
- **Organiser followers (39)** - the `organizer` role no longer gates anything; "organiser" presumably means any host. Confirm.
- **Groups (28) vs calendars** - groups overlap the existing calendars; define the boundary.
- **Uploads on ECS** - §8 requires persistent storage for `uploads/`, but uploads go to local container disk, which ECS does not persist.
- **Production env handling** - §8 names env vars but not where production secrets live.
- **Payouts (44)** - plain tracking vs Stripe Connect onboarding is still open.
- **Invitations vs co-hosts** - Feature 48 overlaps email-based host invites and invite-only privacy (38).
- **Unconfirmed TODOs** in project-plan: problem statement (§1), monetization (§6).
- **Pending migrations** - production must run `scripts.add_user_password_reset`, `scripts.add_discount_codes` and `scripts.add_waitlist` if not already done.
- **Public data exposure** - the public hosts endpoint returns invited hosts' emails, and `GET /events/{id}` serves drafts; candidates for `/fix`.
- **Table name** - project-plan §4 lists `faq_items`; the model table is `event_faq_items`.
