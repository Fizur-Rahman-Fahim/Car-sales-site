import django_filters
from django_filters import rest_framework as filters

from .models import Car


class CarFilter(filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    min_year = django_filters.NumberFilter(
        field_name="model_year",
        lookup_expr="gte",
    )
    max_year = django_filters.NumberFilter(
        field_name="model_year",
        lookup_expr="lte",
    )
    brand = django_filters.NumberFilter(field_name="brand_id")
    category = django_filters.NumberFilter(field_name="category_id")
    status = django_filters.ChoiceFilter(choices=Car.Status.choices)
    fuel_type = django_filters.ChoiceFilter(choices=Car.FuelType.choices)
    transmission = django_filters.ChoiceFilter(choices=Car.Transmission.choices)
    condition = django_filters.ChoiceFilter(choices=Car.Condition.choices)

    class Meta:
        model = Car
        fields = (
            "brand",
            "category",
            "fuel_type",
            "transmission",
            "condition",
            "status",
            "is_featured",
        )
