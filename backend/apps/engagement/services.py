from datetime import date

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.cars.models import Car
from apps.core.exceptions import DomainConflict
from apps.core.models import AuditLog

from .models import TestDriveRequest, WishlistItem


def _record_engagement_event(instance, action: str, actor) -> None:
    AuditLog.objects.create(
        actor=actor,
        action=f"engagement.{action}",
        target_type=instance._meta.model_name,
        target_id=str(instance.pk),
    )


def _public_car(car_id) -> Car:
    try:
        return Car.objects.select_related("brand").get(
            pk=car_id,
            is_deleted=False,
        )
    except Car.DoesNotExist as exc:
        raise NotFound("Car not found.") from exc


@transaction.atomic
def add_to_wishlist(user, car_id) -> tuple[WishlistItem, bool]:
    if user.role != "customer":
        raise PermissionDenied("Only customers can use a wishlist.")
    car = _public_car(car_id)
    if car.status == Car.Status.HIDDEN:
        raise NotFound("Car not found.")
    item, created = WishlistItem.objects.get_or_create(user=user, car=car)
    if created:
        _record_engagement_event(item, "wishlist_added", user)
    return item, created


@transaction.atomic
def remove_from_wishlist(user, car_id) -> None:
    if user.role != "customer":
        raise PermissionDenied("Only customers can use a wishlist.")
    try:
        item = WishlistItem.objects.select_for_update().get(
            user=user,
            car_id=car_id,
        )
    except WishlistItem.DoesNotExist as exc:
        raise NotFound("Wishlist item not found.") from exc
    _record_engagement_event(item, "wishlist_removed", user)
    item.delete()


@transaction.atomic
def create_test_drive_request(
    user,
    *,
    car_id,
    preferred_date: date,
    preferred_time_slot: str,
    phone: str,
    message: str = "",
) -> TestDriveRequest:
    if user.role != "customer":
        raise PermissionDenied("Only customers can request a test drive.")
    if preferred_date <= timezone.localdate():
        raise ValidationError(
            {"preferred_date": "Choose a future date for the test drive."}
        )
    car = _public_car(car_id)
    if car.status != Car.Status.AVAILABLE:
        raise DomainConflict(
            "Test drives are only available for cars currently in stock.",
            code="car_not_available",
        )
    request = TestDriveRequest.objects.create(
        user=user,
        car=car,
        preferred_date=preferred_date,
        preferred_time_slot=preferred_time_slot,
        phone=phone,
        message=message,
    )
    _record_engagement_event(request, "test_drive_requested", user)
    return request


@transaction.atomic
def update_test_drive_request(
    request_id,
    actor,
    *,
    status: str,
    admin_note: str | None = None,
) -> TestDriveRequest:
    try:
        test_drive = (
            TestDriveRequest.objects.select_for_update()
            .select_related("user", "car")
            .get(pk=request_id)
        )
    except TestDriveRequest.DoesNotExist as exc:
        raise NotFound("Test-drive request not found.") from exc

    if actor.role == "customer":
        if test_drive.user_id != actor.pk:
            raise NotFound("Test-drive request not found.")
        if status != TestDriveRequest.Status.CANCELLED:
            raise PermissionDenied("Customers may only cancel their own requests.")
        if test_drive.status not in {
            TestDriveRequest.Status.PENDING,
            TestDriveRequest.Status.APPROVED,
        }:
            raise DomainConflict(
                "This test-drive request cannot be cancelled.",
                code="invalid_test_drive_transition",
            )
    elif actor.role in {"staff", "admin"}:
        allowed_transitions = {
            TestDriveRequest.Status.PENDING: {
                TestDriveRequest.Status.APPROVED,
                TestDriveRequest.Status.REJECTED,
            },
            TestDriveRequest.Status.APPROVED: {TestDriveRequest.Status.COMPLETED},
        }
        if status not in allowed_transitions.get(test_drive.status, set()):
            raise DomainConflict(
                "This test-drive request cannot be updated to that status.",
                code="invalid_test_drive_transition",
            )
        if admin_note is not None:
            test_drive.admin_note = admin_note
    else:
        raise PermissionDenied("You cannot update test-drive requests.")

    test_drive.status = status
    test_drive.save(update_fields=("status", "admin_note", "updated_at"))
    _record_engagement_event(test_drive, f"test_drive_{status}", actor)
    return test_drive
