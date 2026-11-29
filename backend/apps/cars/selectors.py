from django.db.models import QuerySet

from .models import Brand, Car, Category, Feature


def list_cars(*, include_hidden: bool = False) -> QuerySet[Car]:
    queryset = (
        Car.objects.filter(is_deleted=False)
        .select_related("brand", "category")
        .prefetch_related("images", "features")
    )
    if not include_hidden:
        queryset = queryset.exclude(status=Car.Status.HIDDEN)
    return queryset


def list_brands(*, include_inactive: bool = False) -> QuerySet[Brand]:
    queryset = Brand.objects.all()
    if not include_inactive:
        queryset = queryset.filter(is_active=True)
    return queryset


def list_categories() -> QuerySet[Category]:
    return Category.objects.all()


def list_features() -> QuerySet[Feature]:
    return Feature.objects.all()
