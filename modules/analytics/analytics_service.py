from datetime import datetime
from database.db_connection import get_connection
from utils.date_utils import get_today_str, parse_date


def monthly_equivalent(amount: float, cycle: str) -> float:
    cycle = cycle.strip().lower()
    if cycle == "weekly":
        return amount * 4.33
    if cycle == "quarterly":
        return amount / 3.0
    if cycle == "yearly":
        return amount / 12.0
    return amount


def get_category_breakdown() -> list[dict]:
    """Return monthly and yearly spend grouped by category for all active subscriptions."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT category, amount, billing_cycle
            FROM subscriptions
            WHERE status = 'Active'
            """
        )
        rows = cursor.fetchall()
        totals: dict[str, float] = {}
        for r in rows:
            cat = r["category"]
            totals[cat] = totals.get(cat, 0.0) + monthly_equivalent(
                r["amount"], r["billing_cycle"]
            )

        result = [
            {
                "category": cat,
                "monthly": round(val, 2),
                "yearly": round(val * 12, 2),
            }
            for cat, val in totals.items()
        ]
        result.sort(key=lambda x: x["monthly"], reverse=True)
        return result
    finally:
        connection.close()


def get_member_spend_breakdown() -> list[dict]:
    """Return monthly and yearly spend per user/family member."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT u.user_id, u.name, s.amount, s.billing_cycle
            FROM users u
            LEFT JOIN subscriptions s
              ON u.user_id = s.user_id AND s.status = 'Active'
            """
        )
        rows = cursor.fetchall()
        member_totals: dict[str, float] = {}
        for r in rows:
            name = r["name"]
            if name not in member_totals:
                member_totals[name] = 0.0
            if r["amount"] is not None:
                member_totals[name] += monthly_equivalent(
                    r["amount"], r["billing_cycle"]
                )

        return [
            {
                "name": name,
                "monthly": round(val, 2),
                "yearly": round(val * 12, 2),
            }
            for name, val in member_totals.items()
        ]
    finally:
        connection.close()


def get_price_history_records() -> list[dict]:
    """Fetch all price changes joined with subscription service name."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ph.history_id, s.service_name, s.category,
                   ph.old_price, ph.new_price, ph.changed_date
            FROM price_history ph
            JOIN subscriptions s ON ph.subscription_id = s.subscription_id
            ORDER BY ph.changed_date DESC, ph.history_id DESC
            """
        )
        records = cursor.fetchall()
        for rec in records:
            diff = rec["new_price"] - rec["old_price"]
            pct = (diff / rec["old_price"] * 100) if rec["old_price"] > 0 else 0.0
            rec["difference"] = diff
            rec["pct_change"] = pct
        return records
    finally:
        connection.close()


def detect_unused_subscriptions(inactive_days_threshold: int = 30) -> list[dict]:
    """
    Identify active subscriptions that have never been used or haven't been used
    in at least `inactive_days_threshold` days.
    """
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT s.subscription_id, s.service_name, s.category,
                   s.amount, s.billing_cycle, s.last_used_date, u.name AS owner_name
            FROM subscriptions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.status = 'Active'
            ORDER BY s.amount DESC
            """
        )
        subs = cursor.fetchall()
        today = datetime.now().date()
        flagged = []

        for sub in subs:
            last_used = sub["last_used_date"]
            monthly_cost = monthly_equivalent(sub["amount"], sub["billing_cycle"])
            sub["monthly_cost"] = round(monthly_cost, 2)
            sub["yearly_cost"] = round(monthly_cost * 12, 2)

            if not last_used:
                sub["days_inactive"] = None
                sub["reason"] = "Never used / No usage recorded"
                flagged.append(sub)
            else:
                try:
                    last_dt = parse_date(last_used).date()
                    days_idle = (today - last_dt).days
                    if days_idle >= inactive_days_threshold:
                        sub["days_inactive"] = days_idle
                        sub["reason"] = f"Unused for {days_idle} days"
                        flagged.append(sub)
                except ValueError:
                    sub["days_inactive"] = None
                    sub["reason"] = "Invalid last-used date"
                    flagged.append(sub)

        return flagged
    finally:
        connection.close()


def log_subscription_usage(subscription_id: int, usage_date: str | None = None) -> str:
    """Record usage in usage_logs and update last_used_date on the subscription."""
    used_on = usage_date.strip() if usage_date else get_today_str()
    parse_date(used_on)

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO usage_logs (subscription_id, usage_date)
            VALUES (?, ?)
            """,
            (subscription_id, used_on),
        )
        cursor.execute(
            """
            UPDATE subscriptions
            SET last_used_date = ?
            WHERE subscription_id = ?
            """,
            (used_on, subscription_id),
        )
        connection.commit()
        return used_on
    finally:
        connection.close()