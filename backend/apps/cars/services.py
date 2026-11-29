from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Model
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError

from .models import Car, CarImage


@transaction.atomic
def create_catalog_item(model: type[Model], data: dict[str, Any]) -> Model:
    try:
        return model.objects.create(**data)
    except IntegrityError as exc:
        raise ValidationError(
            {"detail": "A catalog item with these values already exists."}
        ) from exc


@transaction.atomic
def update_catalog_item(instance: Model, data: dict[str, Any]) -> Model:
    for field, value in data.items():
        setattr(instance, field, value)
    try:
        instance.save()
    except IntegrityError as exc:
        raise ValidationError(
            {"detail": "A catalog item with these values already exists."}
        ) from exc
    return instance


@transaction.atomic
def delete_catalog_item(instance: Model) -> None:
    try:
        instance.delete()
    except (DjangoValidationError, ProtectedError) as exc:
        raise ValidationError({"detail": "This item cannot be deleted."}) from exc


@transaction.atomic
def create_car(data: dict[str, Any], *, created_by) -> Car:
    features = data.pop("features", [])
    car = Car.objects.create(**data, created_by=created_by)
    car.features.set(features)
    return car


@transaction.atomic
def update_car(car: Car, data: dict[str, Any]) -> Car:
    features = data.pop("features", None)
    for field, value in data.items():
        setattr(car, field, value)
    car.save()
    if features is not None:
        car.features.set(features)
    return car


@transaction.atomic
def soft_delete_car(car: Car) -> None:
    car.soft_delete()


@transaction.atomic
def create_car_image(car: Car, data: dict[str, Any]) -> CarImage:
    locked_car = Car.objects.select_for_update().get(pk=car.pk, is_deleted=False)
    if locked_car.images.count() >= 5:
        raise ValidationError({"image": "A car can have at most 5 images."})
    if data.get("is_primary"):
        locked_car.images.filter(is_primary=True).update(is_primary=False)
    return locked_car.images.create(**data)


@transaction.atomic
def delete_car_image(car: Car, image: CarImage) -> None:
    if image.car_id != car.pk:
        raise ValidationError({"detail": "Image does not belong to this car."})
    image.delete()
