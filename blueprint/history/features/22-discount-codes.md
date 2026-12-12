# Feature: Discount codes

**From build-plan:** feature 22
**Build attempt:** 1
**Branch:** feature/discount-codes
**Status:** verified

## Goal

Event managers can create discount codes for their event. A buyer enters a code
while booking and pays less for each ticket. A code can be a percentage or a
fixed amount off each ticket, can have a usage cap and an expiry, and can be
switched off. When a code (or a free ticket type) brings an order to £0, the
tickets are issued straight away without Stripe.

## In scope

Decisions confirmed with the user for this spec:

| Rule | Decision |
|---|---|
| Discount kind | `percent` (whole number 1–100) or `fixed` (£ off each ticket) |
| Price floor | A discount never takes a ticket below £0.00 |
| Limits | Optional max uses (counted per order), optional expiry, on/off switch |
| Ticket types | A code applies to every ticket type on its event |
| Scope | Per event; managed by event managers (creator, accepted manager co-hosts, admins) |
| £0 orders | Fulfilled immediately: tickets issued, confirmation email sent, no Stripe |

Decisions made in this spec (reversible; flagged for review):

- **Rounding:** a percentage discount is applied per ticket and rounded half-up
  to the penny. `unit_price = round_half_up(price × (100 − percent) / 100, 2)`.
  A fixed discount is `max(price − amount, 0)`.
- **When a use counts:** a use is taken when the order is created (like
  inventory) and given back when a pending order is released (session expired,
  payment failed, or event-cancellation job). Refunds do not give a use back.
- **Expiry and the on/off switch** are checked when the order is created. A
  pending order created before expiry can still be paid.
- **One event per discounted order:** when an order carries a code, every item
  must belong to the code's event (the booking UI only orders one event).
- **Card minimum:** Stripe can't charge less than £0.30 in GBP. Any order whose
  total is above £0 but below £0.30 is rejected at creation with a clear 400,
  instead of failing later at checkout with a 502. This also covers cheap
  ticket types without a code, which fail at checkout today.
- **Editing:** a code's text, kind and amount are fixed once created. Managers
  can change max uses, expiry and the on/off switch. A code can be deleted only
  while it has never been used; otherwise switch it off.
- **Code text:** 3–40 characters, letters, digits, `-` and `_`, case-insensitive
  (stored uppercase), unique per event.

## Out of scope

- Calendar-wide or platform-wide codes, codes limited to some ticket types,
  per-buyer limits, stacking more than one code on an order.
- Showing the discount in the confirmation or refund emails (their totals
  already reflect what was paid).
- Discount reporting in analytics beyond what follows from net prices.
- Rate limiting the code check.
- Waitlist, invitations and add-ons (later features).

## Build loop

`workflow.stepReview` is `feature`: build all steps, then present one final
review packet. `workflow.checkpointCommits` is `disabled`: no per-step commits.
This work touches payments, so the independent review gate applies
(`when-sensitive`). `/complete` creates the single feature commit.

## Build steps

- [x] **1. Data model and schema script.**
  Add `DiscountCode` (`backend/app/models/discount_code.py`) and register it in
  `backend/app/models/__init__.py`. Add `discount_code_id` and `discount_amount`
  to `Order`. Add `backend/scripts/add_discount_codes.py`, which creates the
  enum and table if missing and adds both order columns with
  `ADD COLUMN IF NOT EXISTS`.
  **Done when:** the script runs twice on the dev database without error, and
  `\d discount_codes` and `\d orders` show the new table and columns.

- [x] **2. Management API.**
  Add schemas (`backend/app/schemas/discount_code.py`), CRUD
  (`backend/app/crud/discount_code.py`) and router
  (`backend/app/api/v1/discounts.py`, registered in `main.py`) for list, create,
  update and delete. Every route loads the event with `load_manageable_event`,
  and every code lookup is scoped by `event_id` from the path.
  **Done when:** an in-process TestClient harness shows: a manager can create,
  list, update and delete codes; a non-manager gets 403; a code id from another
  event gets 404; duplicate code text on the same event gets 409 (case-insensitive);
  invalid text, percent outside 1–100, fixed ≤ 0, max uses < 1, and a past
  expiry get 422 or 400; lowering max uses below uses so far gets 400; deleting a
  used code gets 409.

- [x] **3. Applying a code to an order.**
  Extend `OrderCreate` with `discount_code`. In `crud.order.create`, after
  locking ticket types, lock the matching code row (`FOR UPDATE`,
  `populate_existing`), validate it, compute discounted unit prices, increment
  `uses_count`, and store `discount_code_id` and `discount_amount`. Apply the
  £0.30 card minimum. In `release`, give the use back under a lock. Add the
  signed-in check endpoint. Add `discount_code` and `discount_amount` to
  `OrderRead`.
  **Done when:** the harness shows: percent and fixed codes produce the
  expected `unit_price`, `total_amount` and `discount_amount` (including
  rounding and the £0 floor); an inactive, expired, used-up, unknown, or
  other-event code gets 400 with its message and reserves nothing; a code
  with items from two events gets 400; the max-uses cap holds when the last use
  is taken (second order rejected); releasing a pending order gives its use back
  and restores stock; a total between £0.01 and £0.29 gets 400; the check
  endpoint returns the code's terms for a valid code, 400 otherwise, and 401
  when signed out; the Stripe line items use the discounted unit price.

- [x] **4. Free orders skip Stripe.**
  When an order's total is £0, `create` fulfils it in the same request through
  `fulfill` (tickets issued, status `paid`). `POST /orders` queues the order
  confirmation email for a newly paid order, as the webhook does.
  **Done when:** the harness shows a 100%-off order and a free-ticket-type order
  both return `status: paid` with tickets issued and one confirmation email
  queued; calling checkout-session on them returns 400 ("not awaiting
  payment"); a self-refund of a free order cancels its tickets, restocks, and
  calls no Stripe API.

- [x] **5. Frontend.**
  - `DiscountCodeManager.vue` on the event dashboard's Registration tab, below
    ticket types: list (code, discount, uses / max, expiry, on/off), create
    form, on/off toggle, edit max uses and expiry, delete when unused.
  - Event page booking box: "Have a discount code?" field with Apply and
    Remove. Apply calls the check endpoint (signed-out users go to login with a
    redirect back). The total shows the original, the discount and the new
    total, computed with the same per-ticket rule in whole pence. The code is
    sent with the order. A `paid` order skips checkout and goes to
    `/my-tickets` with a notice.
  - My Tickets shows "Discount CODE −£X" on orders that used a code.
  - `types/api.ts` gains the new types and fields.
  **Done when:** `npm run build` passes, and curl against the running dev server
  renders the event page and dashboard route without errors. Browser
  click-through is not run unless the user asks.

- [x] **6. Review repairs (F-23, F-24, F-25).**
  - F-23: the My Tickets discount row reads "Includes discount CODE" and
    "You saved £X", so it isn't taken as a second deduction from lines that
    are already discounted.
  - F-24: deleting a code is one `DELETE ... WHERE id = :id AND uses_count = 0`;
    no row deleted means 409, so a use taken at the same moment can't be lost.
  - F-25: `orders.discount_code_id` gets `index=True`, and the schema script
    creates `ix_orders_discount_code_id` if missing.
  **Done when:** the schema script runs twice and `\d orders` shows the index;
  the harness still passes, plus a check that a delete racing an order that
  holds the code lock returns 409 and keeps the code; `npm run build` passes.

## Files / areas

- Backend: `models/discount_code.py` (new), `models/order.py`,
  `models/__init__.py`, `schemas/discount_code.py` (new), `schemas/order.py`,
  `crud/discount_code.py` (new), `crud/__init__.py`, `crud/order.py`
  (`create`, `release`), `api/v1/discounts.py` (new), `api/v1/orders.py`,
  `main.py`, `scripts/add_discount_codes.py` (new).
- Frontend: `components/DiscountCodeManager.vue` (new),
  `pages/dashboard/events/[id]/index.vue`, `pages/events/[id].vue`,
  `pages/my-tickets.vue`, `types/api.ts`.
- Unchanged on purpose: `core/stripe.py` (line items already read
  `OrderItem.unit_price`), refund code (already refunds `unit_price` and skips
  Stripe for £0), analytics revenue (already sums `unit_price`).

## Data / contracts

**`discount_codes`**

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `event_id` | FK events, `ON DELETE CASCADE`, indexed | |
| `code` | String(40) | stored uppercase; unique (`event_id`, `code`) |
| `kind` | enum `discount_kind` (`PERCENT`, `FIXED`; names stored) | |
| `amount` | Numeric(10,2) | percent: whole number 1–100; fixed: 0.01–10000.00 |
| `max_uses` | int, nullable | ≥ 1; null = unlimited |
| `uses_count` | int, default 0, `server_default 0` | |
| `expires_at` | timestamptz, nullable | null = never |
| `is_active` | bool, default true | |
| `created_at`, `updated_at` | timestamptz | same pattern as other models |

**`orders` additions:** `discount_code_id` (FK discount_codes, `ON DELETE SET
NULL`, nullable) and `discount_amount` (Numeric(10,2), default and
`server_default 0`). `OrderItem.unit_price` keeps meaning "price actually
charged per ticket", now after discount.

**Routes** (all under `/api/v1`):

| Method and path | Who | Result |
|---|---|---|
| `GET /events/{id}/discount-codes` | managers | 200 `DiscountCodeRead[]`, newest first |
| `POST /events/{id}/discount-codes` | managers | 201 `DiscountCodeRead`; 409 duplicate; 400 past expiry |
| `PATCH /events/{id}/discount-codes/{code_id}` | managers | 200; body any of `max_uses`, `expires_at`, `is_active`; 400 if `max_uses < uses_count` |
| `DELETE /events/{id}/discount-codes/{code_id}` | managers | 204; 409 "This code has been used. Switch it off instead." |
| `POST /events/{id}/discount-codes/check` | signed in | 200 `{code, kind, amount}`; 400 with reason; 404 unknown event |

`DiscountCodeRead`: `id, code, kind, amount, max_uses, uses_count, expires_at,
is_active, created_at`.

`OrderCreate.discount_code: str | None` (trimmed, uppercased, ≤ 40).
`OrderRead` adds `discount_code: str | None` and `discount_amount: Decimal`.

**Error messages** (400 from both `POST /orders` and the check endpoint):

- "This discount code isn't valid for this event." (unknown or other event)
- "This discount code is no longer active." (switched off)
- "This discount code has expired."
- "This discount code has reached its usage limit."
- "A discount code can only be used with tickets from one event."
- "Card payments must be at least £0.30. Adjust your tickets or remove the
  discount code." (total between £0.01 and £0.29)

**Locking order:** ticket types, then the discount code (in `create`); order,
then ticket types, then the discount code (in `release`). All locked reads use
`populate_existing`.

## Testing

No test runner is configured. Use an in-process FastAPI TestClient harness in
the session scratchpad, as for Features 20 and 21, with Stripe stubbed (the
container can't reach Stripe). Create throwaway users, events and codes, and
delete them afterwards, restoring any stock. Also run the schema script twice,
`docker exec ren-backend python -m compileall -q app scripts`, and
`docker compose exec frontend npm run build`. Curl the event page and dashboard
route on the running dev server. Do not start a dev server.

## Implementation record

- **Data:** `DiscountCode` model and `DiscountKind` enum; `Order.discount_code_id`,
  `Order.discount_amount`, the `Order.discount` relationship and a
  `discount_code` text property for `OrderRead`. `scripts.add_discount_codes`
  ran twice on the dev database without error.
- **Management:** `crud.discount_code` and `api/v1/discounts.py`. Duplicate
  text is caught from the unique constraint (409). A past expiry on create is
  400; `PATCH` accepts null to clear max uses or expiry.
- **Orders:** `crud.order.create` now reserves stock in `_reserve_stock`,
  takes a code use in `_take_discount_use` (code row locked after the ticket
  types), prices lines in `_price_items`, applies the £0.30 minimum, and for a
  £0 total issues tickets (`_issue_tickets`, shared with `fulfill`) and marks
  the order paid in the same transaction. `release` gives the use back in
  `_give_back_discount_use`. `POST /orders` queues the confirmation email for
  a paid order.
- **Frontend:** `DiscountCodeManager.vue` on the Registration tab; code field,
  preview (subtotal, discount, total in whole pence) and free-order redirect on
  the event page; "You're booked in" notice and discount line on My Tickets.
- **Checks run:** in-process harness
  (`discount_check.py` in the session scratchpad) 54/54 PASS with Stripe and
  email stubbed, including a two-thread race for the last use; the Feature 20
  refund harness rerun as a regression, all PASS; `compileall` OK;
  `npm run build` complete; curl of `/events/105`, `/dashboard/events/105` and
  `/my-tickets?booked=1` returned 200. The event page loads its data in the
  browser only (`server: false`), so curl can't see the booking box, and no
  browser click-through was run.
- **Review repairs (step 6):** F-23 reworded the My Tickets discount row; F-24
  made the delete conditional on `uses_count = 0`; F-25 added the
  `discount_code_id` index. Harness rerun 55/55 PASS (new delete-race check),
  schema script twice OK, `compileall` OK, `npm run build` complete.

## Notes for the AI

- Follow the existing patterns: `load_manageable_event` for authorization,
  `crud` modules with `try/except: rollback; raise`, schema scripts with
  `IF NOT EXISTS`, Postgres enums storing member names.
- The client total is a preview only. The server computes every price.
- Render code text with normal Vue interpolation (no `v-html`).
- Form errors use `role="alert"`, inputs use `aria-invalid` and
  `aria-describedby`, and errors clear on edit. When a submit fails
  validation, move focus to the first invalid field (lesson from F-22).
- Production must run `python -m scripts.add_discount_codes` before deploying.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":14557,"specSha256":"81ca07a74c6dda24aca1ba3ad6ddb77f1850ebaca8edd9d3d5b22a86119d4769","branch":"refs/heads/feature/discount-codes","head":"f6c900a2f0b5130144c873f191049c01d21eb35d","baseRef":"refs/heads/main","baseCommit":"f19c838b539719ca210b1d5e882c574a4b3a78f5","sourceTree":"921fd149e164535942be2a24a0a74d97a2052b99","landing":"local-merge","absentOptional":[]} -->

## Findings

### 22/F-23 [P2] closed - My Tickets discount row reads as a second deduction from already-discounted lines

**File:** frontend/app/pages/my-tickets.vue:205 (line items at frontend/app/pages/my-tickets.vue:200-202)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** `OrderItem.unit_price` is now the price after the code (backend/app/crud/order.py `_price_items`), and My Tickets renders each line from it, then adds a "Discount CODE -£X" row below. For a £10 ticket with 20% off, the card reads "1 x ticket (£8.00 each) £8.00", then "Discount -£2.00", with Total £8.00. The rows read as £8.00 minus £2.00 but the total says £8.00, so the buyer sees arithmetic that does not add up and may think they were overcharged or the discount was applied twice. The booking box on the event page gets this right (original subtotal, discount, new total).
**Suggested fix:** Make the discount row reconcile with the lines: either show a "Subtotal" of `total_amount + discount_amount` before the discount row, or reword the row as "Includes discount CODE (saved £X)" so it is not read as a further deduction. Frontend-only; no current requirement is lost.
**Resolution:** Fixed in step 6: the row now reads "Includes discount CODE" with "You saved £X" (frontend/app/pages/my-tickets.vue). `npm run build` passes. Closed 2026-12-12 by independent review (f6c900a): frontend/app/pages/my-tickets.vue:204-210 renders "Includes discount <code>" and "You saved {discount_amount}" with no minus sign, so it no longer reads as a further deduction from the already-discounted lines; it shows only when a code is present and `discount_amount > 0`. No new defect; `npm run build` complete.

### 22/F-24 [P3] closed - A code can be deleted after an order takes a use concurrently

**File:** backend/app/crud/discount_code.py:115 (code loaded unlocked at backend/app/api/v1/discounts.py:100)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality, security)
**Why it matters:** `delete` checks `uses_count > 0` on the row read by `_get_code_or_404` without a lock. An order created at the same moment holds `FOR UPDATE` on the code and commits `uses_count = 1`; the manager's `DELETE` waits on that lock and then deletes by id anyway, so a used code is removed and the order's `discount_code_id` is set to NULL (it keeps `discount_amount`, but My Tickets then hides the discount row). This breaks the spec rule that a code can be deleted only while it has never been used. Window is narrow and the impact is a lost label, not money. `update` has the same unlocked read for the `max_uses < uses_count` check, but there the only outcome is a code that is already used up, which is harmless.
**Suggested fix:** Re-read the code with `with_for_update()` and `populate_existing` inside `delete` before checking `uses_count`, matching the locking already used in `crud.order`, or issue `DELETE ... WHERE id = :id AND uses_count = 0` and raise `CodeInUseError` when no row is deleted. No current requirement is lost.
**Resolution:** Fixed in step 6: `crud.discount_code.delete` issues `DELETE ... WHERE id AND uses_count = 0 RETURNING id` and raises `CodeInUseError` (409) when nothing is deleted. Harness check: a delete racing an order holding the code lock returns 409 and the code survives with its use. Closed 2026-12-12 by independent review (f6c900a): backend/app/crud/discount_code.py:116-130 deletes with `WHERE id = :id AND uses_count = 0 RETURNING id` and rolls back with `CodeInUseError` when no row returns. Reviewer probe against the dev database (throwaway code, removed afterwards): one transaction held `FOR UPDATE` and took a use while the real `crud.discount_code.delete` ran from an unlocked read that saw 0 uses; the delete raised `CodeInUseError` and the code survived with `uses_count = 1`. Postgres re-evaluates the WHERE on the committed row, so the original race is gone. No new defect.

### 22/F-25 [P3] closed - orders.discount_code_id foreign key has no index

**File:** backend/app/models/order.py:66 (and backend/scripts/add_discount_codes.py:22)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality, performance)
**Why it matters:** The coding standards require foreign keys to declare `index=True`. `discount_code_id` does not, and `\d orders` on the dev database confirms no index. Each deletion of a discount code (direct delete, or cascade when its event is deleted) runs the `ON DELETE SET NULL` action as a scan of `orders`. Cost is small at current scale, so this is standards drift rather than a measured problem.
**Suggested fix:** Add `index=True` to the column and `CREATE INDEX IF NOT EXISTS ix_orders_discount_code_id ON orders (discount_code_id)` to the idempotent schema script. No current requirement is lost.
**Resolution:** Fixed in step 6: `index=True` on `Order.discount_code_id`, and `scripts.add_discount_codes` creates `ix_orders_discount_code_id` if missing. Script ran twice; `\d orders` shows the index. Closed 2026-12-12 by independent review (f6c900a): backend/app/models/order.py declares `index=True`, backend/scripts/add_discount_codes.py:29-35 creates `ix_orders_discount_code_id` with `IF NOT EXISTS` (the same name `create_all` derives, so fresh and migrated databases match), and `\d orders` on the dev database lists `ix_orders_discount_code_id` btree (discount_code_id). No new defect.

## Independent review

**Status:** passed
**Target commit:** f6c900a2f0b5130144c873f191049c01d21eb35d
**Base commit:** f19c838b539719ca210b1d5e882c574a4b3a78f5
**Base ref:** main
**Spec hash:** 81ca07a74c6dda24aca1ba3ad6ddb77f1850ebaca8edd9d3d5b22a86119d4769
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-12T15:27:29Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-12T15:31:00Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `f19c838b539719ca210b1d5e882c574a4b3a78f5..f6c900a2f0b5130144c873f191049c01d21eb35d` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (HEAD = target, merge base = base, spec hash matches, only review.md and findings.md dirty)
- `docker exec ren-backend python -m compileall -q app scripts`: pass
- `docker compose exec -T frontend npm run build`: pass (Build complete)
- `psql \d orders` and `\d discount_codes` on the dev database (read-only): pass (`ix_orders_discount_code_id` present, FK `ON DELETE SET NULL`, `uq_discount_codes_event_code`, `ix_discount_codes_event_id`)
- Reviewer race probe (throwaway code on an existing event, removed afterwards): pass (real `crud.discount_code.delete` returned `CodeInUseError` while an order transaction held the code lock and took a use; code survived with 1 use)
- Test runner: unavailable (none configured)
- Linter: unavailable (none configured)
- Browser tests: unavailable (none configured)

### Evidence

- Full delta f19c838..f6c900a reviewed (18 files): models, schemas, crud and router for discount codes; `crud.order` create/release refactor (`_reserve_stock`, `_take_discount_use`, `_price_items`, `_issue_tickets`, `_give_back_discount_use`); `POST /orders` free-order email; schema script; `DiscountCodeManager.vue`, event page booking box, My Tickets, `types/api.ts`.
- Authorization: every management route calls `load_manageable_event` and scopes code lookups by the path `event_id`; the check route requires a signed-in user and 404s an unknown event.
- Pricing is server-side only; percent rounding is half-up per ticket with a £0 floor, and the client preview mirrors it in whole pence.
- Locking order matches the spec (ticket types then code in create; order, ticket types, code in release; delete/update touch only the code row), so no lock cycle.
- £0 orders are PAID in the same transaction and queue one confirmation email; refunds of £0 skip Stripe (`refund_for_event` amount 0); `GET /orders/my-orders` eager-loads `Order.discount`.
- No em dashes added in changed code; code text rendered with interpolation only.

### Findings

- F-23 closed, F-24 closed, F-25 closed (repairs confirmed)
- F-26 [P3] open: an order that never opens Checkout holds its code use forever (needs a user decision; non-blocking)
- No P0 or P1 finding is open or fixed

### Remaining risk

- No test runner, linter, or browser harness is configured; the builder's in-process harness lives in a session scratchpad and was not rerun here.
- Browser click-through of the booking box, Apply/Remove, the free-order redirect, and the dashboard manager was not run.
- Stripe is unreachable from the containers: acceptance of a £0.00 line item next to a paid line in one Checkout Session (fixed code on mixed-price ticket types) is unverified.
- Production must run `python -m scripts.add_discount_codes` before the new code serves orders, or every order query fails on the missing columns.
