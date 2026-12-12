"""One-off schema migration: add password-reset columns to users.

`Base.metadata.create_all` never alters existing tables, so this adds
`password_changed_at` (login tokens issued before it are rejected) and
`password_reset_sent_at` (throttles reset emails). Both are nullable; nothing
is backfilled.

Idempotent. Run inside the backend container:
    docker exec ren-backend python -m scripts.add_user_password_reset
"""

from sqlalchemy import text

from app.core.database import engine


def run() -> None:
    with engine.begin() as conn:
        for column in ("password_changed_at", "password_reset_sent_at"):
            conn.execute(
                text(
                    f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {column} "
                    "TIMESTAMP WITH TIME ZONE"
                )
            )
            print(f"OK: {column} column")


if __name__ == "__main__":
    run()
