from datetime import date, datetime, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, QuerySet, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.bookings.models import Booking
from apps.cars.models import Car
from apps.payments.models import Payment

PAID_STATUSES = (
    Payment.Status.PAID,
    Payment.Status.REFUND_PENDING,
    Payment.Status.REFUNDED,
    Payment.Status.PARTIALLY_REFUNDED,
    Payment.Status.REFUND_FAILED,
)


def car_status_counts() -> dict[str, int]:
    counts = (
        Car.objects.filter(is_deleted=False)
        .values("status")
        .annotate(count=Count("pk"))
    )
    return {entry["status"]: entry["count"] for entry in counts}


def booking_status_counts() -> dict[str, int]:
    counts = Booking.objects.values("status").annotate(count=Count("pk"))
    return {entry["status"]: entry["count"] for entry in counts}


def user_role_counts() -> dict[str, int]:
    user_model = get_user_model()
    counts = user_model.objects.values("role").annotate(count=Count("pk"))
    return {entry["role"]: entry["count"] for entry in counts}


def gross_paid_total() -> Decimal:
    total = Payment.objects.filter(
        status__in=PAID_STATUSES,
        paid_at__isnull=False,
    ).aggregate(total=Sum("amount"))["total"]
    return total or Decimal("0.00")


def monthly_paid_totals(*, start: date) -> QuerySet:
    start_at = timezone.make_aware(
        datetime.combine(start, time.min),
        timezone.get_current_timezone(),
    )
    return (
        Payment.objects.filter(
            status__in=PAID_STATUSES,
            paid_at__isnull=False,
            paid_at__gte=start_at,
        )
        .annotate(month=TruncMonth("paid_at"))
        .values("month")
        .annotate(amount=Sum("amount"), transactions=Count("pk"))
        .order_by("month")
    )
