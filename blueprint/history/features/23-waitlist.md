# Feature: Waitlist

**From build-plan:** feature 23
**Build attempt:** 1
**Branch:** feature/waitlist
**Status:** verified

## Goal

When a ticket type sells out, a signed-in attendee can join its waitlist. When
tickets of that type come back (an unpaid order is released, a ticket is
refunded, or a host adds stock), everyone waiting is told by email and in the
notification bell, and whoever books first gets the ticket. Hosts see how many
people are waiting on each ticket type.

## In scope

Decisions confirmed with the user for this spec:

| Rule | Decision |
|---|---|
| Granularity | One waitlist per ticket type |
| When tickets free up | Notify everyone waiting on that type at once; first to book wins; nothing is held |
| Channel | Email with a link to the event, plus an in-app notification |
| Host view | Count of people waiting per ticket type; no names or emails |

Decisions made in this spec (reversible; flagged for review):

- **One notification per join:** telling someone removes them from the
  waitlist. If the type sells out again before they book, they can join again.
  This stops one person getting an email every time a single ticket frees up.
- **Who can join:** a signed-in, active user, for a ticket type with
  `quantity_available = 0` on a published event that hasn't started. Joining
  twice is a no-op (same 200 result).
- **When notifications go out:** after any change that leaves a ticket type
  with stock above 0 while people are waiting, on a published event that hasn't
  started. Cancelled, draft, or started events notify no one (their waiters
  stay listed and are removed only if they leave).
- **No duplicate emails under concurrency:** waiters are claimed with a single
  `DELETE ... RETURNING`, so two stock changes at once can't notify the same
  person twice.
- **Leaving:** a waiter can leave at any time.

## Out of scope

- Holding a ticket for the next person, a queue order, or waitlist positions.
- Waitlists for a whole event, or for events that have no ticket types.
- Showing waiters' names or emails to hosts, or messaging them.
- An "available again" notification for event-capacity changes (capacity
  isn't enforced today).
- Fixing the existing new-event email's unescaped HTML (pre-existing).

## Build loop

`workflow.stepReview` is `feature`: build all steps, then present one final
review packet. `workflow.checkpointCommits` is `disabled`: no per-step commits.
This work touches personal data (who is waiting) and sends email, so the
independent review gate applies (`when-sensitive`). `/complete` creates the
single feature commit.

## Build steps

- [x] **1. Data model and schema script.**
  Add `WaitlistEntry` (`backend/app/models/waitlist_entry.py`), register it in
  `models/__init__.py`, and add `NotificationType.WAITLIST_AVAILABLE`. Add
  `backend/scripts/add_waitlist.py`, which creates the table if missing and runs
  `ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'WAITLIST_AVAILABLE'`.
  **Done when:** the script runs twice without error, `\d waitlist_entries`
  shows the table and constraint, and `enum_range(NULL::notification_type)`
  includes `WAITLIST_AVAILABLE`.

- [x] **2. Join, leave and status API.**
  Add `crud/waitlist.py`, `schemas/waitlist.py` and `api/v1/waitlist.py`
  (registered in `main.py`) for join, leave, the signed-in user's entries for an
  event, and the managers' counts.
  **Done when:** an in-process TestClient harness shows: joining a sold-out type
  returns 200 and appears in `/waitlist/me`; joining twice keeps one entry;
  joining a type with stock, a type from another event, a cancelled, draft or
  started event gets 400 or 404 as specified; signed out gets 401; leaving
  returns 204 and is idempotent; a manager gets counts per type; a non-manager
  gets 403.

- [x] **3. Notify when tickets come back.**
  Add `crud.waitlist.claim_available` (one `DELETE ... RETURNING` per call for
  the given ticket types that now have stock, on published, not-yet-started
  events). It creates one in-app notification per claimed waiter and returns an
  email batch. Call it, then queue `email.send_waitlist_emails`, after:
  - the Stripe webhook releases an order (session expired or payment failed),
  - `refund_order_for_event` (host and buyer refunds),
  - `PUT /events/{id}/ticket-types/{tt_id}` when it leaves stock above 0.
  **Done when:** the harness shows: releasing a pending order, refunding a
  ticket, and raising a ticket type's quantity each notify every waiter on that
  type once (one email each, one notification each) and empty its waitlist;
  waiters on other types are untouched; a second stock change notifies no one;
  a cancelled or started event notifies no one; two claims at once notify each
  person once; the email escapes HTML in titles and names and links to
  `{FRONTEND_URL}/events/{id}`.

- [x] **4. Frontend.**
  - Event page: a sold-out ticket type shows "Join waitlist" instead of the
    stepper (signed-out users go to login with a redirect back). Once joined it
    shows "You're on the waitlist" and "Leave". Status comes from
    `/waitlist/me`, loaded when signed in. Errors show in a `role="alert"` line
    next to that type.
  - Dashboard Registration tab: each ticket type row in `TicketTypeManager`
    shows "N waiting" when N > 0.
  - Notifications list: a `waitlist_available` notification opens its event,
    the same as `event_published`.
  - `types/api.ts` gains the new types and notification value.
  **Done when:** `npm run build` passes and curl of the event page and dashboard
  route on the running dev server returns 200. Browser click-through is not run
  unless the user asks.

- [x] **5. Review repairs (F-27, F-28).**
  - F-27: the in-app notification title is capped at `Notification.title`'s
    255 characters, so a long event title can't make the claim fail.
  - F-28: `notify_waitlist` catches any failure, rolls back, and logs the
    ticket type ids and error type only, so a completed refund, release or
    stock change still returns success.
  **Done when:** the harness still passes, plus checks that a 255-character
  event title notifies with a 255-character title, and that a refund and a
  stock change still return 200 when the claim raises.

## Files / areas

- Backend: `models/waitlist_entry.py` (new), `models/notification.py`,
  `models/__init__.py`, `schemas/waitlist.py` (new), `crud/waitlist.py` (new),
  `crud/__init__.py`, `api/v1/waitlist.py` (new), `api/v1/payments.py`
  (webhook release branch), `api/v1/orders.py` (`refund_order_for_event`),
  `api/v1/tickets.py` (`update_ticket_type`), `core/email.py`
  (`WaitlistEmail`, `send_waitlist_emails`), `main.py`,
  `scripts/add_waitlist.py` (new).
- Frontend: `pages/events/[id].vue`, `components/TicketTypeManager.vue`,
  `pages/notifications.vue` (only if it filters by type), `types/api.ts`.

## Data / contracts

**`waitlist_entries`**

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `ticket_type_id` | FK ticket_types, `ON DELETE CASCADE`, indexed | |
| `user_id` | FK users, `ON DELETE CASCADE`, indexed | |
| `created_at` | timestamptz, server default now | |

Unique (`ticket_type_id`, `user_id`).

**`notification_type`** gains `WAITLIST_AVAILABLE` (member names are stored).
The notification has `title` "Tickets available: {event title}", `message`
"{ticket type name} tickets are available again. Book soon, they go to whoever
books first.", and `event_id` set.

**Routes** (all under `/api/v1`):

| Method and path | Who | Result |
|---|---|---|
| `POST /events/{id}/ticket-types/{tt_id}/waitlist` | signed in | 200 `{ticket_type_id}`; 404 unknown event or type not on this event; 400 "Tickets are still available for this ticket type." / "This event isn't open for bookings." (cancelled, draft or started) |
| `DELETE /events/{id}/ticket-types/{tt_id}/waitlist` | signed in | 204, also when not on the list; 404 unknown event or type |
| `GET /events/{id}/waitlist/me` | signed in | 200 `{ticket_type_ids: int[]}` |
| `GET /events/{id}/waitlist` | managers | 200 `[{ticket_type_id, waiting}]` for types with waiters |

The caller is always the token's user; no route accepts a user id.

**Email:** subject "Tickets available: {event title}"; text and HTML bodies name
the ticket type, say tickets go to whoever books first, and link to
`{FRONTEND_URL}/events/{id}`. All interpolated text is HTML-escaped. Sending
never raises; failures are logged with counts only.

## Testing

No test runner is configured. Use an in-process FastAPI TestClient harness in
the session scratchpad, as for earlier features, with Stripe and email stubbed.
Create throwaway events, ticket types and orders and delete them afterwards.
Also run the schema script twice,
`docker exec ren-backend python -m compileall -q app scripts`, and
`docker compose exec frontend npm run build`. Curl the event page and dashboard
route on the running dev server. Do not start a dev server.

## Implementation record

- **Data:** `WaitlistEntry` model; `NotificationType.WAITLIST_AVAILABLE`.
  `scripts.add_waitlist` ran twice on the dev database without error.
- **API:** `crud.waitlist` (`join` uses `INSERT ... ON CONFLICT DO NOTHING`;
  `claim_available` splits into `_claim_waiters`, the single
  `DELETE ... RETURNING`, and `_notify`, which adds in-app notifications and
  builds one `WaitlistEmail` batch per type). Routes in `api/v1/waitlist.py`,
  plus `notify_waitlist`, called after the webhook release, after
  `refund_order_for_event`, and after `update_ticket_type`.
- **Email:** `build_waitlist_email` escapes all interpolated text;
  `send_waitlist_emails` builds and sends each message inside a `try`.
- **Frontend:** sold-out ticket types on a published, upcoming event show
  "Join waitlist" / "You're on the waitlist" + "Leave" with a per-type
  `role="alert"` error; `TicketTypeManager` shows "N waiting" and reloads
  counts after a save; `NotificationType` gains `waitlist_available` (the
  notifications page already opens any notification's event).
- **Checks run:** in-process harness (`waitlist_check.py` in the session
  scratchpad) 27/27 PASS with Stripe and email stubbed, including the real
  webhook route, a buyer refund, a host stock raise, and a three-thread claim
  race; Feature 20 refund harness (45 PASS) and Feature 22 discount harness
  (ALL PASS) rerun as regressions; `compileall` OK; `npm run build` complete;
  curl of `/events/105`, `/dashboard/events/105` and `/notifications` returned
  200, and both signed-out waitlist API reads returned 401. No browser
  click-through was run.
- **Review repairs (step 5):** F-27 caps the notification title at 255
  characters; F-28 makes `notify_waitlist` log and swallow failures. Harness
  rerun 30/30 PASS (three new checks); `compileall` OK. F-29 (P3) left open
  for a user decision.

## Notes for the AI

- Follow existing patterns: `load_manageable_event` for the count route,
  `crud.notification.notify_new_event` for in-app fan-out plus an email batch,
  background tasks for email, schema scripts with `IF NOT EXISTS`.
- Notify after the stock change commits, never inside the locked refund or
  release transaction.
- Render names and titles with normal Vue interpolation (no `v-html`).
- The event page loads its data in the browser only (`server: false`), so curl
  can't see the waitlist buttons.
- Production must run `python -m scripts.add_waitlist` before deploying.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":11434,"specSha256":"e6a0c5cba5b3b32e89dd53929f511e4d77b4165a828a91059fbd78ea97cfe4d1","branch":"refs/heads/feature/waitlist","head":"2c6dfd5c0cd4d02293ae174128b149e387604408","baseRef":"refs/heads/main","baseCommit":"15bda0d67035d5c6c8badeb2218c2cb56eddceff","sourceTree":"fa84d32e84485b52fc6b37274a5c11d0ea3ab639","landing":"local-merge","absentOptional":[]} -->

## Findings

### 23/F-27 [P1] closed - A long event title makes every waitlist claim fail after the stock change has committed

**File:** backend/app/crud/waitlist.py:129 (called through `notify_waitlist` at backend/app/api/v1/orders.py:88, backend/app/api/v1/payments.py:156 and backend/app/api/v1/tickets.py:94)
**Found:** 2026-12-14 by /audit independent (scope: current; lens: quality, security)
**Why it matters:** `Notification.title` is `String(255)` and event titles may be up to 255 characters (backend/app/schemas/event.py:72), but the waitlist title is `"Tickets available: " + event.title`, up to 274 characters. For any event titled over 236 characters with waiters, the `claim_available` commit raises `DataError` (StringDataRightTruncation; reproduced with a rolled-back flush against the dev database). `notify_waitlist` runs after the refund, release or stock update has already committed, so the exception escapes the route: a host or buyer refund returns 500 after Stripe refunded and the tickets were cancelled, and FastAPI drops the queued refund email, because background tasks never run on an error response. A retry then gets 409 "already refunded". `PUT /ticket-types/{id}` returns 500 after saving. The Stripe webhook returns 500, so Stripe keeps retrying, and every retry fails the same way. The waiters are never notified, which breaks the feature's core contract for that event.
**Suggested fix:** Cap the title at the column length when building it (for example `f"Tickets available: {event.title}"[:255]`). The email subject has no such limit. Pair it with F-28 so a notify failure can't fail the committed operation. No current requirement is lost.
**Resolution:** Fixed in step 5: the notification title is sliced to `TITLE_MAX` (255) in `crud.waitlist._notify`. Harness: a 255-character event title with a waiter now returns 200 on a stock raise and stores a 255-character title (it returned 500 before). Closed 2026-12-14 by /audit independent (Phase B, fresh subagent): `crud/waitlist.py` `_notify` builds the title as `f"Tickets available: {event.title}"[:TITLE_MAX]` with `TITLE_MAX = 255`, matching `Notification.title` `String(255)` (character-length slice, same unit as Postgres VARCHAR). A rolled-back probe against the dev database with a 255-character event title, stock 1 and one waiter stored a 255-character `WAITLIST_AVAILABLE` notification, emptied the waitlist and queued one email batch; nothing persisted. `message` is `Text`, so the ticket type name cannot overflow it. No new defect introduced.

### 23/F-28 [P2] closed - A waitlist notify failure turns a completed refund, release or stock change into an error

**File:** backend/app/api/v1/waitlist.py:18 (`notify_waitlist`, unguarded at backend/app/api/v1/orders.py:88, backend/app/api/v1/payments.py:156 and backend/app/api/v1/tickets.py:94)
**Found:** 2026-12-14 by /audit independent (scope: current; lens: quality)
**Why it matters:** The spec says to notify only after the stock change commits, so that the waitlist stays separate from the money path. But any exception from `claim_available` still propagates out of the route, and the refund email that was queued before it is dropped (see F-27). Apart from F-27, a likely trigger is a deploy that skips `scripts.add_waitlist`. `create_all` creates the `waitlist_entries` table on startup, so joins succeed, but the `WAITLIST_AVAILABLE` enum label is missing, so every claim with waiters fails. Every refund on a waitlisted type would then return 500 after the money moved, and the webhook would retry repeatedly. Transient DB errors have the same effect. The claim's delete is rolled back, so no waiter is lost, but the caller sees a failure for an operation that succeeded.
**Suggested fix:** In `notify_waitlist`, wrap `claim_available` in `try/except Exception`, then `db.rollback()` and log the ticket type ids and the error type only. Waiters stay listed and are picked up by the next stock change. This matches the house "notifications are best-effort" rule for email. No current requirement is lost.
**Resolution:** Fixed in step 5: `notify_waitlist` wraps the claim in `try/except`, rolls back, and logs the ticket type ids and error type only. Harness: with the claim forced to raise, a stock change and a buyer refund both still return 200. Closed 2026-12-14 by /audit independent (Phase B, fresh subagent): `api/v1/waitlist.py` `notify_waitlist` wraps only `claim_available` in `try/except Exception`, rolls back, logs sorted ticket type ids and the exception class name only, and returns without queuing email. All three callers (`orders.py` refund, `payments.py` webhook release, `tickets.py` update) call it after their own commit, and the refund email data is built before it, so the queued refund email still runs on the 200 response. Probe with the claim forced to raise: no exception escaped, no task queued, session still usable. Callers read their returned ORM objects after the rollback, which reloads them in the same open session. No new defect introduced.

## Independent review

**Status:** passed
**Target commit:** 2c6dfd5c0cd4d02293ae174128b149e387604408
**Base commit:** 15bda0d67035d5c6c8badeb2218c2cb56eddceff
**Base ref:** main
**Spec hash:** e6a0c5cba5b3b32e89dd53929f511e4d77b4165a828a91059fbd78ea97cfe4d1
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-14T01:54:10Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-14T01:57:01Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `15bda0d67035d5c6c8badeb2218c2cb56eddceff..2c6dfd5c0cd4d02293ae174128b149e387604408` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (HEAD equals target, merge base equals base, spec hash matches, only review.md and findings.md dirty)
- `docker exec ren-backend python -m compileall -q app scripts`: pass
- `docker compose exec -T frontend npm run build`: pass (build complete)
- Rolled-back probe piped to `docker exec -i ren-backend python -` (F-27 255-character title claim, F-28 forced claim failure): pass; all writes rolled back and verified absent
- `curl` signed-out `GET /api/v1/events/1/waitlist/me`, `GET /api/v1/events/1/waitlist`, `POST /api/v1/events/1/ticket-types/1/waitlist`: pass (401 each)
- Test runner: unavailable (none configured)
- Linter: unavailable (none configured)

### Evidence

- Reviewed the full `15bda0d..2c6dfd5` delta: `backend/app/api/v1/{orders,payments,tickets,waitlist}.py`, `backend/app/core/email.py`, `backend/app/crud/{__init__,waitlist}.py`, `backend/app/models/{__init__,notification,waitlist_entry}.py`, `backend/app/schemas/waitlist.py`, `backend/app/main.py`, `backend/scripts/add_waitlist.py`, `frontend/app/components/TicketTypeManager.vue`, `frontend/app/pages/events/[id].vue`, `frontend/app/types/api.ts`, plus callers `crud/order.py` (`release`, `refund_for_event`, `_apply_refund`) and `api/v1/events.py` cancellation paths.
- Routes match the spec contract: caller is always `current_user`, nested ticket type checked against the path event, counts gated by `load_manageable_event`, no names or emails exposed to hosts.
- Claim is a single `DELETE ... RETURNING` filtered to in-stock types on published, not-yet-started events; notifications are added in the same transaction; emails are plain dataclasses sent from a background task, HTML-escaped, never raising.
- Every stock-increase path in the delta's scope (webhook release, `refund_order_for_event`, `PUT` ticket type) calls `notify_waitlist` after its commit; the event-cancellation job's direct refunds and releases target cancelled events, which notify no one by spec.
- F-27 and F-28 repairs confirmed in code and by a rolled-back dev-database probe; both closed.

### Findings

- F-27 [P1] closed
- F-28 [P2] closed
- F-29 [P3] open (unchanged, awaiting user decision)
- No new findings

### Remaining risk

- No test runner or linter is configured; the builder's TestClient harness lives outside the repository and was not rerun here.
- Check was not required and was not run; no browser click-through of the join, leave, or dashboard count UI.
- Real Stripe webhook delivery and SMTP email delivery not exercised (containers cannot reach api.stripe.com).
- Production must run `python -m scripts.add_waitlist` before deploy; if skipped, claims fail and are now logged and swallowed (F-28), so waiters are silently not notified until the script runs.
