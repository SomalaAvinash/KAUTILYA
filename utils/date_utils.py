from datetime import datetime, timedelta
import calendar


DATE_FORMAT = "%Y-%m-%d"


def get_today_str() -> str:
    """Return today's date as YYYY-MM-DD."""
    return datetime.now().strftime(DATE_FORMAT)


def parse_date(date_str: str) -> datetime:
    """Parse a YYYY-MM-DD string into a datetime object."""
    return datetime.strptime(date_str.strip(), DATE_FORMAT)


def calculate_next_payment_date(current_date_str: str, billing_cycle: str) -> str:
    """Calculate the next payment date based on billing cycle."""
    dt = parse_date(current_date_str)
    cycle = billing_cycle.strip().lower()

    if cycle == "weekly":
        next_dt = dt + timedelta(days=7)
    elif cycle == "monthly":
        month = dt.month % 12 + 1
        year = dt.year + (dt.month // 12)
        day = min(dt.day, calendar.monthrange(year, month)[1])
        next_dt = dt.replace(year=year, month=month, day=day)
    elif cycle == "quarterly":
        month = dt.month + 3
        year = dt.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        day = min(dt.day, calendar.monthrange(year, month)[1])
        next_dt = dt.replace(year=year, month=month, day=day)
    elif cycle == "yearly":
        year = dt.year + 1
        day = min(dt.day, calendar.monthrange(year, dt.month)[1])
        next_dt = dt.replace(year=year, day=day)
    else:
        next_dt = dt + timedelta(days=30)

    return next_dt.strftime(DATE_FORMAT)