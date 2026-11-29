import uuid
from datetime import date
from decimal import Decimal

from cloudinary.models import CloudinaryField
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import TimeStampedModel


def validate_model_year(value: int) -> None:
    if value < 1990 or value > date.today().year + 1:
        raise ValidationError("Model year must be between 1990 and next year.")


def create_slug(value: str) -> str:
    return f"{slugify(value) or 'item'}-{uuid.uuid4().hex[:8]}"


class Brand(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    logo = CloudinaryField("image", null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = create_slug(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = create_slug(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Feature(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Car(TimeStampedModel):
    class FuelType(models.TextChoices):
        PETROL = "petrol", "Petrol"
        DIESEL = "diesel", "Diesel"
        OCTANE = "octane", "Octane"
        HYBRID = "hybrid", "Hybrid"
        ELECTRIC = "electric", "Electric"
        CNG = "cng", "CNG"

    class Transmission(models.TextChoices):
        MANUAL = "manual", "Manual"
        AUTOMATIC = "automatic", "Automatic"

    class Condition(models.TextChoices):
        NEW = "new", "New"
        USED = "used", "Used"

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        BOOKED = "booked", "Booked"
        SOLD = "sold", "Sold"
        HIDDEN = "hidden", "Hidden"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name="cars",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="cars",
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    model_year = models.PositiveSmallIntegerField(validators=[validate_model_year])
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    fuel_type = models.CharField(max_length=10, choices=FuelType.choices)
    transmission = models.CharField(max_length=10, choices=Transmission.choices)
    mileage_km = models.PositiveIntegerField()
    engine_cc = models.PositiveIntegerField(null=True, blank=True)
    color = models.CharField(max_length=40)
    condition = models.CharField(max_length=10, choices=Condition.choices)
    description = models.TextField()
    features = models.ManyToManyField(Feature, related_name="cars", blank=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_cars",
    )

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("status", "is_deleted"), name="cars_status_del_idx"),
            models.Index(fields=("price",), name="cars_price_idx"),
            models.Index(fields=("model_year",), name="cars_year_idx"),
            models.Index(fields=("brand",), name="cars_brand_idx"),
            models.Index(fields=("category",), name="cars_category_idx"),
            models.Index(fields=("slug",), name="cars_slug_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = create_slug(self.title)
        super().save(*args, **kwargs)

    def soft_delete(self) -> None:
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=("is_deleted", "deleted_at", "updated_at"))

    def __str__(self) -> str:
        return self.title


class CarImage(TimeStampedModel):
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="images")
    image = CloudinaryField("image")
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("position", "created_at")
        constraints = [
            models.UniqueConstraint(
                fields=("car",),
                condition=models.Q(is_primary=True),
                name="cars_one_primary_image",
            )
        ]

    def __str__(self) -> str:
        return f"Image for {self.car.title}"
