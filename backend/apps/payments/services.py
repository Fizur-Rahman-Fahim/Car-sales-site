import logging
import uuid
from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.bookings.models import Booking
from apps.core.exceptions import DomainConflict
from apps.core.models import AuditLog

from .client import GatewayUnavailable, SSLCommerzClient
from .models import Payment

logger = logging.getLogger(__name__)
CENT = Decimal("0.01")
SENSITIVE_GATEWAY_FIELDS = {
    "store_passwd",
    "password",
    "card_no",
    "card_number",
    "cvv",
    "cvc",
    "security_code",
    "token",
}


def sanitize_gateway_payload(payload: Any) -> Any:
    if isinstance(payload, dict):
        return {
            key: sanitize_gateway_payload(value)
            for key, value in payload.items()
            if key.lower() not in SENSITIVE_GATEWAY_FIELDS
        }
    if isinstance(payload, list):
        return [sanitize_gateway_payload(item) for item in payload]
    return payload


def _record_payment_event(
    payment: Payment,
    action: str,
    actor=None,
    request=None,
    metadata: dict | None = None,
) -> None:
    details = metadata or {}
    if request is not None:
        details = {
            **details,
            "ip_address": request.META.get("REMOTE_ADDR"),
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:500],
        }
    AuditLog.objects.create(
        actor=actor,
        action=f"payment.{action}",
        target_type="payment",
        target_id=str(payment.pk),
        metadata=details,
    )


def _transaction_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:24]}"


def _session_payload(payment: Payment) -> dict[str, str]:
    booking = payment.booking
    user = booking.user
    if not user.phone:
        raise ValidationError(
            {"phone": "Add a phone number to your profile before paying."}
        )
    if len(user.email) > 50:
        raise ValidationError(
            {
                "email": (
                    "The payment gateway accepts email addresses up to 50 characters."
                )
            }
        )
    if not settings.SSLCOMMERZ_STORE_ID or not settings.SSLCOMMERZ_STORE_PASSWORD:
        raise GatewayUnavailable()

    callback_root = settings.BACKEND_URL.rstrip("/").removesuffix("/api/v1")
    profile = user.profile
    return {
        "store_id": settings.SSLCOMMERZ_STORE_ID,
        "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
        "total_amount": f"{payment.amount:.2f}",
        "currency": payment.currency,
        "tran_id": payment.tran_id,
        "success_url": f"{callback_root}/api/v1/payments/success/",
        "fail_url": f"{callback_root}/api/v1/payments/fail/",
        "cancel_url": f"{callback_root}/api/v1/payments/cancel/",
        "ipn_url": f"{callback_root}/api/v1/payments/ipn/",
        "cus_name": user.full_name[:50],
        "cus_email": user.email,
        "cus_add1": profile.address[:50],
        "cus_city": profile.city[:50],
        "cus_country": "Bangladesh",
        "cus_phone": user.phone,
        "shipping_method": "NO",
        "product_name": booking.car.title[:200],
        "product_category": "Car",
        "product_profile": "general",
    }


def initiate_payment(user, booking_id, *, request=None) -> tuple[Payment, str]:
    from apps.bookings.services import expire_due_bookings

    if not Booking.objects.filter(pk=booking_id, user=user).exists():
        raise NotFound("Booking not found.")
    expire_due_bookings(booking_id=booking_id)
    try:
        with transaction.atomic():
            booking = (
                Booking.objects.select_for_update()
                .select_related("user", "car", "user__profile")
                .get(pk=booking_id, user=user)
            )
            if booking.status != Booking.Status.PENDING_PAYMENT:
                raise DomainConflict(
                    (
                        "The booking payment window has expired."
                        if booking.status == Booking.Status.EXPIRED
                        else "Booking is not awaiting payment."
                    ),
                    code=(
                        "booking_expired"
                        if booking.status == Booking.Status.EXPIRED
                        else "booking_not_payable"
                    ),
                )
            if not (
                settings.SSLCOMMERZ_MIN_AMOUNT
                <= booking.booking_amount
                <= settings.SSLCOMMERZ_MAX_AMOUNT
            ):
                raise DomainConflict(
                    "The booking advance is outside the payment gateway limits.",
                    code="payment_amount_out_of_range",
                )
            payment = Payment.objects.create(
                booking=booking,
                tran_id=_transaction_id("PAY"),
                amount=booking.booking_amount,
                currency="BDT",
                status=Payment.Status.INITIATED,
            )
            payload = _session_payload(payment)
    except Booking.DoesNotExist as exc:
        raise NotFound("Booking not found.") from exc
    except IntegrityError as exc:
        raise DomainConflict("Unable to start a payment for this booking.") from exc

    try:
        gateway_url = SSLCommerzClient().initiate_session(payload)
    except GatewayUnavailable:
        Payment.objects.filter(pk=payment.pk).update(
            status=Payment.Status.FAILED,
            updated_at=timezone.now(),
        )
        _record_payment_event(payment, "initiation_failed", actor=user, request=request)
        raise
    _record_payment_event(payment, "initiated", actor=user, request=request)
    return payment, gateway_url


def _validated_fields(
    payment: Payment,
    val_id: str,
    validation: dict,
) -> tuple[bool, str]:
    if validation.get("status") not in {"VALID", "VALIDATED"}:
        return False, "Gateway did not validate the transaction."
    if validation.get("tran_id") != payment.tran_id:
        return False, "Gateway transaction ID did not match."
    try:
        amount = Decimal(str(validation.get("amount"))).quantize(CENT)
    except (InvalidOperation, TypeError, ValueError):
        return False, "Gateway amount is invalid."
    if amount != payment.amount:
        return False, "Gateway amount did not match."
    currency = validation.get("currency")
    if currency != payment.currency or payment.currency != "BDT":
        return False, "Gateway currency did not match."
    if not val_id or validation.get("val_id") != val_id:
        return False, "Gateway validation ID did not match."
    return True, ""


def process_gateway_result(
    *,
    tran_id: str,
    val_id: str,
    raw_response: dict,
) -> Payment:
    try:
        payment = Payment.objects.select_related("booking").get(tran_id=tran_id)
    except Payment.DoesNotExist as exc:
        raise NotFound("Payment not found.") from exc
    if payment.status in {
        Payment.Status.PAID,
        Payment.Status.REFUND_PENDING,
        Payment.Status.REFUNDED,
        Payment.Status.PARTIALLY_REFUNDED,
        Payment.Status.REFUND_FAILED,
    }:
        return payment

    validation = SSLCommerzClient().validate_payment(val_id)
    valid, failure_reason = _validated_fields(payment, val_id, validation)
    sanitized = sanitize_gateway_payload(
        {"callback": raw_response, "validation": validation}
    )
    with transaction.atomic():
        booking = Booking.objects.select_for_update().get(pk=payment.booking_id)
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.status in {
            Payment.Status.PAID,
            Payment.Status.REFUND_PENDING,
            Payment.Status.REFUNDED,
            Payment.Status.PARTIALLY_REFUNDED,
            Payment.Status.REFUND_FAILED,
        }:
            return payment
        if not valid:
            payment.status = Payment.Status.FAILED
            payment.raw_response = sanitized
            payment.save(update_fields=("status", "raw_response", "updated_at"))
            _record_payment_event(
                payment,
                "validation_failed",
                metadata={"reason": failure_reason},
            )
            return payment

        store_amount = validation.get("store_amount")
        try:
            store_amount_decimal = (
                Decimal(str(store_amount)).quantize(CENT)
                if store_amount not in (None, "")
                else None
            )
        except (InvalidOperation, TypeError, ValueError):
            store_amount_decimal = None
        if store_amount_decimal is not None and store_amount_decimal > payment.amount:
            payment.status = Payment.Status.FAILED
            payment.raw_response = sanitized
            payment.save(update_fields=("status", "raw_response", "updated_at"))
            _record_payment_event(payment, "validation_failed")
            return payment

        if (
            Payment.objects.filter(
                booking=booking,
                status=Payment.Status.PAID,
            )
            .exclude(pk=payment.pk)
            .exists()
        ):
            payment.status = Payment.Status.REFUND_PENDING
            payment.raw_response = sanitized
            payment.refund_status = "duplicate_charge_review"
            payment.refund_amount = payment.amount
            payment.val_id = val_id
            payment.bank_tran_id = validation.get("bank_tran_id") or None
            payment.card_type = validation.get("card_type") or None
            payment.store_amount = store_amount_decimal
            payment.gateway_fee = (
                payment.amount - store_amount_decimal
                if store_amount_decimal is not None
                else None
            )
            payment.paid_at = timezone.now()
            payment.save(
                update_fields=(
                    "status",
                    "raw_response",
                    "refund_status",
                    "refund_amount",
                    "val_id",
                    "bank_tran_id",
                    "card_type",
                    "store_amount",
                    "gateway_fee",
                    "paid_at",
                    "updated_at",
                )
            )
            _record_payment_event(payment, "duplicate_charge_review")
            return payment

        payment.status = Payment.Status.PAID
        payment.val_id = val_id
        payment.bank_tran_id = validation.get("bank_tran_id") or None
        payment.card_type = validation.get("card_type") or None
        payment.store_amount = store_amount_decimal
        payment.gateway_fee = (
            payment.amount - store_amount_decimal
            if store_amount_decimal is not None
            else None
        )
        payment.paid_at = timezone.now()
        payment.raw_response = sanitized
        try:
            with transaction.atomic():
                payment.save(
                    update_fields=(
                        "status",
                        "val_id",
                        "bank_tran_id",
                        "card_type",
                        "store_amount",
                        "gateway_fee",
                        "paid_at",
                        "raw_response",
                        "updated_at",
                    )
                )
        except IntegrityError:
            logger.warning(
                "Duplicate paid transaction rejected for payment %s", payment.pk
            )
            payment.status = Payment.Status.INITIATED
            payment.refund_status = "duplicate_charge_review"
            payment.save(update_fields=("status", "refund_status", "updated_at"))
            _record_payment_event(payment, "duplicate_charge_review")
            return payment

        if (
            booking.status == Booking.Status.PENDING_PAYMENT
            and booking.expires_at > timezone.now()
        ):
            booking.status = Booking.Status.CONFIRMED
            booking.confirmed_at = timezone.now()
            booking.save(update_fields=("status", "confirmed_at", "updated_at"))
            transaction.on_commit(
                lambda booking_id=str(booking.pk): _enqueue_booking_confirmation(
                    booking_id
                )
            )
        else:
            _record_payment_event(
                payment,
                "paid_after_booking_closed",
                metadata={"booking_status": booking.status},
            )
        payment.booking = booking
        _record_payment_event(payment, "paid")
        return payment


def _enqueue_booking_confirmation(booking_id: str) -> None:
    from apps.bookings.tasks import send_booking_confirmation

    send_booking_confirmation.delay(booking_id)


@transaction.atomic
def mark_payment_failed(
    *,
    tran_id: str,
    status: str,
    raw_response: dict,
) -> Payment:
    try:
        payment = Payment.objects.select_for_update().get(tran_id=tran_id)
    except Payment.DoesNotExist as exc:
        raise NotFound("Payment not found.") from exc
    if payment.status in {
        Payment.Status.PAID,
        Payment.Status.REFUND_PENDING,
        Payment.Status.REFUNDED,
        Payment.Status.PARTIALLY_REFUNDED,
        Payment.Status.REFUND_FAILED,
    }:
        return payment
    normalized_status = status.lower()
    payment.status = (
        Payment.Status.CANCELLED
        if normalized_status in {"cancelled", "canceled"}
        else Payment.Status.FAILED
    )
    payment.raw_response = sanitize_gateway_payload(raw_response)
    payment.save(update_fields=("status", "raw_response", "updated_at"))
    _record_payment_event(payment, payment.status)
    return payment


def _persist_refund_result(
    payment_id,
    response: dict,
    *,
    query_response: dict | None = None,
) -> Payment:
    raw_response = sanitize_gateway_payload(
        {
            "refund_initiation": response,
            "refund_query": query_response or {},
        }
    )
    gateway_status = (query_response or response).get("status", "").lower()
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment_id)
        payment.raw_response = {**payment.raw_response, **raw_response}
        payment.refund_ref_id = (
            (query_response or response).get("refund_ref_id")
            or response.get("refund_ref_id")
            or payment.refund_ref_id
        )
        payment.refund_status = gateway_status or "pending"
        if gateway_status == "refunded":
            payment.status = (
                Payment.Status.REFUNDED
                if payment.refund_amount == payment.amount
                else Payment.Status.PARTIALLY_REFUNDED
            )
            payment.refunded_at = timezone.now()
        elif gateway_status == "failed":
            payment.status = Payment.Status.REFUND_FAILED
        else:
            payment.status = Payment.Status.REFUND_PENDING
        payment.save(
            update_fields=(
                "raw_response",
                "refund_ref_id",
                "refund_status",
                "status",
                "refunded_at",
                "updated_at",
            )
        )
        _record_payment_event(
            payment,
            "refund_" + payment.refund_status,
        )
        if payment.status in {
            Payment.Status.REFUNDED,
            Payment.Status.PARTIALLY_REFUNDED,
        }:
            transaction.on_commit(
                lambda payment_pk=str(payment.pk): _enqueue_refund_notice(payment_pk)
            )
        return payment


def refund_payment(
    payment_id,
    *,
    amount: Decimal,
    remarks: str,
    actor,
    request=None,
) -> Payment:
    """Initiate or poll a single full/partial gateway refund."""
    with transaction.atomic():
        try:
            payment = Payment.objects.select_for_update().get(pk=payment_id)
        except Payment.DoesNotExist as exc:
            raise NotFound("Payment not found.") from exc
        if payment.refund_status == "pending" and payment.refund_ref_id:
            poll_ref_id = payment.refund_ref_id
            payment_id = payment.pk
            poll_only = True
        else:
            poll_only = False
        if payment.refund_status in {"initiating", "unknown", "success"}:
            raise DomainConflict(
                "The refund outcome must be reconciled before another request.",
                code="refund_outcome_unknown",
            )
        if not poll_only:
            if payment.status not in {
                Payment.Status.PAID,
                Payment.Status.REFUND_PENDING,
                Payment.Status.REFUND_FAILED,
            }:
                raise DomainConflict("This payment cannot be refunded.")
            if payment.refund_status == "initiating":
                raise DomainConflict("A refund is already being processed.")
            if payment.status in {
                Payment.Status.REFUNDED,
                Payment.Status.PARTIALLY_REFUNDED,
            }:
                raise DomainConflict("This payment has already been refunded.")
            if amount <= 0 or amount > payment.amount:
                raise ValidationError({"amount": "Refund amount exceeds the payment."})
            if not payment.bank_tran_id:
                raise DomainConflict("The gateway transaction is missing bank details.")
            payment.refund_amount = amount.quantize(CENT)
            payment.refund_status = "initiating"
            payment.status = Payment.Status.REFUND_PENDING
            payment.save(
                update_fields=(
                    "refund_amount",
                    "refund_status",
                    "status",
                    "updated_at",
                )
            )
            _record_payment_event(
                payment,
                "refund_requested",
                actor=actor,
                request=request,
            )
            poll_ref_id = ""

    client = SSLCommerzClient()
    if poll_only:
        query_response = client.query_refund(poll_ref_id)
        return _persist_refund_result(
            payment_id,
            {},
            query_response=query_response,
        )

    try:
        response = client.initiate_refund(
            bank_tran_id=payment.bank_tran_id,
            refund_trans_id=_transaction_id("REF"),
            amount=f"{amount:.2f}",
            remarks=remarks,
        )
    except GatewayUnavailable:
        with transaction.atomic():
            uncertain_payment = Payment.objects.select_for_update().get(pk=payment.pk)
            uncertain_payment.status = Payment.Status.REFUND_PENDING
            uncertain_payment.refund_status = "unknown"
            uncertain_payment.save(
                update_fields=("status", "refund_status", "updated_at")
            )
            _record_payment_event(uncertain_payment, "refund_outcome_unknown")
        raise
    if response.get("status", "").lower() != "success":
        return _persist_refund_result(payment.pk, response)
    refund_ref_id = response.get("refund_ref_id")
    if not refund_ref_id:
        return _persist_refund_result(payment.pk, response)
    query_response = client.query_refund(refund_ref_id)
    return _persist_refund_result(
        payment.pk,
        response,
        query_response=query_response,
    )


def _enqueue_refund_notice(payment_id: str) -> None:
    from .tasks import send_refund_notice

    send_refund_notice.delay(payment_id)
