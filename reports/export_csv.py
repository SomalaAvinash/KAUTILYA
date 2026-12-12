import csv
from database.db_connection import get_connection
from modules.analytics.analytics_service import (
    get_category_breakdown,
    get_member_spend_breakdown,
)


def export_subscriptions_csv(filepath: str) -> int:
    """Export all subscriptions with owner names to a CSV file. Returns row count."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT s.subscription_id, u.name AS owner, s.service_name,
                   s.category, s.amount, s.billing_cycle,
                   s.next_payment_date, s.status, s.last_used_date
            FROM subscriptions s
            JOIN users u ON s.user_id = u.user_id
            ORDER BY s.subscription_id ASC
            """
        )
        rows = cursor.fetchall()
        headers = [
            "Subscription ID",
            "Owner",
            "Service Name",
            "Category",
            "Amount (INR)",
            "Billing Cycle",
            "Next Payment Date",
            "Status",
            "Last Used Date",
        ]

        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

        return len(rows)
    finally:
        connection.close()


def export_payments_csv(filepath: str) -> int:
    """Export all payment history records to a CSV file. Returns row count."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT p.payment_id, s.service_name, s.category,
                   p.amount, p.due_date, p.payment_date, p.status
            FROM payments p
            JOIN subscriptions s ON p.subscription_id = s.subscription_id
            ORDER BY p.payment_date DESC, p.payment_id DESC
            """
        )
        rows = cursor.fetchall()
        headers = [
            "Payment ID",
            "Service Name",
            "Category",
            "Amount Paid (INR)",
            "Due Date",
            "Payment Date",
            "Status",
        ]

        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

        return len(rows)
    finally:
        connection.close()


def export_expense_summary_csv(filepath: str) -> int:
    """Export category-wise and member-wise monthly/yearly expense breakdown to CSV."""
    categories = get_category_breakdown()
    members = get_member_spend_breakdown()

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["--- CATEGORY EXPENSE SUMMARY ---"])
        writer.writerow(["Category", "Monthly Spend (INR)", "Yearly Spend (INR)"])
        for c in categories:
            writer.writerow([c["category"], c["monthly"], c["yearly"]])

        writer.writerow([])
        writer.writerow(["--- FAMILY MEMBER EXPENSE SUMMARY ---"])
        writer.writerow(["Member Name", "Monthly Spend (INR)", "Yearly Spend (INR)"])
        for m in members:
            writer.writerow([m["name"], m["monthly"], m["yearly"]])

    return len(categories) + len(members)