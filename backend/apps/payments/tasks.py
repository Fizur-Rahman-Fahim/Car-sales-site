from celery import shared_task
from django.core.mail import send_mail

from apps.core.email_delivery import send_email_once

from .models import Payment


@shared_task
def send_refund_notice(payment_id: str) -> None:
    payment = (
        Payment.objects.select_related("booking", "booking__user", "booking__car")
        .filter(pk=payment_id)
        .first()
    )
    if payment is None or payment.status not in {
        Payment.Status.REFUNDED,
        Payment.Status.PARTIALLY_REFUNDED,
    }:
        return

    def send():
        send_mail(
            subject=f"Refund update: {payment.booking.booking_no}",
            message=(
                f"Your refund for {payment.booking.car.title} is "
                f"{payment.get_status_display().lower()}.\n"
                f"Refund amount: BDT {payment.refund_amount or '0.00'}."
            ),
            from_email=None,
            recipient_list=[payment.booking.user.email],
            fail_silently=False,
        )

    send_email_once(f"refund-notice:{payment.pk}", send)
