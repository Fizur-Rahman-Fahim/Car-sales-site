import uuid

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

from apps.core.models import TimeStampedModel


class WishlistItem(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )
    car = models.ForeignKey(
        "cars.Car",
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("user", "car"),
                name="engagement_wishlist_user_car_uniq",
            )
        ]


class TestDriveRequest(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="test_drive_requests",
    )
    car = models.ForeignKey(
        "cars.Car",
        on_delete=models.PROTECT,
        related_name="test_drive_requests",
    )
    preferred_date = models.DateField()
    preferred_time_slot = models.CharField(max_length=50)
    phone = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(regex=r"^(01\d{9}|\+8801\d{9})$"),
        ],
    )
    message = models.CharField(max_length=1000, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    admin_note = models.CharField(max_length=1000, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("user", "status"),
                name="eng_drive_user_status_idx",
            )
        ]
