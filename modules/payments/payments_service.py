from datetime import datetime
from database.db_connection import get_connection
from utils.date_utils import (
    get_today_str,
    parse_date,
    calculate_next_payment_date,
)


def get_due_subscriptions(user_id: int) -> list[dict]:
    """
    Fetch active subscriptions enriched with days_remaining and urgency status.
    """
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT * FROM subscriptions
            WHERE user_id = ? AND status = 'Active'
            ORDER BY next_payment_date ASC
            """,
            (user_id,),
        )
        subs = cursor.fetchall()
        today = datetime.now().date()

        for sub in subs:
            due_dt = parse_date(sub["next_payment_date"]).date()
            days_left = (due_dt - today).days
            sub["days_remaining"] = days_left

            if days_left < 0:
                sub["urgency"] = f"Overdue ({abs(days_left)}d)"
            elif days_left == 0:
                sub["urgency"] = "Due Today"
            elif days_left <= 7:
                sub["urgency"] = f"In {days_left} days"
            else:
                sub["urgency"] = f"In {days_left} days"

        return subs
    finally:
        connection.close()


def mark_subscription_paid(subscription_id: int, payment_date: str | None = None) -> str:
    """
    1. Inserts a 'Paid' record into the payments table.
    2. Marks any 'Pending' reminders for this subscription as 'Completed'.
    3. Advances next_payment_date on the subscription by one billing cycle.
    Returns the new next_payment_date.
    """
    paid_on = payment_date.strip() if payment_date else get_today_str()
    # Validate date format
    parse_date(paid_on)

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
        sub = cursor.fetchone()
        if not sub:
            raise ValueError("Subscription not found.")

        due_date = sub["next_payment_date"]
        amount = sub["amount"]
        new_next_date = calculate_next_payment_date(due_date, sub["billing_cycle"])

        # 1. Insert into payments table
        cursor.execute(
            """
            INSERT INTO payments (
                subscription_id, amount, due_date, payment_date, status
            )
            VALUES (?, ?, ?, ?, 'Paid')
            """,
            (subscription_id, amount, due_date, paid_on),
        )

        # 2. Complete pending reminders for this subscription
        cursor.execute(
            """
            UPDATE reminders
            SET status = 'Completed'
            WHERE subscription_id = ? AND status = 'Pending'
            """,
            (subscription_id,),
        )

        # 3. Advance subscription next_payment_date
        cursor.execute(
            """
            UPDATE subscriptions
            SET next_payment_date = ?
            WHERE subscription_id = ?
            """,
            (new_next_date, subscription_id),
        )

        connection.commit()
        return new_next_date
    finally:
        connection.close()


def get_payment_history(user_id: int) -> list[dict]:
    """Fetch all recorded payments joined with subscription details."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT p.payment_id, s.service_name, s.category,
                   p.amount, p.due_date, p.payment_date, p.status
            FROM payments p
            JOIN subscriptions s ON p.subscription_id = s.subscription_id
            WHERE s.user_id = ?
            ORDER BY p.payment_date DESC, p.payment_id DESC
            """,
            (user_id,),
        )
        return cursor.fetchall()
    finally:
        connection.close()


def add_reminder(subscription_id: int, reminder_date: str) -> int:
    """Schedule a new payment reminder."""
    parse_date(reminder_date)
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO reminders (subscription_id, reminder_date, status)
            VALUES (?, ?, 'Pending')
            """,
            (subscription_id, reminder_date.strip()),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def get_reminders(user_id: int) -> list[dict]:
    """Fetch all reminders joined with subscription names."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT r.reminder_id, r.subscription_id, s.service_name,
                   s.amount, s.next_payment_date, r.reminder_date, r.status
            FROM reminders r
            JOIN subscriptions s ON r.subscription_id = s.subscription_id
            WHERE s.user_id = ?
            ORDER BY r.reminder_date ASC
            """,
            (user_id,),
        )
        return cursor.fetchall()
    finally:
        connection.close()


def update_reminder_status(reminder_id: int, status: str) -> bool:
    """Mark a reminder as Completed or Dismissed."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE reminders SET status = ? WHERE reminder_id = ?",
            (status, reminder_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def delete_reminder(reminder_id: int) -> bool:
    """Delete a reminder by ID."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM reminders WHERE reminder_id = ?", (reminder_id,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()