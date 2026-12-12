# Feature: Refunds and cancellations

**From build-plan:** feature 20
**Build attempt:** 1
**Branch:** feature/refunds-and-cancellations
**Status:** verified

## Goal

Paid tickets can be refunded through Stripe. A host or admin can refund any
guest's order for their event. An attendee can refund their own order for an
event until it starts. Cancelling an event refunds every paid order for it
automatically and emails each holder. Refunded tickets stop working at the door
and go back on sale.

## In scope

Decisions confirmed with the user for this spec:

| Rule | Decision |
|---|---|
| Who can refund | Event managers (creator, accepted manager co-host, admin) for any paid order on their event; the buyer for their own order |
| Attendee cutoff | Before the event's `start_datetime`, and only if none of that order's tickets for the event is checked in (`used`) |
| Host limits | None on timing or check-in: a host may refund after start and after check-in |
| Refund unit | Whole order, scoped to one event: every non-cancelled ticket for that event in the order. No per-ticket or partial-amount refunds |
| Inventory | Refunded tickets are restocked to their ticket type (`quantity_available += n`) |
| Event cancellation | All paid orders for the event are refunded through Stripe, their tickets cancelled, and holders emailed. Pending orders are released. New orders are rejected |
| Un-cancel | An event cannot leave `cancelled` once any of its tickets has been refunded |

- Data: `refunded` order status, `refunded_amount` and `refunded_at` on orders, plus a schema script
- Stripe refund wrapper and one idempotent refund function in the CRUD layer
- Host refund endpoint and a Refund action in the dashboard guest list
- Attendee refund endpoint and a Refund action in My Tickets
- Refund email to the buyer, with a cancellation variant
- Event cancellation side effects, triggered when an event moves to `cancelled` from the dashboard form or the admin events page (both use `PUT /events/{id}`)
- Analytics: revenue excludes refunded tickets, and order counts include `refunded`

## Out of scope

- Handling refunds made in the Stripe Dashboard (`charge.refunded` webhooks)
- Refund policies set by hosts, partial or per-ticket refunds, and refund reasons
- Blocking orders on `draft` events (existing behavior, unchanged)
- In-app notifications for refunds (notifications stay `event_published` only)
- Payouts (24), invoices (25), and any money flow beyond refunding the original payment

## Build loop

`workflow.stepReview` is `feature`, so build every step, then stop once for
review at the end. `workflow.checkpointCommits` is `disabled`; `/complete`
makes the only commit. No test runner is configured, so verify each step with
the running app (`docker compose up`), `http://localhost:8000/docs`, Stripe test
mode, and `docker compose exec frontend npm run build` for frontend steps.

## Build steps

- [x] **1. Refund data model.** Add `OrderStatus.REFUNDED = "refunded"`.
  Add `Order.refunded_amount` (`Numeric(10, 2)`, not null, default 0) and
  `Order.refunded_at` (`DateTime(timezone=True)`, nullable). Add
  `backend/scripts/add_order_refunds.py`: `ALTER TYPE order_status ADD VALUE IF
  NOT EXISTS 'REFUNDED'`, which stores the member name the same way the existing
  labels do (`PENDING`, `PAID`, `CANCELLED`), and add both columns `IF NOT
  EXISTS`. Expose `refunded_amount` and `refunded_at` on `OrderRead`. Add
  `'refunded'` to `OrderStatus` and the new fields to `Order` in
  `frontend/app/types/api.ts`.
  *Done when:* the script runs twice without error;
  `select enum_range(null::order_status)` includes `REFUNDED`; `GET
  /api/v1/my-orders` returns `refunded_amount: "0.00"` and `refunded_at: null`
  on existing orders; the frontend build passes.

- [x] **2. Host refund, end to end.**
  - `core/stripe.py`: `create_refund(*, payment_intent_id, amount, idempotency_key, metadata)` calls `stripe.Refund.create` with `amount` in minor units (reuse `_to_minor_units`). It raises `StripeNotConfiguredError` when no key is set.
  - `crud/order.py`: `refund_for_event(db, *, order_id, event_id) -> RefundResult`. A `RefundResult` holds the order, the amount, and the cancelled ticket codes.
  - Errors: `OrderNotFoundError`, `OrderNotRefundableError` (with a sentence message), and Stripe errors, which propagate.
  - `core/email.py`: `RefundEmail` dataclass (to, buyer name, event title, amount, `event_cancelled: bool`) and `send_refund_email`. Like the other email helpers, it never raises.
  - Endpoint `POST /api/v1/events/{event_id}/orders/{order_id}/refund`, for event managers via `load_manageable_event`. It returns `RefundRead {order_id, event_id, amount_refunded: Decimal, order_status}` and queues the refund email.
  - Errors: 404 when the order has no tickets for this event; 409 when nothing for this event is refundable; 503 when Stripe is not configured; 502 when Stripe fails, with no state changed.

  *Done when:* in Stripe test mode, refunding a paid order through `/docs` shows the refund in the Stripe test dashboard. The order is `refunded`, its tickets for the event are `cancelled`, and stock is back up by the ticket count. Scanning a refunded code at check-in returns the existing "cancelled" 409. A second call returns 409, and Stripe shows no second refund. The refund email is logged to the backend console. A caller who is not a manager gets 403.

- [x] **3. Guest list refund action.** `get_event_guests` also loads
  `Order.tickets`. A guest row's `status` is `refunded` when the order has a
  `refunded_amount > 0` and every one of its tickets for this event is
  `cancelled`; otherwise it is the order's status. `GuestList.vue` adds a
  `refunded` badge style and a **Refund** button on `paid` rows. The button asks
  with `confirm()`, as other destructive actions do, shows a busy state, then
  refetches. On error it shows the API `detail` inline next to the row, in an
  `aria-live="polite"` region.
  *Done when:* on `/dashboard/events/[id]`, refunding a paid guest flips the
  badge to `refunded` and removes the button; a forced error (Stripe key unset)
  shows the 503 message next to the row; the frontend build passes.

- [x] **4. Attendee self-refund.** `POST /api/v1/orders/{order_id}/refund` with
  body `{event_id: int}`, for the signed-in buyer only. Someone else's order
  returns 404. The endpoint returns 409 when the event has started (`now >=
  start_datetime`, UTC-aware) or when any of the order's tickets for the event is
  `used`. Otherwise it calls `refund_for_event`, returns `RefundRead`, and
  queues the email.
  `my-tickets.vue` shows a **Refund** button on a `paid` order for each event
  that hasn't started and has no checked-in tickets. The page has the start time
  from the order's tickets and ticket types; confirm during build what it
  already loads. If start times are missing, add the smallest needed field to
  `TicketRead`. The button asks with `confirm()`, then refetches. Show the
  refunded amount and a `refunded` badge on refunded orders; their cancelled
  tickets already render as "Cancelled".
  *Done when:* a buyer refunds a future event's order from My Tickets; the API
  rejects a past event and a checked-in order with 409, and another user's order
  with 404; the frontend build passes.

- [x] **5. Event cancellation.**
  - `crud.order.create` rejects ticket types whose event is `cancelled` with a new `EventNotOnSaleError`, mapped to 409 in `orders.py`.
  - `update_event`: when the status moves from anything else to `cancelled`, it commits the status, then schedules a background job. The job opens its own `SessionLocal` session.
  - The job first handles pending orders for the event. For each one with a `stripe_session_id`, it calls `stripe.checkout.Session.expire`, logging and continuing on error. It then calls `crud.order.release`.
  - Next, it calls `refund_for_event` for each paid order with non-cancelled tickets for the event. Each order is its own try/except, so one Stripe failure is logged and does not stop the rest.
  - Finally, it sends a cancellation-variant `RefundEmail` for each successful refund.
  - `update_event` rejects moving a `cancelled` event to any other status with 409 ("Ticket holders have been refunded, so this event can't be reinstated.") when any ticket of the event is `cancelled`.
  - The confirm text in `OrganizerEventForm.vue` and `admin/events.vue` says that all paid orders will be refunded and holders emailed.

  *Done when:*
  - Cancelling an event with two paid orders and one pending order in test mode refunds both paid orders in Stripe, releases the pending order, and logs two cancellation emails.
  - Ordering from that event returns 409.
  - Setting it back to `published` returns 409.
  - An order whose Stripe refund failed stays `paid` and can be refunded again from the guest list.

- [x] **6. Analytics.** In `_ticket_type_stats`, revenue becomes the sum of
  `unit_price` over non-cancelled tickets on `paid` orders. Join
  `OrderItem` on `(order_id, ticket_type_id)`. `OrderStatusCounts` adds
  `refunded`, shown in `EventAnalytics.vue` and the frontend type.
  *Done when:* after one refund on an event, its analytics revenue drops by the
  refunded amount, `sold` drops by the ticket count, and `orders.refunded` is 1;
  the frontend build passes.

- [x] **7. Repair independent-review findings (F-10, F-11, F-12, F-14, F-15).**
  - **F-10:** the cancellation job releases a pending order only after its Checkout Session expired, or when it has none. Each pending order is isolated in its own try/except. `release` and `fulfill` lock with `populate_existing`.
  - **F-11:** `refund_for_event` locks the event's ticket rows (`FOR UPDATE OF tickets`, `populate_existing`) before the self-service check and the Stripe call.
  - **F-12:** the locked order select uses `populate_existing`.
  - **F-14:** only `AlreadyRefundedError` is skipped silently.
  - **F-15:** the frontend `OrderRead` type declares `events`.
  - F-13 (P3, idempotency key replay) is left open for a user decision.
  *Done when:* the harness passes all prior checks, plus an unexpirable session leaving its order pending and ticket rows proven locked during the Stripe call; the backend compiles and the frontend build passes.

- [x] **8. Repair re-review findings (F-16, F-17).**
  - **F-16:** ticket-type locks in `create`, `release` and `refund_for_event` re-read rows with `populate_existing`.
  - **F-17:** the cancellation job share-locks the event and re-checks `cancelled` before each order, and stops otherwise. `update_event` locks the event `FOR UPDATE` before the reinstate guard.

  *Done when:* the harness shows a concurrent sale during a refund is preserved, a reinstatement is blocked while a refund is in flight, and a job started after reinstatement refunds nothing, with all prior checks passing; the backend compiles and the frontend build passes.

- [x] **9. Repair third-review findings (F-18, F-19).**
  - **F-18:** `crud.order.lock_pending` locks a pending order. The checkout-session endpoint holds that lock through the Stripe call and the commit, and returns 409 for a cancelled event. The cancellation job locks each order before reading its session, through expire and release. `fulfill` logs payments that arrive for cancelled orders.
  - **F-19:** the refund and cancellation-job functions are split into private helpers. Behaviour is unchanged.

  *Done when:* the harness shows the order locked during the job's expire call, a 409 for checkout on a cancelled event, the late-payment warning logged, and normal checkout still working, with all prior checks passing; the backend compiles and the frontend build passes.

## Files / areas

- Backend:
  - models `order.py`
  - schemas `order.py`, `guest.py`, `event.py` (`OrderStatusCounts`)
  - crud `order.py`, `event.py`
  - core `stripe.py`, `email.py`
  - api `events.py`, `orders.py`
  - new `backend/scripts/add_order_refunds.py`
- Frontend:
  - `types/api.ts`
  - `components/GuestList.vue`, `EventAnalytics.vue`, `OrganizerEventForm.vue`
  - `pages/my-tickets.vue`, `pages/admin/events.vue`

## Data / contracts

- **Postgres enums store member names.** The new label is `REFUNDED`, and the API value is `refunded`.
- **`refund_for_event` steps:**
  1. Lock the order `FOR UPDATE`. This matches `release`/`fulfill`: order first, then ticket types ordered by id.
  2. Require the order to be `paid` and to have at least one non-cancelled ticket whose ticket type belongs to `event_id`.
  3. Compute the amount as the sum of each such ticket's `OrderItem.unit_price`.
  4. If the amount is above 0, require `stripe_payment_intent_id`; without it the order is not refundable (409). Call Stripe with idempotency key `refund-order-{order_id}-event-{event_id}` and metadata `order_id` and `event_id`.
  5. If the amount is 0 (free tickets), skip Stripe.
  6. Only after Stripe succeeds:
     - cancel the tickets
     - restock the ticket types
     - `refunded_amount += amount`
     - `refunded_at = now()`
     - set status to `refunded` if the order has no non-cancelled tickets left
  7. Commit. On any exception, roll back.
- **Idempotency.** The row lock prevents double refunds from concurrent clicks. The Stripe idempotency key covers a retry after a commit failure.
- **Orders spanning several events.** Refunds are per event, so the order stays `paid` while it still has tickets for another event.
- **`RefundRead`:** `{order_id: int, event_id: int, amount_refunded: Decimal, order_status: OrderStatus}`.
- **Errors.** `HTTPException` with a one-sentence `detail`, following the existing routes.
- **Emails.**
  - Subject: "Refund for {event title}", or "{event title} has been cancelled" for the cancellation variant.
  - Body: the amount in `STRIPE_CURRENCY`, and a note that the card refund can take 5–10 business days.
  - Text and HTML follow the existing builders. Event titles are escaped in the HTML, as `build_order_confirmation` does.

## Testing

No test runner is configured (see `AGENTS.md`), so this feature adds no
automated tests. Evidence is manual and must be recorded as run:

- Stripe test mode with the Stripe CLI forwarding webhooks
- `/docs` API calls for the 403, 404 and 409 paths
- check-in scan of a refunded code
- the frontend build

Don't claim any live Stripe evidence that wasn't run.

## Implementation record

Deviations from the spec, all narrower or more accurate than the original wording:

- **Guest row status.** A guest row shows `refunded` when `refunded_at` is set (instead of `refunded_amount > 0`) and all of the order's tickets for the event are cancelled. This keeps free orders correct, because their refunded amount stays 0.
- **My Tickets data.** `OrderRead` gains `events: [{event_id, title, start_datetime, can_refund}]`, filled only by `GET /my-orders`, as step 4 allowed. `can_refund` uses the same rule (`crud.order.self_refund_block_reason`) that the attendee endpoint checks under the order lock.
- **Refund email variant.** The cancellation wording follows the event's status, so a host retrying a failed refund on a cancelled event sends the cancellation email.
- **Error messages.** A second refund returns 409 "This order has already been refunded."

Evidence (2026-12-12):

- **Stripe access.** Neither the dev container nor the host can reach `api.stripe.com` from this environment. No live Stripe test-mode refund was run.
- **In-process checks.** A FastAPI TestClient script ran against the real DB with only `create_refund` and `expire_checkout_session` stubbed, and all 37 checks passed. The script is at `/private/tmp/claude-501/s/134324148313/scratchpad/refund_check.py`.
  - Step 2: 403, 404, 502 with nothing changed, 200, the amount, the idempotency key, tickets cancelled, restock, 409 with no second Stripe call, check-in rejection, and the `/my-orders` fields.
  - Step 3: guest status.
  - Step 4: 404 and 409 paths, and `can_refund`.
  - Step 5: on a throwaway event, two refunds, one failure left paid then retried, pending released and session expired, 409 on new orders and on reinstating, and the emails.
  - Step 6: revenue, sold, the refunded count, and the dashboard match.
  - All test data was removed afterwards.
- **Migration.** `scripts.add_order_refunds` ran twice; `enum_range` now includes `REFUNDED`.
- **Builds.** `docker exec ren-backend python -m compileall -q app scripts` passed, and so did `docker compose exec frontend npm run build`.
- **Not run.** No UI was checked in a browser.
- **Repair rerun (step 9).** The harness passed all checks, including the F-18 assertions and normal checkout. Test data was removed, and the frontend build passed.
- **Repair rerun (step 8).** The harness passed all checks, including the F-16 and F-17 assertions. Test data was removed, and the frontend build passed.
- **Repair rerun (step 7).** The harness passed all checks, including the new F-10 and F-11 assertions. Test data was removed, `compileall` passed, and the frontend build passed.

## Notes for the AI

- **Trust boundaries.**
  - The buyer comes from `current_user`, never the body.
  - The host path goes through `load_manageable_event`.
  - Every order lookup checks that the order has tickets for the event in the path.
- **Locking.** Holding the order row lock during the Stripe call is intended: it serializes refunds for one order.
- **Remaining race.** A buyer can complete Checkout just as an event is cancelled. The webhook then fulfils a pending order on a cancelled event. The session expire call narrows this window; write a log line in `fulfill` when the event is cancelled, but don't auto-refund there. Mention this in the review.
- **Background job logging.** The cancellation job must not log ticket codes or emails. Log order ids and the Stripe error type only.
- **Keep it simple.** Reuse `_to_minor_units`, `release`, `confirm()`, and the existing badge styles. Add no new dependency, settings, or table.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":17988,"specSha256":"cdf54c1a821c37126995eee491faea7af6f5be6169cad18e24330a52b6d24e81","branch":"refs/heads/feature/refunds-and-cancellations","head":"b626d4ef92ba8153f768cb1bf76e5df2a0868508","baseRef":"refs/heads/main","baseCommit":"57578c953455d7026790f3c14981c9989715511e","sourceTree":"279a9aa5230a2914682a0b7c085666fcddef710a","landing":"local-merge","absentOptional":[]} -->

## Findings

### 20/F-10 [P1] closed - Cancellation job releases pending orders even when their Checkout Session could not be expired

**File:** backend/app/api/v1/events.py:162 (expire attempt at backend/app/api/v1/events.py:152-161)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security, quality)
**Why it matters:** `_settle_cancelled_event` calls `crud.order.release` for every pending order whether or not `expire_checkout_session` succeeded. Stripe refuses to expire a session that has already completed, and any `StripeError` (or a missing key) leaves the session payable. In both cases the order is set to CANCELLED and its stock returned. When the buyer's payment then lands, the `checkout.session.completed` webhook calls `fulfill`, which returns early for any non-PENDING order (backend/app/crud/order.py:377-379). The result is a buyer who has been charged but has no tickets, no refund, and no in-app way to get one: `refund_for_event` accepts only PAID orders, so the host cannot refund it from the guest list, and the new "needs a refund" warning in `fulfill` never fires. There is also a stale-read variant. The job preloads the order with `crud.order.get`, and `release` re-selects it `FOR UPDATE` without `populate_existing`, while `SessionLocal` uses `expire_on_commit=False`. If the webhook fulfils the order during the expire call, `release` still sees the cached PENDING status. It then overwrites PAID with CANCELLED and restocks inventory for tickets that were already issued. Separately, `release` is not wrapped in try/except, so a single DB error there aborts the whole job before any paid order is refunded.
**Suggested fix:** Release only after `expire_checkout_session` succeeds, or when the order has no `stripe_session_id`. On failure, log the error and leave the order PENDING. The Stripe webhook will then either release it (`expired`) or fulfil it, so it becomes PAID, logged, and refundable from the guest list. Read `stripe_session_id` with a scalar query, or add `.execution_options(populate_existing=True)` to the locked select in `release`, as `crud.ticket.check_in` already does. Wrap each pending order in its own try/except, as the refund loop does. This narrows the spec's literal "log and continue, then release" wording. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 7). `_settle_cancelled_event` releases a pending order only after its Checkout Session expired or when it has none. On expiry failure the order stays pending for the webhook. Each pending order has its own try/except. `release` and `fulfill` lock with `populate_existing=True`. Harness check: an unexpirable session leaves the order PENDING.
Closed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: backend/app/api/v1/events.py:150-174 now `continue`s on any expire failure before `release`, each pending order has its own try/except, and `release` (backend/app/crud/order.py:436-442) locks the order with `populate_existing`, so a webhook-paid order is seen as PAID and left alone. Original defect gone; the repair adds no new defect. The separate ticket-type staleness on the same path is recorded as F-16.

### 20/F-11 [P1] closed - Self-service refund can cancel a ticket that is checked in during the Stripe call

**File:** backend/app/crud/order.py:518 (ticket write at backend/app/crud/order.py:554)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security)
**Why it matters:** The spec says a buyer may refund only if no ticket for the event is checked in. `refund_for_event` evaluates `self_refund_block_reason` against ticket rows read without a lock, then calls Stripe while holding only the order lock. `crud.ticket.check_in` locks only the ticket row, so it never waits on the order. A check-in can therefore commit USED during the Stripe round trip, after which the refund unconditionally writes `status = CANCELLED` over it and commits. The guest gets in and the buyer gets their money back. The buyer controls both actions (showing the QR code and pressing Refund) and doors usually open before `start_datetime`, so this is reachable on purpose. The docstring claims "a check-in can't slip in between check and refund", but the code does not enforce that.
**Suggested fix:** In `refund_for_event`, lock the event's live tickets for the order (`select(Ticket).where(Ticket.id.in_(...)).order_by(Ticket.id).with_for_update().execution_options(populate_existing=True)`) after the order lock and before the block-reason check and the Stripe call. Recompute `live` from the locked rows. The resulting lock order (order, then tickets, then ticket types) does not conflict with `check_in`, which locks a single ticket. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 7). `refund_for_event` locks the event's tickets (`FOR UPDATE OF tickets`, ordered by id, `populate_existing`) after the order lock and before the self-service check and the Stripe call. Harness check: another connection's `FOR UPDATE NOWAIT` on those tickets fails while the stubbed Stripe call is in flight.
Closed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: backend/app/crud/order.py:518-526 locks the order's tickets for the event `FOR UPDATE OF tickets` with `populate_existing` before the self-service check (:535) and the Stripe call (:555). `crud.ticket.check_in` locks the same ticket row, so it waits and then sees CANCELLED. `live` and the block reason are computed from the refreshed rows. Lock order (order, tickets, ticket types) cannot deadlock with check-in, create, or release. Original defect gone; no new defect from the repair.

### 20/F-12 [P2] closed - Attendee refund works on a stale cached order, so concurrent refunds can lose `refunded_amount`

**File:** backend/app/api/v1/orders.py:169 (locked select at backend/app/crud/order.py:497-506)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** `refund_my_order` loads the order with `db.get` before calling `refund_for_event`. The later `SELECT ... FOR UPDATE` returns the same identity-map object, and SQLAlchemy 2.1.9 does not refresh already-loaded columns without `populate_existing`. Consider an order spanning two events, where the host refunds event A while the buyer refunds event B. The buyer's request blocks on the lock, then computes `order.refunded_amount = <stale 0> + amount_B`. That overwrites A's amount and under-reports the total refunded to the buyer. Ticket rows are loaded fresh, so no double Stripe refund results. The impact is limited to the order's money record and the "Refunded X" display. This needs multi-event orders and simultaneous refunds, and was not reproduced.
**Suggested fix:** Add `.execution_options(populate_existing=True)` to the locked order select in `refund_for_event`, which is the same pattern `crud.ticket.check_in` uses. Alternatively, check ownership with a scalar `select(Order.user_id)` instead of `db.get`. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 7). The locked order select in `refund_for_event` uses `populate_existing=True`, so the `db.get` preload no longer yields stale `refunded_amount`.
Closed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: the locked order select (backend/app/crud/order.py:503-512) carries `populate_existing=True`, so the order's columns, including `refunded_amount`, are re-read under the lock. Original defect gone; no new defect from the repair. Ticket types loaded by the same select are not re-read at their later lock; that is a different defect, F-16.

### 20/F-13 [P3] accepted - Fixed refund idempotency key replays a failed Stripe attempt for 24 hours

**File:** backend/app/crud/order.py:540
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** Stripe stores the first response for an idempotency key for about 24 hours, including error responses once the request has started executing, and returns that stored response on every retry. The key `refund-order-{order_id}-event-{event_id}` never changes for a given order and event. A refund that fails inside Stripe (for example an API 500 or a balance error) therefore keeps returning the same failure for a day, even though the spec relies on the host retrying a failed refund from the guest list. Network failures that never reach Stripe are not stored. This is based on Stripe's documented behaviour and was not reproduced, because Stripe is unreachable from this environment.
**Suggested fix:** Accept this as a known delay, or add a component that only changes after a failure, for example a refund-attempt counter on the order that is incremented when Stripe returns an error. Keep the key stable across commit-failure retries. No current requirement is lost.
**Resolution:** Re-assessed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: still present, the key is now at backend/app/crud/order.py:558 and is unchanged. Remains open, P3, pending the user's decision. Not accepted by the reviewer. Accepted by the user on 2026-12-12 as a known limit. Most failures (network errors, Stripe outages) are not cached under the key, so a retry still works. Only a rejection that Stripe stores would repeat, for up to 24 hours.

### 20/F-14 [P3] closed - Cancellation job silently skips paid orders it cannot refund

**File:** backend/app/api/v1/events.py:172
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** `except crud.order.OrderNotRefundableError: continue` assumes the order was already refunded. It also swallows "This order has no Stripe payment to refund.", which is raised for a paid order with an amount but no `stripe_payment_intent_id`. That order is neither counted as failed nor logged, and its holder is not emailed. The summary line can then report "0 failed" while a paid order on a cancelled event still holds valid tickets.
**Suggested fix:** Keep skipping orders with no live tickets for the event, but log every other `OrderNotRefundableError` by order id and count it in `failed`. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 7). Added `AlreadyRefundedError(OrderNotRefundableError)`. The job skips only that error; other not-refundable cases fall through to the logged and counted failure path.
Closed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: `AlreadyRefundedError` is raised only for an order already REFUNDED (backend/app/crud/order.py:529-530) or with no live tickets for the event (:539-542); the job skips only that (backend/app/api/v1/events.py:183-184). "No Stripe payment to refund" and other not-refundable cases now reach the logged, counted failure branch. Original defect gone; no new defect from the repair.

### 20/F-15 [P3] closed - Frontend `OrderRead` type is missing the new `events` field

**File:** frontend/app/types/api.ts:148 (used at frontend/app/pages/my-tickets.vue:229)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** The backend `OrderRead` gained `events: list[OrderEventRead]`, and `my-tickets.vue` reads `order.events`, but the TypeScript `OrderRead` interface was not updated. `coding-standards.md` asks that `types/api.ts` mirror the backend schemas. The Nuxt build does not type-check, so the build passes, but `vue-tsc` or an editor would flag the template.
**Suggested fix:** Add `events: OrderEventRead[]` to `OrderRead` in `frontend/app/types/api.ts`. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 7). Added `events: OrderEventRead[]` to `OrderRead` in `frontend/app/types/api.ts`.
Closed 2026-12-12 by /audit independent (fresh subagent) at 2ab46d0: frontend/app/types/api.ts:158 declares `events: OrderEventRead[]`, matching backend `OrderRead.events`; the frontend build passes. Original defect gone; no new defect from the repair.

### 20/F-16 [P1] closed - Refund restocks ticket types from a stale cached count, losing concurrent sales or releases

**File:** backend/app/crud/order.py:563 (stale write at backend/app/crud/order.py:570; preload at backend/app/crud/order.py:508; same pattern in the cancellation job at backend/app/api/v1/events.py:153 with the write at backend/app/crud/order.py:459)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security, performance)
**Why it matters:** `refund_for_event` loads each ticket's `TicketType` through `selectinload(Order.tickets).selectinload(Ticket.ticket_type)` at the start. That loader does not inherit `FOR UPDATE`; only `populate_existing` propagates (SQLAlchemy 2.1.9 `_SelectInLoader`). The ticket types are therefore read unlocked, before the Stripe refund call. The later `select(TicketType) ... with_for_update()` has no `populate_existing`, so it locks the rows but returns the identity-map objects with their old `quantity_available`. `quantity_available += n` then writes an absolute `stale + n`. Any `crud.order.create` that reserved stock on that ticket type during the Stripe round trip has its decrement overwritten, so the type is oversold by that amount. A concurrent `release` restock is likewise lost, under-stating stock. The host and attendee refund endpoints hit this on any event still on sale, which is the normal case. The cancellation job has the same gap in `release`: `crud.order.get` preloads ticket types before the `expire_checkout_session` network call, and `release` locks them without `populate_existing`. With `expire_on_commit=False`, the job's long-lived session keeps those cached values across orders. A concurrent host or buyer refund, or a webhook release of another order, can then be lost. Confirmed by code path and library source; not reproduced against the database, because this review may not write data.
**Suggested fix:** Add `.execution_options(populate_existing=True)` to the ticket-type lock in `refund_for_event` and in `release`, the pattern `crud.ticket.check_in` and the order locks already use. Alternatively, do the restock as a SQL-side increment (`update(TicketType).where(...).values(quantity_available=TicketType.quantity_available + n)`). No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 8). All three ticket-type locks (`create`, `release` and `refund_for_event`) use `populate_existing=True`, so stock is re-read under the lock. Harness check: a sale committed by another connection during the stubbed Stripe call is kept (384, minus 1 sold, plus 2 restocked, gives 385).
Closed 2026-12-12 by /audit independent (fresh subagent) at 5f7aa36: the ticket-type locks in `create` (backend/app/crud/order.py:259-265), `release` (:450-456) and `refund_for_event` (:565-573) all carry `populate_existing=True`, so `quantity_available` is re-read under the row lock before the `+=`/`-=` write; the cancellation job's `release` call therefore no longer reuses the stock preloaded by `crud.order.get`. Each re-read happens before any in-session change to those rows (`autoflush=False`), so it discards no pending write. Original defect gone; no new defect from the repair.

### 20/F-17 [P2] closed - Cancellation job keeps refunding after the event is reinstated

**File:** backend/app/api/v1/events.py:176 (reinstate guard at backend/app/api/v1/events.py:443-452)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality, security)
**Why it matters:** `update_event` allows `cancelled` to move back to another status while `event_has_refunds` is false. The background job reads the paid-order ids once and never rechecks the event's status. If a manager or admin cancels and then reinstates the event before the job's first refund commits, the reinstatement passes. This is easy to hit, because the job first runs one Stripe expire call per pending order and then one Stripe refund per paid order before any ticket is cancelled. The job then refunds and cancels every paid order of a now-published event, expires live checkouts, and emails buyers that their tickets are no longer valid. The host loses revenue they chose to keep, and attendees lose tickets for an event that is going ahead. It needs the host's own cancel-then-undo within the job's run, so it is not P1.
**Suggested fix:** In `_settle_cancelled_event`, re-read the event status with a fresh scalar query (for example `db.scalar(select(Event.status).where(Event.id == event_id))`) before each pending-order release and each refund, and stop when it is no longer `cancelled`. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 8). `_settle_cancelled_event` share-locks the event row and re-checks it is still `cancelled` before each release and refund. If it isn't, the job stops. `update_event` takes `FOR UPDATE` on the event before its reinstate guard, so a reinstatement either wins first (the job stops) or waits for the in-flight refund (then gets 409). Harness checks: a reinstatement lock attempt during a refund times out, and a job run after reinstating refunds nothing.
Closed 2026-12-12 by /audit independent (fresh subagent) at 5f7aa36: `_still_cancelled` (backend/app/api/v1/events.py:140-149) takes `FOR SHARE` on the event through a fresh scalar select before each pending release (:166) and each refund (:197), and the lock lasts until that order's commit or rollback. `update_event` takes `FOR UPDATE` and re-reads the status before `event_has_refunds` (:463-477). A reinstatement therefore either wins first, and the job stops at its next check, or waits for the in-flight order and then sees the refund and returns 409. Lock order is event (share), then order, tickets and ticket types; no path holds an order, ticket or ticket type and then waits on the event, so the repair adds no deadlock cycle. Original defect gone; no new defect from the repair.

### 20/F-18 [P1] closed - Cancellation job can release a pending order while its buyer opens a new Checkout Session

**File:** backend/app/api/v1/events.py:169 (release at backend/app/api/v1/events.py:183; unlocked checkout at backend/app/api/v1/payments.py:39-66)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security, quality)
**Why it matters:** `_settle_cancelled_event` reads `stripe_session_id` with the unlocked `crud.order.get` and decides from that value whether to expire a session. It locks the order only inside `release`. `POST /payments/orders/{id}/checkout-session` also reads the order unlocked, checks `PENDING`, calls Stripe, and then commits the new `stripe_session_id`. It never locks or re-reads the status and never checks whether the event is cancelled. The event page calls that endpoint immediately after `POST /orders`, and My Tickets offers "Complete payment" on any pending order, so the two can overlap. Two sequences end the same way. (1) The job sees no session id and releases the order while the endpoint's Stripe call is in flight. (2) The job expires the old session S1 while the buyer opens S2. In both cases the order is committed CANCELLED with its stock returned, and the endpoint then stores a live session on it and hands the buyer the checkout URL. When the buyer pays, `fulfill` returns early for a non-PENDING order (backend/app/crud/order.py:383-385). It logs nothing and issues no tickets. `refund_for_event` accepts only PAID orders, so the host cannot refund it either. The result is a buyer who was charged with no tickets, no refund, and no record in the app. This is the failure class F-10 closed, reached through a different interleaving. The window is the length of one Stripe call during the job's pass over that order. Confirmed by code path; not reproduced, because this review may not write data or call Stripe. Separately, a pending order whose session expiry failed stays payable: the buyer can open a fresh session for the cancelled event at any time, which is wider than the spec's "remaining race". That variant ends PAID, logged and refundable, so it is recoverable.
**Suggested fix:** In the checkout-session endpoint, re-select the order `FOR UPDATE` with `populate_existing=True` and hold the lock through the Stripe create and the commit. Reject it unless it is still PENDING, and reject it (409) when any of its ticket types belongs to a cancelled event. In `_settle_cancelled_event`, lock the order the same way before reading `stripe_session_id`, and keep that lock through the expire call and `release`. `release` re-locks the same row in the same transaction, so this is safe. Whichever side gets the order lock first, the other then sees its result. The lock order is event (share), then order, in the job, and only the order in the endpoint, so this adds no deadlock cycle. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 9). New `crud.order.lock_pending` locks the order (`FOR UPDATE OF orders`, `populate_existing`).
  - **Checkout endpoint:** holds that lock through the Stripe call and the commit, and returns 409 when the order's event is cancelled.
  - **Cancellation job:** takes the same lock before reading `stripe_session_id`, holds it through expire and release, and skips orders no longer PENDING.
  - **`fulfill`:** now logs a warning when a payment completes for a CANCELLED order.
  - **Harness checks:** the order row is locked while the job's expire call runs; checkout for a cancelled event returns 409 without reaching Stripe; the late-payment warning is logged; normal checkout still returns 201 and stores the session.
Closed 2026-12-12 by /audit independent (fresh subagent) at b626d4e: `crud.order.lock_pending` (backend/app/crud/order.py:119-134) takes `FOR UPDATE OF orders` with `populate_existing`. The checkout endpoint (backend/app/api/v1/payments.py:45-86) holds it through the PENDING and cancelled-event checks, the Stripe create and the commit, and rolls back on every error path. The job (backend/app/api/v1/events.py:164-181) takes the same lock before reading `stripe_session_id` and keeps it through expire and `release`, skipping orders no longer PENDING. Both interleavings in the finding now serialize: whichever side locks first, the other sees its committed result. The checkout endpoint locks only the order, and the job locks event (share) then order, so no deadlock cycle is added. Original defect gone; the repair adds no new defect. A separate pre-existing gap, older Checkout Sessions left payable when a new one is opened, is recorded as F-20.

### 20/F-19 [P3] closed - Refund and cancellation functions far exceed the 50-line guideline

**File:** backend/app/crud/order.py:487 (`refund_for_event`, lines 487-590; also `_settle_cancelled_event` at backend/app/api/v1/events.py:152-223)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** `coding-standards.md` (Code Quality) asks to keep functions under 50 lines when possible. `refund_for_event` runs about 100 lines and interleaves locking, eligibility rules, amount calculation, the Stripe call, and the state writes. `_settle_cancelled_event` runs about 70 lines and holds two loops with nested exception handling. These are the feature's money-critical paths, and their size makes lock and ordering review harder: F-11, F-12, F-16, F-17 and F-18 were all found in them. This is standards drift, not a defect.
**Suggested fix:** Extract small private helpers without changing behaviour. In `refund_for_event`, use `_lock_order_for_refund` (order and ticket locks), `_refundable_tickets` (status and self-service checks, returning `live`), and `_apply_refund` (restock and writes). In the job, split out `_settle_pending_order(db, event_id, order_id)` and `_refund_paid_order(...)`. No current requirement is lost.
**Resolution:** Fixed in /implement (repair step 9). `refund_for_event` is split into `_lock_for_refund`, `_refundable_tickets` and `_apply_refund`. `_settle_cancelled_event` is split into `_release_pending_orders` and `_refund_paid_orders`. Behaviour is unchanged, and all harness checks pass.
Closed 2026-12-12 by /audit independent (fresh subagent) at b626d4e: `git diff 5f7aa36..b626d4e` shows a pure extraction. `refund_for_event` (backend/app/crud/order.py:590-632) now delegates to `_lock_for_refund`, `_refundable_tickets` and `_apply_refund`, with the same statements, lock order, checks and writes in the same sequence. `_settle_cancelled_event` (backend/app/api/v1/events.py:226-236) delegates to `_release_pending_orders` and `_refund_paid_orders`. Every function is now under 50 lines. The only behavioural change in that commit is the F-18 repair (`lock_pending` in place of `crud.order.get`), which was reviewed under F-18. Original drift gone; no new defect from the repair.

## Independent review

**Status:** passed
**Target commit:** b626d4ef92ba8153f768cb1bf76e5df2a0868508
**Base commit:** 57578c953455d7026790f3c14981c9989715511e
**Base ref:** main
**Spec hash:** cdf54c1a821c37126995eee491faea7af6f5be6169cad18e24330a52b6d24e81
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-12T14:12:14Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-12T14:16:30Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `57578c953455d7026790f3c14981c9989715511e..b626d4ef92ba8153f768cb1bf76e5df2a0868508` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD` / `git merge-base main HEAD` / `shasum -a 256 blueprint/context/current-feature.md` / `git status --porcelain --untracked-files=all`: pass (HEAD, base and spec hash match; only review.md and findings.md differ)
- `git diff 57578c9..b626d4e` (full delta, 20 files) and `git diff 5f7aa36..b626d4e` (last repair): reviewed
- `docker exec ren-backend python -m compileall -q app scripts`: pass
- `docker compose exec -T frontend npm run build`: pass (build complete; working tree unchanged afterwards)
- Read-only SDK inspection in `ren-backend` (SQLAlchemy 2.1.9, stripe 17.1.0: `stripe.error.StripeError is stripe.StripeError`, `Session.expire` class-method variant): pass
- Test command: unavailable (no test runner configured)
- Live Stripe test-mode calls: unavailable (no outbound network to Stripe; not permitted)

### Evidence

- Lock order across the paths: job takes event `FOR SHARE`, then order, tickets, ticket types; host and attendee refund take order, tickets (`FOR UPDATE OF tickets`), ticket types sorted by id; `release` takes order, then ticket types; `create` takes ticket types only; `fulfill` and the checkout endpoint take the order only; `check_in` takes one ticket; `update_event` takes the event `FOR UPDATE` only. No path holds an order, ticket or ticket type and then waits on the event, so there is no cycle.
- Every lock that re-reads mutable state uses `populate_existing` (backend/app/crud/order.py:133, 282, 396, 463, 478, 524, 534, 577), which addresses identity-map staleness under `expire_on_commit=False`.
- Authorization: the host refund goes through `load_manageable_event` (backend/app/api/v1/events.py:439); the attendee refund checks `order.user_id == current_user.id` and returns 404 otherwise (backend/app/api/v1/orders.py:169-174); checkout still checks ownership under the lock (backend/app/api/v1/payments.py:47). Refunds are scoped to the path or body `event_id` through `_event_tickets`.
- Stripe: the refund amount is the sum of `OrderItem.unit_price` over the live tickets for the event, and Stripe is called before any write (backend/app/crud/order.py:610-625). The idempotency key is stable per order and event. A failed Stripe call rolls back with no state changed.
- The cancellation job logs only order and event ids and exception type names. The refund email escapes the title and the buyer name, and strips newlines from the subject.
- F-18 and F-19 re-examined and closed; F-13 left `accepted`.
- Frontend: `types/api.ts` mirrors the new schemas. The refund buttons use `confirm()`, a busy state and an `aria-live` announcement. New code adds no em dashes.

### Findings

- F-20 [P2] open: an order's older Checkout Sessions stay payable after the cancellation job releases it (backend/app/api/v1/payments.py:84)
- F-18 [P1] fixed -> closed
- F-19 [P3] fixed -> closed

### Remaining risk

- No test runner is configured, so there are no automated tests. The builder's harness lives in a scratchpad outside the repository and was not re-run.
- No live Stripe test-mode refund, expire or checkout was run, because outbound network to Stripe is unavailable here. SDK behaviour was checked only by reading its source.
- No concurrency interleaving was reproduced against the database, because this review may not write data. The lock analysis is from code and library source.
- The cancellation job runs in-process through `BackgroundTasks`. A server restart mid-job leaves the remaining paid orders unrefunded with no re-trigger. The host can refund them one by one from the guest list.
- An order created in the milliseconds between the cancellation commit and the job's pending-order query can stay PENDING with its stock reserved. Checkout then returns 409, so no money is at risk.
- Stripe refunds that are created and later fail asynchronously (`charge.refund.updated`) are not handled. That is out of scope per the spec.
- If a refund commit fails after Stripe succeeds and no one retries within Stripe's 24-hour idempotency window, a later retry could issue a second refund on a multi-event order.
- No browser check of the UI was done.
