from django.urls import path

from .views import (
    AdminPaymentListView,
    InitiatePaymentView,
    PaymentCancelView,
    PaymentDetailView,
    PaymentFailView,
    PaymentIPNView,
    PaymentSuccessView,
    RefundPaymentView,
)

urlpatterns = [
    path("payments/initiate/", InitiatePaymentView.as_view(), name="payment-initiate"),
    path("admin/payments/", AdminPaymentListView.as_view(), name="admin-payments"),
    path("payments/success/", PaymentSuccessView.as_view(), name="payment-success"),
    path("payments/fail/", PaymentFailView.as_view(), name="payment-fail"),
    path("payments/cancel/", PaymentCancelView.as_view(), name="payment-cancel"),
    path("payments/ipn/", PaymentIPNView.as_view(), name="payment-ipn"),
    path(
        "payments/<uuid:payment_id>/",
        PaymentDetailView.as_view(),
        name="payment-detail",
    ),
    path(
        "admin/payments/<uuid:payment_id>/refund/",
        RefundPaymentView.as_view(),
        name="payment-refund",
    ),
]
