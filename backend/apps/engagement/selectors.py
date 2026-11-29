from django.db.models import QuerySet

from .models import TestDriveRequest, WishlistItem


def wishlist_queryset(user) -> QuerySet[WishlistItem]:
    return (
        WishlistItem.objects.filter(user=user)
        .select_related(
            "car",
            "car__brand",
            "car__category",
        )
        .prefetch_related("car__images")
    )


def test_drive_queryset() -> QuerySet[TestDriveRequest]:
    return TestDriveRequest.objects.select_related("user", "car", "car__brand")
