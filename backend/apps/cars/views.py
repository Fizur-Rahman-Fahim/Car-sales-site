from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin

from . import selectors, services
from .filters import CarFilter
from .models import Brand, CarImage, Category, Feature
from .permissions import PublicReadStaffWrite
from .serializers import (
    BrandSerializer,
    CarImageReadSerializer,
    CarImageSerializer,
    CarSerializer,
    CategorySerializer,
    FeatureSerializer,
)


@extend_schema_view(
    list=extend_schema(tags=["Catalog"], summary="List cars"),
    retrieve=extend_schema(tags=["Catalog"], summary="Get car details"),
    create=extend_schema(tags=["Catalog"], summary="Create a car"),
    update=extend_schema(tags=["Catalog"], summary="Update a car"),
    partial_update=extend_schema(tags=["Catalog"], summary="Partially update a car"),
    destroy=extend_schema(tags=["Catalog"], summary="Soft-delete a car"),
)
class CarViewSet(viewsets.ModelViewSet):
    serializer_class = CarSerializer
    lookup_field = "slug"
    permission_classes = (PublicReadStaffWrite,)
    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )
    filterset_class = CarFilter
    search_fields = ("title", "brand__name", "description")
    ordering_fields = ("price", "created_at", "model_year", "mileage_km")
    ordering = ("-created_at",)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def get_queryset(self):
        return selectors.list_cars(
            include_hidden=bool(
                self.request.user.is_authenticated
                and self.request.user.role in {"staff", "admin"}
            )
        )

    def get_permissions(self):
        if self.action == "destroy":
            return (IsAdmin(),)
        return super().get_permissions()

    def perform_destroy(self, instance):
        services.soft_delete_car(instance)

    @extend_schema(
        methods=["GET"],
        tags=["Catalog"],
        summary="List car images",
        responses=CarImageReadSerializer(many=True),
    )
    @extend_schema(
        methods=["POST"],
        tags=["Catalog"],
        summary="Upload a car image",
        request=CarImageSerializer,
        responses={201: CarImageReadSerializer},
    )
    @action(
        detail=True,
        methods=("get", "post"),
        url_path="images",
        parser_classes=(MultiPartParser, FormParser, JSONParser),
        permission_classes=(PublicReadStaffWrite,),
    )
    def images(self, request, slug=None):
        car = self.get_object()
        if request.method == "GET":
            return Response(CarImageReadSerializer(car.images.all(), many=True).data)
        serializer = CarImageSerializer(
            data=request.data,
            context={**self.get_serializer_context(), "car": car},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        methods=["DELETE"],
        tags=["Catalog"],
        summary="Delete a car image",
        request=None,
        parameters=[
            OpenApiParameter(
                name="image_id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
            )
        ],
        responses={204: None},
    )
    @action(
        detail=True,
        methods=("delete",),
        url_path=r"images/(?P<image_id>[^/.]+)",
        permission_classes=(PublicReadStaffWrite,),
    )
    def delete_image(self, request, slug=None, image_id=None):
        car = self.get_object()
        try:
            image = car.images.get(pk=image_id)
        except CarImage.DoesNotExist as exc:
            raise NotFound("Car image not found.") from exc
        services.delete_car_image(car, image)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CatalogReferenceViewSet(viewsets.ModelViewSet):
    permission_classes = (PublicReadStaffWrite,)

    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.role in {
            "staff",
            "admin",
        }:
            return self.model.objects.all()
        return self.public_queryset()

    def perform_destroy(self, instance):
        services.delete_catalog_item(instance)

    def public_queryset(self) -> QuerySet:
        raise NotImplementedError


@extend_schema_view(
    list=extend_schema(tags=["Catalog"], summary="List brands"),
    retrieve=extend_schema(tags=["Catalog"], summary="Get brand details"),
    create=extend_schema(tags=["Catalog"], summary="Create a brand"),
    update=extend_schema(tags=["Catalog"], summary="Update a brand"),
    partial_update=extend_schema(tags=["Catalog"], summary="Partially update a brand"),
    destroy=extend_schema(tags=["Catalog"], summary="Delete a brand"),
)
class BrandViewSet(CatalogReferenceViewSet):
    serializer_class = BrandSerializer
    model = Brand
    lookup_field = "slug"
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def public_queryset(self):
        return selectors.list_brands()


@extend_schema_view(
    list=extend_schema(tags=["Catalog"], summary="List categories"),
    retrieve=extend_schema(tags=["Catalog"], summary="Get category details"),
    create=extend_schema(tags=["Catalog"], summary="Create a category"),
    update=extend_schema(tags=["Catalog"], summary="Update a category"),
    partial_update=extend_schema(
        tags=["Catalog"],
        summary="Partially update a category",
    ),
    destroy=extend_schema(tags=["Catalog"], summary="Delete a category"),
)
class CategoryViewSet(CatalogReferenceViewSet):
    serializer_class = CategorySerializer
    model = Category
    lookup_field = "slug"

    def public_queryset(self):
        return selectors.list_categories()


@extend_schema_view(
    list=extend_schema(tags=["Catalog"], summary="List features"),
    retrieve=extend_schema(tags=["Catalog"], summary="Get feature details"),
    create=extend_schema(tags=["Catalog"], summary="Create a feature"),
    update=extend_schema(tags=["Catalog"], summary="Update a feature"),
    partial_update=extend_schema(
        tags=["Catalog"], summary="Partially update a feature"
    ),
    destroy=extend_schema(tags=["Catalog"], summary="Delete a feature"),
)
class FeatureViewSet(CatalogReferenceViewSet):
    serializer_class = FeatureSerializer
    model = Feature

    def public_queryset(self):
        return selectors.list_features()
