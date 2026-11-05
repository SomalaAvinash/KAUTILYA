
from database.db_connection import get_connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    # 1. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE
        )
    """)

    # 2. Families table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS families (
            family_id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_name TEXT NOT NULL
        )
    """)

    # 3. Family members table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_members (
            family_id INTEGER,
            user_id INTEGER,
            role TEXT DEFAULT 'Member',
            PRIMARY KEY (family_id, user_id),
            FOREIGN KEY (family_id) REFERENCES families(family_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    # 4. Subscriptions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscriptions (
            subscription_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            service_name TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            billing_cycle TEXT NOT NULL,
            next_payment_date TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            last_used_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    # 5. Payments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscription_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            payment_date TEXT,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (subscription_id)
                REFERENCES subscriptions(subscription_id)
        )
    """)

    # 6. Reminders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            reminder_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscription_id INTEGER NOT NULL,
            reminder_date TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (subscription_id)
                REFERENCES subscriptions(subscription_id)
        )
    """)

    # 7. Price history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscription_id INTEGER NOT NULL,
            old_price REAL NOT NULL,
            new_price REAL NOT NULL,
            changed_date TEXT NOT NULL,
            FOREIGN KEY (subscription_id)
                REFERENCES subscriptions(subscription_id)
        )
    """)

    # 8. Usage logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usage_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscription_id INTEGER NOT NULL,
            usage_date TEXT NOT NULL,
            FOREIGN KEY (subscription_id)
                REFERENCES subscriptions(subscription_id)
        )
    """)

    connection.commit()
    connection.close()

    print("KAUTILYA database tables created successfully!")


if __name__ == "__main__":
    create_tables()
