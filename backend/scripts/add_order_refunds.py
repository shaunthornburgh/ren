"""One-off schema migration: add refund tracking to orders.

`Base.metadata.create_all` never alters existing tables or enum types, so this
adds the REFUNDED label to the `order_status` enum (SQLAlchemy stores member
names, like the existing PENDING/PAID/CANCELLED) plus the `refunded_amount`
and `refunded_at` columns.

Idempotent. Run inside the backend container:
    docker exec ren-backend python -m scripts.add_order_refunds
"""

from sqlalchemy import text

from app.core.database import engine


def run() -> None:
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TYPE order_status ADD VALUE IF NOT EXISTS 'REFUNDED'")
        )
        print("OK: order_status REFUNDED")
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS refunded_amount "
                "NUMERIC(10, 2) NOT NULL DEFAULT 0"
            )
        )
        print("OK: refunded_amount column")
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS refunded_at "
                "TIMESTAMP WITH TIME ZONE"
            )
        )
        print("OK: refunded_at column")


if __name__ == "__main__":
    run()
