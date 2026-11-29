from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.cars.models import Car
from apps.core.exceptions import DomainConflict
from apps.core.models import AuditLog

from .models import Booking

CENT = Decimal("0.01")
ONE_HUNDRED = Decimal("100")


def _record_booking_event(
    booking: Booking,
    action: str,
    actor=None,
    request=None,
) -> None:
    metadata: dict[str, Any] = {}
    if request is not None:
        metadata = {
            "ip_address": request.META.get("REMOTE_ADDR"),
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:500],
        }
    AuditLog.objects.create(
        actor=actor,
        action=f"booking.{action}",
        target_type="booking",
        target_id=str(booking.pk),
        **metadata,
    )


def _booking_amount(price: Decimal) -> Decimal:
    percentage = settings.BOOKING_PERCENTAGE
    amount = (price * percentage / ONE_HUNDRED).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )
    return min(amount, settings.SSLCOMMERZ_MAX_AMOUNT)


@transaction.atomic
def create_booking(user, car_id, *, request=None) -> Booking:
    """Lock a car and reserve it with an immutable price and payment snapshot."""
    if user.role != "customer":
        raise PermissionDenied("Only customers can create bookings.")
    if not user.is_verified:
        raise PermissionDenied("Verify your email before booking a car.")
    try:
        car = Car.objects.select_for_update().get(pk=car_id, is_deleted=False)
    except Car.DoesNotExist as exc:
        raise NotFound("Car not found.") from exc
    if car.status != Car.Status.AVAILABLE:
        raise DomainConflict("Car is not available.", code="car_not_available")

    booking_amount = _booking_amount(car.price)
    if booking_amount < settings.SSLCOMMERZ_MIN_AMOUNT:
        raise ValidationError(
            {"car_id": "The booking advance is below the payment gateway minimum."}
        )

    now = timezone.now()
    try:
        booking = Booking.objects.create(
            user=user,
            car=car,
            status=Booking.Status.PENDING_PAYMENT,
            price_snapshot=car.price,
            booking_percentage=settings.BOOKING_PERCENTAGE,
            booking_amount=booking_amount,
            remaining_amount=car.price - booking_amount,
            expires_at=now + timedelta(minutes=settings.BOOKING_PAYMENT_WINDOW_MINUTES),
        )
    except IntegrityError as exc:
        raise DomainConflict(
            "This car already has an active booking.",
            code="car_not_available",
        ) from exc
    car.status = Car.Status.BOOKED
    car.save(update_fields=("status", "updated_at"))
    _record_booking_event(booking, "created", actor=user, request=request)
    return booking


def _release_car_if_unreserved(car: Car) -> None:
    if not Booking.objects.filter(
        car=car,
        status__in=(Booking.Status.PENDING_PAYMENT, Booking.Status.CONFIRMED),
    ).exists():
        car.status = Car.Status.AVAILABLE
        car.save(update_fields=("status", "updated_at"))


@transaction.atomic
def expire_due_bookings(*, booking_id=None, now=None) -> int:
    """Expire bounded batches of unpaid reservations and release their cars."""
    now = now or timezone.now()
    due: QuerySet[Booking] = Booking.objects.filter(
        status=Booking.Status.PENDING_PAYMENT,
        expires_at__lte=now,
    )
    if booking_id is not None:
        due = due.filter(pk=booking_id)
    booking_ids = list(due.order_by("expires_at").values_list("pk", flat=True)[:500])
    expired_count = 0
    for pk in booking_ids:
        booking = (
            Booking.objects.select_for_update()
            .filter(
                pk=pk,
                status=Booking.Status.PENDING_PAYMENT,
                expires_at__lte=now,
            )
            .first()
        )
        if booking is None:
            continue
        car = Car.objects.select_for_update().get(pk=booking.car_id)
        booking.status = Booking.Status.EXPIRED
        booking.save(update_fields=("status", "updated_at"))
        _release_car_if_unreserved(car)
        _record_booking_event(booking, "expired")
        transaction.on_commit(
            lambda booking_pk=str(booking.pk): _enqueue_booking_update(booking_pk)
        )
        expired_count += 1
    return expired_count


def _enqueue_booking_update(booking_id: str) -> None:
    from .tasks import send_booking_status_email

    send_booking_status_email.delay(booking_id)


@transaction.atomic
def cancel_booking(booking_id, actor, *, reason: str = "", request=None) -> Booking:
    """Apply customer refund eligibility or the authorized admin cancellation."""
    try:
        booking = (
            Booking.objects.select_for_update().select_related("car").get(pk=booking_id)
        )
    except Booking.DoesNotExist as exc:
        raise NotFound("Booking not found.") from exc
    if actor.role == "customer" and booking.user_id != actor.pk:
        raise NotFound("Booking not found.")
    now = timezone.now()
    if booking.status == Booking.Status.PENDING_PAYMENT:
        booking.status = Booking.Status.CANCELLED
    elif booking.status == Booking.Status.CONFIRMED:
        from apps.payments.models import Payment

        if actor.role == "customer":
            payment = (
                Payment.objects.select_for_update()
                .filter(booking=booking, status=Payment.Status.PAID)
                .order_by("-paid_at")
                .first()
            )
            refund_window = timedelta(hours=settings.REFUND_FULL_WINDOW_HOURS)
            if payment is None or payment.paid_at is None:
                raise DomainConflict("No paid transaction is available to refund.")
            if now - payment.paid_at > refund_window:
                raise DomainConflict(
                    "The 48-hour cancellation window has passed.",
                    code="refund_window_expired",
                )
            refund_amount = payment.amount - (payment.gateway_fee or Decimal("0.00"))
            if refund_amount <= 0:
                raise DomainConflict("The refundable amount is not positive.")
            payment.status = Payment.Status.REFUND_PENDING
            payment.refund_amount = refund_amount
            payment.refund_status = "awaiting_approval"
            payment.save(
                update_fields=(
                    "status",
                    "refund_amount",
                    "refund_status",
                    "updated_at",
                )
            )
        elif actor.role != "admin":
            raise PermissionDenied("Only an admin can cancel a confirmed booking.")
        booking.status = Booking.Status.CANCELLED
    else:
        raise DomainConflict(
            "This booking cannot be cancelled in its current state.",
            code="invalid_booking_transition",
        )

    booking.cancelled_at = now
    booking.cancelled_by = actor
    booking.cancel_reason = reason
    booking.save(
        update_fields=(
            "status",
            "cancelled_at",
            "cancelled_by",
            "cancel_reason",
            "updated_at",
        )
    )
    car = Car.objects.select_for_update().get(pk=booking.car_id)
    _release_car_if_unreserved(car)
    _record_booking_event(booking, "cancelled", actor=actor, request=request)
    transaction.on_commit(
        lambda booking_pk=str(booking.pk): _enqueue_booking_update(booking_pk)
    )
    return booking


@transaction.atomic
def complete_booking(booking_id, actor, *, request=None) -> Booking:
    if actor.role not in {"staff", "admin"}:
        raise PermissionDenied("Only staff can complete a booking.")
    try:
        booking = (
            Booking.objects.select_for_update().select_related("car").get(pk=booking_id)
        )
    except Booking.DoesNotExist as exc:
        raise NotFound("Booking not found.") from exc
    if booking.status != Booking.Status.CONFIRMED:
        raise DomainConflict(
            "Only confirmed bookings can be completed.",
            code="invalid_booking_transition",
        )
    car = Car.objects.select_for_update().get(pk=booking.car_id)
    booking.status = Booking.Status.COMPLETED
    booking.completed_at = timezone.now()
    booking.save(update_fields=("status", "completed_at", "updated_at"))
    car.status = Car.Status.SOLD
    car.save(update_fields=("status", "updated_at"))
    _record_booking_event(booking, "completed", actor=actor, request=request)
    return booking
