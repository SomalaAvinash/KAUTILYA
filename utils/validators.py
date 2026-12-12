from utils.date_utils import parse_date


VALID_BILLING_CYCLES = ("Weekly", "Monthly", "Quarterly", "Yearly")
VALID_STATUSES = ("Active", "Paused", "Cancelled")


def validate_subscription_input(
    service_name: str,
    category: str,
    amount_str: str,
    billing_cycle: str,
    next_payment_date: str,
    status: str = "Active",
) -> tuple[bool, str, float]:
    """
    Validate subscription form inputs.
    Returns (is_valid, error_message, parsed_amount).
    """
    if not service_name or not service_name.strip():
        return False, "Service name is required.", 0.0

    if not category or not category.strip():
        return False, "Category is required.", 0.0

    try:
        amount = float(amount_str)
        if amount < 0:
            return False, "Amount cannot be negative.", 0.0
    except ValueError:
        return False, "Amount must be a valid number.", 0.0

    if billing_cycle not in VALID_BILLING_CYCLES:
        return False, f"Billing cycle must be one of: {', '.join(VALID_BILLING_CYCLES)}.", 0.0

    try:
        parse_date(next_payment_date)
    except ValueError:
        return False, "Next payment date must be in YYYY-MM-DD format.", 0.0

    if status not in VALID_STATUSES:
        return False, f"Status must be one of: {', '.join(VALID_STATUSES)}.", 0.0

    return True, "", amount