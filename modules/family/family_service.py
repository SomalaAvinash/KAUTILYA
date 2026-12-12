from database.db_connection import get_connection


def _monthly_equivalent(amount: float, cycle: str) -> float:
    cycle = cycle.strip().lower()
    if cycle == "weekly":
        return amount * 4.33
    if cycle == "quarterly":
        return amount / 3.0
    if cycle == "yearly":
        return amount / 12.0
    return amount


def get_or_create_default_family(
    primary_user_id: int, family_name: str = "My Family"
) -> int:
    """
    Ensures at least one family exists and links primary_user_id as Admin.
    Returns family_id.
    """
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT family_id FROM families LIMIT 1")
        row = cursor.fetchone()
        if row:
            family_id = row[0]
        else:
            cursor.execute(
                "INSERT INTO families (family_name) VALUES (?)",
                (family_name.strip(),),
            )
            family_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT OR IGNORE INTO family_members (family_id, user_id, role)
            VALUES (?, ?, 'Admin')
            """,
            (family_id, primary_user_id),
        )
        connection.commit()
        return family_id
    finally:
        connection.close()


def get_family_details(family_id: int) -> dict | None:
    """Return family_id and family_name."""
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT * FROM families WHERE family_id = ?", (family_id,))
        return cursor.fetchone()
    finally:
        connection.close()


def update_family_name(family_id: int, new_name: str) -> bool:
    """Rename the family group."""
    if not new_name or not new_name.strip():
        raise ValueError("Family name cannot be empty.")

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE families SET family_name = ? WHERE family_id = ?",
            (new_name.strip(), family_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def add_family_member(
    family_id: int, name: str, email: str | None = None, role: str = "Member"
) -> int:
    """
    Creates a new user (or reuses existing email) and adds them to family_members.
    Returns user_id.
    """
    if not name or not name.strip():
        raise ValueError("Member name is required.")

    clean_email = email.strip() if email and email.strip() else None

    connection = get_connection()
    cursor = connection.cursor()
    try:
        user_id = None
        if clean_email:
            cursor.execute("SELECT user_id FROM users WHERE email = ?", (clean_email,))
            existing = cursor.fetchone()
            if existing:
                user_id = existing[0]

        if user_id is None:
            cursor.execute(
                "INSERT INTO users (name, email) VALUES (?, ?)",
                (name.strip(), clean_email),
            )
            user_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO family_members (family_id, user_id, role)
            VALUES (?, ?, ?)
            ON CONFLICT(family_id, user_id) DO UPDATE SET role = excluded.role
            """,
            (family_id, user_id, role.strip()),
        )
        connection.commit()
        return user_id
    finally:
        connection.close()


def remove_family_member(family_id: int, user_id: int) -> bool:
    """Removes a member from the family group (cannot remove primary Admin user_id=1)."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT role FROM family_members
            WHERE family_id = ? AND user_id = ?
            """,
            (family_id, user_id),
        )
        row = cursor.fetchone()
        if row and row[0] == "Admin":
            raise ValueError("Cannot remove the primary family Admin.")

        # Reassign any subscriptions of this member back to Admin before removing
        cursor.execute(
            """
            SELECT user_id FROM family_members
            WHERE family_id = ? AND role = 'Admin' LIMIT 1
            """,
            (family_id,),
        )
        admin_row = cursor.fetchone()
        if admin_row:
            cursor.execute(
                "UPDATE subscriptions SET user_id = ? WHERE user_id = ?",
                (admin_row[0], user_id),
            )

        cursor.execute(
            "DELETE FROM family_members WHERE family_id = ? AND user_id = ?",
            (family_id, user_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def get_family_expense_comparison(family_id: int) -> list[dict]:
    """
    Returns each family member with their active subscription count,
    estimated monthly spend, and estimated yearly spend.
    """
    connection = get_connection()
    connection.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT u.user_id, u.name, u.email, fm.role
            FROM family_members fm
            JOIN users u ON fm.user_id = u.user_id
            WHERE fm.family_id = ?
            ORDER BY u.user_id ASC
            """,
            (family_id,),
        )
        members = cursor.fetchall()

        for member in members:
            cursor.execute(
                """
                SELECT amount, billing_cycle
                FROM subscriptions
                WHERE user_id = ? AND status = 'Active'
                """,
                (member["user_id"],),
            )
            subs = cursor.fetchall()
            monthly = sum(
                _monthly_equivalent(s["amount"], s["billing_cycle"]) for s in subs
            )
            member["active_count"] = len(subs)
            member["monthly_spend"] = monthly
            member["yearly_spend"] = monthly * 12

        return members
    finally:
        connection.close()


def assign_subscription_to_member(subscription_id: int, user_id: int) -> bool:
    """Reassign an existing subscription to a specific family member."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE subscriptions SET user_id = ? WHERE subscription_id = ?",
            (user_id, subscription_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()