from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import selectors, services
from .models import TestDriveRequest, WishlistItem
from .permissions import IsCustomer, IsCustomerOrStaff
from .serializers import (
    TestDriveCreateSerializer,
    TestDriveCustomerUpdateSerializer,
    TestDriveListFilterSerializer,
    TestDriveRequestSerializer,
    TestDriveStaffRequestSerializer,
    TestDriveStaffUpdateSerializer,
    WishlistCreateSerializer,
    WishlistItemSerializer,
)


@extend_schema_view(
    list=extend_schema(tags=["Engagement"], summary="List my wishlist"),
    create=extend_schema(tags=["Engagement"], summary="Add a car to my wishlist"),
)
class WishlistViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = (IsCustomer,)
    queryset = WishlistItem.objects.none()

    def get_queryset(self):
        return selectors.wishlist_queryset(self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return WishlistCreateSerializer
        return WishlistItemSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item, created = services.add_to_wishlist(
            request.user,
            serializer.validated_data["car_id"],
        )
        return Response(
            WishlistItemSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Engagement"],
        summary="Remove a car from my wishlist",
        request=None,
        responses={204: None},
    )
    @action(
        detail=False,
        methods=("delete",),
        url_path=r"(?P<car_id>[0-9a-f-]+)",
        permission_classes=(IsCustomer,),
    )
    def remove(self, request, car_id=None):
        services.remove_from_wishlist(request.user, car_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(
        tags=["Engagement"],
        summary="List test-drive requests",
        parameters=[TestDriveListFilterSerializer],
    ),
    create=extend_schema(tags=["Engagement"], summary="Request a test drive"),
    partial_update=extend_schema(
        tags=["Engagement"],
        summary="Cancel or update a test-drive request",
    ),
)
class TestDriveRequestViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = (IsCustomerOrStaff,)
    queryset = TestDriveRequest.objects.none()
    http_method_names = ("get", "post", "patch", "head", "options")

    def get_permissions(self):
        if self.action == "create":
            return [IsCustomer()]
        return super().get_permissions()

    def get_queryset(self):
        queryset = selectors.test_drive_queryset()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            serializer = TestDriveListFilterSerializer(data={"status": status_filter})
            serializer.is_valid(raise_exception=True)
            queryset = queryset.filter(status=serializer.validated_data["status"])
        if getattr(self.request.user, "role", None) == "customer":
            queryset = queryset.filter(user=self.request.user)
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return TestDriveCreateSerializer
        if self.action == "partial_update":
            if getattr(self.request.user, "role", None) == "customer":
                return TestDriveCustomerUpdateSerializer
            return TestDriveStaffUpdateSerializer
        if getattr(self.request.user, "role", None) in {"staff", "admin"}:
            return TestDriveStaffRequestSerializer
        return TestDriveRequestSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        test_drive = serializer.save()
        return Response(
            TestDriveRequestSerializer(test_drive).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        test_drive = serializer.save()
        response_serializer = (
            TestDriveStaffRequestSerializer
            if request.user.role in {"staff", "admin"}
            else TestDriveRequestSerializer
        )
        return Response(response_serializer(test_drive).data)
