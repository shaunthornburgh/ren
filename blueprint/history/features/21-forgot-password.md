# Feature: Forgot password

**From build-plan:** feature 21
**Build attempt:** 1
**Branch:** feature/forgot-password
**Status:** verified

## Goal

Someone who has forgotten their password can request a reset link by email,
choose a new password from that link, and sign in again. Resetting signs out
every session that was already signed in. The request form never reveals
whether an account exists, and it can't be used to flood an inbox.

## In scope

Decisions confirmed with the user for this spec:

| Rule | Decision |
|---|---|
| Link lifetime | 1 hour, and single-use: the link stops working once the password changes |
| Existing sessions | Signed out by a reset (login tokens issued before the change are rejected) |
| Throttling | At most one reset email per account every **5 minutes**. The user asked for "every few minutes"; 5 is this spec's value, so change it on review if needed |

- `POST /api/v1/auth/forgot-password` and `POST /api/v1/auth/reset-password`
- A reset email with the link
- Two user columns, `password_changed_at` and `password_reset_sent_at`, with a schema script
- Rejecting login tokens issued before the last password change
- Frontend: a "Forgot password?" link on `/login`, new `/forgot-password` and `/reset-password` pages, and a success notice on `/login`

## Out of scope

- Changing the password while signed in (from the account page)
- Rate limiting by IP address, or a CAPTCHA
- Email verification at registration
- Changing how emails are matched: lookups stay exact-match, like login
- Throttle or reset changes to the admin user tools

## Build loop

`workflow.stepReview` is `feature`, so build every step, then stop once for
review at the end. `workflow.checkpointCommits` is `disabled`; `/complete`
makes the only commit. No test runner is configured. Verify with the running
app (`docker compose up`), `http://localhost:8000/docs`, an in-process
TestClient script against the dev database (cleaning up its data), the console
email backend, and `docker compose exec frontend npm run build`.

## Build steps

- [x] **1. Columns and session sign-out.**
  - Add `User.password_changed_at` and `User.password_reset_sent_at`, both `DateTime(timezone=True)`, nullable, default null.
  - Add `backend/scripts/add_user_password_reset.py`, which adds both columns with `ADD COLUMN IF NOT EXISTS`.
  - In `deps.py`, `get_current_user` and `get_current_user_optional` reject a token when the user has a `password_changed_at` and the token's `iat` is missing or earlier than `int(password_changed_at.timestamp())`. `get_current_user` raises the existing 401; the optional variant returns `None`.

  *Done when:*
  - The script runs twice without error.
  - Existing logins still work, because the column is null.
  - Setting a user's `password_changed_at` to now makes their earlier token get 401 from `/auth/me`, and a fresh login works.

- [x] **2. Reset backend.**
  - **`core/security.py`:** `create_password_reset_token(user)` and `verify_password_reset_token(token) -> (user_id, fingerprint) | None` (contract below).
  - **`core/email.py`:** a `PasswordResetEmail` dataclass and `send_password_reset_email`, best-effort and never raising.
  - **`crud/user.py`:**
    - `claim_reset_email_slot(db, *, user_id) -> bool`, the atomic cooldown update.
    - `reset_password(db, *, user_id, fingerprint, new_password) -> bool`: lock the user row `FOR UPDATE` with `populate_existing`, re-check `is_active` and the fingerprint under the lock, then set `hashed_password`, set `password_changed_at = now()`, clear `password_reset_sent_at`, and commit.
  - **Routes in `api/v1/auth.py`:** as in Data / contracts.

  *Done when:*
  - Requesting a reset for an existing active user logs the email, with its link, to the console.
  - An unknown email, an inactive user, and a second request within 5 minutes all return the same 202, and no email is sent.
  - The link's token resets the password: the old password fails, the new one works, and the old login token gets 401.
  - Reusing the token, using an expired or tampered token, or using a normal login token as the reset token all return 400.
  - A reset token used as a Bearer token on `/auth/me` gets 401.
  - A password shorter than 8 or longer than 128 characters returns 422.

- [x] **3. Frontend pages.**
  - **`login.vue`:** add a "Forgot password?" link to `/forgot-password`. When `?reset=1` is present, show a `role="status"` notice: "Your password was updated. Sign in with your new password."
  - **`pages/forgot-password.vue`:** an email field and a submit button (disabled with "Sending…" while busy). On 202 it replaces the form with a neutral confirmation, in an `aria-live="polite"` region, that repeats the API message. A 422 or network error shows a `role="alert"` message and keeps the form.
  - **`pages/reset-password.vue`:**
    - Sets `useHead({ meta: [{ name: 'referrer', content: 'no-referrer' }] })` so the token isn't sent in Referer headers.
    - Reads `token` from the query. If it's missing, it shows "This reset link is invalid or has expired." with a link to `/forgot-password`.
    - Fields: new password and confirm, both `autocomplete="new-password"`, `minlength` 8 and `maxlength` 128.
    - A client-side mismatch or length error is shown next to the field with `aria-describedby` and `aria-invalid`, and clears when the user edits.
    - On a 400 it shows the API message with the `/forgot-password` link. On success it calls `logout()` and goes to `/login?reset=1`.
  - Both pages are public, with no auth middleware, and follow `login.vue`'s card and input styles.

  *Done when:* the frontend build passes, and the pages behave as described when walked through with the dev server and a console-logged link (record whether this was actually run).

## Files / areas

- **Backend:**
  - `app/models/user.py`
  - `app/deps.py`
  - `app/core/security.py`, `app/core/email.py`
  - `app/crud/user.py`
  - `app/schemas/user.py` (request schemas)
  - `app/api/v1/auth.py`
  - new `scripts/add_user_password_reset.py`
- **Frontend:**
  - `app/pages/login.vue`
  - new `app/pages/forgot-password.vue`, `app/pages/reset-password.vue`

## Data / contracts

- **Columns:** `users.password_changed_at` and `users.password_reset_sent_at`, both `TIMESTAMP WITH TIME ZONE NULL`. Nothing is backfilled.
- **Reset token:** a JWT signed with HS256 (`settings.ALGORITHM`).
  - It uses a **derived key** `f"{settings.SECRET_KEY}:password-reset"`, so it can never pass as a login token, and a login token can never pass as a reset token.
  - Claims: `sub` (the user id as a string), `purpose: "password_reset"`, `iat`, `exp = iat + 60 min`, and `pwd`, the first 16 hex characters of `sha256(hashed_password)`.
  - Verifying it means: the signature and `exp` are valid, `purpose` matches, and the user exists, is active, and has a `pwd` that matches the current hash (compared with `hmac.compare_digest`).
  - Changing the password changes the hash, which is what makes the token single-use.
  - The 60-minute lifetime and the 5-minute cooldown are module constants, not new environment settings.
- **`POST /auth/forgot-password`**
  - Body: `{email: EmailStr}`.
  - Always returns `202 {"detail": "If an account exists for that email, we've sent a link to reset your password."}`, unless the body is invalid (422).
  - It sends the email only when the user exists and is active, and the cooldown is claimed with `UPDATE users SET password_reset_sent_at = now() WHERE id = :id AND is_active AND (password_reset_sent_at IS NULL OR password_reset_sent_at < now() - interval '5 minutes') RETURNING id`. That single update is atomic, so concurrent requests send at most one email.
  - The email is queued as a background task, so response time doesn't reveal whether the account exists.
- **`POST /auth/reset-password`**
  - Body: `{token: str (1–2048), password: str (8–128, the same rule as registration)}`.
  - Success returns `200 {"detail": "Your password has been updated. Please sign in."}`.
  - Any invalid, expired, used or wrong-purpose token, or an inactive user, returns `400 {"detail": "This reset link is invalid or has expired."}`.
  - It does not sign the user in.
- **Session sign-out:** a token is rejected if `iat < int(password_changed_at.timestamp())`. Precision is to the second: a login token issued in the same second as the reset, before it, survives. That edge is accepted.
- **Email:**
  - Subject: "Reset your {EMAILS_FROM_NAME} password".
  - Text and HTML parts. The link is `{FRONTEND_URL}/reset-password?token=<token>`. The body says the link expires in 1 hour and can be ignored if the reader didn't ask for it. The HTML is escaped like the other builders.
  - The console backend logs the body in dev (that is how the link is tested). Nothing else logs the token or the email address beyond the existing `_deliver` lines.

## Testing

No test runner is configured, so this feature adds no automated tests. The
evidence is the step 2 cases, run with FastAPI TestClient against the dev database, plus the
script run twice and the frontend build. Users created for the checks are deleted afterwards.
Don't claim a browser walkthrough unless it was run.

## Implementation record

Evidence (2026-12-12):

- **Migration.** `scripts.add_user_password_reset` ran twice without error.
- **In-process checks.** A FastAPI TestClient script ran against the dev database with throwaway users (deleted afterwards) and reset emails captured, and all 24 checks passed. The script is at `/private/tmp/claude-501/s/134324148313/scratchpad/reset_check.py`.
  - Step 1: login works while the column is null, a token from before a change gets 401, and a fresh login works.
  - Step 2: one email for an active user, and identical 202 replies with no email for unknown, inactive and throttled requests. Bad email gives 422. The reset token is rejected as a Bearer token (401), a login token is rejected as a reset token (400), and tampered and expired tokens get 400. Passwords shorter than 8 or longer than 128 get 422. A valid reset gives 200; afterwards the old password fails, the new one works, the token from before the reset gets 401 and a new one works. Reusing the token gives 400, the cooldown is cleared, an inactive user's token gives 400, and the email subject, link and expiry are correct.
- **Console email.** `send_password_reset_email` logged the subject, link and expiry through the dev console backend.
- **Pages.** On the already-running dev server, `/forgot-password`, `/reset-password?token=…` (with the no-referrer meta), `/reset-password` with no token (the invalid-link message) and `/login?reset=1` (the notice and the "Forgot password?" link) all returned 200 and rendered as specified. Submitting the forms in a browser was **not** done.
- **Build.** `docker compose exec frontend npm run build` passed.
- **Small deviation.** The email says "expires in 60 minutes" (from the constant) rather than "1 hour". The forgot-password confirmation on the page says "The link expires in 1 hour."

## Notes for the AI

- **Never reveal account existence.** `forgot-password` gives the same status, body and timing behaviour for unknown, inactive, throttled and successful requests.
- **Tokens are never logged** outside the dev console email body.
- **Signed-out sessions need no frontend change.** `useAuth.fetchUser` already clears a token that `/auth/me` rejects, and the reset page also calls `logout()`.
- **Concurrent resets with one token:** the row lock plus the fingerprint re-check means only the first one wins.
- **Keep it simple:** no new table, dependency or env setting. Reuse `hash_password`, the email helpers and the login page styles.

<!-- blueprint:completion {"schemaVersion":2,"specBytes":11699,"specSha256":"6cd809fb85533f53e5cabf10613474af7220a1c5c0d511dc882fbe5bb885be52","branch":"refs/heads/feature/forgot-password","head":"0a7e53984b0f565156819fcf5f6c3c3863de3801","baseRef":"refs/heads/main","baseCommit":"8ce5d76a0ed0da81c119f9aa56d82f51bd72caf9","sourceTree":"63ae546b4a0598d33c49229c1474deb74e5a4e65","landing":"local-merge","absentOptional":[]} -->

## Findings

No findings were resolved by this feature. F-21 (P2, unverified) and F-22 (P3, open) were raised by its independent review and remain in the live ledger.

## Independent review

**Status:** passed
**Target commit:** 0a7e53984b0f565156819fcf5f6c3c3863de3801
**Base commit:** 8ce5d76a0ed0da81c119f9aa56d82f51bd72caf9
**Base ref:** main
**Spec hash:** 6cd809fb85533f53e5cabf10613474af7220a1c5c0d511dc882fbe5bb885be52
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-12T14:44:27Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-12T14:46:55Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `8ce5d76a0ed0da81c119f9aa56d82f51bd72caf9..0a7e53984b0f565156819fcf5f6c3c3863de3801` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (HEAD equals target, merge base equals base, spec hash matches, only review.md differed)
- `docker exec ren-backend python -m compileall -q app scripts`: pass
- `docker compose exec -T frontend npm run build`: pass
- `docker exec ren-backend python -c "<print bcrypt, passlib, jose versions; hash a 100-character password>"`: pass (bcrypt 4.0.1, passlib 1.7.4, jose 3.5.0; long passwords hash without error)
- Test command: unavailable (no test runner configured)
- Lint command: unavailable (no linter configured)

### Evidence

- Reviewed the full `8ce5d76..0a7e539` delta: backend auth routes, security, email, crud, deps, model, schemas, schema script; frontend login, forgot-password and reset-password pages; the spec.
- Key separation: reset tokens sign with `SECRET_KEY + ":password-reset"` and carry `purpose`; login tokens decode only with `SECRET_KEY` (backend/app/core/security.py:49-56, 67-105). Neither verifies under the other's key. `exp` is enforced by jose, and `algorithms=[HS256]` is pinned.
- Single use: the `pwd` fingerprint of the current hash is re-checked with `hmac.compare_digest` under `SELECT ... FOR UPDATE` with `populate_existing` (backend/app/crud/user.py:147-177). A second concurrent reset blocks, then sees the new hash and returns 400.
- Cooldown: one `UPDATE ... WHERE ... RETURNING` statement (backend/app/crud/user.py:127-144). A concurrent second update re-evaluates the WHERE on the committed row under READ COMMITTED and matches nothing.
- Session sign-out: `_user_from_token` (backend/app/deps.py:47-64) is the only path that resolves a user from a token. Both `get_current_user` and `get_current_user_optional` use it. A grep found no other `decode_access_token` or `jwt.decode` callers.
- Enumeration: identical 202 body for every case; the email is sent from a background task to the stored address. Account existence is already exposed by `/auth/register` (409) and the `/auth/login` inactive 403, which predate this delta.
- Frontend: the no-referrer meta is set on the reset page; the token is sent only in the POST body; `role="alert"` and `aria-live` regions are present on the new forms.

### Findings

- F-21 [P2] unverified: reset links are logged whenever the console email fallback is active
- F-22 [P3] open: reset-password field errors are not announced when submit fails

### Remaining risk

- No test runner is configured, so there are no automated tests for token, cooldown or sign-out logic. The builder's TestClient evidence was not rerun.
- No linter is configured.
- Browser form submission was not walked through by the reviewer or, per the spec, by the builder.
- Whether production sets SMTP is not visible in the repository (F-21).
- Residual timing difference: an existing account costs one extra UPDATE and commit on `forgot-password`. This is low value given the existing register and login disclosures.
- The reset token stays in the address bar, browser history and frontend host access logs until it is used or expires. This is inherent to the spec's link design.
- Login tokens issued in the same second as a reset, before it, survive. The spec accepts this.
