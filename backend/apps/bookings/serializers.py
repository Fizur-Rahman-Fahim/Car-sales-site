from rest_framework import serializers

from . import services
from .models import Booking


class BookingCreateSerializer(serializers.Serializer):
    car_id = serializers.UUIDField()

    def create(self, validated_data):
        return services.create_booking(
            self.context["request"].user,
            validated_data["car_id"],
            request=self.context["request"],
        )


class BookingCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class BookingSerializer(serializers.ModelSerializer):
    car_title = serializers.CharField(source="car.title", read_only=True)
    car_slug = serializers.CharField(source="car.slug", read_only=True)
    car_brand = serializers.CharField(source="car.brand.name", read_only=True)
    user_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Booking
        fields = (
            "id",
            "booking_no",
            "user_id",
            "car",
            "car_title",
            "car_slug",
            "car_brand",
            "status",
            "price_snapshot",
            "booking_percentage",
            "booking_amount",
            "remaining_amount",
            "expires_at",
            "confirmed_at",
            "cancelled_at",
            "completed_at",
            "cancel_reason",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class BookingListFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Booking.Status.choices, required=False)
