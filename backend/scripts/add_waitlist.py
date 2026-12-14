"""One-off schema migration: add waitlists.

Creates the `waitlist_entries` table if missing, and adds the
WAITLIST_AVAILABLE label to the `notification_type` enum (SQLAlchemy stores
member names), which `Base.metadata.create_all` can't do for an existing type.

Idempotent. Run inside the backend container:
    docker exec ren-backend python -m scripts.add_waitlist
"""

from sqlalchemy import text

from app.core.database import engine
from app.models.waitlist_entry import WaitlistEntry


def run() -> None:
    WaitlistEntry.__table__.create(bind=engine, checkfirst=True)
    print("OK: waitlist_entries table")
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TYPE notification_type "
                "ADD VALUE IF NOT EXISTS 'WAITLIST_AVAILABLE'"
            )
        )
        print("OK: notification_type WAITLIST_AVAILABLE")


if __name__ == "__main__":
    run()
