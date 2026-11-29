from decimal import Decimal

from rest_framework import serializers

from apps.bookings.models import Booking

from .models import Payment


class PaymentInitiateSerializer(serializers.Serializer):
    booking_id = serializers.UUIDField()

    def validate_booking_id(self, value):
        user = self.context["request"].user
        if not Booking.objects.filter(pk=value, user=user).exists():
            raise serializers.ValidationError("Booking not found.")
        return value


class PaymentInitiatedSerializer(serializers.Serializer):
    gateway_url = serializers.URLField()
    payment_id = serializers.UUIDField()


class GatewayCallbackSerializer(serializers.Serializer):
    tran_id = serializers.CharField(max_length=30)
    val_id = serializers.CharField(max_length=50, required=False, allow_blank=True)
    status = serializers.CharField(max_length=30, required=False, allow_blank=True)


class PaymentSerializer(serializers.ModelSerializer):
    booking_no = serializers.CharField(source="booking.booking_no", read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "booking",
            "booking_no",
            "tran_id",
            "amount",
            "currency",
            "status",
            "val_id",
            "bank_tran_id",
            "card_type",
            "store_amount",
            "gateway_fee",
            "refund_amount",
            "refund_ref_id",
            "refund_status",
            "paid_at",
            "refunded_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class RefundRequestSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    remarks = serializers.CharField(max_length=255, allow_blank=False)
