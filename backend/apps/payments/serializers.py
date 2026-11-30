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


class AdminPaymentSerializer(PaymentSerializer):
    customer_name = serializers.CharField(
        source="booking.user.full_name",
        read_only=True,
    )
    car_title = serializers.CharField(source="booking.car.title", read_only=True)

    class Meta(PaymentSerializer.Meta):
        fields = PaymentSerializer.Meta.fields + ("customer_name", "car_title")


class AdminPaymentListFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Payment.Status.choices,
        required=False,
    )
    search = serializers.CharField(max_length=100, required=False, allow_blank=True)
    page = serializers.IntegerField(min_value=1, required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=50, required=False)

    def validate(self, attrs):
        unknown_fields = set(self.initial_data) - {
            "status",
            "search",
            "page",
            "page_size",
        }
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown query parameter." for field in unknown_fields}
            )
        return attrs


class RefundRequestSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    remarks = serializers.CharField(max_length=255, allow_blank=False)
