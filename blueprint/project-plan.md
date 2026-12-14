# Project Plan

> Seeded by `/adopt` from the existing codebase plus a short interview. Updated
> to include the Floko UI + key feature port. Items marked `> TODO (confirm)`
> are inferences; correct them before `/overview` if needed.

## 1. Problem - What problem are we solving?

Independent organizers and communities need a simple way to publish events, sell
tickets, and run the door, without the cost and complexity of large ticketing
platforms. Attendees need one place to discover events, buy tickets, and keep
track of the ones they hold.

We are also bringing the public discovery experience closer to a polished
directory style (inspired by Floko Events) so events are easier to browse and
filter.

> TODO (confirm): problem statement inferred from the code and "independent
> organizers" answer. Add anything specific (fees, UX, community focus).

## 2. Users - Who is this for?

- **Any signed-in user** can host. On registration they automatically receive a personal calendar (name taken from `full_name`, never the email; slug is slugified with a `-2`, `-3`, … suffix if taken; public by default). They can create events on calendars they own.
- **Attendees** (role `customer`, the default) - people who discover events, buy tickets, follow calendars, and present a QR ticket at the door. The same account can also host.
- **Organizers** (role `organizer`) - the role still exists but no longer gates calendar or event creation. It is retained for any future organiser-specific features.
- **Admins** (role `admin`) - platform operators. The role bypasses ownership checks in the API and has a dedicated admin UI (Feature 16) for managing users, roles, and events.

## 3. Features - What does the MVP need?

Already shipped (1–22):

- Email/password registration and login with JWT and roles
- User profiles with avatars and public profile pages
- Calendars with public slug pages and followers (including automatic personal calendar on registration)
- Events with draft/published/cancelled status, images, geocoded location and map
- Event search and discovery
- Ticket types (price, quantity, max per order)
- Orders with inventory reservation and Stripe Checkout payment (webhook fulfilment)
- My Tickets with QR codes
- Dashboard open to every signed-in user (calendars, events, analytics on the event management page)
- Event agenda, FAQ, registration questions, and co-hosts (manager/host roles)
- Guest list with registration answers
- Organizer messages to guests (email) and one-time order confirmation email
- In-app notifications and email to calendar followers on new events
- Door check-in by QR scan, with stats
- Light/dark theme
- Admin area (Feature 16)
- Organizer analytics (Feature 17)
- Ticket emails (Feature 18)
- Luma-style hosting: any signed-in user can host and receives a personal calendar at registration (Feature 19)
- Refunds and cancellations (Feature 20)
- Forgot password (Feature 21)
- Discount codes (Feature 22)

**Floko port (new direction):**  
Bring Floko’s public UI and key features into the existing Nuxt + FastAPI stack, one feature at a time. Priority order:

- Floko design system and header (colors, CSS variables, dark mode, card styles, sticky header)
- Directory homepage (hero, richer EventCard, filter bar)
- Event detail refresh (booking card layout)
- Categories and tags (already Feature 27)
- Room vibe (size / noise / style)
- Then optional later items: city/region hubs, organiser followers, comments, recurrence, early bird, fee modes, groups, venues, blog, Friday digest, sponsors

Remaining pre-existing roadmap items (23–31) and the new Floko items live in `build-plan.md`.

## 4. Data - What are we storing?

PostgreSQL via SQLAlchemy models in `backend/app/models/`:

- `users` (email, hashed password, role, profile, avatar)
- `calendars`, `calendar_followers`
- `events` (status, schedule, location and coordinates, image, capacity)
- `ticket_types`, `orders`, `order_items`, `tickets` (unique check-in `code`, `checked_in_at`)
- `agenda_items`, `faq_items`, `registration_questions` and answers
- `event_hosts`, `event_messages`, `notifications`
- Uploaded files (avatars, event images) on local disk under `backend/uploads/`

Later Floko-inspired features may add fields or tables (e.g. category, room vibe attributes, waitlist, private visibility). These will be added through the normal model + idempotent script pattern when each feature is built.

## 5. Tech - What stack are we using?

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (`Mapped` declarative), Pydantic v2, pydantic-settings
- **Database:** PostgreSQL 16. Tables created by `Base.metadata.create_all` on startup; column changes ship as idempotent one-off scripts in `backend/scripts/`
- **Auth:** JWT (python-jose) with passlib/bcrypt; token stored in browser localStorage
- **Payments:** Stripe Checkout + webhook
- **Email:** SMTP via stdlib `smtplib`, console logging fallback in dev
- **Maps:** Google Maps Places Autocomplete and Maps Embed (browser key)
- **Frontend:** Nuxt 4 (Vue 3, TypeScript), `@nuxtjs/tailwindcss` (Tailwind v3), Boxicons, `qrcode` and `jsqr` for tickets and scanning
- **Dev environment:** Docker Compose (db, backend, frontend) with hot reload

The user confirmed this stack and structure are intentional. The Floko port stays on this stack (Nuxt + FastAPI); we are not switching to Next.js + Supabase.

## 6. Monetize - How will this make money?

> TODO (confirm): not established. Options include a per-ticket platform fee or
> organizer subscription. Leave blank if not decided.

## 7. UI/UX - How should this look and feel?

Public-facing UI is moving toward the Floko Events directory style while keeping Ren’s information architecture and routes.

Target look:
- Purple/magenta brand (`#8b2cf5` / `#741de0` / `#d93879`) with gradient CTAs
- CSS variables for light and dark surfaces
- Sticky header with clear nav, theme toggle, and primary “list event” CTA
- Richer card-based directory homepage with filters
- Cleaner event detail and booking card layout
- Persisted light/dark theme

Organizer tools stay under `/dashboard`. We reuse existing Tailwind and Nuxt components rather than introducing a new CSS framework.

Reference: partner’s `floko-events` codebase (available locally under `blueprint/reference/floko-events/` and gitignored). Use it for UI and feature inspiration only. Port into the existing Nuxt + FastAPI stack.

## 8. Deployment - Where and how will this ship?

Production targets (from git history and GitHub Actions):

- **Backend**: Docker image built and pushed to Amazon ECR, then deployed to AWS ECS Express via the workflow in `.github/workflows/deploy-backend.yml` (runs on push to `main` when backend files change). Region `us-west-2`, service `ren-backend`.
- **Frontend**: Deployed to AWS Amplify.
- **Database**: PostgreSQL (production instance separate from the local Docker Compose Postgres).
- **Persistent storage**: required for `uploads/` (avatars and event images).

Known runtime needs:

- Backend: `uvicorn app.main:app`, health check `GET /health`
- Frontend: `nuxt build` then `node .output/server/index.mjs` (or `nuxt generate`)
- Env vars: `DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `FRONTEND_URL`, `BACKEND_CORS_ORIGINS`, `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_CURRENCY`, `EMAIL_ENABLED`, `SMTP_*`, `EMAILS_FROM_*`, `NUXT_PUBLIC_API_BASE`, `NUXT_PUBLIC_GOOGLE_MAPS_API_KEY`

## 9. Usage model and constraints (optional)

- Internet-facing: public event pages, real payments via Stripe.
- Real trust boundaries: auth and roles, event ownership and co-host permissions,
  Stripe webhook signature verification, file uploads, ticket check-in codes.