from celery import shared_task
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from apps.core.email_delivery import send_email_once

from .invoices import create_invoice_pdf
from .models import Booking


@shared_task
def expire_pending_bookings() -> int:
    from .services import expire_due_bookings

    return expire_due_bookings()


@shared_task
def send_booking_confirmation(booking_id: str) -> None:
    booking = (
        Booking.objects.select_related("user", "car", "car__brand")
        .filter(pk=booking_id)
        .first()
    )
    if booking is None or booking.status not in {
        Booking.Status.CONFIRMED,
        Booking.Status.COMPLETED,
    }:
        return

    def send():
        context = {"booking": booking}
        message = EmailMultiAlternatives(
            subject=f"Booking confirmed: {booking.booking_no}",
            body=render_to_string("bookings/booking_confirmation.txt", context),
            from_email=None,
            to=[booking.user.email],
        )
        message.attach_alternative(
            render_to_string("bookings/booking_confirmation.html", context),
            "text/html",
        )
        message.attach(
            f"{booking.booking_no}.pdf",
            create_invoice_pdf(booking),
            "application/pdf",
        )
        message.send(fail_silently=False)

    send_email_once(f"booking-confirmation:{booking.pk}", send)


@shared_task
def send_booking_status_email(booking_id: str) -> None:
    booking = (
        Booking.objects.select_related("user", "car").filter(pk=booking_id).first()
    )
    if booking is None:
        return

    def send():
        context = {"booking": booking}
        message = EmailMultiAlternatives(
            subject=f"Booking update: {booking.booking_no}",
            body=render_to_string("bookings/booking_status.txt", context),
            from_email=None,
            to=[booking.user.email],
        )
        message.attach_alternative(
            render_to_string("bookings/booking_status.html", context),
            "text/html",
        )
        message.send(fail_silently=False)

    send_email_once(f"booking-status:{booking.pk}:{booking.status}", send)
