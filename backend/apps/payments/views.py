from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.bookings.models import Booking
from apps.bookings.permissions import IsCustomer
from apps.core.pagination import StandardPagination

from . import selectors, services
from .client import GatewayUnavailable
from .models import Payment
from .serializers import (
    AdminPaymentListFilterSerializer,
    AdminPaymentSerializer,
    GatewayCallbackSerializer,
    PaymentInitiatedSerializer,
    PaymentInitiateSerializer,
    PaymentSerializer,
    RefundRequestSerializer,
)


class InitiatePaymentView(APIView):
    permission_classes = (IsCustomer,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "payment"

    @extend_schema(
        tags=["Payments"],
        summary="Start SSLCommerz checkout",
        request=PaymentInitiateSerializer,
        responses={200: PaymentInitiatedSerializer},
    )
    def post(self, request):
        serializer = PaymentInitiateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        payment, gateway_url = services.initiate_payment(
            request.user,
            serializer.validated_data["booking_id"],
            request=request,
        )
        return Response(
            PaymentInitiatedSerializer(
                {"gateway_url": gateway_url, "payment_id": payment.pk}
            ).data
        )


class PaymentDetailView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Payments"],
        summary="Get payment details",
        responses=PaymentSerializer,
    )
    def get(self, request, payment_id):
        payment = (
            Payment.objects.select_related("booking").filter(pk=payment_id).first()
        )
        if payment is None:
            raise NotFound("Payment not found.")
        if (
            request.user.role == "customer"
            and payment.booking.user_id != request.user.pk
        ):
            raise NotFound("Payment not found.")
        if request.user.role not in {"customer", "staff", "admin"}:
            raise NotFound("Payment not found.")
        return Response(PaymentSerializer(payment).data)


class RefundPaymentView(APIView):
    permission_classes = (IsAdmin,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "payment"

    @extend_schema(
        tags=["Payments"],
        summary="Initiate or poll a payment refund",
        request=RefundRequestSerializer,
        responses=AdminPaymentSerializer,
    )
    def post(self, request, payment_id):
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = services.refund_payment(
            payment_id,
            amount=serializer.validated_data["amount"],
            remarks=serializer.validated_data["remarks"],
            actor=request.user,
            request=request,
        )
        return Response(AdminPaymentSerializer(payment).data)


class AdminPaymentListView(APIView):
    permission_classes = (IsAdmin,)
    pagination_class = StandardPagination

    @extend_schema(
        tags=["Admin"],
        summary="List payments for administration",
        parameters=[AdminPaymentListFilterSerializer],
        responses=AdminPaymentSerializer(many=True),
    )
    def get(self, request):
        filters = AdminPaymentListFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        queryset = selectors.admin_payment_queryset(
            status=filters.validated_data.get("status"),
            search=filters.validated_data.get("search", "").strip(),
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(
            AdminPaymentSerializer(page, many=True).data
        )


@method_decorator(csrf_exempt, name="dispatch")
class GatewayCallbackView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)

    callback_status = ""
    requires_validation = False

    @extend_schema(
        tags=["Payments"],
        summary="Receive SSLCommerz browser callback",
        request=GatewayCallbackSerializer,
        responses={302: None},
    )
    def post(self, request):
        serializer = GatewayCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            if self.requires_validation:
                if not data.get("val_id"):
                    raise ValidationError({"val_id": "This field is required."})
                payment = services.process_gateway_result(
                    tran_id=data["tran_id"],
                    val_id=data["val_id"],
                    raw_response=request.data,
                )
                if (
                    payment.status == Payment.Status.PAID
                    and payment.booking.status
                    in {Booking.Status.CONFIRMED, Booking.Status.COMPLETED}
                ):
                    result = "success"
                elif payment.status in {
                    Payment.Status.INITIATED,
                    Payment.Status.REFUND_PENDING,
                }:
                    result = "processing"
                else:
                    result = "failed"
            else:
                payment = services.mark_payment_failed(
                    tran_id=data["tran_id"],
                    status=self.callback_status,
                    raw_response=request.data,
                )
                result = (
                    "success"
                    if payment.status == Payment.Status.PAID
                    else self.callback_status
                )
        except GatewayUnavailable:
            result = "processing"
            payment = Payment.objects.filter(tran_id=data["tran_id"]).first()
        return HttpResponseRedirect(
            _frontend_result_url(result, payment.booking_id if payment else None)
        )


class PaymentSuccessView(GatewayCallbackView):
    requires_validation = True


class PaymentFailView(GatewayCallbackView):
    callback_status = "failed"


class PaymentCancelView(GatewayCallbackView):
    callback_status = "cancelled"


@method_decorator(csrf_exempt, name="dispatch")
class PaymentIPNView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Payments"],
        summary="Receive and verify an SSLCommerz IPN",
        request=GatewayCallbackSerializer,
        responses={200: None},
    )
    def post(self, request):
        serializer = GatewayCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        status_value = data.get("status", "").lower()
        if status_value in {"valid", "validated"}:
            if not data.get("val_id"):
                raise ValidationError({"val_id": "This field is required."})
            payment = services.process_gateway_result(
                tran_id=data["tran_id"],
                val_id=data["val_id"],
                raw_response=request.data,
            )
        elif status_value in {"failed", "cancelled", "canceled"}:
            payment = services.mark_payment_failed(
                tran_id=data["tran_id"],
                status=status_value,
                raw_response=request.data,
            )
        else:
            raise ValidationError({"status": "Unsupported gateway status."})
        return Response(
            {"status": payment.status},
            status=status.HTTP_200_OK,
        )


def _frontend_result_url(result: str, booking_id) -> str:
    query = urlencode(
        {
            "status": result,
            "booking": str(booking_id) if booking_id else "",
        }
    )
    return f"{settings.FRONTEND_URL.rstrip('/')}/payment/result?{query}"
