import secrets
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.cars.models import Car
from apps.core.models import TimeStampedModel


def generate_booking_number() -> str:
    return f"BK-{timezone.localdate():%Y%m%d}-{secrets.token_hex(3).upper()}"


class Booking(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "Pending payment"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"
        COMPLETED = "completed", "Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking_no = models.CharField(
        max_length=20,
        unique=True,
        default=generate_booking_number,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    car = models.ForeignKey(Car, on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
        db_index=True,
    )
    price_snapshot = models.DecimalField(max_digits=12, decimal_places=2)
    booking_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    booking_amount = models.DecimalField(max_digits=12, decimal_places=2)
    remaining_amount = models.DecimalField(max_digits=12, decimal_places=2)
    expires_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="cancelled_bookings",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("status", "expires_at"),
                name="bookings_status_exp_idx",
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=("car",),
                condition=Q(
                    status__in=("pending_payment", "confirmed"),
                ),
                name="bookings_one_active_car",
            )
        ]

    def __str__(self) -> str:
        return self.booking_no
