"""One-off schema migration: add discount codes.

Creates the `discount_codes` table (and its `discount_kind` enum) if missing,
then adds `discount_code_id` and `discount_amount` to `orders`, which
`Base.metadata.create_all` can't do for an existing table.

Idempotent. Run inside the backend container:
    docker exec ren-backend python -m scripts.add_discount_codes
"""

from sqlalchemy import text

from app.core.database import engine
from app.models.discount_code import DiscountCode


def run() -> None:
    # Creates the enum type along with the table, skipping both if present.
    DiscountCode.__table__.create(bind=engine, checkfirst=True)
    print("OK: discount_codes table")
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount_code_id "
                "INTEGER REFERENCES discount_codes(id) ON DELETE SET NULL"
            )
        )
        print("OK: discount_code_id column")
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_orders_discount_code_id "
                "ON orders (discount_code_id)"
            )
        )
        print("OK: discount_code_id index")
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount_amount "
                "NUMERIC(10, 2) NOT NULL DEFAULT 0"
            )
        )
        print("OK: discount_amount column")


if __name__ == "__main__":
    run()
