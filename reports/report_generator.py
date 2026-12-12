import json
from datetime import datetime
from database.db_connection import get_connection


TABLES_IN_ORDER = [
    "users",
    "families",
    "family_members",
    "subscriptions",
    "payments",
    "reminders",
    "price_history",
    "usage_logs",
]


def backup_database_to_json(filepath: str) -> dict[str, int]:
    """
    Dump all 8 KAUTILYA tables into a structured JSON backup file.
    Returns a dictionary of {table_name: row_count}.
    """
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        backup_payload = {
            "app": "KAUTILYA",
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tables": {},
        }
        counts: dict[str, int] = {}

        for table in TABLES_IN_ORDER:
            cursor.execute(f"SELECT * FROM {table}")
            rows = cursor.fetchall()
            backup_payload["tables"][table] = rows
            counts[table] = len(rows)

        with open(filepath, mode="w", encoding="utf-8") as f:
            json.dump(backup_payload, f, indent=4, ensure_ascii=False)

        return counts
    finally:
        connection.close()


def restore_database_from_json(filepath: str) -> dict[str, int]:
    """
    Restore all 8 KAUTILYA tables from a valid JSON backup file.
    Replaces existing records safely inside a single transaction.
    """
    with open(filepath, mode="r", encoding="utf-8") as f:
        payload = json.load(f)

    if payload.get("app") != "KAUTILYA" or "tables" not in payload:
        raise ValueError("Selected file is not a valid KAUTILYA JSON backup.")

    tables_data = payload["tables"]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = OFF")

        # Delete in reverse dependency order
        for table in reversed(TABLES_IN_ORDER):
            cursor.execute(f"DELETE FROM {table}")

        # Reset autoincrement sequences if table exists
        cursor.execute("DELETE FROM sqlite_sequence")

        counts: dict[str, int] = {}
        for table in TABLES_IN_ORDER:
            rows = tables_data.get(table, [])
            counts[table] = len(rows)
            if not rows:
                continue

            columns = list(rows[0].keys())
            col_list = ", ".join(columns)
            placeholders = ", ".join(["?"] * len(columns))
            insert_sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"

            values = [tuple(row[col] for col in columns) for row in rows]
            cursor.executemany(insert_sql, values)

        connection.commit()
        cursor.execute("PRAGMA foreign_keys = ON")
        return counts
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()