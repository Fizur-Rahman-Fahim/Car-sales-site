from django.db.models import Q, QuerySet

from .models import Payment


def admin_payment_queryset(
    *,
    status: str | None = None,
    search: str = "",
) -> QuerySet[Payment]:
    queryset = Payment.objects.select_related(
        "booking",
        "booking__user",
        "booking__car",
    )
    if status:
        queryset = queryset.filter(status=status)
    if search:
        queryset = queryset.filter(
            Q(tran_id__icontains=search)
            | Q(booking__booking_no__icontains=search)
            | Q(booking__user__full_name__icontains=search)
            | Q(booking__car__title__icontains=search)
        )
    return queryset
