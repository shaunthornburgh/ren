# Feature: Luma-style hosting

**From build-plan:** feature 19
**Build attempt:** 1
**Branch:** feature/luma-style-hosting
**Status:** verified

## Goal

Any signed-in user can host. Registering creates the new user's personal
calendar in the same transaction, so they can create an event right away. The
`ORGANIZER` role no longer controls who can create calendars or events, or who
sees the dashboard. Ownership, co-host (manager), and admin checks on existing
resources stay exactly as they are.

## In scope

- Backend: replace `require_role(UserRole.ORGANIZER, UserRole.ADMIN)` with
  `get_current_active_user` on the only four endpoints that use it:
  `POST /calendars`, `GET /calendars/me`, `POST /events`, `GET /events/me`.
  `_assert_calendar_owned` still requires the event's calendar to belong to the
  caller (admins bypass, as now).
- Backend: `POST /auth/register` creates the user and their personal calendar
  in one commit. If calendar creation fails, the user is not created either.
- Frontend: dashboard pages need only a signed-in user (`auth` middleware).
  Delete the `organizer` middleware. The header shows the **Dashboard** link to
  every signed-in user. The **Admin** link stays admin-only.
- Update docstrings and comments that still say "Organizers (and admins) only".

## Out of scope

- Backfilling personal calendars for existing users. A user without a calendar
  sees the existing "No calendars yet" empty state and can now create one.
- Removing the `organizer` enum value, changing the admin role picker, or
  migrating stored roles. `organizer` stays a valid role with no gating effect.
- Changes to the seed data, which creates users directly rather than through
  registration.
- Any change to ownership, co-host, or admin-bypass rules on event or calendar
  management endpoints.
- Later features (refunds, payouts, privacy, and so on).

## Build loop

`workflow.stepReview` is `feature`: build every step, then stop once for review
of the whole feature. `workflow.checkpointCommits` is `disabled`, so make no
commits mid-feature. `/complete` creates the single feature commit.

## Build steps

- [x] **1. Open hosting on the backend.** In `backend/app/api/v1/calendars.py`
  and `backend/app/api/v1/events.py`, change the four `require_role(...)`
  dependencies to `get_current_active_user` and update their docstrings. Drop
  imports this leaves unused (`require_role`, and `UserRole` only if nothing
  else in the file uses it; the admin-bypass checks still do). Leave
  `require_role` in `deps.py`, because `admin.py` still uses it.
  **Done when:** signed in as a `customer`, `POST /calendars`,
  `GET /calendars/me`, `POST /events` on a calendar you own, and
  `GET /events/me` all succeed (checked through `/docs` or curl). `POST /events`
  on someone else's calendar still returns 403, and calls without a token still
  return 401.

- [x] **2. Create a personal calendar at registration.** Add a keyword-only
  `commit: bool = True` to `crud.user.create` and `crud.calendar.create`. When
  it is False, call `db.flush()` instead of `commit()` + `refresh()`, so the
  user's `id` is available without committing. Add
  `crud.calendar.create_personal(db, *, user)`. It builds a
  `CalendarCreate(name=<name>, is_public=True)` and calls `create(...,
  commit=False)`, which takes its slug from `_unique_slug` as now. In
  `register`, create the user with `commit=False`, call `create_personal`, then
  `db.commit()` and `db.refresh(user)` once. If anything raises, roll back with
  `db.rollback()`, so that neither row persists, and re-raise. Pending host
  invites are linked after that commit, as now.
  **Done when:** registering a new account returns 201 with the same
  `UserRead` shape as before. Afterwards, `GET /calendars/me` with that user's
  token returns exactly one calendar with the expected name and a unique slug.
  Registering twice with the same full name gives slugs `x` and `x-2`. A
  duplicate email still returns 409, and no calendar is created for it.

- [x] **3. Open hosting on the frontend.** Switch `definePageMeta` from
  `'organizer'` to `'auth'` on every `pages/dashboard/**` page that uses it.
  These are the dashboard index, the calendars index, the new calendar page,
  `calendars/[id]`, the new event page, and `events/[id]/index`. Delete
  `frontend/app/middleware/organizer.ts`. In `AppHeader.vue`, add the Dashboard
  link whenever `isAuthenticated` is true, and keep the admin check for the
  Admin link.
  **Done when:** `grep -rn "organizer'" frontend/app/pages frontend/app/middleware`
  returns no route-guard hits, and `npm run build` in `frontend` succeeds. As
  a newly registered customer, the header shows Dashboard, `/dashboard` loads
  without redirecting, `/dashboard/calendars` lists the personal calendar, and
  `/dashboard/events/new` preselects it and creates an event. A signed-out
  visit to `/dashboard` still redirects to `/login?redirect=/dashboard`.

## Files / areas

- `backend/app/api/v1/calendars.py`: `create_calendar` and
  `list_my_calendars` dependencies and docstrings.
- `backend/app/api/v1/events.py`: `create_event` and `list_my_events`
  dependencies and docstrings.
- `backend/app/api/v1/auth.py`: `register` creates the user and calendar in
  one transaction.
- `backend/app/crud/user.py`: `create(..., commit=True)`.
- `backend/app/crud/calendar.py`: `create(..., commit=True)` and
  `create_personal`.
- `backend/app/schemas/user.py`: `UserCreate` docstring, which is still
  accurate because the role stays `customer`.
- `frontend/app/pages/dashboard/**`: page middleware.
- `frontend/app/middleware/organizer.ts`: delete.
- `frontend/app/components/AppHeader.vue`: Dashboard link condition.

## Data / contracts

- No schema change and no migration. This uses the existing `calendars` table
  (`slug` unique, `is_public` default true, `owner_id` FK to `users` with
  CASCADE).
- Personal calendar name: `user.full_name` with whitespace trimmed when it is
  non-empty, otherwise `"Personal"`. Never derive the name or slug from the
  email address, because the slug is public in `/calendar/<slug>`. The slug
  comes from the name through the existing `_unique_slug`, for example
  `olivia-grant`, then `olivia-grant-2`. `is_public` is `true` and
  `description` and `image_url` are null. The owner can rename the calendar or
  make it private on the existing calendar edit page.
- Atomicity: the user row and the calendar row commit together. If two people
  register with the same name at the same instant, one slug insert can hit the
  unique constraint. That registration then fails with a 500 and nothing is
  persisted, so the person can simply retry. This is accepted rather than
  handled with retry logic.
- API contracts that do not change: the `POST /auth/register` request and
  `UserRead` response; the `CalendarRead` and `OrganizerEventRead` shapes; the
  401 for a missing or invalid token and the 403 for an inactive user (both
  from `get_current_active_user`); the 403 "You do not own this calendar." on
  `POST /events`.
- What changes: a customer who previously got 403 from the four endpoints now
  gets 2xx.
- Trust boundary: the owner of a new calendar or event always comes from the
  token (`current_user.id`), never from the request body. This matches the
  current code.

## Testing

No test runner is configured (AGENTS.md: "Test: none configured"), so do not
claim automated test coverage. Verify by hand against the running Compose
stack, using the Done-when checks: Swagger at http://localhost:8000/docs for
the backend, and the browser at http://localhost:3000 for the frontend. Run
`npm run build` for the frontend. Record only the checks that were actually
run.

## Notes for the AI

- The two places in `events.py` and `calendars.py` that check
  `current_user.role is not UserRole.ADMIN` are the admin bypass. Keep them.
- `crud.event_host.link_pending_for_user` runs after the registration commit,
  as now. Do not fold it into the new transaction.
- `OrganizerEventForm.vue` already defaults to the first calendar and blocks
  saving when there is none. No change is needed there.
- Pages that were organizer-gated are now reachable by co-host managers who
  have the `customer` role. The backend's manager and ownership checks still
  decide what they can see and change, so do not add frontend role checks.
- `blueprint/context/project-overview.md` still says only `organizer` owns
  calendars and events, and it uses the old feature numbering. Leave it alone
  in this feature. Run `/overview` separately.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":8571,"specSha256":"0e18cda8156161afa3a0bc58c7a8398ad4b7ef142a2f56dcc2b3b78ed7cfdb6e","branch":"refs/heads/feature/luma-style-hosting","head":"0c6f6fa1340f006d3ee794ac57e600ec529ad2fa","baseRef":"refs/heads/main","baseCommit":"af317deff08daebfce6c32ee7ae93c0c928afb3d","sourceTree":"d6fe78aaa2a6307689ea16dd313220e0a922e380","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** 0c6f6fa1340f006d3ee794ac57e600ec529ad2fa
**Base commit:** af317deff08daebfce6c32ee7ae93c0c928afb3d
**Base ref:** main
**Spec hash:** 0e18cda8156161afa3a0bc58c7a8398ad4b7ef142a2f56dcc2b3b78ed7cfdb6e
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-11-28T17:44:42Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-11-28T17:46:34Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `af317deff08daebfce6c32ee7ae93c0c928afb3d..0c6f6fa1340f006d3ee794ac57e600ec529ad2fa` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main 0c6f6fa`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (HEAD, merge base, and spec hash match the request; only review.md differed)
- `git diff af317de..0c6f6fa` (all 15 files): pass (reviewed in full)
- `git grep` for remaining `organizer` route guards, `require_role`/`UserRole` uses, stale "Organizers only" docstrings, and new U+2014: pass (none left; `require_role` still used by admin.py; `UserRole` still used by admin bypass checks)
- `curl` unauthenticated and invalid-token `GET /api/v1/calendars/me` and `GET /api/v1/events/me`: pass (401 each)
- Lint: unavailable (none configured)
- Tests: unavailable (none configured)
- `npm run build`: not run (writes build output; reviewer limited to read-only commands)

### Evidence

- Backend: the four endpoints now depend on `get_current_active_user`; owner still comes from `current_user.id`; `_assert_calendar_owned` and admin bypass checks unchanged (backend/app/api/v1/events.py:59, backend/app/api/v1/calendars.py:44,101).
- Register: user flush, personal calendar flush, single commit, rollback and re-raise on any exception, then `link_pending_for_user` after commit, as the spec requires (backend/app/api/v1/auth.py:44-54).
- Personal calendar name uses trimmed `full_name` or "Personal", never the email; `full_name` is already public through `display_name_for`, so no new exposure.
- Frontend: all seven `pages/dashboard/**` pages use `auth`; `organizer.ts` deleted; header shows Dashboard when `isAuthenticated`, Admin only for `admin`.
- build-plan.md renumbers only unbuilt features, consistent with its own rule.

### Findings

- F-08 [P2] open - Nameless registrations all probe one "personal-N" slug chain
- F-09 [P3] open - Max-length full name makes the second same-name registration fail

### Remaining risk

- No lint or test runner is configured, so there is no automated coverage of the register transaction or the opened endpoints.
- Frontend build and browser flows (Dashboard link, `/dashboard` redirect for signed-out users) were not run by the reviewer.
- Registration and authenticated 2xx paths were not exercised at runtime because they write data; they were verified by code reading only.
- Any signed-in user can now create paid ticket types and sell through the platform Stripe account with no vetting step; this follows the spec's intent, but payouts and abuse controls remain out of scope.
- The dashboard activity helper (`run-state.mjs`) was not run because this reviewer was limited to writing findings.md and review.md.

## Try it now

Run or do:

```bash
API=http://localhost:8000/api/v1; E="try$(date +%s)@example.com"
curl -s -X POST $API/auth/register -H "Content-Type: application/json" -d "{\"email\":\"$E\",\"password\":\"password123\",\"full_name\":\"Try Host\"}" -o /dev/null -w "%{http_code}\n"
T=$(curl -s -X POST $API/auth/login -H "Content-Type: application/json" -d "{\"email\":\"$E\",\"password\":\"password123\"}" | python3 -c "import sys,json;print(json.load(sys.stdin)[\"access_token\"])")
curl -s $API/calendars/me -H "Authorization: Bearer $T"
```

Expected:

`201`, then a list with one calendar: `"name":"Try Host"`, `"slug":"try-host"` (or `try-host-2` and so on if that slug is already taken), `"is_public":true`, and `owner_id` set to the new user.

This proves:

A brand-new customer account gets a personal calendar at sign-up and can list it without the organizer role.
