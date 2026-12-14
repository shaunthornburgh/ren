# Findings

> **Generated file.** The findings ledger: review findings raised by `/audit`
> against the work in progress, each with a durable ID, severity (P0-P3), and
> status. `/implement` marks repaired findings `fixed`, a later `/audit` pass
> moves them to `closed`, and `/complete` refuses to land while any P0 or P1
> finding is `open` or `fixed`, then archives resolved findings with the work
> and resets this file.

### F-01 [P3] open - Load more can append rows from a superseded filter

**File:** frontend/app/pages/admin/index.vue:44 (same pattern in frontend/app/pages/admin/events.vue:44)
**Found:** 2026-11-20 by /audit independent (scope: current; lens: quality)
**Why it matters:** `loadMore` captures the current `appliedQ` / filter when it starts. If the admin changes the role/status filter or submits a new search while that request is in flight, `useAsyncData` refetches page 0 for the new filter, and the older Load more response then resolves and is appended to the new list. The list briefly mixes rows that don't match the visible filter and `hasMore` reflects the old query. Needs a slow request to hit; no data is changed.
**Suggested fix:** Remember the filter key (or a request counter) at the start of `loadMore` and drop the response if it changed, or hide/disable Load more while `pending`. No current requirement lost.
**Resolution:**

### F-02 [P3] open - New code adds em dashes against the writing standard

**File:** frontend/app/pages/admin/index.vue:191
**Found:** 2026-11-20 by /audit independent (scope: current; lens: quality)
**Why it matters:** `coding-standards.md` (Writing) bans U+2014 in generated content including comments. The new self-row note ("This is you — you can't ...") is user-facing copy, and the new comments at frontend/app/middleware/admin.ts:15 and backend/scripts/set_user_role.py:14 also use em dashes (both copied from existing files, so this is drift, not a defect).
**Suggested fix:** Rephrase with a comma or period, for example "This is you. You can't change your own role or status." and "Signed in but not permitted, so send home rather than to login." No current requirement lost.
**Resolution:**

### F-03 [P3] unverified - Two admins deactivating each other concurrently can leave no active admin

**File:** backend/app/api/v1/admin.py:56
**Found:** 2026-11-20 by /audit independent (scope: current; lens: security)
**Why it matters:** The spec states at least one active admin always remains because an admin can't demote or deactivate themselves. That holds sequentially, but two simultaneous PATCHes (A deactivates B, B deactivates A) both pass `require_role` before either commits. Recovery is possible: `scripts.set_user_role` can promote another active user to admin, though it cannot reactivate an account. Not reproduced; requires near-simultaneous requests by two admins.
**Suggested fix:** Accept as a known edge for this platform size, or document that recovery path in the script docstring. Locking is not warranted without a real requirement.
**Resolution:**

### F-04 [P3] open - Attendance bar uses an inline style binding

**File:** frontend/app/components/EventAnalytics.vue:72
**Found:** 2026-11-20 by /audit independent (scope: current; lens: quality)
**Why it matters:** `coding-standards.md` (Styling) says "No inline styles", and this `:style="{ width: ... }"` on the decorative attendance bar is the only `style`/`:style` binding in `frontend/app`. It is standards drift, not a defect: the bar is `aria-hidden` and the text percentage carries the value.
**Suggested fix:** Replace the two nested divs with a native `<progress :value="data.attendance_rate ?? 0" max="1" aria-hidden="true">` styled with Tailwind classes (or drop the bar, which the spec makes optional with "Any attendance bar"). No current requirement lost.
**Resolution:**

### F-07 [P3] open - Confirmation builder exceeds the 50-line function guideline

**File:** backend/app/core/email.py:250
**Found:** 2026-11-20 by /audit independent (scope: current; lens: quality)
**Why it matters:** `coding-standards.md` (Code Quality) asks to keep functions under 50 lines when possible. `build_order_confirmation` runs 68 lines (250-317) and interleaves text-part lines, HTML markup, and image collection for events and tickets in one loop; every other function in `email.py` is under 50 lines. It is standards drift, not a defect: the output was verified correct.
**Suggested fix:** Extract the per-event block (text lines, HTML fragment, and its tickets' QR images) into a small private helper such as `_render_event(event) -> tuple[list[str], str, list[tuple[str, bytes]]]`. No current requirement lost.
**Resolution:**

### F-08 [P2] open - Nameless registrations all probe one "personal-N" slug chain

**File:** backend/app/crud/calendar.py:79 (probe loop at backend/app/crud/calendar.py:22)
**Found:** 2026-11-28 by /audit independent (scope: current; lens: performance)
**Why it matters:** Full name is optional on the register form (frontend/app/pages/register.vue:46), so every user who skips it gets a calendar named "Personal". `_unique_slug` probes `personal`, `personal-2`, ... one SELECT at a time, so the Nth nameless registration runs N queries inside the unauthenticated `POST /auth/register` transaction. The same single shared prefix also makes the spec's accepted concurrent-slug 500 far more likely than the same-full-name case the spec reasoned about: any two nameless signups at the same moment race for the same next slug. Code path confirmed; the latency at a given user count is not measured.
**Suggested fix:** Keep the `x`, `x-2` format but resolve the next free suffix in one query (select existing slugs equal to `base` or matching `base-%` and pick max+1), or, with a user decision because it changes the spec's slug contract, give the "Personal" fallback a short random suffix. No current requirement lost with the first option.
**Resolution:**

### F-09 [P3] open - Max-length full name makes the second same-name registration fail

**File:** backend/app/crud/calendar.py:27
**Found:** 2026-11-28 by /audit independent (scope: current; lens: quality)
**Why it matters:** `UserCreate.full_name` has no length limit below the 255-character column, and `_slugify` does not truncate. A 254-255 character ASCII name yields a 254-255 character slug; the next registration with that name gets `<slug>-2`, which exceeds `calendars.slug` String(255), so the flush fails, the transaction rolls back, and registration returns 500 for that person indefinitely. The truncation gap predates this feature (`POST /calendars` with a long name), but registration now depends on it. Unlikely in practice.
**Suggested fix:** Truncate the slug base in `_unique_slug` (for example `base[:240]`) before appending the suffix. No current requirement lost.
**Resolution:**

### F-20 [P2] open - An order's older Checkout Sessions stay payable after the cancellation job releases it

**File:** backend/app/api/v1/payments.py:84 (expire of the latest session only at backend/app/api/v1/events.py:170-181)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security, quality)
**Why it matters:** Each call to `POST /payments/orders/{id}/checkout-session` creates a new Stripe session and overwrites `stripe_session_id`. It never expires the previous session, and sessions use Stripe's default 24-hour lifetime (backend/app/core/stripe.py:50-65 sets no `expires_at`). The normal UI reaches this: a buyer leaves Checkout through Stripe's back link (`cancel_url` lands on My Tickets), then clicks "Complete payment" (frontend/app/pages/my-tickets.vue:68), which opens S2 while S1 is still open. When the event is cancelled, `_release_pending_orders` expires only S2, treats the order as safe, and releases it to CANCELLED. If the buyer then pays S1, from an open tab or browser history, within its 24 hours, `fulfill` sees a CANCELLED order and only logs "refund it in Stripe" (backend/app/crud/order.py:401-408). The buyer is charged, holds no tickets, and has no in-app refund path, because `refund_for_event` accepts only PAID orders. This defeats the F-10/F-18 rule that the job releases an order only once its checkout can no longer be paid. Reachability is low: it needs two abandoned sessions, a cancellation between them, and the buyer paying the stale one afterwards. A manual Stripe refund recovers it from the log line. The session overwrite predates this feature; the cancellation job is a new trigger for it. The same overwrite also lets S1's natural expiry webhook release an order while S2 is open, which is pre-existing and outside this delta.
**Suggested fix:** In the checkout endpoint, while it holds the order lock, expire the existing `stripe_session_id` before creating a new session. If that expire fails because the session already completed, return 409 and let the webhook settle the order. An order then has at most one open session, so the job's single expire covers it, and the pre-existing expiry variant closes too. Alternatively, reuse the existing session when Stripe reports it still `open`. No current requirement is lost.
**Resolution:**

### F-21 [P2] unverified - Reset links are written to logs whenever the console email fallback is active

**File:** backend/app/core/email.py:462 (logging in the existing console branch at backend/app/core/email.py:119-126)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: security)
**Why it matters:** `send_password_reset_email` hands the message to `_deliver`, which logs the full text body, including `{FRONTEND_URL}/reset-password?token=...`, whenever `EMAIL_ENABLED` is false or `SMTP_HOST` is blank. That is the default in `backend/app/core/config.py:62-63`, and nothing restricts the fallback to dev. A reset token is a one-hour, account-takeover credential, so any deployment that runs without SMTP configured would write takeover links for every requested account to its log sink, and anyone with log read access could reset any account that asks for a reset (an attacker can trigger the request for a victim through the public `forgot-password` endpoint). The spec accepts console logging in dev. Whether production sets SMTP is not visible in the repository (the ECS task definition and its environment are outside it), so this is unverified.
**Suggested fix:** Confirm the deployed backend sets `EMAIL_ENABLED=true` and `SMTP_HOST`. If any non-dev environment can run without them, skip the body in the console branch for this message (for example, log only the subject and "link withheld" unless a dev flag is set). No current requirement is lost, as long as dev keeps a way to see the link.
**Resolution:**

### F-22 [P3] open - Reset-password field errors are not announced when submit fails

**File:** frontend/app/pages/reset-password.vue:38 (error paragraphs at frontend/app/pages/reset-password.vue:91 and :108)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality)
**Why it matters:** The form uses `novalidate`, so a short password or a mismatch is reported only by `validate()`, which renders the error paragraphs and sets `aria-invalid` and `aria-describedby` on the inputs. Focus stays on the submit button and the error paragraphs have no live region, so a screen reader user who presses "Save new password" hears nothing and the submit seems to do nothing. The errors are only read if the user moves back into each field. The spec's wiring (`aria-describedby`, `aria-invalid`) is present; the missing piece is the announcement.
**Suggested fix:** When `validate()` fails, move focus to the first invalid input (with a template ref and `nextTick`), so its described-by error is read. Alternatively give the two error paragraphs `role="alert"`. No current requirement is lost.
**Resolution:**

### F-26 [P3] open - An order that never opens Checkout holds its discount code use forever

**File:** backend/app/crud/order.py:379 (use taken in `_take_discount_use`; given back only in `release` at backend/app/crud/order.py:565)
**Found:** 2026-12-12 by /audit independent (scope: current; lens: quality, security)
**Why it matters:** A use is taken when `POST /orders` creates the pending order, and is given back only by `release`, which runs on a Checkout Session expiry or payment-failure webhook or the event-cancellation job. A pending order that never gets a Checkout Session has none of those triggers: the buyer closes the tab between the two calls, `checkout-session` returns 503 (payments not configured) or 502 (Stripe error) and the booking box only shows a message (frontend/app/pages/events/[id].vue:246-256), or a signed-in user posts orders directly to the API. There is no route for a buyer to cancel a pending order and no sweeper. Each such order keeps one use of a capped code permanently, so "used 10 of 10" can show while fewer orders were ever paid, and later buyers get "This discount code has reached its usage limit." The same gap already exists for reserved stock (pre-existing); the spec chose "like inventory" deliberately, so this extends a known limitation rather than breaking the contract. A manager can work around it by raising max uses. Code path confirmed; not reproduced in a browser.
**Suggested fix:** Needs a user decision because it changes spec behavior. Options: accept it as a known limitation alongside stock reservation and note it in the spec; or count a use only for orders that are paid or have an open Checkout Session (take the use in the checkout-session endpoint under the order lock, and immediately for a free order). A pending-order expiry job would also fix stock but is new machinery and should be its own feature. No current requirement is lost with the first option.
**Resolution:**

### F-29 [P3] open - A join that races a restock can leave the user waiting on a type that has stock

**File:** backend/app/api/v1/waitlist.py:70 (stock check before the insert at backend/app/api/v1/waitlist.py:75)
**Found:** 2026-12-14 by /audit independent (scope: current; lens: quality)
**Why it matters:** `join_waitlist` checks `quantity_available > 0` on a row it read without a lock, then inserts. If a refund or release restocks the type and runs its claim between that check and the insert, the entry is created after the claim and nobody notifies it. The user stays "on the waitlist" for a type that has tickets, and the host sees a waiting count on an in-stock type, until some later stock change claims them. Impact is low: the event page shows the stepper whenever stock is above 0, so the user can still book. The race window is narrow. Confirmed from the code path only, not reproduced.
**Suggested fix:** Optional. After the insert, call `crud.waitlist.claim_available` for that type (cheap, and it is a no-op while stock is 0), or accept this as a known limitation. No current requirement is lost.
**Resolution:**
