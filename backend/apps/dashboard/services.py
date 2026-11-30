from datetime import date

from django.utils import timezone

from . import selectors

CAR_STATUSES = ("available", "booked", "sold", "hidden")
BOOKING_STATUSES = (
    "pending_payment",
    "confirmed",
    "completed",
    "cancelled",
    "expired",
)
USER_ROLES = ("customer", "staff", "admin")


def _month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def get_dashboard_stats() -> dict:
    """Build the staff dashboard counts and the last twelve months of paid sales."""
    today = timezone.localdate()
    current_month_index = today.year * 12 + today.month - 1
    months = [
        _month_start(
            (current_month_index - offset) // 12,
            (current_month_index - offset) % 12 + 1,
        )
        for offset in range(11, -1, -1)
    ]
    first_month = months[0]

    car_counts = selectors.car_status_counts()
    booking_counts = selectors.booking_status_counts()
    user_counts = selectors.user_role_counts()
    sales_by_month = {
        row["month"].date().replace(day=1): row
        for row in selectors.monthly_paid_totals(start=first_month)
    }

    return {
        "inventory": {
            "total": sum(car_counts.values()),
            **{status: car_counts.get(status, 0) for status in CAR_STATUSES},
        },
        "bookings": {
            "total": sum(booking_counts.values()),
            **{status: booking_counts.get(status, 0) for status in BOOKING_STATUSES},
        },
        "users": {
            "total": sum(user_counts.values()),
            **{role: user_counts.get(role, 0) for role in USER_ROLES},
        },
        "payments": {
            "gross_paid": selectors.gross_paid_total(),
        },
        "monthly_paid_sales": [
            {
                "month": month.strftime("%Y-%m"),
                "amount": sales_by_month.get(month, {}).get("amount", 0),
                "transactions": sales_by_month.get(month, {}).get("transactions", 0),
            }
            for month in months
        ],
    }
