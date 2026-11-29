from django.http import HttpResponse
from drf_spectacular.utils import (
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsStaffOrAdmin as AccountStaffPermission

from . import selectors, services
from .invoices import create_invoice_pdf
from .permissions import IsCustomer
from .serializers import (
    BookingCancelSerializer,
    BookingCreateSerializer,
    BookingListFilterSerializer,
    BookingSerializer,
)


@extend_schema_view(
    list=extend_schema(tags=["Bookings"], summary="List bookings"),
    retrieve=extend_schema(tags=["Bookings"], summary="Get booking details"),
    create=extend_schema(tags=["Bookings"], summary="Create a booking"),
)
class BookingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BookingSerializer
    permission_classes = (IsAuthenticated,)
    lookup_field = "pk"
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        queryset = selectors.booking_queryset()
        if getattr(self.request.user, "role", None) == "customer":
            queryset = queryset.filter(user=self.request.user)
        if self.action == "list":
            status_filter = self.request.query_params.get("status")
            if status_filter:
                status_serializer = BookingListFilterSerializer(
                    data={"status": status_filter}
                )
                status_serializer.is_valid(raise_exception=True)
                queryset = queryset.filter(
                    status=status_serializer.validated_data["status"]
                )
        return queryset

    def get_permissions(self):
        if self.action == "create":
            return [IsCustomer()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "create":
            return BookingCreateSerializer
        if self.action == "cancel":
            return BookingCancelSerializer
        return BookingSerializer

    def list(self, request, *args, **kwargs):
        services.expire_due_bookings()
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        services.expire_due_bookings(booking_id=kwargs["pk"])
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()
        return Response(
            BookingSerializer(booking, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        tags=["Bookings"],
        summary="Cancel a booking",
        request=BookingCancelSerializer,
        responses=BookingSerializer,
    )
    @action(
        detail=True,
        methods=("post",),
        permission_classes=(IsAuthenticated,),
    )
    def cancel(self, request, pk=None):
        booking = self.get_object()
        serializer = BookingCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = services.cancel_booking(
            booking.pk,
            request.user,
            reason=serializer.validated_data.get("reason", ""),
            request=request,
        )
        return Response(BookingSerializer(booking).data)

    @extend_schema(
        tags=["Bookings"],
        summary="Mark a confirmed booking as completed",
        request=None,
        responses=BookingSerializer,
    )
    @action(
        detail=True,
        methods=("post",),
        permission_classes=(AccountStaffPermission,),
    )
    def complete(self, request, pk=None):
        booking = self.get_object()
        booking = services.complete_booking(booking.pk, request.user, request=request)
        return Response(BookingSerializer(booking).data)

    @extend_schema(
        tags=["Bookings"],
        summary="Download the booking invoice",
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF invoice download",
            )
        },
    )
    @action(
        detail=True,
        methods=("get",),
        permission_classes=(IsAuthenticated,),
    )
    def invoice(self, request, pk=None):
        booking = self.get_object()
        if not booking.payments.filter(status="paid").exists():
            raise NotFound("Invoice is not available.")
        pdf = create_invoice_pdf(booking)
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{booking.booking_no}.pdf"'
        )
        return response
