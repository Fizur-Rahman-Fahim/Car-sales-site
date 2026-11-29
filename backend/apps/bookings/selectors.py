from django.db.models import QuerySet

from .models import Booking


def booking_queryset() -> QuerySet[Booking]:
    return (
        Booking.objects.select_related(
            "user",
            "car",
            "car__brand",
            "car__category",
        )
        .prefetch_related("payments")
        .order_by("-created_at")
    )
