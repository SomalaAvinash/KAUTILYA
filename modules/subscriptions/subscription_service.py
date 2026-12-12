from database.db_connection import get_connection
from utils.date_utils import get_today_str


def ensure_default_user(name: str = "Avinash", email: str = "avinash@kautilya.local") -> int:
    """Ensure at least one user exists in the database and return user_id."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT user_id FROM users LIMIT 1")
        row = cursor.fetchone()
        if row:
            return row[0]

        cursor.execute(
            "INSERT INTO users (name, email) VALUES (?, ?)",
            (name, email),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def add_subscription(
    user_id: int,
    service_name: str,
    category: str,
    amount: float,
    billing_cycle: str,
    next_payment_date: str,
    status: str = "Active",
    last_used_date: str | None = None,
) -> int:
    """Insert a new subscription and return its subscription_id."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO subscriptions (
                user_id, service_name, category, amount,
                billing_cycle, next_payment_date, status, last_used_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                service_name.strip(),
                category.strip(),
                float(amount),
                billing_cycle.strip(),
                next_payment_date.strip(),
                status.strip(),
                last_used_date,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def get_all_subscriptions(user_id: int | None = None, status: str | None = None) -> list[dict]:
    """Fetch subscriptions ordered by next_payment_date."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        query = "SELECT * FROM subscriptions WHERE 1=1"
        params = []

        if user_id is not None:
            query += " AND user_id = ?"
            params.append(user_id)

        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY next_payment_date ASC"
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        connection.close()


def get_subscription_by_id(subscription_id: int) -> dict | None:
    """Fetch a single subscription by ID."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT * FROM subscriptions WHERE subscription_id = ?",
            (subscription_id,),
        )
        return cursor.fetchone()
    finally:
        connection.close()


def update_subscription(
    subscription_id: int,
    service_name: str,
    category: str,
    amount: float,
    billing_cycle: str,
    next_payment_date: str,
    status: str,
    last_used_date: str | None = None,
) -> bool:
    """
    Update a subscription and log any price change into price_history.
    """
    existing = get_subscription_by_id(subscription_id)
    if not existing:
        return False

    connection = get_connection()
    cursor = connection.cursor()
    try:
        old_price = float(existing["amount"])
        new_price = float(amount)

        cursor.execute(
            """
            UPDATE subscriptions
            SET service_name = ?,
                category = ?,
                amount = ?,
                billing_cycle = ?,
                next_payment_date = ?,
                status = ?,
                last_used_date = ?
            WHERE subscription_id = ?
            """,
            (
                service_name.strip(),
                category.strip(),
                new_price,
                billing_cycle.strip(),
                next_payment_date.strip(),
                status.strip(),
                last_used_date,
                subscription_id,
            ),
        )

        if old_price != new_price:
            cursor.execute(
                """
                INSERT INTO price_history (
                    subscription_id, old_price, new_price, changed_date
                )
                VALUES (?, ?, ?, ?)
                """,
                (subscription_id, old_price, new_price, get_today_str()),
            )

        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def delete_subscription(subscription_id: int) -> bool:
    """Delete a subscription and its dependent records safely."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM payments WHERE subscription_id = ?", (subscription_id,))
        cursor.execute("DELETE FROM reminders WHERE subscription_id = ?", (subscription_id,))
        cursor.execute("DELETE FROM price_history WHERE subscription_id = ?", (subscription_id,))
        cursor.execute("DELETE FROM usage_logs WHERE subscription_id = ?", (subscription_id,))
        cursor.execute("DELETE FROM subscriptions WHERE subscription_id = ?", (subscription_id,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()