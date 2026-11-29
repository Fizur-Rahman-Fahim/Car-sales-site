from collections.abc import Callable
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import EmailDelivery

DELIVERY_LEASE = timedelta(minutes=15)


@transaction.atomic
def _claim_delivery(event_key: str):
    delivery, _ = EmailDelivery.objects.get_or_create(event_key=event_key)
    delivery = EmailDelivery.objects.select_for_update().get(pk=delivery.pk)
    now = timezone.now()
    if delivery.sent_at is not None or (
        delivery.claimed_at is not None and delivery.claimed_at > now - DELIVERY_LEASE
    ):
        return None

    delivery.claimed_at = now
    delivery.save(update_fields=("claimed_at", "updated_at"))
    return delivery.pk, now


def send_email_once(event_key: str, send: Callable[[], None]) -> bool:
    claim = _claim_delivery(event_key)
    if claim is None:
        return False

    delivery_id, claimed_at = claim
    sent = False
    try:
        send()
        sent = True
    finally:
        updates = {"claimed_at": None}
        if sent:
            updates["sent_at"] = timezone.now()
        EmailDelivery.objects.filter(
            pk=delivery_id,
            claimed_at=claimed_at,
        ).update(**updates)
    return True
